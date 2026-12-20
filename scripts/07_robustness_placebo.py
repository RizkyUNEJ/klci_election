"""Stage 7: robustness of the centrality-rank stability result to the placebo pool.

The rank correlation of expected MST degree between the pre and post windows is compared with
three placebo pools: all eligible dates, all eligible dates outside the COVID-19 crash
(15 Jan - 31 Aug 2020), and eligible dates from 2021 on only (the years in which most elections fall).
Event set: all events except the Sheraton Move (which coincides with the COVID crash).
Needs the cached windows from 06_permutation_test.py.

    .venv/Scripts/python klci_election/scripts/07_robustness_placebo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klgraph as gl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main():
    codes = list(pd.read_csv(ROOT / "config/tickers.csv").code)
    r = pd.read_csv(ROOT / "data/processed/log_returns.csv", index_col="date", parse_dates=True)[codes].loc["2018-01-01":]
    ev = pd.read_csv(ROOT / "config/events.csv")
    pos = gl.event_positions(r.index, ev)
    rng = np.random.default_rng(1)
    rows, years = [], []
    for D in (22, 60):
        boot = np.load(ROOT / f"graphs/daily_d{D}/windows.npz")["boot"]
        T = len(r)
        deg = np.nansum(boot, 2)
        deg[np.isnan(np.diagonal(boot, axis1=1, axis2=2))] = np.nan
        ps = np.arange(D, T - D + 1)

        def sp(p):
            a, b = deg[p - D], deg[p]
            ok = ~np.isnan(a) & ~np.isnan(b)
            return stats.spearmanr(a[ok], b[ok])[0]

        v = np.array([sp(p) for p in ps])
        d = r.index[ps]
        dist = np.abs(ps[:, None] - pos[None]).min(1)
        covid = (d >= "2020-01-15") & (d <= "2020-08-31")
        evk = [k for k, p in enumerate(pos) if D <= p <= T - D and "Sheraton" not in ev.event[k]]
        real = np.mean([sp(pos[k]) for k in evk])
        for name, pl in (("all eligible dates", dist >= D), ("without COVID crash 2020", (dist >= D) & ~covid),
                         ("2021 onwards only", (dist >= D) & (d >= "2021-01-01"))):
            pool = v[pl]
            draws = np.array([pool[rng.choice(len(pool), len(evk), replace=False)].mean() for _ in range(10000)])
            p2 = min(1.0, 2 * min((draws >= real).sum() + 1, (draws <= real).sum() + 1) / 10001)
            rows.append({"window_days": D, "placebo_pool": name, "n_placebo": int(pl.sum()), "n_events": len(evk),
                         "event_mean_spearman": real, "placebo_mean_spearman": pool.mean(), "p_two_sided": p2})
        for y, m in pd.Series(v[dist >= D], index=d[dist >= D].year).groupby(level=0).mean().items():
            years.append({"window_days": D, "year": y, "placebo_mean_spearman": m})
    out = ROOT / "results/permutation"
    pd.DataFrame(rows).to_csv(out / "robustness_placebo_pool.csv", index=False, float_format="%.4f")
    pd.DataFrame(years).to_csv(out / "placebo_spearman_by_year.csv", index=False, float_format="%.4f")
    print(pd.DataFrame(rows).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
