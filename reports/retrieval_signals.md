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

Role candidates: m002, m050.

Ravi reported that Meera prefers jasmine tea. Evidence IDs ['m002'].

First row: m002 = 1 / (60 + 1) + 1 / (60 + 2) = 0.032522475.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m002 | Ravi | Meera | 1 | 0.779047122 | 2 | 2.892882229 | 0.032522475 | Reporting roles match |
| 2 | m050 | Ravi | Meera | 2 | 0.776271844 | 1 | 3.221003681 | 0.032522475 | Reporting roles match |
| 3 | m003 | Meera | Meera | 3 | 0.626270581 | 3 | 1.673784112 | 0.031746032 | Different speaker |
| 4 | m007 | Meera | Meera | 4 | 0.400814034 | 6 | 1.446441115 | 0.030776515 | Different speaker |
| 5 | m010 | Ravi | user | 6 | 0.382121698 | 4 | 1.551830384 | 0.030776515 | Different subject |
| 6 | m021 | Meera | Meera | 5 | 0.396117780 | 10 | 1.354456101 | 0.029670330 | Different speaker |
| 7 | m041 | Meera | Meera | 7 | 0.378385536 | 8 | 1.446441115 | 0.029631255 | Different speaker |
| 8 | m027 | Meera | user | 11 | 0.338962968 | 5 | 1.497283533 | 0.029469122 | Different subject |
| 9 | m016 | Meera | Meera | 8 | 0.373921978 | 9 | 1.398938155 | 0.029198636 | Different speaker |
| 10 | m042 | Meera | Meera | 9 | 0.371174838 | 14 | 1.312715664 | 0.028006267 | Different speaker |
| 11 | m025 | Ravi | user | 19 | 0.250382381 | 7 | 1.446441115 | 0.027583601 | Different subject |
| 12 | m032 | Meera | Meera | 15 | 0.293464242 | 11 | 1.354456101 | 0.027417840 | Different speaker |
| 13 | m046 | Ravi | Ravi | 12 | 0.310600213 | 15 | 1.312715664 | 0.027222222 | Different subject |
| 14 | m033 | Ravi | user | 10 | 0.367525488 | 19 | 1.236504638 | 0.026943942 | Different subject |
| 15 | m006 | Ravi | Ravi | 13 | 0.307930100 | 16 | 1.273470956 | 0.026856525 | Different subject |
| 16 | m015 | Aisha | Ravi | 18 | 0.264189522 | 12 | 1.312715664 | 0.026709402 | Different subject |
| 17 | m030 | Ravi | Ravi | 17 | 0.271054443 | 13 | 1.312715664 | 0.026685643 | Different subject |
| 18 | m017 | Meera | Meera | 14 | 0.304988633 | 17 | 1.273470956 | 0.026500527 | Different speaker |
| 19 | m018 | Ravi | user | 16 | 0.272996333 | 20 | 1.201623898 | 0.025657895 | Different subject |
| 20 | m031 | Ravi | Ravi | 21 | 0.189512906 | 18 | 1.236504638 | 0.025166192 | Different subject |
| 21 | m001 | user | user | 20 | 0.190910842 | 21 | 0.000000000 | 0.012500000 | Different subject |
| 22 | m035 | Aisha | Aisha | 22 | 0.140222758 | 35 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m029 | user | user | 23 | 0.104812468 | 33 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m005 | Aisha | Aisha | 24 | 0.085081206 | 23 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m013 | user | user | 25 | 0.083979199 | 27 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m022 | Aisha | Aisha | 26 | 0.079364406 | 30 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m036 | user | user | 27 | 0.070377015 | 36 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m011 | user | user | 28 | 0.039321671 | 25 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m038 | user | user | 29 | 0.029358963 | 37 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m024 | user | user | 30 | 0.019697154 | 31 | 0.000000000 | 0.011111111 | Different subject |
| 31 | m019 | user | user | 31 | 0.019145892 | 28 | 0.000000000 | 0.010989011 | Different subject |
| 32 | m045 | user | user | 32 | 0.010415065 | 41 | 0.000000000 | 0.010869565 | Different subject |
| 33 | m049 | user | user | 33 | 0.004732424 | 44 | 0.000000000 | 0.010752688 | Different subject |
| 34 | m048 | Aisha | Aisha | 34 | 0.003665916 | 43 | 0.000000000 | 0.010638298 | Different subject |
| 35 | m004 | user | user | 39 | -0.041941974 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 36 | m009 | user | user | 38 | -0.041515033 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m012 | Aisha | user | 43 | -0.069198817 | 26 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m020 | user | user | 40 | -0.042377244 | 29 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m026 | user | user | 42 | -0.068659078 | 32 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m034 | user | user | 35 | -0.006678827 | 34 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m039 | Aisha | user | 36 | -0.025828047 | 38 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m040 | user | user | 37 | -0.033189974 | 39 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m043 | Aisha | user | 44 | -0.076238257 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m047 | user | user | 41 | -0.059511611 | 42 | 0.000000000 | 0.000000000 | No positive score |

## What does Ravi prefer?

