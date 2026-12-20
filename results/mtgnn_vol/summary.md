# MTGNN volatility forecasts: summary

Tables are plain text; open in a monospace font.

## Test MAE (log volatility), horizon 1

phase             all  normal  post (<=22d after)  pre (<=22d before)
model                                                                
naive          0.4363  0.4383              0.4311              0.4241
HAR            0.3569  0.3589              0.3496              0.3460
MTGNN-learned  0.3553  0.3573              0.3443              0.3476
MTGNN-mst      0.3549  0.3569              0.3457              0.3468
MTGNN-nograph  0.3549  0.3570              0.3454              0.3452

## Test MAE (log volatility), horizon 5

phase             all  normal  post (<=22d after)  pre (<=22d before)
model                                                                
naive          0.5043  0.5075              0.4933              0.4865
HAR            0.3855  0.3884              0.3676              0.3772
MTGNN-learned  0.3840  0.3868              0.3645              0.3780
MTGNN-mst      0.3838  0.3864              0.3657              0.3779
MTGNN-nograph  0.3847  0.3874              0.3665              0.3781

## Seed spread (test, all days, h = 1)

                 mean     std     min     max
family                                       
MTGNN-learned  0.3567  0.0005  0.3564  0.3573
MTGNN-mst      0.3566  0.0008  0.3557  0.3571
MTGNN-nograph  0.3564  0.0006  0.3560  0.3571

## Diebold-Mariano, test, h = 1 (negative: first model better)

            a             b              phase    dm_stat  p_value  n_days
MTGNN-learned           HAR                all  -2.914800   0.0036     966
MTGNN-learned           HAR pre (<=22d before)   1.360000   0.1738      88
MTGNN-learned           HAR post (<=22d after)  -3.294000   0.0010      86
MTGNN-learned MTGNN-nograph                all   1.450600   0.1469     966
MTGNN-learned MTGNN-nograph pre (<=22d before)   3.683500   0.0002      88
MTGNN-learned MTGNN-nograph post (<=22d after)  -1.263000   0.2066      86
MTGNN-learned     MTGNN-mst                all   0.616600   0.5375     966
MTGNN-learned     MTGNN-mst pre (<=22d before)   0.822100   0.4110      88
MTGNN-learned     MTGNN-mst post (<=22d after)  -1.652800   0.0984      86
    MTGNN-mst MTGNN-nograph                all   0.740200   0.4592     966
    MTGNN-mst MTGNN-nograph pre (<=22d before)   2.461400   0.0138      88
    MTGNN-mst MTGNN-nograph post (<=22d after)   0.195800   0.8448      86
          HAR         naive                all -39.227798   0.0000     966
          HAR         naive pre (<=22d before) -15.205500   0.0000      88
          HAR         naive post (<=22d after) -16.097799   0.0000      86

## MAE h = 1 in the 22 days before / after each event

                                                                     event       date window split  naive    HAR  MTGNN-nograph  MTGNN-mst  MTGNN-learned
                                                     GE14 general election 2018-05-09    pre train 0.5042 0.4120         0.4066     0.4063         0.4065
                                                     GE14 general election 2018-05-09   post train 0.5361 0.4389         0.4364     0.4306         0.4329
                      Sheraton Move government collapse (Mahathir resigns) 2020-02-24    pre train 0.5163 0.4129         0.4082     0.4068         0.4046
                      Sheraton Move government collapse (Mahathir resigns) 2020-02-24   post train 0.5319 0.5141         0.4359     0.4244         0.4176
                                                      Sabah state election 2020-09-26    pre train 0.4707 0.3660         0.3618     0.3623         0.3614
                                                      Sabah state election 2020-09-26   post train 0.4592 0.3694         0.3643     0.3631         0.3631
                                          Muhyiddin government resignation 2021-08-16    pre train 0.4231 0.3346         0.3246     0.3227         0.3238
                                          Muhyiddin government resignation 2021-08-16   post train 0.4644 0.3660         0.3640     0.3622         0.3637
                                                     Melaka state election 2021-11-20    pre train 0.4220 0.3416         0.3393     0.3359         0.3366
                                                     Melaka state election 2021-11-20   post train 0.4311 0.3471         0.3477     0.3446         0.3462
                                                    Sarawak state election 2021-12-18    pre train 0.4347 0.3550         0.3574     0.3538         0.3547
                                                    Sarawak state election 2021-12-18   post   val 0.4600 0.3530         0.3495     0.3494         0.3497
                                                      Johor state election 2022-03-12    pre   val 0.4575 0.3712         0.3713     0.3676         0.3659
                                                      Johor state election 2022-03-12   post   val 0.4404 0.3517         0.3449     0.3401         0.3413
                                                     GE15 general election 2022-11-19    pre   val 0.4359 0.3433         0.3373     0.3398         0.3407
                                                     GE15 general election 2022-11-19   post   val 0.4848 0.3771         0.3770     0.3766         0.3769
Six-state elections (Selangor Kelantan Terengganu N.Sembilan Kedah Penang) 2023-08-12    pre  test 0.4255 0.3357         0.3297     0.3325         0.3314
Six-state elections (Selangor Kelantan Terengganu N.Sembilan Kedah Penang) 2023-08-12   post  test 0.4419 0.3679         0.3570     0.3541         0.3547
                                                      Sabah state election 2025-11-29    pre  test 0.4502 0.3702         0.3743     0.3741         0.3759
                                                      Sabah state election 2025-11-29   post  test 0.4623 0.3737         0.3717     0.3721         0.3705
                                                      Johor state election 2026-07-11    pre  test 0.3963 0.3258         0.3227     0.3229         0.3259
                                                      Johor state election 2026-07-11   post  test 0.3912 0.3092         0.3085     0.3111         0.3112
                                                     Melaka state election 2026-11-14    pre  test 0.4243 0.3522         0.3539     0.3578         0.3570
                                                     Melaka state election 2026-11-14   post  test 0.4289 0.3474         0.3442     0.3454         0.3403

## Learned graph

```
{
  "top_edges_overlap_with_mst_prior": 0.10714285714285714,
  "random_expected_overlap": 0.06436781609195402,
  "top_edges_same_sector_share": 0.14285714285714285,
  "all_pairs_same_sector_share": 0.1103448275862069,
  "top_edges_jaccard_between_seeds": 0.024466891133557798,
  "most_influential_in_weight": [
    "DIAL",
    "NESM",
    "SIME",
    "RHBC",
    "GENT"
  ]
}
```