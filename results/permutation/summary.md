# Event-study permutation test

Placebo sets: 10,000 per test. Bootstrap: 200 replicates per window. delta = post - pre. p_perm two-sided; q = Benjamini-Hochberg within each window length and event set. Plain-text tables.

## D = 22 trading days, all events (n = 12)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr      0.0011       -0.0015        0.0941  0.9074           0.9979
              delta lambda_max_share      0.0180       -0.0016        0.6849  0.4737           0.9979
        delta normalized_tree_length     -0.0162        0.0015       -0.7111  0.4599           0.9979
                delta mst_max_degree      0.3333       -0.0215        1.0081  0.4151           0.9979
                  delta mst_diameter      0.5000        0.0575        0.5634  0.5961           0.9979
            delta mst_mean_boot_freq      0.0046        0.0007        0.2120  0.8617           0.9979
     delta financial_share_of_degree     -0.0093        0.0016       -0.9352  0.3463           0.9979
        delta gaming_share_of_degree      0.0006        0.0001        0.1152  0.9084           0.9979
                    mst_edge_jaccard      0.0677        0.0683       -0.0472  0.9979           0.9979
                   boot_graph_cosine      0.2624        0.2582        0.2481  0.7781           0.9979
                corr_mean_abs_change      0.2636        0.2657       -0.2098  0.9445           0.9979
                degree_rank_spearman      0.1915        0.1284        1.2121  0.2285           0.9979
    pre level gaming_share_of_degree      0.0700        0.0717       -0.4434  0.6767           0.9979
 pre level financial_share_of_degree      0.2698        0.2591        1.3077  0.1974           0.9979
                 pre level mean_corr      0.2128        0.1831        1.0894  0.2312           0.9979
   post level gaming_share_of_degree      0.0706        0.0718       -0.2928  0.7946           0.9979
post level financial_share_of_degree      0.2605        0.2606       -0.0169  0.9906           0.9979
                post level mean_corr      0.2138        0.1816        1.3037  0.1682           0.9979

## D = 22 trading days, elections (n = 10)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr     -0.0303       -0.0015       -0.7932  0.4235           0.8636
              delta lambda_max_share     -0.0104       -0.0016       -0.2644  0.7985           0.8636
        delta normalized_tree_length      0.0101        0.0015        0.3004  0.7604           0.8636
                delta mst_max_degree      0.3000       -0.0215        0.8312  0.5231           0.8636
                  delta mst_diameter      1.1000        0.0575        1.2410  0.2106           0.8636
            delta mst_mean_boot_freq      0.0170        0.0007        0.8226  0.4193           0.8636
     delta financial_share_of_degree     -0.0166        0.0016       -1.3969  0.1620           0.8636
        delta gaming_share_of_degree     -0.0012        0.0001       -0.2367  0.8156           0.8636
                    mst_edge_jaccard      0.0721        0.0683        0.3726  0.6848           0.8636
                   boot_graph_cosine      0.2642        0.2582        0.3112  0.7262           0.8636
                corr_mean_abs_change      0.2537        0.2657       -1.0615  0.3368           0.8636
                degree_rank_spearman      0.1535        0.1284        0.4265  0.6803           0.8636
    pre level gaming_share_of_degree      0.0700        0.0717       -0.3914  0.7210           0.8636
 pre level financial_share_of_degree      0.2694        0.2591        1.1146  0.2740           0.8636
                 pre level mean_corr      0.2074        0.1831        0.8195  0.3608           0.8636
   post level gaming_share_of_degree      0.0688        0.0718       -0.7422  0.4774           0.8636
post level financial_share_of_degree      0.2528        0.2606       -0.8456  0.4045           0.8636
                post level mean_corr      0.1771        0.1816       -0.1614  0.9308           0.9308

