# Replication of the 2023 state-election MSTs

Our data: Yahoo Finance unadjusted closes; the paper used Investing.com. Small differences in correlations are expected from the source and from how the window edges were cut.

## pre: 2023-07-11 to 2023-08-11

- trading days: 23, returns: 22 (stocks: 30)
- positive pairs: 366 (paper 367), negative pairs: 69 (paper 68)
- corr GENM-GENT: ours 0.8458, paper 0.8458
- corr MRDI-SIME: ours -0.5447, paper -0.5447
- MST distance GENM-GENT: ours 0.5553 (in our MST, bootstrap freq 0.95), paper 0.5553
- MST distance AMMB-PUBM: ours 0.6946 (in our MST, bootstrap freq 0.63), paper 0.6946
- highest MST degree: GENM 5, AMMB 4, RHBC 4, CIMB 3 (paper: GENM (degree plot) / RHBC (MST text))
- MST edges seen in >= 50% of 1,000 block-bootstrap replicates: 13 of 29; mean frequency 0.46
- sampling s.e. of one correlation at T = 22: about 0.23 (Fisher z)

## post: 2023-08-13 to 2023-09-13

- trading days: 22, returns: 21 (stocks: 30)
- positive pairs: 324 (paper 324), negative pairs: 111 (paper 111)
- corr IOIB-SIPL: ours 0.7641, paper 0.7641
- corr MXSC-WPHB: ours -0.4795, paper -0.4795
- MST distance GENM-GENT: ours 0.7961 (in our MST, bootstrap freq 0.57), paper 0.7961
- MST distance AXIA-RHBC: ours 0.7084 (in our MST, bootstrap freq 0.85), paper 0.7084
- highest MST degree: CIMB 4, SIPL 4, RHBC 4, IHHH 3 (paper: RHBC, CIMB (+ one more))
- MST edges seen in >= 50% of 1,000 block-bootstrap replicates: 12 of 29; mean frequency 0.43
- sampling s.e. of one correlation at T = 21: about 0.24 (Fisher z)
