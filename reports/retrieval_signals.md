# Retrieval signal comparison

Both questions use the same 44 permitted records. The input is the fictional transcript corpus only. No evaluation rubrics enter the index.

Dense rank is the standalone cosine baseline using 16-dimensional latent semantic analysis. BM25 uses k1 = 1.2 and b = 0.75. Both signals use the same tokens with missing participant names added once.

Each positive score contributes 1 / (60 + rank). Nonpositive scores contribute zero. All ranks are one-based positions including the nonmatching tail for audit purposes. Ties use ascending record ID. Rank on unrounded fusion sums. Display scores to nine decimal places.

The role check filters evidence after scoring. Preference terms include likes, favourite and preference. The final answer requires an explicit preference.

## One-record attribution control

The only record has speaker Ravi, subject Meera and text “Ravi said Meera prefers tea.” Each probe retrieves it first. The metadata stays fixed as the requested roles change.

| Question | Role check | Answer | Evidence |
|---|---|---|---|
| What did Ravi say about Meera? | Reporting roles match | Ravi reported that Meera prefers tea. | r |
| What does Ravi prefer? | Different subject | Insufficient evidence. | none |
| What did Meera say? | Different speaker | Insufficient evidence. | none |
| What does Meera prefer? | Attributed report | Ravi reported that Meera prefers tea. | r |
| What does Meera personally prefer? | Different speaker | Insufficient evidence. | none |

## What did Ravi say about Meera?

Document frequencies after tokenization and stopword removal: ravi = 11, say = 0, meera = 11.

Role candidates: m050, m002.

Ravi reported that Meera prefers jasmine tea. Evidence IDs ['m002'].