## D = 22 trading days, all except Sheraton/COVID (n = 11)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr     -0.0314       -0.0015       -0.8827  0.3717           0.8967
              delta lambda_max_share     -0.0089       -0.0016       -0.2440  0.8050           0.9094
        delta normalized_tree_length      0.0114        0.0015        0.3770  0.7033           0.9043
                delta mst_max_degree      0.2727       -0.0215        0.7800  0.5281           0.8967
                  delta mst_diameter      0.5455        0.0575        0.5998  0.6195           0.8967
            delta mst_mean_boot_freq      0.0114        0.0007        0.5785  0.5603           0.8967
     delta financial_share_of_degree     -0.0152        0.0016       -1.3377  0.1746           0.8967
        delta gaming_share_of_degree     -0.0007        0.0001       -0.1423  0.8825           0.9110
                    mst_edge_jaccard      0.0705        0.0683        0.2202  0.8083           0.9094
                   boot_graph_cosine      0.2665        0.2582        0.4490  0.6476           0.8967
                corr_mean_abs_change      0.2527        0.2657       -1.1948  0.2633           0.8967
                degree_rank_spearman      0.1609        0.1284        0.5892  0.5420           0.8967
    pre level gaming_share_of_degree      0.0687        0.0717       -0.7524  0.4656           0.8967
 pre level financial_share_of_degree      0.2703        0.2591        1.2863  0.1992           0.8967
                 pre level mean_corr      0.2138        0.1831        1.1041  0.2190           0.8967
   post level gaming_share_of_degree      0.0679        0.0718       -0.9857  0.3366           0.8967
post level financial_share_of_degree      0.2551        0.2606       -0.6150  0.5435           0.8967
                post level mean_corr      0.1824        0.1816        0.0397  0.9110           0.9110

## D = 22 trading days, elections from 2023 (post-paper) (n = 4)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr     -0.0122       -0.0015       -0.2142  0.8064           0.9775
              delta lambda_max_share      0.0100       -0.0016        0.1986  0.8172           0.9775
        delta normalized_tree_length      0.0087        0.0015        0.1855  0.8160           0.9775
                delta mst_max_degree      0.5000       -0.0215        0.8331  0.5318           0.9775
                  delta mst_diameter      0.2500        0.0575        0.1536  0.9258           0.9775
            delta mst_mean_boot_freq     -0.0257        0.0007       -0.8667  0.3838           0.9775
     delta financial_share_of_degree     -0.0237        0.0016       -1.2579  0.2006           0.8535
        delta gaming_share_of_degree     -0.0104        0.0001       -1.1648  0.2371           0.8535
                    mst_edge_jaccard      0.0661        0.0683       -0.1239  0.9775           0.9775
                   boot_graph_cosine      0.2555        0.2582       -0.0838  0.9518           0.9775
                corr_mean_abs_change      0.2572        0.2657       -0.4753  0.7399           0.9775
                degree_rank_spearman      0.1340        0.1284        0.0475  0.9675           0.9775
    pre level gaming_share_of_degree      0.0717        0.0717        0.0170  0.9557           0.9775
 pre level financial_share_of_degree      0.2889        0.2591        2.0753  0.0350           0.6299
                 pre level mean_corr      0.1319        0.1831       -1.0870  0.3128           0.9383
   post level gaming_share_of_degree      0.0613        0.0718       -1.6417  0.1067           0.8535
post level financial_share_of_degree      0.2652        0.2606        0.2945  0.7721           0.9775
                post level mean_corr      0.1197        0.1816       -1.4430  0.1654           0.8535

## D = 22: stocks whose expected MST degree changed most (elections)

code                 sector  mean_delta_exp_degree       z  p_perm   q_bh
DIAL                 Energy                 0.3145  1.5266  0.1239 0.6464
IHHH             Healthcare                 0.3080  1.4839  0.1384 0.6464
PUBM              Financial                -0.3825 -1.4380  0.1504 0.6464
MRDI     Consumer Cyclicals                -0.2675 -1.3525  0.1704 0.6464
NESM Consumer Non-Cyclicals                 0.2090  1.2568  0.1789 0.6464
TLMM             Technology                 0.3010  1.3333  0.1809 0.6464
MXSC             Technology                -0.2770 -1.3195  0.1989 0.6464
RHBC              Financial                -0.3185 -1.1815  0.2409 0.6464

