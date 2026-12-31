# Retrieval signal comparison

Both questions use the same 44 permitted records. The input is the fictional transcript corpus only. No evaluation rubrics enter the index.

Dense rank is the standalone cosine baseline using 16-dimensional latent semantic analysis. BM25 uses k1 = 1.2 and b = 0.75. Both signals use the same tokens with missing participant names added once.

Each positive score contributes 1 / (60 + rank). Nonpositive scores contribute zero. All ranks are one-based positions including the nonmatching tail for audit purposes. Ties use ascending record ID. Rank on unrounded fusion sums. Display scores to nine decimal places.

The role check is applied after ranking. It flags possible sources for human inspection and does not change either signal. A candidate is not a verified answer.

## What did Ravi say about Meera?

Document frequencies after tokenization and stopword removal: ravi = 11, say = 0, meera = 11.

Role candidates: m050, m002.

First row: m050 = 1 / (60 + 1) + 1 / (60 + 1) = 0.032786885.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m050 | Ravi | Meera | 1 | 0.780267991 | 1 | 3.221003681 | 0.032786885 | Speaker and subject match |
| 2 | m002 | Ravi | Meera | 2 | 0.773942005 | 2 | 2.892882229 | 0.032258065 | Speaker and subject match |
| 3 | m003 | Meera | Meera | 3 | 0.578070942 | 3 | 1.673784112 | 0.031746032 | Different speaker |
| 4 | m010 | Ravi | user | 7 | 0.391968522 | 4 | 1.551830384 | 0.030550373 | Different subject |
| 5 | m041 | Meera | Meera | 4 | 0.398001899 | 8 | 1.446441115 | 0.030330882 | Different speaker |
| 6 | m007 | Meera | Meera | 6 | 0.392481039 | 6 | 1.446441115 | 0.030303030 | Different speaker |
| 7 | m021 | Meera | Meera | 5 | 0.394469482 | 10 | 1.354456101 | 0.029670330 | Different speaker |
| 8 | m027 | Meera | user | 10 | 0.349324238 | 5 | 1.497283533 | 0.029670330 | Different speaker |
| 9 | m016 | Meera | Meera | 8 | 0.384062034 | 9 | 1.398938155 | 0.029198636 | Different speaker |
| 10 | m042 | Meera | Meera | 9 | 0.361774416 | 14 | 1.312715664 | 0.028006267 | Different speaker |
| 11 | m032 | Meera | Meera | 12 | 0.304729145 | 11 | 1.354456101 | 0.027973396 | Different speaker |
| 12 | m025 | Ravi | user | 17 | 0.258002930 | 7 | 1.446441115 | 0.027912386 | Different subject |
| 13 | m046 | Ravi | Ravi | 11 | 0.328995873 | 15 | 1.312715664 | 0.027417840 | Different subject |
| 14 | m006 | Ravi | Ravi | 13 | 0.302814368 | 16 | 1.273470956 | 0.026856525 | Different subject |
| 15 | m030 | Ravi | Ravi | 16 | 0.271728641 | 13 | 1.312715664 | 0.026856525 | Different subject |
| 16 | m015 | Aisha | Ravi | 18 | 0.253146912 | 12 | 1.312715664 | 0.026709402 | Different speaker |
| 17 | m017 | Meera | Meera | 14 | 0.294910479 | 17 | 1.273470956 | 0.026500527 | Different speaker |
| 18 | m018 | Ravi | user | 15 | 0.279050688 | 20 | 1.201623898 | 0.025833333 | Different subject |
| 19 | m033 | Ravi | user | 19 | 0.244628173 | 19 | 1.236504638 | 0.025316456 | Different subject |
| 20 | m031 | Ravi | Ravi | 21 | 0.190298707 | 18 | 1.236504638 | 0.025166192 | Different subject |
| 21 | m001 | user | user | 20 | 0.198156628 | 21 | 0.000000000 | 0.012500000 | Different speaker |
| 22 | m035 | Aisha | Aisha | 22 | 0.145211090 | 35 | 0.000000000 | 0.012195122 | Different speaker |
| 23 | m029 | user | user | 23 | 0.105292591 | 33 | 0.000000000 | 0.012048193 | Different speaker |
| 24 | m005 | Aisha | Aisha | 24 | 0.092996720 | 23 | 0.000000000 | 0.011904762 | Different speaker |
| 25 | m022 | Aisha | Aisha | 25 | 0.081284685 | 30 | 0.000000000 | 0.011764706 | Different speaker |
| 26 | m013 | user | user | 26 | 0.077990913 | 27 | 0.000000000 | 0.011627907 | Different speaker |
| 27 | m036 | user | user | 27 | 0.075056897 | 36 | 0.000000000 | 0.011494253 | Different speaker |
| 28 | m024 | user | user | 28 | 0.027982135 | 31 | 0.000000000 | 0.011363636 | Different speaker |
| 29 | m038 | user | user | 29 | 0.025944904 | 37 | 0.000000000 | 0.011235955 | Different speaker |
| 30 | m019 | user | user | 30 | 0.025645536 | 28 | 0.000000000 | 0.011111111 | Different speaker |
| 31 | m011 | user | user | 31 | 0.020343281 | 25 | 0.000000000 | 0.010989011 | Different speaker |
| 32 | m049 | user | user | 32 | 0.008582337 | 44 | 0.000000000 | 0.010869565 | Different speaker |
| 33 | m045 | user | user | 33 | 0.006396708 | 41 | 0.000000000 | 0.010752688 | Different speaker |
| 34 | m048 | Aisha | Aisha | 34 | 0.004232006 | 43 | 0.000000000 | 0.010638298 | Different speaker |
| 35 | m034 | user | user | 35 | 0.003678573 | 34 | 0.000000000 | 0.010526316 | Different speaker |
| 36 | m004 | user | user | 38 | -0.037441568 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m009 | user | user | 39 | -0.038061154 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m012 | Aisha | user | 43 | -0.078843466 | 26 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m020 | user | user | 40 | -0.045426373 | 29 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m026 | user | user | 41 | -0.053352564 | 32 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m039 | Aisha | user | 36 | -0.033959772 | 38 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m040 | user | user | 37 | -0.034509871 | 39 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m043 | Aisha | user | 44 | -0.080542519 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m047 | user | user | 42 | -0.071048323 | 42 | 0.000000000 | 0.000000000 | No positive score |

