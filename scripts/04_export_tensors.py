"""Stage 4: export model-ready tensors.

    .venv/Scripts/python klci_election/scripts/04_export_tensors.py --graphs rolling_w60_s5

Writes klci_election/tensors/
  panel.npz            for MTGNN / Graph WaveNet / A3T-GCN (node-level forecasting)
      X        [T, N, 2] float32  log return, log Parkinson range volatility (0 where missing)
      mask     [T, N]    bool     True where the stock traded that day
      market   [T]       float32  KLCI index log return
      dates    [T]       str
      codes    [N]       str
      split    [T]       int8     0 train / 1 val / 2 test (chronological, see --val-start/--test-start)
      event_offset [T]   float32  signed trading days to the nearest event (NaN if > 60 away)
      event_phase  [T]   int8     0 normal / 1 pre (<= 22 days before) / 2 post (<= 22 days after)
      A_prior_mst, A_prior_pmfg [N, N]  graphs from training-period correlations only (no leakage)
      A_sector     [N, N]           1 if same sector
  snapshots_<graphs>.pt  for EvolveGCN (dynamic graph, one snapshot per window): list of dicts with
      edge_index [2, E] (MST edges plus any pair with bootstrap MST frequency >= 0.5, both directions),
      edge_weight [E] (correlation), x [N, F] node features, node_mask [N], y_* next-window targets
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klgraph as gl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tensors"


def adjacency(edges, n):
    a = np.zeros((n, n), np.float32)
    for i, j in edges:
        a[i, j] = a[j, i] = 1
    return a


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--graphs", default="rolling_w60_s5")
    ap.add_argument("--start", default="2018-01-01")
    ap.add_argument("--val-start", default="2022-01-01")
    ap.add_argument("--test-start", default="2023-01-01")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    P = ROOT / "data/processed"
    tick = pd.read_csv(ROOT / "config/tickers.csv")
    codes = list(tick.code)
    r = pd.read_csv(P / "log_returns.csv", index_col="date", parse_dates=True)[codes].loc[args.start:]
    pv = pd.read_csv(P / "parkinson_vol.csv", index_col="date", parse_dates=True)[codes].loc[r.index]
    mk = pd.read_csv(P / "klci_index.csv", index_col="date", parse_dates=True).loc[r.index, "log_return"]
    mask = r.notna().to_numpy()
    X = np.stack([r.fillna(0).to_numpy(), np.log(pv.to_numpy() + 1e-4)], axis=-1)
    X[..., 1][~mask] = 0
    dates = r.index
    split = np.where(dates < args.val_start, 0, np.where(dates < args.test_start, 1, 2)).astype(np.int8)

    ev = pd.read_csv(ROOT / "config/events.csv")
    ev = ev[pd.to_datetime(ev.date).between(dates.min(), dates.max())].reset_index(drop=True)
    pos = gl.event_positions(dates, ev)
    t = np.arange(len(dates))
    off = t[:, None] - pos[None, :]  # >= 0 on/after the event
    nearest = off[np.arange(len(t)), np.abs(off).argmin(axis=1)]
    offset = np.where(np.abs(nearest) <= 60, nearest, np.nan).astype(np.float32)
    phase = np.where((nearest < 0) & (nearest >= -22), 1, np.where((nearest >= 0) & (nearest < 22), 2, 0)).astype(np.int8)

    # prior graphs from training data only
    tr = r.loc[: pd.Timestamp(args.val_start) - pd.Timedelta(days=1)]
    ok = tr.notna().mean() > 0.5
    c = gl.corr_pairwise(tr.to_numpy())
    c[~ok.to_numpy()] = c[:, ~ok.to_numpy()] = np.nan
    idx = np.flatnonzero(ok)
    sub = c[np.ix_(idx, idx)]
    A_mst = np.zeros((len(codes),) * 2, np.float32)
    A_pmfg = np.zeros_like(A_mst)
    A_mst[np.ix_(idx, idx)] = adjacency(gl.mst_edges(sub), len(idx))
    A_pmfg[np.ix_(idx, idx)] = adjacency(gl.pmfg_edges(sub), len(idx))
    sec = tick.sector.str.replace(r"s$", "", regex=True).to_numpy()
    A_sec = (sec[:, None] == sec[None, :]).astype(np.float32)
    np.fill_diagonal(A_sec, 0)

    np.savez_compressed(OUT / "panel.npz", X=X.astype(np.float32), mask=mask, market=mk.fillna(0).to_numpy(np.float32),
                        dates=dates.strftime("%Y-%m-%d").to_numpy().astype("U10"), codes=np.array(codes, dtype="U4"), split=split,
                        event_offset=offset, event_phase=phase,
                        A_prior_mst=A_mst, A_prior_pmfg=A_pmfg, A_sector=A_sec)
    print(f"panel.npz: X {X.shape}, train/val/test days {np.bincount(split).tolist()}, "
          f"prior graphs from {tr.index.min().date()}..{tr.index.max().date()} "
          f"(excluded: {', '.join(np.array(codes)[~ok.to_numpy()]) or 'none'})")

    # ---- EvolveGCN snapshots from the rolling graphs
    G = ROOT / "graphs" / args.graphs
    if not G.exists():
        print(f"no graphs/{args.graphs}: skip snapshots"); return
    W = pd.read_csv(G / "windows.csv")
    corr = np.load(G / "corr.npy")
    boot = np.load(G / "boot_mst_freq.npy")
    nm = pd.read_csv(G / "node_metrics.csv")
    E = pd.read_csv(G / "edges.csv")
    feat_cols = ["mst_degree_centrality", "mst_betweenness", "mst_closeness", "pmfg_degree",
                 "pmfg_eigenvector", "boot_expected_mst_degree"]
    ci = {c_: i for i, c_ in enumerate(codes)}
    pv_full = pd.read_csv(P / "parkinson_vol.csv", index_col="date", parse_dates=True)[codes]
    rr_full = pd.read_csv(P / "log_returns.csv", index_col="date", parse_dates=True)[codes]
    snaps = []
    for k, w in W.iterrows():
        n = len(codes)
        node_mask = ~np.isnan(np.diag(corr[k]))
        x = np.zeros((n, len(feat_cols) + 3), np.float32)
        m = nm[nm.window_id == k].set_index("code")
        for cd, row in m.iterrows():
            x[ci[cd], :len(feat_cols)] = row[feat_cols].fillna(0).to_numpy()
        seg_r = rr_full.loc[w.start_date:w.end_date]
        seg_v = pv_full.loc[w.start_date:w.end_date]
        x[:, -3] = seg_r.mean().fillna(0).to_numpy()
        x[:, -2] = seg_r.std().fillna(0).to_numpy()
        x[:, -1] = np.log(seg_v.mean().fillna(0).to_numpy() + 1e-4)
        e = E[(E.window_id == k) & (E.in_mst | (E.boot_mst_freq >= 0.5))]
        src = e.src.map(ci).to_numpy(); dst = e.dst.map(ci).to_numpy()
        snaps.append({"window_id": int(k), "start_date": w.start_date, "end_date": w.end_date,
                      "phase": w.phase, "event": w.event if isinstance(w.event, str) else "",
                      "edge_index": torch.tensor(np.stack([np.r_[src, dst], np.r_[dst, src]]), dtype=torch.long),
                      "edge_weight": torch.tensor(np.r_[e["corr"], e["corr"]], dtype=torch.float32),
                      "edge_boot_freq": torch.tensor(np.r_[e.boot_mst_freq, e.boot_mst_freq], dtype=torch.float32),
                      "x": torch.tensor(x), "node_mask": torch.tensor(node_mask),
                      "corr": torch.tensor(np.nan_to_num(corr[k])), "boot": torch.tensor(np.nan_to_num(boot[k]))})
    # next-window targets: link prediction (MST edges of t+1) and node volatility of t+1
    for a, b in zip(snaps[:-1], snaps[1:]):
        a["y_next_edge_index"] = b["edge_index"]
        a["y_next_logvol"] = b["x"][:, -1]
    torch.save({"codes": codes, "feature_names": feat_cols + ["mean_ret", "std_ret", "log_park_vol"],
                "snapshots": snaps}, OUT / f"snapshots_{args.graphs}.pt")
    print(f"snapshots_{args.graphs}.pt: {len(snaps)} snapshots, "
          f"mean edges {np.mean([s['edge_index'].shape[1] / 2 for s in snaps]):.1f}")


if __name__ == "__main__":
    main()