## D = 22: each event's percentile among placebo dates (0-100; <5 or >95 is unusual)

                                                                     event       date  d_mean_corr  d_lambda_max_share  d_normalized_tree_length  d_mst_max_degree  d_mst_diameter  d_mst_mean_boot_freq  d_financial_share_of_degree  d_gaming_share_of_degree  mst_edge_jaccard  boot_graph_cosine  corr_mean_abs_change  degree_rank_spearman  pre level gaming_share_of_degree  pre level financial_share_of_degree  pre level mean_corr  post level gaming_share_of_degree  post level financial_share_of_degree  post level mean_corr
                                                     GE14 general election 2018-05-09         15.0                14.0                      67.0              33.0            71.0                  50.0                          6.0                      51.0              18.0               27.0                  58.0                  30.0                              24.0                                 86.0                 82.0                               27.0                                  10.0                  37.0
                      Sheraton Move government collapse (Mahathir resigns) 2020-02-24         99.0                98.0                       1.0              67.0            41.0                  13.0                         91.0                      80.0              18.0               27.0                  97.0                  99.0                              83.0                                 55.0                 70.0                               97.0                                  99.0                 100.0
                                                      Sabah state election 2020-09-26         65.0                73.0                      59.0              67.0            71.0                  51.0                         66.0                      53.0              65.0               78.0                   5.0                  93.0                              13.0                                 60.0                 84.0                               18.0                                  83.0                  90.0
                                          Muhyiddin government resignation 2021-08-16         31.0                52.0                      67.0              33.0             2.0                  22.0                         44.0                      58.0              26.0               71.0                  21.0                  71.0                               8.0                                 75.0                 87.0                               19.0                                  70.0                  79.0
                                                     Melaka state election 2021-11-20         34.0                36.0                      83.0               2.0            71.0                  58.0                          6.0                      67.0              26.0               38.0                  47.0                  26.0                              32.0                                 70.0                 82.0                               57.0                                   2.0                  72.0
                                                    Sarawak state election 2021-12-18         60.0                56.0                       6.0              11.0            56.0                  99.0                         70.0                      23.0              95.0               89.0                  24.0                  24.0                              51.0                                  4.0                 71.0                               13.0                                  23.0                  76.0
                                                      Johor state election 2022-03-12         12.0                15.0                      86.0              67.0            41.0                  87.0                         45.0                      93.0              65.0               67.0                  46.0                  70.0                              54.0                                 77.0                 87.0                               96.0                                  74.0                  44.0
                                                     GE15 general election 2022-11-19         26.0                44.0                      41.0              90.0            83.0                  71.0                         68.0                      60.0              49.0               42.0                  50.0                  85.0                              88.0                                  4.0                 92.0                               94.0                                  21.0                  84.0
Six-state elections (Selangor Kelantan Terengganu N.Sembilan Kedah Penang) 2023-08-12         30.0                27.0                      77.0              33.0            83.0                  25.0                         36.0                       7.0               2.0               17.0                   7.0                  64.0                              87.0                                 85.0                 68.0                               22.0                                  71.0                  41.0
                                                      Sabah state election 2025-11-29         61.0                62.0                      25.0              67.0            71.0                  27.0                         30.0                      40.0               9.0               14.0                  77.0                  71.0                              33.0                                 93.0                 31.0                               20.0                                  77.0                  43.0
                                                      Johor state election 2026-07-11         25.0                44.0                      78.0              67.0             5.0                  14.0                         11.0                      46.0              95.0               94.0                  21.0                  45.0                              20.0                                 91.0                 23.0                               17.0                                  34.0                   4.0
                                                     Melaka state election 2026-11-14         62.0                83.0                      37.0              33.0            41.0                  71.0                         36.0                      29.0              49.0               65.0                  77.0                  26.0                              63.0                                 55.0                  8.0                               34.0                                  40.0                  17.0

