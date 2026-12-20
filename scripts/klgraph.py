"""Shared functions: correlation, MST, PMFG, block bootstrap, centralities, event labels."""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import minimum_spanning_tree

EPS = 1e-12


# ---------------------------------------------------------------- correlation
def corr_pairwise(r: np.ndarray) -> np.ndarray:
    """Pearson correlation with pairwise-complete observations (as pandas .corr())."""
    return pd.DataFrame(r).corr(min_periods=5).to_numpy(copy=True)


def corr_filled(r: np.ndarray) -> np.ndarray:
    """Fast Pearson correlation; missing returns set to the column mean (used inside the bootstrap)."""
    r = r - np.nanmean(r, axis=0)
    r = np.nan_to_num(r)
    sd = np.sqrt((r ** 2).sum(axis=0))
    sd[sd == 0] = np.nan
    c = (r.T @ r) / np.outer(sd, sd)
    np.fill_diagonal(c, 1.0)
    return np.clip(c, -1, 1)


def corr_distance(c: np.ndarray) -> np.ndarray:
    """Mantegna (1999) distance d = sqrt(2(1 - C))."""
    return np.sqrt(np.clip(2 * (1 - c), 0, 4))


# ---------------------------------------------------------------- filtered graphs
def mst_edges(c: np.ndarray) -> list[tuple[int, int]]:
    """MST edges (i < j) on the distance matrix. Equivalent to Kruskal; ties are broken arbitrarily."""
    d = corr_distance(c) + EPS  # scipy treats exact zeros as missing edges
    np.fill_diagonal(d, 0)
    t = minimum_spanning_tree(d).tocoo()
    return sorted((min(i, j), max(i, j)) for i, j in zip(t.row, t.col))


def pmfg_edges(c: np.ndarray) -> list[tuple[int, int]]:
    """Planar Maximally Filtered Graph (Tumminello et al. 2005): add edges by decreasing
    correlation, keep an edge if the graph stays planar, stop at 3(n - 2) edges."""
    n = c.shape[0]
    iu = np.triu_indices(n, 1)
    order = np.argsort(-c[iu], kind="stable")
    g = nx.Graph()
    g.add_nodes_from(range(n))
    target = 3 * (n - 2)
    for k in order:
        i, j = int(iu[0][k]), int(iu[1][k])
        g.add_edge(i, j)
        if not nx.check_planarity(g)[0]:
            g.remove_edge(i, j)
        if g.number_of_edges() == target:
            break
    return sorted((min(i, j), max(i, j)) for i, j in g.edges())


def block_bootstrap_mst(r: np.ndarray, n_boot: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Share of moving-block bootstrap replicates in which each pair is an MST edge."""
    t, n = r.shape
    freq = np.zeros((n, n))
    n_blocks = int(np.ceil(t / block))
    for _ in range(n_boot):
        starts = rng.integers(0, t - block + 1, size=n_blocks)
        rows = (starts[:, None] + np.arange(block)).ravel()[:t]
        for i, j in mst_edges(corr_filled(r[rows])):
            freq[i, j] += 1
    freq /= n_boot
    return freq + freq.T


# ---------------------------------------------------------------- metrics
def node_metrics(n: int, mst: list, pmfg: list, boot: np.ndarray) -> dict[str, np.ndarray]:
    gm = nx.Graph(); gm.add_nodes_from(range(n)); gm.add_edges_from(mst)
    gp = nx.Graph(); gp.add_nodes_from(range(n)); gp.add_edges_from(pmfg)
    deg = np.array([gm.degree(i) for i in range(n)], float)
    out = {
        "mst_degree": deg,
        "mst_degree_centrality": deg / (n - 1),  # Freeman (1978), as in the paper
        "mst_betweenness": _vec(nx.betweenness_centrality(gm), n),
        "mst_closeness": _vec(nx.closeness_centrality(gm), n),
        "pmfg_degree": np.array([gp.degree(i) for i in range(n)], float),
        "pmfg_eigenvector": _vec(nx.eigenvector_centrality_numpy(gp), n),
        "boot_expected_mst_degree": boot.sum(axis=1),
    }
    return out


def window_metrics(c: np.ndarray, mst: list, boot: np.ndarray) -> dict[str, float]:
    n = c.shape[0]
    iu = np.triu_indices(n, 1)
    off = c[iu]
    d = corr_distance(c)
    ev = np.linalg.eigvalsh(np.nan_to_num(c))
    gm = nx.Graph(); gm.add_edges_from(mst)
    mst_freq = np.array([boot[i, j] for i, j in mst])
    return {
        "n_nodes": n,
        "mean_corr": float(off.mean()),
        "n_pos_pairs": int((off > 0).sum()),
        "n_neg_pairs": int((off < 0).sum()),
        "lambda_max_share": float(ev[-1] / n),  # market-mode strength (absorption ratio, 1 factor)
        "normalized_tree_length": float(np.mean([d[i, j] for i, j in mst])),  # Onnela et al. 2003
        "mst_diameter": int(nx.diameter(gm)) if nx.is_connected(gm) else -1,
        "mst_max_degree": int(max(dict(gm.degree()).values())),
        "mst_mean_boot_freq": float(mst_freq.mean()),
        "mst_share_edges_boot_ge_0.5": float((mst_freq >= 0.5).mean()),
    }


def _vec(d: dict, n: int) -> np.ndarray:
    return np.array([d.get(i, np.nan) for i in range(n)], float)


# ---------------------------------------------------------------- events
def event_positions(dates: pd.DatetimeIndex, events: pd.DataFrame) -> np.ndarray:
    """Index of the first trading day on or after each event date (elections are mostly on Saturdays)."""
    return dates.searchsorted(pd.to_datetime(events.date).to_numpy())


def label_window(start: int, end: int, ev_pos: np.ndarray, events: pd.DataFrame, horizon: int) -> dict:
    """Phase of a window [start, end] (inclusive positions) relative to the nearest event.
    pre      : the event falls within `horizon` trading days after the window ends
    spanning : the event's first trading day lies inside the window
    post     : the window starts within `horizon` trading days after the event
    normal   : none of the above"""
    best = None
    for k, p in enumerate(ev_pos):
        if start <= p <= end:
            cand = ("spanning", 0, k)
        elif end < p <= end + horizon:
            cand = ("pre", end - p, k)  # negative: window ends before the event
        elif p < start <= p + horizon:
            cand = ("post", start - p, k)
        else:
            continue
        if best is None or abs(cand[1]) < abs(best[1]):
            best = cand
    if best is None:
        return {"phase": "normal", "event": "", "event_type": "", "event_date": "", "offset_days": np.nan}
    ph, off, k = best
    e = events.iloc[k]
    return {"phase": ph, "event": e.event, "event_type": e.type, "event_date": e.date, "offset_days": off}
