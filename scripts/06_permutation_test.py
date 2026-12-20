"""Stage 6: event-study permutation test. Does the stock network change around elections more
than it changes around ordinary dates?

For an event on trading day p (first trading day on or after the polling date):
    pre  window = the D trading days before p,   post window = p .. p+D-1
    delta_m(p)  = metric m on post - metric m on pre             (window-level metrics)
    sim_m(p)    = similarity of the pre and post graphs           (pairwise metrics)
Differencing within an event removes the event's own level (an event fixed effect).

Null distribution: the same quantities at placebo dates, i.e. every trading day whose pre and
post windows do not contain a real event day (|p - event| >= D) and fit inside the sample.
Test of an event set of size n: draw n placebo dates without replacement, average, repeat
--n-perm times; two-sided p = share of placebo averages at least as far from the placebo
median as the real average (with +1 correction). Each event also gets its own percentile
among single placebo dates.

Node-level: change in each stock's expected MST degree (bootstrap), averaged over the events,
tested the same way, with Benjamini-Hochberg FDR over the 30 stocks.

    .venv/Scripts/python klci_election/scripts/06_permutation_test.py --days 22 60

Writes klci_election/results/permutation/ and caches per-window graphs in
klci_election/graphs/daily_d<D>/ (rebuilt only with --rebuild).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klgraph as gl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "permutation"


# ------------------------------------------------------------------ per-window graphs
def precompute(R: np.ndarray, D: int, n_boot: int, seed: int, cache: Path, rebuild: bool):
    f = cache / "windows.npz"
    if f.exists() and not rebuild:
        z = np.load(f)
        if int(z["n_boot"]) == n_boot and z["corr"].shape[0] == len(R) - D + 1:
            return z["corr"], z["mst"], z["boot"]
    cache.mkdir(parents=True, exist_ok=True)
    T, N = R.shape
    S = T - D + 1
    corr = np.full((S, N, N), np.nan, np.float32)
    mst = np.zeros((S, N, N), bool)
    boot = np.full((S, N, N), np.nan, np.float32)
    rng = np.random.default_rng(seed)
    t0 = time.time()
    for s in range(S):
        blk = R[s: s + D]
        ok = np.flatnonzero(np.isnan(blk).mean(0) <= 0.10)
        sub = blk[:, ok]
        c = gl.corr_pairwise(sub)
        ix = np.ix_(ok, ok)
        corr[s][ix] = c
        a = np.zeros((len(ok), len(ok)), bool)
        for i, j in gl.mst_edges(c):
            a[i, j] = a[j, i] = True
        mst[s][ix] = a
        boot[s][ix] = gl.block_bootstrap_mst(sub, n_boot, 5, rng)
        if (s + 1) % 250 == 0:
            print(f"    D={D}: {s + 1}/{S} windows, {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(f, corr=corr, mst=mst, boot=boot, n_boot=n_boot)
    return corr, mst, boot


def window_level(c, a, b, sector, codes):
    ok = ~np.isnan(np.diag(c))
    c, a, b = c[np.ix_(ok, ok)], a[np.ix_(ok, ok)], b[np.ix_(ok, ok)]
    n = len(c)
    iu = np.triu_indices(n, 1)
    d = gl.corr_distance(c)
    g = nx.from_numpy_array(a.astype(int))
    bdeg = b.sum(1)
    sec = sector[ok]
    cd = np.array(codes)[ok]
    edges = a[iu]
    return {
        "mean_corr": c[iu].mean(),
        "lambda_max_share": np.linalg.eigvalsh(c)[-1] / n,
        "normalized_tree_length": d[iu][edges].mean(),
        "mst_max_degree": a.sum(1).max(),
        "mst_diameter": nx.diameter(g),
        "mst_mean_boot_freq": b[iu][edges].mean(),
        "financial_share_of_degree": bdeg[sec == "Financial"].sum() / bdeg.sum(),
        "gaming_share_of_degree": bdeg[np.isin(cd, ["GENT", "GENM"])].sum() / bdeg.sum(),
    }


def pair_level(c1, a1, b1, c2, a2, b2):
    ok = ~np.isnan(np.diag(c1)) & ~np.isnan(np.diag(c2))
    sel = np.ix_(ok, ok)
    c1, a1, b1, c2, a2, b2 = (m[sel] for m in (c1, a1, b1, c2, a2, b2))
    iu = np.triu_indices(len(c1), 1)
    e1, e2 = a1[iu], a2[iu]
    v1, v2 = b1[iu], b2[iu]
    return {
        "mst_edge_jaccard": (e1 & e2).sum() / (e1 | e2).sum(),
        "boot_graph_cosine": v1 @ v2 / np.sqrt((v1 @ v1) * (v2 @ v2)),
        "corr_mean_abs_change": np.abs(c1[iu] - c2[iu]).mean(),
        "degree_rank_spearman": stats.spearmanr(b1.sum(1), b2.sum(1))[0],
    }


# ------------------------------------------------------------------ testing
def perm_test(real: np.ndarray, pool: np.ndarray, n_perm: int, rng) -> tuple[float, float, float]:
    """real: values at the n event dates; pool: values at eligible placebo dates."""
    n = len(real)
    draws = np.array([pool[rng.choice(len(pool), n, replace=False)].mean(0) for _ in range(n_perm)])
    centre = np.median(draws, axis=0)
    stat = real.mean(0)
    p = ((np.abs(draws - centre) >= np.abs(stat - centre)).sum(0) + 1) / (n_perm + 1)
    z = (stat - draws.mean(0)) / draws.std(0)
    return stat, p, z


def bh(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    q = p[o] * len(p) / np.arange(1, len(p) + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty_like(q); out[o] = np.minimum(q, 1)
    return out


def run(D, args, R, dates, codes, sector, events, rng):
    corr, mst, boot = precompute(R, D, args.n_boot, args.seed, ROOT / "graphs" / f"daily_d{D}", args.rebuild)
    T = len(R)
    W = [window_level(corr[s], mst[s], boot[s], sector, codes) for s in range(len(corr))]
    W = pd.DataFrame(W)
    wl_names = list(W.columns)
    # every possible event day p needs pre = window starting p-D and post = window starting p
    ps = np.arange(D, T - D + 1)
    delta = (W.iloc[ps].to_numpy() - W.iloc[ps - D].to_numpy())
    pair = pd.DataFrame([pair_level(corr[p - D], mst[p - D], boot[p - D], corr[p], mst[p], boot[p]) for p in ps])
    pl_names = list(pair.columns)
    deg = np.nansum(boot, axis=2)  # [S, N] expected MST degree over the stocks present
    deg[np.isnan(np.diagonal(boot, axis1=1, axis2=2))] = np.nan  # NaN for an excluded stock
    ddeg = deg[ps] - deg[ps - D]

    ev_pos = gl.event_positions(dates, events)
    is_ev = np.isin(ps, ev_pos)
    dist = np.abs(ps[:, None] - ev_pos[None]).min(1)
    placebo = dist >= D
    evrow = {int(p): k for k, p in enumerate(ev_pos) if p in set(ps)}
    print(f"  D={D}: {is_ev.sum()} events with full windows, {placebo.sum()} placebo dates")

    rows, per_event, nodes = [], [], []
    sets = {"all events": [k for k in evrow.values()],
            "elections": [k for k in evrow.values() if events.type[k] == "election"],
            "all except Sheraton/COVID": [k for k in evrow.values() if "Sheraton" not in events.event[k]],
            "elections from 2023 (post-paper)": [k for k in evrow.values()
                                                 if events.type[k] == "election" and events.date[k] >= "2023-01-01"]}
    p_of = {k: p for p, k in evrow.items()}
    row_of = {p: i for i, p in enumerate(ps)}
    lv = ["gaming_share_of_degree", "financial_share_of_degree", "mean_corr"]
    pre_lvl = W[lv].iloc[ps - D].to_numpy()  # level in the pre-event window (paper: GENM hub before the vote)
    post_lvl = W[lv].iloc[ps].to_numpy()
    vals = np.c_[delta, pair.to_numpy(), pre_lvl, post_lvl]
    names = ([f"delta {m}" for m in wl_names] + pl_names + [f"pre level {m}" for m in lv]
             + [f"post level {m}" for m in lv])
    for sname, ks in sets.items():
        if len(ks) < 2:
            continue
        ri = [row_of[p_of[k]] for k in ks]
        stat, p, z = perm_test(vals[ri], vals[placebo], args.n_perm, rng)
        base = vals[placebo].mean(0)
        for m, s_, b_, p_, z_ in zip(names, stat, base, p, z):
            rows.append({"window_days": D, "event_set": sname, "n_events": len(ks), "metric": m,
                         "event_mean": s_, "placebo_mean": b_, "z_vs_placebo": z_, "p_perm": p_})
        if sname == "elections":
            # per stock: only events and placebo dates where the stock is in both windows
            st, pn, zn = (np.full(len(codes), np.nan) for _ in range(3))
            for i in range(len(codes)):
                er, pr = ddeg[ri, i], ddeg[placebo, i]
                er, pr = er[~np.isnan(er)], pr[~np.isnan(pr)]
                if len(er) >= 2:
                    a_, b_, c_ = perm_test(er[:, None], pr[:, None], args.n_perm // 5, rng)
                    st[i], pn[i], zn[i] = a_[0], b_[0], c_[0]
            q = np.full(len(pn), np.nan); q[~np.isnan(pn)] = bh(pn[~np.isnan(pn)])
            for i, c in enumerate(codes):
                nodes.append({"window_days": D, "code": c, "sector": sector[i], "mean_delta_exp_degree": st[i],
                              "z": zn[i], "p_perm": pn[i], "q_bh": q[i]})
    pool = vals[placebo]
    for k in sorted(evrow.values()):
        i = row_of[p_of[k]]
        r = {"window_days": D, "event": events.event[k], "date": events.date[k], "type": events.type[k]}
        for j, m in enumerate(names):
            r[m] = vals[i, j]
            r[f"pct {m}"] = (pool[:, j] < vals[i, j]).mean() * 100  # percentile among placebo dates
        per_event.append(r)
    return rows, per_event, nodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, nargs="+", default=[22, 60])
    ap.add_argument("--n-boot", type=int, default=100)
    ap.add_argument("--n-perm", type=int, default=10000)
    ap.add_argument("--start", default="2018-01-01")
    ap.add_argument("--seed", type=int, default=2023)
    ap.add_argument("--rebuild", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    tick = pd.read_csv(ROOT / "config/tickers.csv")
    codes = list(tick.code)
    sector = tick.sector.to_numpy()
    r = pd.read_csv(ROOT / "data/processed/log_returns.csv", index_col="date", parse_dates=True)[codes]
    r = r.loc[args.start:]
    ev = pd.read_csv(ROOT / "config/events.csv")
    ev = ev[pd.to_datetime(ev.date) >= r.index.min()].reset_index(drop=True)
    rng = np.random.default_rng(args.seed)

    A, B, C = [], [], []
    for D in args.days:
        a, b, c = run(D, args, r.to_numpy(), r.index, codes, sector, ev, rng)
        A += a; B += b; C += c
    A, B, C = pd.DataFrame(A), pd.DataFrame(B), pd.DataFrame(C)
    A["q_bh_within_set"] = A.groupby(["window_days", "event_set"]).p_perm.transform(bh)
    A.to_csv(OUT / "tests.csv", index=False, float_format="%.5g")
    B.to_csv(OUT / "per_event.csv", index=False, float_format="%.5g")
    C.to_csv(OUT / "node_tests.csv", index=False, float_format="%.5g")
    (OUT / "params.json").write_text(json.dumps(vars(args), indent=2))
    summary(A, B, C, args)


def summary(A, B, C, args):
    L = ["# Event-study permutation test", "",
         f"Placebo sets: {args.n_perm:,} per test. Bootstrap: {args.n_boot} replicates per window. "
         "delta = post - pre. p_perm two-sided; q = Benjamini-Hochberg within each window length and "
         "event set. Plain-text tables.", ""]
    pd.set_option("display.width", 250)
    for D in sorted(A.window_days.unique()):
        for s in A.event_set.unique():
            t = A[(A.window_days == D) & (A.event_set == s)]
            if t.empty:
                continue
            L += [f"## D = {D} trading days, {s} (n = {t.n_events.iloc[0]})", "",
                  t[["metric", "event_mean", "placebo_mean", "z_vs_placebo", "p_perm", "q_bh_within_set"]]
                  .round(4).to_string(index=False), ""]
        c = C[C.window_days == D].sort_values("p_perm").head(8)
        L += [f"## D = {D}: stocks whose expected MST degree changed most (elections)", "",
              c[["code", "sector", "mean_delta_exp_degree", "z", "p_perm", "q_bh"]].round(4).to_string(index=False), ""]
        b = B[B.window_days == D]
        cols = [x for x in b.columns if x.startswith("pct ")]
        L += [f"## D = {D}: each event's percentile among placebo dates (0-100; <5 or >95 is unusual)", "",
              b[["event", "date"] + cols].rename(columns=lambda x: x.replace("pct ", "").replace("delta ", "d_"))
              .round(0).to_string(index=False), ""]
    (OUT / "summary.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
