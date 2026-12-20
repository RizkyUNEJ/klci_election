# klci_election: rolling-window stock graphs around Malaysian elections

Data pipeline for extending Rosli, Laham, Ismail & Bahaludin (2026), *Network Topology of KLCI
During the 2023 Malaysian State Elections: A Minimum Spanning Tree Approach*, MJSSH 11(4), e003903,
doi:10.47405/mjssh.v11i4.3903.

The paper builds two MSTs from about 21 daily returns each (one month before and one month after
the six-state elections of 12 Aug 2023). This pipeline:

1. rebuilds the paper's data for the same 30 KLCI stocks from Yahoo Finance, 2017 to today;
2. reproduces the paper's two MSTs and adds the edge-reliability check it lacks (block bootstrap);
3. builds MST, PMFG and bootstrapped-MST graphs for (a) pre/post windows around every Malaysian
   election and political crisis since 2018 and (b) rolling 60-day windows over the whole period;
4. exports tensors for the models: MTGNN / Graph WaveNet (node forecasting with a learned graph)
   and EvolveGCN (dynamic graph snapshots).

Chosen design for the main paper: **MTGNN as the main model** (it learns the stock graph, so the
learned graph can be compared across election and normal periods), Graph WaveNet as the second
learned-graph model, A3T-GCN on the fixed MST/PMFG prior as the baseline that uses the paper's
graph, and EvolveGCN for next-window edge prediction. The bootstrapped MST/PMFG are the
non-learning baseline that reproduces the paper's method.

## Reproduce from a clone of this repository

Scripts find their files relative to the repository root, so they run from any folder.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