## D = 60 trading days, all events (n = 11)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr      0.0169       -0.0127        0.9133  0.3623           0.5928
              delta lambda_max_share      0.0187       -0.0114        0.9640  0.3310           0.5928
        delta normalized_tree_length     -0.0314        0.0145       -1.5845  0.1177           0.5694
                delta mst_max_degree     -0.6364        0.0187       -1.3094  0.2422           0.5694
                  delta mst_diameter      0.5455        0.0601        0.5949  0.6164           0.7397
            delta mst_mean_boot_freq      0.0106       -0.0049        1.1638  0.2435           0.5694
     delta financial_share_of_degree     -0.0010       -0.0027        0.1400  0.8740           0.8740
        delta gaming_share_of_degree      0.0006       -0.0013        0.3188  0.7412           0.7848
                    mst_edge_jaccard      0.1076        0.1003        0.6097  0.5219           0.6928
                   boot_graph_cosine      0.4018        0.3732        1.4142  0.1583           0.5694
                corr_mean_abs_change      0.1749        0.1802       -0.4608  0.6923           0.7789
                degree_rank_spearman      0.4123        0.2403        2.9529  0.0027           0.0486
    pre level gaming_share_of_degree      0.0700        0.0745       -1.2317  0.2357           0.5694
 pre level financial_share_of_degree      0.2853        0.2765        0.9957  0.3209           0.5928
                 pre level mean_corr      0.2027        0.1875        0.7444  0.4145           0.6217
   post level gaming_share_of_degree      0.0706        0.0732       -0.6944  0.5388           0.6928
post level financial_share_of_degree      0.2842        0.2738        1.1576  0.2531           0.5694
                post level mean_corr      0.2197        0.1748        2.1192  0.0291           0.2619

## D = 60 trading days, elections (n = 9)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr     -0.0111       -0.0127        0.0551  0.9638           0.9734
              delta lambda_max_share     -0.0106       -0.0114        0.0333  0.9734           0.9734
        delta normalized_tree_length     -0.0081        0.0145       -0.7164  0.4738           0.8395
                delta mst_max_degree     -0.7778        0.0187       -1.4093  0.1963           0.5888
                  delta mst_diameter      0.4444        0.0601        0.4149  0.7535           0.8477
            delta mst_mean_boot_freq      0.0196       -0.0049        1.6284  0.1034           0.5462
     delta financial_share_of_degree     -0.0071       -0.0027       -0.3414  0.7323           0.8477
        delta gaming_share_of_degree     -0.0037       -0.0013       -0.3731  0.7153           0.8477
                    mst_edge_jaccard      0.1125        0.1003        0.9238  0.3388           0.6775
                   boot_graph_cosine      0.4139        0.3732        1.8315  0.0645           0.5462
                corr_mean_abs_change      0.1627        0.1802       -1.3940  0.1887           0.5888
                degree_rank_spearman      0.4148        0.2403        2.6897  0.0067           0.1206
    pre level gaming_share_of_degree      0.0702        0.0745       -1.0618  0.3127           0.6775
 pre level financial_share_of_degree      0.2863        0.2765        0.9925  0.3218           0.6775
                 pre level mean_corr      0.1992        0.1875        0.4836  0.5596           0.8395
   post level gaming_share_of_degree      0.0666        0.0732       -1.5976  0.1214           0.5462
post level financial_share_of_degree      0.2793        0.2738        0.5336  0.6128           0.8477
                post level mean_corr      0.1881        0.1748        0.5667  0.5375           0.8395