Document frequencies after tokenization and stopword removal: ravi = 11, prefer = 3.

Role candidates: none.

Insufficient evidence. Evidence IDs [].

First row: m002 = 1 / (60 + 1) + 1 / (60 + 1) = 0.032786885.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m002 | Ravi | Meera | 1 | 0.858256711 | 1 | 4.154073912 | 0.032786885 | Different subject |
| 2 | m033 | Ravi | user | 4 | 0.458673709 | 2 | 3.551151588 | 0.031754032 | Different subject |
| 3 | m050 | Ravi | Meera | 2 | 0.835490966 | 4 | 1.610501841 | 0.031754032 | Different subject |
| 4 | m003 | Meera | Meera | 3 | 0.664850691 | 3 | 3.133202389 | 0.031746032 | Different subject |
| 5 | m010 | Ravi | user | 6 | 0.351405493 | 5 | 1.551830384 | 0.030536131 | Different subject |
| 6 | m025 | Ravi | user | 7 | 0.319153854 | 6 | 1.446441115 | 0.030076888 | Different subject |
| 7 | m046 | Ravi | Ravi | 5 | 0.437739289 | 9 | 1.312715664 | 0.029877369 | Instruction or nonliteral cue |
| 8 | m015 | Aisha | Ravi | 12 | 0.245485390 | 7 | 1.312715664 | 0.028814262 | No explicit preference for subject |
| 9 | m018 | Ravi | user | 8 | 0.264753976 | 12 | 1.201623898 | 0.028594771 | Different subject |
| 10 | m030 | Ravi | Ravi | 14 | 0.190534529 | 8 | 1.312715664 | 0.028219396 | Instruction or nonliteral cue |
| 11 | m006 | Ravi | Ravi | 13 | 0.237582986 | 10 | 1.273470956 | 0.027984344 | No explicit preference for subject |
| 12 | m031 | Ravi | Ravi | 15 | 0.155048072 | 11 | 1.236504638 | 0.027417840 | No explicit preference for subject |
| 13 | m041 | Meera | Meera | 9 | 0.260716604 | 38 | 0.000000000 | 0.014492754 | Different subject |
| 14 | m035 | Aisha | Aisha | 10 | 0.257720340 | 33 | 0.000000000 | 0.014285714 | Different subject |
| 15 | m001 | user | user | 11 | 0.247899938 | 13 | 0.000000000 | 0.014084507 | Different subject |
| 16 | m036 | user | user | 16 | 0.134447454 | 34 | 0.000000000 | 0.013157895 | Different subject |
| 17 | m021 | Meera | Meera | 17 | 0.127456203 | 25 | 0.000000000 | 0.012987013 | Different subject |
| 18 | m032 | Meera | Meera | 18 | 0.106686024 | 31 | 0.000000000 | 0.012820513 | Different subject |
| 19 | m029 | user | user | 19 | 0.097431722 | 30 | 0.000000000 | 0.012658228 | Different subject |
| 20 | m027 | Meera | user | 20 | 0.089559125 | 29 | 0.000000000 | 0.012500000 | Different subject |
| 21 | m034 | user | user | 21 | 0.082341237 | 32 | 0.000000000 | 0.012345679 | Different subject |
| 22 | m016 | Meera | Meera | 22 | 0.071020480 | 21 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m005 | Aisha | Aisha | 23 | 0.069767494 | 15 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m049 | user | user | 24 | 0.068218437 | 44 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m024 | user | user | 25 | 0.063928126 | 27 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m022 | Aisha | Aisha | 26 | 0.060771004 | 26 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m026 | user | user | 27 | 0.060458879 | 28 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m007 | Meera | Meera | 28 | 0.038528198 | 16 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m013 | user | user | 29 | 0.024962376 | 20 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m004 | user | user | 30 | 0.023612961 | 14 | 0.000000000 | 0.011111111 | Different subject |
| 31 | m048 | Aisha | Aisha | 31 | 0.018257073 | 43 | 0.000000000 | 0.010989011 | Different subject |
| 32 | m042 | Meera | Meera | 32 | 0.009203863 | 39 | 0.000000000 | 0.010869565 | Different subject |
| 33 | m009 | user | user | 35 | -0.022344355 | 17 | 0.000000000 | 0.000000000 | No positive score |
| 34 | m011 | user | user | 40 | -0.102266902 | 18 | 0.000000000 | 0.000000000 | No positive score |
| 35 | m012 | Aisha | user | 44 | -0.150282871 | 19 | 0.000000000 | 0.000000000 | No positive score |
| 36 | m017 | Meera | Meera | 39 | -0.101066567 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m019 | user | user | 42 | -0.110055129 | 23 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m020 | user | user | 38 | -0.095448439 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m038 | user | user | 34 | -0.019742953 | 35 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m039 | Aisha | user | 36 | -0.023691129 | 36 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m040 | user | user | 37 | -0.043823063 | 37 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m043 | Aisha | user | 41 | -0.103817792 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m045 | user | user | 33 | -0.008773348 | 41 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m047 | user | user | 43 | -0.117291727 | 42 | 0.000000000 | 0.000000000 | No positive score |