## What does Ravi prefer?

Document frequencies after tokenization and stopword removal: ravi = 11, prefer = 0.

Role candidates: none.

First row: m002 = 1 / (60 + 1) + 1 / (60 + 3) = 0.032266458.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m002 | Ravi | Meera | 1 | 0.579741519 | 3 | 1.446441115 | 0.032266458 | Different subject |
| 2 | m050 | Ravi | Meera | 3 | 0.543510140 | 1 | 1.610501841 | 0.032266458 | Different subject |
| 3 | m010 | Ravi | user | 2 | 0.557515053 | 2 | 1.551830384 | 0.032258065 | Different subject |
| 4 | m025 | Ravi | user | 4 | 0.527652383 | 4 | 1.446441115 | 0.031250000 | Different subject |
| 5 | m015 | Aisha | Ravi | 6 | 0.461992922 | 5 | 1.312715664 | 0.030536131 | Third-party report |
| 6 | m046 | Ravi | Ravi | 5 | 0.517940018 | 7 | 1.312715664 | 0.030309989 | Nonliteral cue |
| 7 | m030 | Ravi | Ravi | 8 | 0.392614532 | 6 | 1.312715664 | 0.029857398 | Nonliteral cue |
| 8 | m006 | Ravi | Ravi | 7 | 0.422834403 | 8 | 1.273470956 | 0.029631255 | No explicit preference |
| 9 | m018 | Ravi | user | 9 | 0.334589966 | 11 | 1.201623898 | 0.028577261 | Different subject |
| 10 | m033 | Ravi | user | 10 | 0.324345629 | 10 | 1.236504638 | 0.028571429 | Different subject |
| 11 | m031 | Ravi | Ravi | 12 | 0.270507386 | 9 | 1.236504638 | 0.028381643 | No explicit preference |
| 12 | m035 | Aisha | Aisha | 11 | 0.300797848 | 33 | 0.000000000 | 0.014084507 | Different subject |
| 13 | m001 | user | user | 13 | 0.246637421 | 12 | 0.000000000 | 0.013698630 | Different subject |
| 14 | m029 | user | user | 14 | 0.178655712 | 30 | 0.000000000 | 0.013513514 | Different subject |
| 15 | m021 | Meera | Meera | 15 | 0.177075267 | 25 | 0.000000000 | 0.013333333 | Different subject |
| 16 | m036 | user | user | 16 | 0.148262676 | 34 | 0.000000000 | 0.013157895 | Different subject |
| 17 | m003 | Meera | Meera | 17 | 0.144193948 | 13 | 0.000000000 | 0.012987013 | Different subject |
| 18 | m022 | Aisha | Aisha | 18 | 0.140572171 | 26 | 0.000000000 | 0.012820513 | Different subject |
| 19 | m013 | user | user | 19 | 0.092721357 | 20 | 0.000000000 | 0.012658228 | Different subject |
| 20 | m007 | Meera | Meera | 20 | 0.087828650 | 16 | 0.000000000 | 0.012500000 | Different subject |
| 21 | m027 | Meera | user | 21 | 0.078326420 | 29 | 0.000000000 | 0.012345679 | Different subject |
| 22 | m034 | user | user | 22 | 0.062408232 | 32 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m005 | Aisha | Aisha | 23 | 0.053971463 | 15 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m042 | Meera | Meera | 24 | 0.037664097 | 39 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m004 | user | user | 25 | 0.026074365 | 14 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m026 | user | user | 26 | 0.013333924 | 28 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m048 | Aisha | Aisha | 27 | 0.010040919 | 43 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m039 | Aisha | user | 28 | 0.008505874 | 36 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m011 | user | user | 29 | 0.003145708 | 18 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m009 | user | user | 40 | -0.082078909 | 17 | 0.000000000 | 0.000000000 | No positive score |
| 31 | m012 | Aisha | user | 42 | -0.089499208 | 19 | 0.000000000 | 0.000000000 | No positive score |
| 32 | m016 | Meera | Meera | 33 | -0.020481924 | 21 | 0.000000000 | 0.000000000 | No positive score |
| 33 | m017 | Meera | Meera | 41 | -0.084552233 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 34 | m019 | user | user | 36 | -0.043740372 | 23 | 0.000000000 | 0.000000000 | No positive score |
| 35 | m020 | user | user | 43 | -0.091678974 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 36 | m024 | user | user | 32 | -0.012315283 | 27 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m032 | Meera | Meera | 34 | -0.024951679 | 31 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m038 | user | user | 37 | -0.055624033 | 35 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m040 | user | user | 35 | -0.035779318 | 37 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m041 | Meera | Meera | 30 | -0.004019135 | 38 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m043 | Aisha | user | 44 | -0.106947149 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m045 | user | user | 31 | -0.004904259 | 41 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m047 | user | user | 39 | -0.077215126 | 42 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m049 | user | user | 38 | -0.063105649 | 44 | 0.000000000 | 0.000000000 | No positive score |