## D = 60 trading days, all except Sheraton/COVID (n = 10)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr     -0.0078       -0.0127        0.1736  0.8642           0.8642
              delta lambda_max_share     -0.0052       -0.0114        0.2203  0.8206           0.8642
        delta normalized_tree_length     -0.0084        0.0145       -0.7889  0.4196           0.6865
                delta mst_max_degree     -0.6000        0.0187       -1.1713  0.2937           0.6765
                  delta mst_diameter      0.5000        0.0601        0.4890  0.6816           0.8642
            delta mst_mean_boot_freq      0.0144       -0.0049        1.3669  0.1745           0.6670
     delta financial_share_of_degree     -0.0064       -0.0027       -0.2911  0.7703           0.8642
        delta gaming_share_of_degree     -0.0030       -0.0013       -0.2692  0.7905           0.8642
                    mst_edge_jaccard      0.1107        0.1003        0.8392  0.3836           0.6865
                   boot_graph_cosine      0.4152        0.3732        1.9781  0.0471           0.4239
                corr_mean_abs_change      0.1638        0.1802       -1.3842  0.1853           0.6670
                degree_rank_spearman      0.4125        0.2403        2.8102  0.0037           0.0666
    pre level gaming_share_of_degree      0.0698        0.0745       -1.2508  0.2333           0.6765
 pre level financial_share_of_degree      0.2859        0.2765        0.9797  0.3285           0.6765
                 pre level mean_corr      0.2024        0.1875        0.6597  0.4638           0.6956
   post level gaming_share_of_degree      0.0668        0.0732       -1.6280  0.1168           0.6670
post level financial_share_of_degree      0.2796        0.2738        0.5967  0.5489           0.7601
                post level mean_corr      0.1946        0.1748        0.9132  0.3383           0.6765

## D = 60 trading days, elections from 2023 (post-paper) (n = 3)

                              metric  event_mean  placebo_mean  z_vs_placebo  p_perm  q_bh_within_set
                     delta mean_corr      0.0302       -0.0127        0.6968  0.4923           0.7521
              delta lambda_max_share      0.0231       -0.0114        0.5779  0.5308           0.7521
        delta normalized_tree_length     -0.0264        0.0145       -0.7339  0.4528           0.7521
                delta mst_max_degree      0.3333        0.0187        0.3135  0.8614           0.8614
                  delta mst_diameter     -1.3333        0.0601       -0.8783  0.4491           0.7521
            delta mst_mean_boot_freq     -0.0133       -0.0049       -0.3376  0.7312           0.8226
     delta financial_share_of_degree      0.0030       -0.0027        0.2445  0.7997           0.8468
        delta gaming_share_of_degree     -0.0078       -0.0013       -0.5901  0.5849           0.7521
                    mst_edge_jaccard      0.1236        0.1003        1.0170  0.2622           0.7521
                   boot_graph_cosine      0.4084        0.3732        0.9112  0.3791           0.7521
                corr_mean_abs_change      0.1636        0.1802       -0.7482  0.6553           0.7864
                degree_rank_spearman      0.3958        0.2403        1.3815  0.1732           0.6868
    pre level gaming_share_of_degree      0.0698        0.0745       -0.6556  0.5726           0.7521
 pre level financial_share_of_degree      0.2990        0.2765        1.3118  0.1908           0.6868
                 pre level mean_corr      0.1027        0.1875       -2.1026  0.0630           0.6868
   post level gaming_share_of_degree      0.0621        0.0732       -1.5485  0.1451           0.6868
post level financial_share_of_degree      0.3019        0.2738        1.6161  0.1083           0.6868
                post level mean_corr      0.1329        0.1748       -1.0300  0.3605           0.7521

## D = 60: stocks whose expected MST degree changed most (elections)

code                 sector  mean_delta_exp_degree       z  p_perm   q_bh
IOIB Consumer Non-Cyclicals                -0.8222 -3.3229  0.0010 0.0300
IHHH             Healthcare                 0.3800  2.3751  0.0215 0.3223
NESM Consumer Non-Cyclicals                 0.3872  2.0145  0.0425 0.4085
GENT     Consumer Cyclicals                -0.4344 -1.9613  0.0545 0.4085
MISC            Industrials                 0.2950  1.6083  0.1049 0.5397
GENM     Consumer Cyclicals                 0.2183  1.6167  0.1079 0.5397
PGAS              Utilities                 0.2756  1.0713  0.2759 0.8946
HLCB              Financial                -0.1156 -1.0698  0.2954 0.8946