Then run stages 1 to 7 in order, replacing `klci_election\scripts\` in the commands below with
`scripts\`.

### What the repository contains

Everything needed to check the paper's numbers without rerunning the whole pipeline:

- the code (`scripts/`, `models/`) and configuration (`config/`);
- the processed daily data (`data/processed/`) used for every result;
- all graphs (`graphs/`), including the daily-window caches used by the permutation test;
- the model inputs (`tensors/`);
- the results tables and MTGNN predictions (`results/`).

Not included: the raw Yahoo download (`data/raw/yahoo_long.csv`, rebuilt by stage 1) and the
manuscript.

You can start from any stage: the files each stage reads are already in the repository. Running
stage 1 again downloads fresh prices and overwrites `data/processed/`. Results can then differ
slightly if Yahoo has revised its history since 17 December 2026.

### Data source

The prices, adjusted prices and volumes in `data/processed/` (and the KLCI index in
`klci_index.csv`) come from Yahoo Finance via the `yfinance` package. They are shared only so
that the results can be reproduced. They remain subject to Yahoo's terms of use and are not
licensed for any other use. `log_returns.csv` and `parkinson_vol.csv` are calculated from them.

## Run (from the project root, PowerShell)

```powershell
.venv\Scripts\python klci_election\scripts\01_download.py --start 2017-01-01
```

```powershell
.venv\Scripts\python klci_election\scripts\02_build_graphs.py event --days 22
```

```powershell
.venv\Scripts\python klci_election\scripts\02_build_graphs.py rolling --window 60 --step 5 --start 2018-01-01
```

```powershell
.venv\Scripts\python klci_election\scripts\03_replicate_paper.py
```

```powershell
.venv\Scripts\python klci_election\scripts\04_export_tensors.py --graphs rolling_w60_s5
```

`yfinance` was added to `.venv` for stage 1; the other stages need only numpy, pandas, scipy,
networkx and torch, which were already installed.

```powershell
.venv\Scripts\python klci_election\scripts\05_train_mtgnn.py --seeds 0 1 2
```

## First MTGNN run (2026-12-19, `results/mtgnn_vol/`)

Task: forecast each stock's log range volatility 1 to 5 days ahead from the last 22 days.
Model in `models/mtgnn.py` (plain PyTorch, after Wu et al. 2020). Three variants, three seeds each,
about 25 epochs to early stopping, CPU, about 8 minutes in total.

| Test 2023–2026, MAE at h = 1 | all days | 22 days before an event | 22 days after |
|---|---|---|---|
| naive | 0.436 | 0.424 | 0.431 |
| HAR | 0.357 | 0.346 | 0.350 |
| MTGNN, no graph | 0.355 | 0.345 | 0.345 |
| MTGNN, MST prior graph | 0.355 | 0.347 | 0.346 |
| MTGNN, learned graph | 0.355 | 0.348 | 0.344 |

- MTGNN beats HAR slightly but significantly (Diebold–Mariano p = 0.004), mostly in the 22 days after
  events (p = 0.001).
- **The graph adds nothing.** Learned, MST and no-graph variants are within seed noise (s.d. 0.0005).
  Before events the no-graph variant is better than the learned graph (DM p < 0.001).
- **The learned graph is not identifiable.** Its top 28 edges barely repeat across seeds
  (Jaccard 0.02), overlap the MST prior on 11% of edges (random would give 6%), and are not
  sector-aligned (14% vs 11% for random pairs). Do not interpret its edges.
- One hyperparameter setting only (k = 8, 16 channels, lr 1e-3). The static learned graph cannot
  change by phase, so this run does not answer whether the graph changes around elections.

`summary.md` has all tables; `metrics.csv`, `dm_tests.csv`, `event_mae_h1.csv`,
`learned_adj_mean.csv`, `learned_top_edges.csv`, `predictions.npz` and `train_log.txt` are beside it.

## Event-study permutation test (2026-12-19, `results/permutation/`)

```powershell
.venv\Scripts\python klci_election\scripts\06_permutation_test.py --days 22 60
```

```powershell
.venv\Scripts\python klci_election\scripts\07_robustness_placebo.py
```

For each event, compare the D trading days before the first trading day on or after polling with
the D days from it (D = 22, the paper's design, and D = 60). Statistics are post minus pre (or a
pre/post similarity), so each event is its own control. The null is the same statistic at
placebo dates: every trading day at least D days from a real event (1,671 dates for D = 22,
1,015 for D = 60), with 10,000 random placebo sets of the same size. The window graphs for every
start day are cached in `graphs/daily_d22/` and `graphs/daily_d60/` (200 bootstrap replicates each).

Findings:

- **No election effect at the paper's one-month scale (D = 22).** None of 8 window metrics and
  4 pre/post similarity measures differs from placebo dates, for all 12 events, the 10 elections,
  or all events without the Sheraton/COVID one (every q > 0.5).
- **The paper's "gaming hub before the vote" does not generalise.** The share of MST degree held
  by GENM and GENT before elections is not above placebo levels (D = 22: 0.070 vs 0.072,
  p = 0.72; D = 60: p = 0.31).
- **The 2023 six-state election alone.** Its point-estimate MST changed unusually (edge overlap
  at the 2nd percentile of placebo dates for D = 22, 1st for D = 60). The bootstrap-weighted graph
  did not (cosine similarity at the 17th and 30th percentiles). The paper's "regime shift" is a
  change in the unstable edges. Gaming share was high before the vote (87th percentile) and fell
  after (7th percentile), which is the paper's direction but not extreme.
- **At D = 60 the centrality ranking is more stable across events than across random dates**
  (Spearman 0.41 vs 0.24, p = 0.003, q = 0.049, all events). This holds without COVID 2020
  placebos (p = 0.004) but weakens to p = 0.034 with 2021+ placebos only. The elections fall in
  years whose structure is more stable anyway, so part of this is a period effect.
- **Per stock (elections, D = 60):** only IOIB passes FDR. Its expected MST degree falls after
  elections (−0.82, q = 0.03). Nothing passes at D = 22.

`summary.md` has all tables. `tests.csv`, `per_event.csv` (each event's percentile among placebo
dates) and `node_tests.csv` are beside it.

## Folders

| Path | Contents |
|---|---|
| `config/tickers.csv` | the 30 stocks: paper code, name, Yahoo ticker, industry, sector |
| `config/events.csv` | election and political-crisis dates; `verified` = no means check the date before publishing |
| `data/raw/yahoo_long.csv` | everything Yahoo returned (not in the repository; rebuilt by stage 1) |
| `data/processed/` | close, adj_close, log_returns, parkinson_vol, volume (dates x stocks), KLCI index, coverage |
| `graphs/paper_2023/` | replication of the paper: `report.md`, MST edges with bootstrap frequency, degrees |
| `graphs/event_d22/` | pre and post windows of 22 trading days around every event |
| `graphs/rolling_w60_s5/` | 60-day windows moved 5 days at a time, labelled pre / spanning / post / normal |
| `graphs/daily_d22/`, `graphs/daily_d60/` | `windows.npz`: pre/post window graphs for every start day, used by the permutation test |
| `tensors/panel.npz` | daily panel for MTGNN / Graph WaveNet with train/val/test split and prior graphs |
| `tensors/snapshots_rolling_w60_s5.pt` | EvolveGCN snapshots with node features and next-window targets |

Each `graphs/<name>/` folder holds `windows.csv` (dates, label, window metrics), `edges.csv`
(MST and PMFG edges with correlation, distance and bootstrap frequency), `node_metrics.csv`
(degree, betweenness, closeness, PMFG degree and eigenvector, expected bootstrap degree),
`corr.npy` and `boot_mst_freq.npy` ([windows, 30, 30]), `nodes.csv` and `params.json`.

## Method choices and caveats

- **Returns** are log returns of the adjusted close; the paper replication uses unadjusted closes,
  as Investing.com does.
- **Stale days.** Yahoo repeats the last price on days with zero volume and high = low; these are set
  to missing. Dates on which more than half the stocks are stale are dropped from the calendar
  (6 dates; most are holidays, but 2020-03-13 was a trading day on which Yahoo has no prices).
  AMMB and IOIB have many stale days in 2017, so the graphs start in 2018.
- **Missing stocks.** A stock is left out of a window if more than 10% of its returns are missing
  (MRDI before its listing in Oct 2020, SIPL before Nov 2017). It shows as NaN in `corr.npy` and
  is listed in the `excluded` column.
- **Survivorship.** The stock list is the paper's 2023 KLCI list, held fixed over the sample.
  Index membership changed over time; that is fine for a fixed-panel study but should be stated.
- **Bootstrap.** Moving blocks of 5 trading days, 200 replicates per window (1,000 in the
  replication). Missing returns inside a window are mean-filled only inside the bootstrap.
- **Shrinkage does not change the MST.** Ledoit–Wolf shrinkage towards the identity scales every
  off-diagonal correlation by the same factor, so the order of distances and the MST are
  unchanged. That is why reliability is checked by bootstrap and not by shrinkage.
- **Event dates** were checked against Bernama, The Star and Malay Mail reports on 2026-12-19
  (source given in the `verified` column). There are 12 events: 10 elections and 2 government
  collapses. The Sarawak 2027 election is not yet held. Add new events to `config/events.csv` and
  rerun stages 2 and 4.
- **Confounding.** The window after the Sheraton Move (Feb–Mar 2020) is also the COVID crash, so
  phase averages should be read with event fixed effects or with that event left out.
- **Train/val/test** for the models: train 2018–2021, validation 2022 (includes GE15),
  test 2023 onwards (includes the 2023 six-state and 2025 Sabah elections). Prior graphs in
  `panel.npz` use training data only.
