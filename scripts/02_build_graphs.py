"""Stage 2: build correlation graphs (MST, PMFG, bootstrapped MST) for windows of daily log returns.

Two modes (run from the project root):

  rolling  sliding windows over the whole sample, each labelled pre / spanning / post / normal
           relative to the nearest political event in config/events.csv
      .venv/Scripts/python klci_election/scripts/02_build_graphs.py rolling --window 60 --step 5

  event    one 'pre' and one 'post' window of D trading days around every event
           (D = 22 is the paper's one-month design)
      .venv/Scripts/python klci_election/scripts/02_build_graphs.py event --days 22

Writes into klci_election/graphs/<name>/
    windows.csv       one row per window: dates, phase label, window-level metrics
    corr.npy          [K, N, N] float32 Pearson correlations (NaN rows/cols for excluded stocks)
    boot_mst_freq.npy [K, N, N] float32 share of bootstrap replicates with that MST edge
    edges.csv         MST and PMFG edges per window with corr, distance and bootstrap frequency
    node_metrics.csv  per window x stock: degree, betweenness, closeness, PMFG eigenvector, ...
    nodes.csv         node order (code, name, sector)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klgraph as gl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def load():
    r = pd.read_csv(ROOT / "data/processed/log_returns.csv", index_col="date", parse_dates=True)
    r = r.iloc[1:]  # first row has no return
    tick = pd.read_csv(ROOT / "config/tickers.csv")
    ev = pd.read_csv(ROOT / "config/events.csv")
    ev = ev[pd.to_datetime(ev.date).between(r.index.min(), r.index.max())].reset_index(drop=True)
    return r[tick.code], tick, ev


def build(windows: list[dict], r: pd.DataFrame, args, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    codes = np.array(r.columns)
    n_all = len(codes)
    R = r.to_numpy()
    rng = np.random.default_rng(args.seed)
    K = len(windows)
    corr_all = np.full((K, n_all, n_all), np.nan, np.float32)
    boot_all = np.full((K, n_all, n_all), np.nan, np.float32)
    rows, edges, nodes = [], [], []
    t0 = time.time()
    for k, w in enumerate(windows):
        block = R[w["start"]: w["end"] + 1]
        ok = np.isnan(block).mean(axis=0) <= args.max_missing
        idx = np.flatnonzero(ok)
        sub = block[:, idx]
        c = gl.corr_pairwise(sub)
        mst = gl.mst_edges(c)
        pmfg = gl.pmfg_edges(c) if not args.no_pmfg else []
        boot = gl.block_bootstrap_mst(sub, args.n_boot, args.block, rng) if args.n_boot else np.zeros_like(c)
        corr_all[k][np.ix_(idx, idx)] = c
        boot_all[k][np.ix_(idx, idx)] = boot
        d = gl.corr_distance(c)
        pm = set(pmfg)
        for i, j in sorted(set(mst) | pm):
            edges.append({"window_id": k, "src": codes[idx[i]], "dst": codes[idx[j]],
                          "corr": c[i, j], "dist": d[i, j], "in_mst": (i, j) in set(mst),
                          "in_pmfg": (i, j) in pm, "boot_mst_freq": boot[i, j]})
        for name, vals in gl.node_metrics(len(idx), mst, pmfg, boot).items():
            for i, v in enumerate(vals):
                nodes.append((k, codes[idx[i]], name, v))
        rows.append({"window_id": k, **{kk: vv for kk, vv in w.items() if kk not in ("start", "end")},
                     "start_date": r.index[w["start"]].date(), "end_date": r.index[w["end"]].date(),
                     "n_days": w["end"] - w["start"] + 1,
                     "excluded": ";".join(codes[~ok]),
                     **gl.window_metrics(c, mst, boot)})
        if (k + 1) % 25 == 0 or k + 1 == K:
            print(f"  {k + 1}/{K} windows  {time.time() - t0:.0f}s", flush=True)

    pd.DataFrame(rows).to_csv(out / "windows.csv", index=False, float_format="%.6g")
    pd.DataFrame(edges).to_csv(out / "edges.csv", index=False, float_format="%.6g")
    nm = pd.DataFrame(nodes, columns=["window_id", "code", "metric", "value"])
    nm.pivot_table(index=["window_id", "code"], columns="metric", values="value", sort=False
                   ).reset_index().to_csv(out / "node_metrics.csv", index=False, float_format="%.6g")
    np.save(out / "corr.npy", corr_all)
    np.save(out / "boot_mst_freq.npy", boot_all)
    (out / "params.json").write_text(json.dumps(vars(args), indent=2, default=str))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    pr = sub.add_parser("rolling"); pr.add_argument("--window", type=int, default=60)
    pr.add_argument("--step", type=int, default=5)
    pr.add_argument("--horizon", type=int, default=None, help="label horizon in trading days (default = window)")
    pe = sub.add_parser("event"); pe.add_argument("--days", type=int, default=22)
    for p in (pr, pe):
        p.add_argument("--n-boot", type=int, default=200)
        p.add_argument("--block", type=int, default=5, help="moving-block length in trading days")
        p.add_argument("--max-missing", type=float, default=0.10,
                       help="exclude a stock from a window if more of its returns are missing")
        p.add_argument("--no-pmfg", action="store_true")
        p.add_argument("--seed", type=int, default=2023)
        p.add_argument("--start", default=None, help="first date used (default: whole sample)")
        p.add_argument("--name", default=None, help="output folder name under graphs/")
    args = ap.parse_args()

    r, tick, ev = load()
    if args.start:
        r = r.loc[args.start:]
    ev = ev[pd.to_datetime(ev.date) >= r.index.min()].reset_index(drop=True)
    ev_pos = gl.event_positions(r.index, ev)
    T = len(r)

    if args.mode == "rolling":
        hz = args.horizon or args.window
        windows = []
        for s in range(0, T - args.window + 1, args.step):
            e = s + args.window - 1
            windows.append({"start": s, "end": e, **gl.label_window(s, e, ev_pos, ev, hz)})
        name = args.name or f"rolling_w{args.window}_s{args.step}"
    else:
        D = args.days
        windows = []
        for k, p in enumerate(ev_pos):
            e = ev.iloc[k]
            meta = {"event": e.event, "event_type": e.type, "event_date": e.date}
            if p - D >= 0:
                windows.append({"start": p - D, "end": p - 1, "phase": "pre", **meta})
            if p + D <= T:
                windows.append({"start": p, "end": p + D - 1, "phase": "post", **meta})
        name = args.name or f"event_d{D}"

    out = ROOT / "graphs" / name
    print(f"{args.mode}: {len(windows)} windows over {r.index[0].date()}..{r.index[-1].date()} -> {out}")
    build(windows, r, args, out)
    tick.to_csv(out / "nodes.csv", index=False)
    if args.mode == "rolling":
        print(pd.read_csv(out / "windows.csv").phase.value_counts().to_string())


if __name__ == "__main__":
    main()
