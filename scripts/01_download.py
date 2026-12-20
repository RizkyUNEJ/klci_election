"""Stage 1: download daily prices for the 30 KLCI stocks (+ the KLCI index) from Yahoo Finance
and build clean panels.

Run from the project root:
    .venv/Scripts/python klci_election/scripts/01_download.py --start 2017-01-01

Writes
    klci_election/data/raw/yahoo_long.csv        every field Yahoo returned, long format
    klci_election/data/processed/close.csv       unadjusted close   (dates x codes)
    klci_election/data/processed/adj_close.csv   dividend/split adjusted close
    klci_election/data/processed/log_returns.csv ln(P_t / P_{t-1}) from adj_close
    klci_election/data/processed/parkinson_vol.csv  daily range volatility sqrt(ln(H/L)^2 / (4 ln 2))
    klci_election/data/processed/volume.csv
    klci_election/data/processed/klci_index.csv  ^KLSE close and log return
    klci_election/data/processed/coverage.csv     first/last date and missing share per stock
"""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
INDEX_TICKER = "^KLSE"


def download(tickers: list[str], start: str, end: str) -> pd.DataFrame:
    df = yf.download(tickers, start=start, end=end, auto_adjust=False,
                     progress=False, group_by="column", threads=True)
    if df.empty:
        raise SystemExit("Yahoo returned no data: check the network connection.")
    long = (df.stack(level="Ticker", future_stack=True)
              .reset_index()
              .rename(columns={"Date": "date", "Ticker": "ticker"}))
    long.columns = [c.lower().replace(" ", "_") for c in long.columns]
    return long.dropna(subset=["close"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2017-01-01")
    ap.add_argument("--end", default=(dt.date.today() + dt.timedelta(days=1)).isoformat(),
                    help="exclusive end date (default: tomorrow)")
    args = ap.parse_args()

    tick = pd.read_csv(CONFIG / "tickers.csv")
    y2code = dict(zip(tick.yahoo, tick.code))
    RAW.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)

    long = download(list(tick.yahoo) + [INDEX_TICKER], args.start, args.end)
    long.to_csv(RAW / "yahoo_long.csv", index=False)
    missing = sorted(set(tick.yahoo) - set(long.ticker))
    if missing:
        print("WARNING: no data for", missing)

    # trading calendar = days on which the KLCI index traded
    idx = long[long.ticker == INDEX_TICKER].set_index("date").sort_index()
    cal = idx.index
    stocks = long[long.ticker != INDEX_TICKER].copy()
    stocks["code"] = stocks.ticker.map(y2code)

    def panel(field: str) -> pd.DataFrame:
        p = stocks.pivot(index="date", columns="code", values=field)
        return p.reindex(index=cal, columns=tick.code)

    close, adj, high, low, vol = (panel(f) for f in ("close", "adj_close", "high", "low", "volume"))

    # Yahoo repeats the previous close on suspended days with zero volume and H == L.
    # Treat those as missing so they do not enter correlations as fake zero returns.
    stale = (vol == 0) & (high == low)
    for p in (close, adj, high, low):
        p[stale] = np.nan

    # Yahoo also prints index rows on some public holidays (e.g. 25 Dec, Hari Raya) on which
    # almost every stock is stale. Those are not trading days: drop them from the calendar.
    listed = adj.ffill().notna()
    holiday = (adj.isna() & listed).sum(axis=1) > 0.5 * listed.sum(axis=1)
    if holiday.any():
        print(f"dropping {int(holiday.sum())} non-trading dates:",
              ", ".join(d.strftime('%Y-%m-%d') for d in cal[holiday.values]))
    keep = ~holiday.values
    close, adj, high, low, vol, stale = (p.loc[keep] for p in (close, adj, high, low, vol, stale))
    idx, cal = idx.loc[keep], cal[keep]

    logret = np.log(adj / adj.shift(1))  # NaN where either day is missing
    park = np.sqrt(np.log(high / low) ** 2 / (4 * np.log(2)))

    for name, p in {"close": close, "adj_close": adj, "log_returns": logret,
                    "parkinson_vol": park, "volume": vol}.items():
        p.index.name = "date"
        p.to_csv(PROC / f"{name}.csv", float_format="%.8g")

    pd.DataFrame({"close": idx.close, "log_return": np.log(idx.adj_close / idx.adj_close.shift(1))}
                 ).rename_axis("date").to_csv(PROC / "klci_index.csv", float_format="%.8g")

    cov = pd.DataFrame({
        "first_date": adj.apply(lambda s: s.first_valid_index()),
        "last_date": adj.apply(lambda s: s.last_valid_index()),
        "n_days": adj.notna().sum(),
        "missing_share_after_first": [adj[c].loc[adj[c].first_valid_index():].isna().mean()
                                      if adj[c].notna().any() else 1.0 for c in adj.columns],
        "stale_days": stale.sum(),
    })
    cov.index.name = "code"
    cov.to_csv(PROC / "coverage.csv")
    print(f"{len(cal)} trading days {cal.min().date()} .. {cal.max().date()}, {adj.shape[1]} stocks")
    print(cov.to_string())


if __name__ == "__main__":
    main()