First row: m050 = 1 / (60 + 1) + 1 / (60 + 1) = 0.032786885.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m050 | Ravi | Meera | 1 | 0.783153616 | 1 | 3.221003681 | 0.032786885 | Reporting roles match |
| 2 | m002 | Ravi | Meera | 2 | 0.754916827 | 2 | 2.892882229 | 0.032258065 | Reporting roles match |
| 3 | m003 | Meera | Meera | 3 | 0.623702142 | 3 | 1.673784112 | 0.031746032 | Different speaker |
| 4 | m010 | Ravi | user | 6 | 0.396210951 | 4 | 1.551830384 | 0.030776515 | Different subject |
| 5 | m007 | Meera | Meera | 5 | 0.406849036 | 6 | 1.446441115 | 0.030536131 | Different speaker |
| 6 | m041 | Meera | Meera | 4 | 0.414195832 | 8 | 1.446441115 | 0.030330882 | Different speaker |
| 7 | m027 | Meera | user | 10 | 0.353473107 | 5 | 1.497283533 | 0.029670330 | Different subject |
| 8 | m021 | Meera | Meera | 7 | 0.389141475 | 10 | 1.354456101 | 0.029211087 | Different speaker |
| 9 | m016 | Meera | Meera | 8 | 0.361893451 | 9 | 1.398938155 | 0.029198636 | Different speaker |
| 10 | m042 | Meera | Meera | 11 | 0.339399689 | 14 | 1.312715664 | 0.027598021 | Different speaker |
| 11 | m025 | Ravi | user | 19 | 0.250048380 | 7 | 1.446441115 | 0.027583601 | Different subject |
| 12 | m032 | Meera | Meera | 15 | 0.288657879 | 11 | 1.354456101 | 0.027417840 | Different speaker |
| 13 | m030 | Ravi | Ravi | 13 | 0.301669609 | 13 | 1.312715664 | 0.027397260 | Different subject |
| 14 | m033 | Ravi | user | 9 | 0.355726830 | 19 | 1.236504638 | 0.027150981 | Different subject |
| 15 | m006 | Ravi | Ravi | 12 | 0.304590104 | 16 | 1.273470956 | 0.027046784 | Different subject |
| 16 | m046 | Ravi | Ravi | 14 | 0.298074802 | 15 | 1.312715664 | 0.026846847 | Different subject |
| 17 | m015 | Aisha | Ravi | 18 | 0.260559374 | 12 | 1.312715664 | 0.026709402 | Different subject |
| 18 | m017 | Meera | Meera | 16 | 0.283051013 | 17 | 1.273470956 | 0.026144908 | Different speaker |
| 19 | m018 | Ravi | user | 17 | 0.276366233 | 20 | 1.201623898 | 0.025487013 | Different subject |
| 20 | m031 | Ravi | Ravi | 20 | 0.203371872 | 18 | 1.236504638 | 0.025320513 | Different subject |
| 21 | m001 | user | user | 21 | 0.187992257 | 21 | 0.000000000 | 0.012345679 | Different subject |
| 22 | m035 | Aisha | Aisha | 22 | 0.142082905 | 35 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m029 | user | user | 23 | 0.127916993 | 33 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m005 | Aisha | Aisha | 24 | 0.111646403 | 23 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m013 | user | user | 25 | 0.100275194 | 27 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m022 | Aisha | Aisha | 26 | 0.095386566 | 30 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m024 | user | user | 27 | 0.032402977 | 31 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m036 | user | user | 28 | 0.026848393 | 36 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m009 | user | user | 29 | 0.025172487 | 24 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m038 | user | user | 30 | 0.017161627 | 37 | 0.000000000 | 0.011111111 | Different subject |
| 31 | m019 | user | user | 31 | 0.015128781 | 28 | 0.000000000 | 0.010989011 | Different subject |
| 32 | m045 | user | user | 32 | 0.011413745 | 41 | 0.000000000 | 0.010869565 | Different subject |
| 33 | m011 | user | user | 33 | 0.011083053 | 25 | 0.000000000 | 0.010752688 | Different subject |
| 34 | m049 | user | user | 34 | 0.008017051 | 44 | 0.000000000 | 0.010638298 | Different subject |
| 35 | m048 | Aisha | Aisha | 35 | 0.004906311 | 43 | 0.000000000 | 0.010526316 | Different subject |
| 36 | m004 | user | user | 37 | -0.029448367 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m012 | Aisha | user | 41 | -0.062937660 | 26 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m020 | user | user | 40 | -0.052262777 | 29 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m026 | user | user | 44 | -0.074314922 | 32 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m034 | user | user | 36 | -0.013591108 | 34 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m039 | Aisha | user | 38 | -0.039840627 | 38 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m040 | user | user | 39 | -0.043558672 | 39 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m043 | Aisha | user | 42 | -0.063589904 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m047 | user | user | 43 | -0.068955908 | 42 | 0.000000000 | 0.000000000 | No positive score |

## What does Ravi prefer?

Document frequencies after tokenization and stopword removal: ravi = 11, prefer = 3.

Role candidates: none.

Insufficient evidence. Evidence IDs [].