## D = 60: each event's percentile among placebo dates (0-100; <5 or >95 is unusual)

                                                                     event       date  d_mean_corr  d_lambda_max_share  d_normalized_tree_length  d_mst_max_degree  d_mst_diameter  d_mst_mean_boot_freq  d_financial_share_of_degree  d_gaming_share_of_degree  mst_edge_jaccard  boot_graph_cosine  corr_mean_abs_change  degree_rank_spearman  pre level gaming_share_of_degree  pre level financial_share_of_degree  pre level mean_corr  post level gaming_share_of_degree  post level financial_share_of_degree  post level mean_corr
                                                     GE14 general election 2018-05-09         21.0                19.0                      68.0              36.0            72.0                  38.0                          1.0                      55.0              33.0               10.0                  64.0                  43.0                              30.0                                 95.0                 77.0                               33.0                                  13.0                  43.0
                      Sheraton Move government collapse (Mahathir resigns) 2020-02-24        100.0               100.0                       0.0              17.0            59.0                  31.0                         89.0                      96.0              33.0                7.0                  99.0                  77.0                              53.0                                 55.0                 76.0                               97.0                                  98.0                 100.0
                                                      Sabah state election 2020-09-26         43.0                65.0                      18.0               7.0            82.0                  93.0                         33.0                      75.0              54.0               88.0                  45.0                  98.0                              26.0                                 73.0                 85.0                               74.0                                  51.0                  82.0
                                          Muhyiddin government resignation 2021-08-16         77.0                85.0                      33.0              62.0            59.0                  27.0                         57.0                      63.0              40.0               78.0                  67.0                  75.0                              22.0                                 60.0                 80.0                               43.0                                  61.0                  83.0
                                                     Melaka state election 2021-11-20         42.0                26.0                      32.0               7.0            82.0                  95.0                         35.0                      19.0              40.0               55.0                  63.0                  79.0                              61.0                                 52.0                 81.0                                5.0                                  30.0                  81.0
                                                    Sarawak state election 2021-12-18         71.0                69.0                      15.0               2.0            59.0                  75.0                         77.0                      60.0              40.0               81.0                   5.0                  84.0                              15.0                                 33.0                 81.0                               27.0                                  66.0                  83.0
                                                      Johor state election 2022-03-12         22.0                30.0                      79.0              36.0             2.0                  94.0                         64.0                      68.0              40.0               92.0                  61.0                  82.0                              30.0                                 61.0                 81.0                               69.0                                  68.0                  71.0
                                                     GE15 general election 2022-11-19         19.0                21.0                      50.0              17.0            90.0                  67.0                         77.0                      29.0              95.0               95.0                  47.0                  79.0                              80.0                                  6.0                 89.0                               47.0                                  28.0                  80.0
Six-state elections (Selangor Kelantan Terengganu N.Sembilan Kedah Penang) 2023-08-12         82.0                83.0                      22.0              36.0            16.0                  31.0                         77.0                      34.0               1.0               30.0                  64.0                  82.0                              80.0                                 50.0                 10.0                               60.0                                  77.0                  46.0
                                                      Sabah state election 2025-11-29         83.0                84.0                      13.0              62.0            28.0                  73.0                         70.0                      46.0              19.0               37.0                  63.0                  40.0                              16.0                                 88.0                  6.0                                7.0                                  98.0                  29.0
                                                      Johor state election 2026-07-11         76.0                59.0                      50.0              36.0            28.0                  23.0                         24.0                      40.0             100.0              100.0                  18.0                  95.0                              15.0                                 83.0                  2.0                                2.0                                  54.0                  18.0
