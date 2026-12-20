"""Stage 3: reproduce the two MSTs of the MJSSH 2026 KLCI paper (doi 10.47405/mjssh.v11i4.3903)
from our Yahoo data and compare with the numbers the paper reports. Adds the bootstrap check
the paper does not have.

    .venv/Scripts/python klci_election/scripts/03_replicate_paper.py

Writes klci_election/graphs/paper_2023/ (report.md, edges_pre.csv, edges_post.csv, degree.csv).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klgraph as gl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "graphs" / "paper_2023"
# the paper's windows (section 2.1); prices from Investing.com, unadjusted closes
WINDOWS = {"pre": ("2023-07-11", "2023-08-11"), "post": ("2023-08-13", "2023-09-13")}
# values printed in the paper: correlations (sections 3.1) and MST distances (section 3.2)
REPORTED = {
    "pre": {"corr": {("GENM", "GENT"): 0.84582, ("MRDI", "SIME"): -0.54469},
            "dist": {("GENM", "GENT"): 0.555302, ("AMMB", "PUBM"): 0.694551},
            "pos_pairs": 367, "neg_pairs": 68, "hub": "GENM (degree plot) / RHBC (MST text)"},
    "post": {"corr": {("IOIB", "SIPL"): 0.764074, ("MXSC", "WPHB"): -0.47952},
             "dist": {("GENM", "GENT"): 0.796107, ("AXIA", "RHBC"): 0.70844},
             "pos_pairs": 324, "neg_pairs": 111, "hub": "RHBC, CIMB (+ one more)"},
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    close = pd.read_csv(ROOT / "data/processed/close.csv", index_col="date", parse_dates=True)
    codes = list(close.columns)
    pos = {c: i for i, c in enumerate(codes)}
    rng = np.random.default_rng(2023)
    lines = ["# Replication of the 2023 state-election MSTs", "",
             "Our data: Yahoo Finance unadjusted closes; the paper used Investing.com. "
             "Small differences in correlations are expected from the source and from how "
             "the window edges were cut.", ""]
    deg_tab = {}
    for ph, (a, b) in WINDOWS.items():
        p = close.loc[a:b]
        r = np.log(p / p.shift(1)).iloc[1:]
        c = gl.corr_pairwise(r.to_numpy())
        d = gl.corr_distance(c)
        mst = gl.mst_edges(c)
        boot = gl.block_bootstrap_mst(r.to_numpy(), 1000, 5, rng)
        iu = np.triu_indices(len(codes), 1)
        deg = np.zeros(len(codes), int)
        for i, j in mst:
            deg[i] += 1; deg[j] += 1
        deg_tab[ph] = deg
        rep = REPORTED[ph]
        lines += [f"## {ph}: {a} to {b}", "",
                  f"- trading days: {len(p)}, returns: {len(r)} (stocks: {len(codes)})",
                  f"- positive pairs: {(c[iu] > 0).sum()} (paper {rep['pos_pairs']}), "
                  f"negative pairs: {(c[iu] < 0).sum()} (paper {rep['neg_pairs']})"]
        for (x, y), v in rep["corr"].items():
            lines.append(f"- corr {x}-{y}: ours {c[pos[x], pos[y]]:.4f}, paper {v:.4f}")
        for (x, y), v in rep["dist"].items():
            ij = (min(pos[x], pos[y]), max(pos[x], pos[y]))
            lines.append(f"- MST distance {x}-{y}: ours {d[pos[x], pos[y]]:.4f} "
                         f"({'in' if ij in mst else 'NOT in'} our MST, bootstrap freq "
                         f"{boot[ij]:.2f}), paper {v:.4f}")
        top = np.argsort(-deg)[:4]
        lines.append("- highest MST degree: " + ", ".join(f"{codes[i]} {deg[i]}" for i in top)
                     + f" (paper: {rep['hub']})")
        freq = np.array([boot[i, j] for i, j in mst])
        lines += [f"- MST edges seen in >= 50% of 1,000 block-bootstrap replicates: "
                  f"{(freq >= 0.5).sum()} of {len(mst)}; mean frequency {freq.mean():.2f}",
                  f"- sampling s.e. of one correlation at T = {len(r)}: about "
                  f"{1 / np.sqrt(len(r) - 3):.2f} (Fisher z)", ""]
        pd.DataFrame([{"src": codes[i], "dst": codes[j], "corr": c[i, j], "dist": d[i, j],
                       "boot_freq": boot[i, j]} for i, j in mst]
                     ).sort_values("boot_freq", ascending=False
                     ).to_csv(OUT / f"edges_{ph}.csv", index=False, float_format="%.4f")
    pd.DataFrame(deg_tab, index=codes).rename_axis("code").to_csv(OUT / "degree.csv")
    (OUT / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