First row: m002 = 1 / (60 + 1) + 1 / (60 + 1) = 0.032786885.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m002 | Ravi | Meera | 1 | 0.861725732 | 1 | 4.154073912 | 0.032786885 | Different subject |
| 2 | m033 | Ravi | user | 4 | 0.465900213 | 2 | 3.551151588 | 0.031754032 | Different subject |
| 3 | m050 | Ravi | Meera | 2 | 0.825598314 | 4 | 1.610501841 | 0.031754032 | Different subject |
| 4 | m003 | Meera | Meera | 3 | 0.658322251 | 3 | 3.133202389 | 0.031746032 | Different subject |
| 5 | m010 | Ravi | user | 6 | 0.351580435 | 5 | 1.551830384 | 0.030536131 | Different subject |
| 6 | m025 | Ravi | user | 7 | 0.305750417 | 6 | 1.446441115 | 0.030076888 | Different subject |
| 7 | m046 | Ravi | Ravi | 5 | 0.405575676 | 9 | 1.312715664 | 0.029877369 | Instruction or nonliteral cue |
| 8 | m015 | Aisha | Ravi | 12 | 0.260524726 | 7 | 1.312715664 | 0.028814262 | No explicit preference for subject |
| 9 | m030 | Ravi | Ravi | 14 | 0.193444956 | 8 | 1.312715664 | 0.028219396 | Instruction or nonliteral cue |
| 10 | m006 | Ravi | Ravi | 13 | 0.234811289 | 10 | 1.273470956 | 0.027984344 | No explicit preference for subject |
| 11 | m018 | Ravi | user | 11 | 0.268795092 | 12 | 1.201623898 | 0.027973396 | Different subject |
| 12 | m031 | Ravi | Ravi | 16 | 0.132303111 | 11 | 1.236504638 | 0.027242402 | No explicit preference for subject |
| 13 | m041 | Meera | Meera | 8 | 0.287799794 | 38 | 0.000000000 | 0.014705882 | Different subject |
| 14 | m035 | Aisha | Aisha | 9 | 0.286496907 | 33 | 0.000000000 | 0.014492754 | Different subject |
| 15 | m001 | user | user | 10 | 0.275140536 | 13 | 0.000000000 | 0.014285714 | Different subject |
| 16 | m021 | Meera | Meera | 15 | 0.135661798 | 25 | 0.000000000 | 0.013333333 | Different subject |
| 17 | m027 | Meera | user | 17 | 0.108356493 | 29 | 0.000000000 | 0.012987013 | Different subject |
| 18 | m005 | Aisha | Aisha | 18 | 0.103549512 | 15 | 0.000000000 | 0.012820513 | Different subject |
| 19 | m029 | user | user | 19 | 0.103323405 | 30 | 0.000000000 | 0.012658228 | Different subject |
| 20 | m036 | user | user | 20 | 0.080315708 | 34 | 0.000000000 | 0.012500000 | Different subject |
| 21 | m034 | user | user | 21 | 0.068867569 | 32 | 0.000000000 | 0.012345679 | Different subject |
| 22 | m032 | Meera | Meera | 22 | 0.066451638 | 31 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m026 | user | user | 23 | 0.065357582 | 28 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m024 | user | user | 24 | 0.061734759 | 27 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m007 | Meera | Meera | 25 | 0.057450379 | 16 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m022 | Aisha | Aisha | 26 | 0.057033930 | 26 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m004 | user | user | 27 | 0.040329272 | 14 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m049 | user | user | 28 | 0.037899257 | 44 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m016 | Meera | Meera | 29 | 0.032643357 | 21 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m038 | user | user | 30 | 0.023976711 | 35 | 0.000000000 | 0.011111111 | Different subject |
| 31 | m042 | Meera | Meera | 31 | 0.018443066 | 39 | 0.000000000 | 0.010989011 | Different subject |
| 32 | m039 | Aisha | user | 32 | 0.008757235 | 36 | 0.000000000 | 0.010869565 | Different subject |
| 33 | m045 | user | user | 33 | 0.007772823 | 41 | 0.000000000 | 0.010752688 | Different subject |
| 34 | m009 | user | user | 34 | -0.002937245 | 17 | 0.000000000 | 0.000000000 | No positive score |
| 35 | m011 | user | user | 44 | -0.187677366 | 18 | 0.000000000 | 0.000000000 | No positive score |
| 36 | m012 | Aisha | user | 42 | -0.101947681 | 19 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m013 | user | user | 37 | -0.055256714 | 20 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m017 | Meera | Meera | 39 | -0.092701397 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m019 | user | user | 43 | -0.113226931 | 23 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m020 | user | user | 38 | -0.072278036 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m040 | user | user | 36 | -0.036694074 | 37 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m043 | Aisha | user | 41 | -0.098050549 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m047 | user | user | 40 | -0.094178614 | 42 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m048 | Aisha | Aisha | 35 | -0.020652549 | 43 | 0.000000000 | 0.000000000 | No positive score |
