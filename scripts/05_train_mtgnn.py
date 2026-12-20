"""Stage 5: train MTGNN to forecast stock volatility and test whether a graph helps, overall and
around elections.

Task: from the last L = 22 trading days of [log return, log range volatility, KLCI return] for all
30 stocks, forecast each stock's log Parkinson volatility for the next H = 5 trading days.

Models
  MTGNN-learned  graph learned from node embeddings (the main model)
  MTGNN-mst      same network on the fixed MST of training-period correlations (the paper's graph)
  MTGNN-nograph  same network with graph convolution switched off (ablation)
  HAR            per-stock heterogeneous autoregression on 1-, 5- and 22-day mean volatility
                 (Corsi 2009), the standard volatility benchmark
  naive          last observed volatility

Split by date (from panel.npz): train 2018-2021, validation 2022, test 2023-2026.
Errors are in log-volatility units, on stock-days where the stock traded.

    .venv/Scripts/python klci_election/scripts/05_train_mtgnn.py --seeds 0 1 2
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "scripts"))
from mtgnn import MTGNN  # noqa: E402
import klgraph as gl  # noqa: E402


# ------------------------------------------------------------------ data
def load_data(L: int, H: int):
    z = np.load(ROOT / "tensors/panel.npz")
    X, mask, split = z["X"], z["mask"], z["split"]
    T, N, _ = X.shape
    vol = X[..., 1].copy()
    vol[~mask] = np.nan
    feats = np.concatenate([X, np.repeat(z["market"][:, None, None], N, axis=1)], axis=-1)  # [T,N,3]
    tr = split == 0
    mu = np.array([np.nanmean(np.where(mask[tr], feats[tr, :, f], np.nan), axis=0) for f in range(3)]).T  # [N,3]
    sd = np.array([np.nanstd(np.where(mask[tr], feats[tr, :, f], np.nan), axis=0) for f in range(3)]).T
    mu = np.nan_to_num(mu); sd = np.where(np.isnan(sd) | (sd == 0), 1, sd)
    Z = np.where(mask[..., None], (feats - mu) / sd, 0).astype(np.float32)
    Z[..., 2] = ((feats[..., 2] - mu[:, 2]) / sd[:, 2])  # market return is never missing
    # samples: input days t-L+1..t, targets t+1..t+H, all in one split
    ts = np.array([t for t in range(L - 1, T - H) if len(set(split[t + 1: t + H + 1])) == 1])
    s_split = split[ts + 1]
    idx_in = ts[:, None] + np.arange(-L + 1, 1)[None]
    idx_out = ts[:, None] + np.arange(1, H + 1)[None]
    xin = Z[idx_in].transpose(0, 3, 2, 1)  # [S, C, N, L]
    y = vol[idx_out]  # [S, H, N] raw log vol, NaN where missing
    return dict(z=z, vol=vol, mask=mask, ts=ts, s_split=s_split, xin=xin, y=y,
                vmu=mu[:, 1].astype(np.float32), vsd=sd[:, 1].astype(np.float32),
                dates=pd.to_datetime(z["dates"]), codes=list(z["codes"]), N=N)


def har_features(vol: np.ndarray, ts: np.ndarray) -> np.ndarray:
    """[S, N, 3]: mean log vol over the last 1, 5 and 22 days (NaN-aware)."""
    out = []
    for w in (1, 5, 22):
        idx = ts[:, None] + np.arange(-w + 1, 1)[None]
        with np.errstate(all="ignore"):
            out.append(np.nanmean(vol[idx], axis=1))
    return np.stack(out, -1)


def fit_har(D, H):
    F_ = har_features(D["vol"], D["ts"])  # [S,N,3]
    tr = D["s_split"] == 0
    pred = np.full_like(D["y"], np.nan)
    for i in range(D["N"]):
        for h in range(H):
            f = F_[:, i]; yy = D["y"][:, h, i]
            ok = tr & ~np.isnan(f).any(1) & ~np.isnan(yy)
            A = np.c_[np.ones(ok.sum()), f[ok]]
            beta = np.linalg.lstsq(A, yy[ok], rcond=None)[0]
            good = ~np.isnan(f).any(1)
            pred[good, h, i] = np.c_[np.ones(good.sum()), f[good]] @ beta
    # fallback where the stock has no history yet
    return np.where(np.isnan(pred), np.nanmean(D["y"][tr]), pred)


def naive(D, H):
    last = np.nan_to_num(har_features(D["vol"], D["ts"])[..., 0], nan=float(np.nanmean(D["y"])))
    return np.repeat(last[:, None], H, axis=1)


# ------------------------------------------------------------------ training
def train_mtgnn(D, mode, seed, args, prior):
    torch.manual_seed(seed); np.random.seed(seed)
    dev = torch.device("cpu")
    model = MTGNN(D["N"], 3, args.seq_len, args.horizon, graph_mode=mode,
                  fixed_adj=torch.tensor(prior) if mode == "fixed" else None, k=args.k).to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=args.wd)
    vmu, vsd = torch.tensor(D["vmu"]), torch.tensor(D["vsd"])
    xin = torch.tensor(D["xin"]); y = torch.tensor(D["y"])
    ym = ~torch.isnan(y); yz = torch.where(ym, (y - vmu) / vsd, torch.zeros_like(y))
    tr = np.flatnonzero(D["s_split"] == 0); va = np.flatnonzero(D["s_split"] == 1)

    def loss_on(ix):
        out = model(xin[ix])
        m = ym[ix]
        return ((out - yz[ix]) ** 2)[m].mean()

    best, best_state, bad = np.inf, None, 0
    for ep in range(args.epochs):
        model.train()
        perm = np.random.permutation(tr)
        for b in range(0, len(perm), args.batch):
            ix = perm[b: b + args.batch]
            opt.zero_grad(); l = loss_on(ix); l.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0); opt.step()
        model.eval()
        with torch.no_grad():
            v = float(loss_on(va))
        if v < best - 1e-5:
            best, bad = v, 0
            best_state = {k: t.clone() for k, t in model.state_dict().items()}
        else:
            bad += 1
            if bad >= args.patience:
                break
    model.load_state_dict(best_state); model.eval()
    with torch.no_grad():
        pred = torch.cat([model(xin[b: b + 256]) for b in range(0, len(xin), 256)]) * vsd + vmu
        A = model.adjacency()
        A_dense = model.gc.dense() if mode == "learned" else None
    return pred.numpy(), (None if A is None else A.numpy()), (None if A_dense is None else A_dense.numpy()), ep + 1, best


# ------------------------------------------------------------------ evaluation
def errors(pred, D, sel, h):
    e = pred[sel, h] - D["y"][sel, h]
    e = e[~np.isnan(e)]
    return np.abs(e).mean(), np.sqrt((e ** 2).mean()), e.size


def dm_test(pa, pb, D, sel, h=0, lag=5):
    """Diebold-Mariano on the daily cross-sectional mean squared-error difference, Newey-West s.e.
    Negative statistic: model a has the lower error."""
    ea = (pa[sel, h] - D["y"][sel, h]) ** 2
    eb = (pb[sel, h] - D["y"][sel, h]) ** 2
    d = np.nanmean(ea - eb, axis=1)
    d = d[~np.isnan(d)]
    n, dc = len(d), d - d.mean()
    v = dc @ dc / n + 2 * sum((1 - k / (lag + 1)) * (dc[k:] @ dc[:-k]) / n for k in range(1, lag + 1))
    s = d.mean() / np.sqrt(v / n)
    return s, 2 * stats.norm.sf(abs(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--modes", nargs="+", default=["learned", "fixed", "none"])
    ap.add_argument("--seq-len", type=int, default=22)
    ap.add_argument("--horizon", type=int, default=5)
    ap.add_argument("--k", type=int, default=8, help="top-k neighbours kept per stock in the learned graph")
    ap.add_argument("--epochs", type=int, default=150)
    ap.add_argument("--patience", type=int, default=20)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--wd", type=float, default=1e-4)
    ap.add_argument("--out", default="results/mtgnn_vol")
    args = ap.parse_args()
    torch.set_num_threads(max(1, torch.get_num_threads()))
    out = ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "params.json").write_text(json.dumps(vars(args), indent=2))

    D = load_data(args.seq_len, args.horizon)
    H = args.horizon
    prior = D["z"]["A_prior_mst"] + np.eye(D["N"], dtype=np.float32) * 0  # self loops added inside MixProp
    names = {"learned": "MTGNN-learned", "fixed": "MTGNN-mst", "none": "MTGNN-nograph"}
    print(f"samples train/val/test: {np.bincount(D['s_split']).tolist()}, stocks {D['N']}, L={args.seq_len}, H={H}")

    preds = {"naive": naive(D, H), "HAR": fit_har(D, H)}
    runs, adjs = [], {}
    for mode in args.modes:
        seed_preds = []
        for s in args.seeds:
            t0 = time.time()
            p, A, Ad, ep, vbest = train_mtgnn(D, mode, s, args, prior)
            seed_preds.append(p)
            preds[f"{names[mode]}#s{s}"] = p
            if A is not None and mode == "learned":
                adjs[s] = (A, Ad)
            runs.append({"model": names[mode], "seed": s, "epochs": ep, "best_val_mse_z": vbest,
                         "seconds": round(time.time() - t0, 1)})
            print(f"  {names[mode]} seed {s}: {ep} epochs, val mse(z) {vbest:.4f}, {time.time() - t0:.0f}s", flush=True)
        preds[names[mode]] = np.mean(seed_preds, axis=0)  # seed ensemble
    pd.DataFrame(runs).to_csv(out / "runs.csv", index=False)

    # ---- metrics: overall and by election phase of the first target day
    phase = D["z"]["event_phase"][D["ts"] + 1]
    ph_name = {0: "normal", 1: "pre (<=22d before)", 2: "post (<=22d after)"}
    rows = []
    for name, p in preds.items():
        for sp, spn in ((1, "val"), (2, "test")):
            for ph in (None, 0, 1, 2):
                sel = (D["s_split"] == sp) & (True if ph is None else phase == ph)
                if sel.sum() == 0:
                    continue
                for h in (0, H - 1):
                    mae, rmse, n = errors(p, D, sel, h)
                    rows.append({"model": name, "split": spn, "phase": "all" if ph is None else ph_name[ph],
                                 "horizon": h + 1, "mae": mae, "rmse": rmse, "n_stock_days": n,
                                 "n_days": int(sel.sum())})
    M = pd.DataFrame(rows)
    M.to_csv(out / "metrics.csv", index=False, float_format="%.5f")

    # ---- Diebold-Mariano on the test set, h = 1
    test = D["s_split"] == 2
    dm_rows = []
    for a, b in [("MTGNN-learned", "HAR"), ("MTGNN-learned", "MTGNN-nograph"), ("MTGNN-learned", "MTGNN-mst"),
                 ("MTGNN-mst", "MTGNN-nograph"), ("HAR", "naive")]:
        if a in preds and b in preds:
            for ph in (None, 1, 2):
                sel = test & (True if ph is None else phase == ph)
                s, pval = dm_test(preds[a], preds[b], D, sel)
                dm_rows.append({"a": a, "b": b, "phase": "all" if ph is None else ph_name[ph],
                                "dm_stat": s, "p_value": pval, "n_days": int(sel.sum())})
    DM = pd.DataFrame(dm_rows)
    DM.to_csv(out / "dm_tests.csv", index=False, float_format="%.4f")

    # ---- per test event: MAE (h=1) in the 22 days before and after
    ev = pd.read_csv(ROOT / "config/events.csv")
    dates = D["dates"]
    pos = gl.event_positions(dates, ev)
    ev_rows = []
    tdates = D["ts"] + 1
    for k, p0 in enumerate(pos):
        for ph, lo, hi in (("pre", p0 - 22, p0 - 1), ("post", p0, p0 + 21)):
            sel = (tdates >= lo) & (tdates <= hi)
            if sel.sum() < 10:
                continue
            row = {"event": ev.event[k], "date": ev.date[k], "window": ph,
                   "split": ["train", "val", "test"][int(np.bincount(D["s_split"][sel]).argmax())]}
            for name in ("naive", "HAR", "MTGNN-nograph", "MTGNN-mst", "MTGNN-learned"):
                if name in preds:
                    row[name] = errors(preds[name], D, sel, 0)[0]
            ev_rows.append(row)
    EV = pd.DataFrame(ev_rows)
    EV.to_csv(out / "event_mae_h1.csv", index=False, float_format="%.4f")

    # ---- learned graph
    codes = D["codes"]
    if adjs:
        A_mean = np.mean([a for a, _ in adjs.values()], axis=0)
        pd.DataFrame(A_mean, index=codes, columns=codes).to_csv(out / "learned_adj_mean.csv", float_format="%.4f")
        prior_e = {(i, j) for i in range(len(codes)) for j in range(len(codes)) if i < j and prior[i, j] > 0}
        sym = np.maximum(A_mean, A_mean.T)
        iu = np.triu_indices(len(codes), 1)
        order = np.argsort(-sym[iu])[: len(prior_e)]
        top = {(int(iu[0][o]), int(iu[1][o])) for o in order}
        sec = pd.read_csv(ROOT / "config/tickers.csv").set_index("code").loc[codes, "sector"].str.rstrip("s").to_numpy()
        same_sector = np.mean([sec[i] == sec[j] for i, j in top])
        base_sector = np.mean([sec[i] == sec[j] for i, j in zip(*iu)])
        seeds = list(adjs)
        jac = [len(_top(adjs[a][0], len(prior_e)) & _top(adjs[b][0], len(prior_e))) /
               len(_top(adjs[a][0], len(prior_e)) | _top(adjs[b][0], len(prior_e)))
               for x, a in enumerate(seeds) for b in seeds[x + 1:]]
        out_deg = (A_mean > 0).sum(1); in_w = A_mean.sum(0)
        G = {"top_edges_overlap_with_mst_prior": len(top & prior_e) / len(prior_e),
             "random_expected_overlap": len(prior_e) / len(iu[0]),
             "top_edges_same_sector_share": same_sector, "all_pairs_same_sector_share": base_sector,
             "top_edges_jaccard_between_seeds": float(np.mean(jac)) if jac else None,
             "most_influential_in_weight": [codes[i] for i in np.argsort(-in_w)[:5]]}
        (out / "learned_graph.json").write_text(json.dumps(G, indent=2))
        pd.DataFrame([{"src": codes[i], "dst": codes[j], "weight": sym[i, j], "in_mst_prior": (i, j) in prior_e,
                       "same_sector": sec[i] == sec[j]} for i, j in sorted(top, key=lambda e: -sym[e])]
                     ).to_csv(out / "learned_top_edges.csv", index=False, float_format="%.4f")
    np.savez_compressed(out / "predictions.npz", ts=D["ts"], split=D["s_split"], y=D["y"],
                        **{k.replace("#", "_"): v.astype(np.float32) for k, v in preds.items()})
    _summary(out, M, DM, EV, H)


def _top(A, m):
    s = np.maximum(A, A.T); iu = np.triu_indices(A.shape[0], 1)
    o = np.argsort(-s[iu])[:m]
    return {(int(iu[0][x]), int(iu[1][x])) for x in o}


def _summary(out, M, DM, EV, H):
    ens = [m for m in M.model.unique() if "#" not in m]
    t = M[(M.split == "test") & M.model.isin(ens)]
    lines = ["# MTGNN volatility forecasts: summary", "", "Tables are plain text; open in a monospace font.", ""]
    for h in (1, H):
        p = t[t.horizon == h].pivot(index="model", columns="phase", values="mae").loc[ens]
        lines += [f"## Test MAE (log volatility), horizon {h}", "", p.round(4).to_string(), ""]
    seeds = M[(M.split == "test") & M.model.str.contains("#") & (M.phase == "all") & (M.horizon == 1)].copy()
    seeds["family"] = seeds.model.str.split("#").str[0]
    lines += ["## Seed spread (test, all days, h = 1)", "",
              seeds.groupby("family").mae.agg(["mean", "std", "min", "max"]).round(4).to_string(), "",
              "## Diebold-Mariano, test, h = 1 (negative: first model better)", "",
              DM.round(4).to_string(index=False), "",
              "## MAE h = 1 in the 22 days before / after each event", "",
              EV.round(4).to_string(index=False), ""]
    if (out / "learned_graph.json").exists():
        lines += ["## Learned graph", "", "```", (out / "learned_graph.json").read_text(), "```"]
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
