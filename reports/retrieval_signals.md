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
| 1 | m050 | Ravi | Meera | 1 | 0.783517095 | 1 | 3.221003681 | 0.032786885 | Reporting roles match |
| 2 | m002 | Ravi | Meera | 2 | 0.753208097 | 2 | 2.892882229 | 0.032258065 | Reporting roles match |
| 3 | m003 | Meera | Meera | 3 | 0.624973635 | 3 | 1.673784112 | 0.031746032 | Different speaker |
| 4 | m010 | Ravi | user | 7 | 0.383895705 | 4 | 1.551830384 | 0.030550373 | Different subject |
| 5 | m007 | Meera | Meera | 5 | 0.397431039 | 6 | 1.446441115 | 0.030536131 | Different speaker |
| 6 | m041 | Meera | Meera | 4 | 0.429999796 | 8 | 1.446441115 | 0.030330882 | Different speaker |
| 7 | m027 | Meera | user | 10 | 0.342912226 | 5 | 1.497283533 | 0.029670330 | Different subject |
| 8 | m021 | Meera | Meera | 6 | 0.390093676 | 10 | 1.354456101 | 0.029437229 | Different speaker |
| 9 | m016 | Meera | Meera | 8 | 0.379110687 | 9 | 1.398938155 | 0.029198636 | Different speaker |
| 10 | m042 | Meera | Meera | 9 | 0.360701577 | 14 | 1.312715664 | 0.028006267 | Different speaker |
| 11 | m032 | Meera | Meera | 14 | 0.298754578 | 11 | 1.354456101 | 0.027598021 | Different speaker |
| 12 | m025 | Ravi | user | 19 | 0.242651864 | 7 | 1.446441115 | 0.027583601 | Different subject |
| 13 | m046 | Ravi | Ravi | 12 | 0.310749662 | 15 | 1.312715664 | 0.027222222 | Different subject |
| 14 | m030 | Ravi | Ravi | 15 | 0.297246704 | 13 | 1.312715664 | 0.027031963 | Different subject |
| 15 | m006 | Ravi | Ravi | 13 | 0.306378511 | 16 | 1.273470956 | 0.026856525 | Different subject |
| 16 | m033 | Ravi | user | 11 | 0.341068373 | 19 | 1.236504638 | 0.026742735 | Different subject |
| 17 | m015 | Aisha | Ravi | 18 | 0.257541924 | 12 | 1.312715664 | 0.026709402 | Different subject |
| 18 | m017 | Meera | Meera | 16 | 0.290720729 | 17 | 1.273470956 | 0.026144908 | Different speaker |
| 19 | m018 | Ravi | user | 17 | 0.274849180 | 20 | 1.201623898 | 0.025487013 | Different subject |
| 20 | m031 | Ravi | Ravi | 20 | 0.205874781 | 18 | 1.236504638 | 0.025320513 | Different subject |
| 21 | m001 | user | user | 21 | 0.181564262 | 21 | 0.000000000 | 0.012345679 | Different subject |
| 22 | m035 | Aisha | Aisha | 22 | 0.130875819 | 35 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m029 | user | user | 23 | 0.112869779 | 33 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m013 | user | user | 24 | 0.109766606 | 27 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m005 | Aisha | Aisha | 25 | 0.107882303 | 23 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m022 | Aisha | Aisha | 26 | 0.096405517 | 30 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m036 | user | user | 27 | 0.074491911 | 36 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m024 | user | user | 28 | 0.036189342 | 31 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m019 | user | user | 29 | 0.016803654 | 28 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m011 | user | user | 30 | 0.013165298 | 25 | 0.000000000 | 0.011111111 | Different subject |
| 31 | m049 | user | user | 31 | 0.010836906 | 44 | 0.000000000 | 0.010989011 | Different subject |
| 32 | m038 | user | user | 32 | 0.006515938 | 37 | 0.000000000 | 0.010869565 | Different subject |
| 33 | m045 | user | user | 33 | 0.005324729 | 41 | 0.000000000 | 0.010752688 | Different subject |
| 34 | m048 | Aisha | Aisha | 34 | 0.004529418 | 43 | 0.000000000 | 0.010638298 | Different subject |
| 35 | m004 | user | user | 37 | -0.032930924 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 36 | m009 | user | user | 36 | -0.026325317 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m012 | Aisha | user | 41 | -0.062333123 | 26 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m020 | user | user | 40 | -0.053834708 | 29 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m026 | user | user | 42 | -0.064094131 | 32 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m034 | user | user | 35 | -0.004376014 | 34 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m039 | Aisha | user | 39 | -0.050386050 | 38 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m040 | user | user | 38 | -0.042122224 | 39 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m043 | Aisha | user | 44 | -0.067025961 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m047 | user | user | 43 | -0.066242797 | 42 | 0.000000000 | 0.000000000 | No positive score |

## What does Ravi prefer?

Document frequencies after tokenization and stopword removal: ravi = 11, prefer = 3.

Role candidates: none.

Insufficient evidence. Evidence IDs [].

First row: m002 = 1 / (60 + 1) + 1 / (60 + 1) = 0.032786885.

| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |
|---:|---|---|---|---:|---:|---:|---:|---:|---|
| 1 | m002 | Ravi | Meera | 1 | 0.862524045 | 1 | 4.154073912 | 0.032786885 | Different subject |
| 2 | m033 | Ravi | user | 4 | 0.459947434 | 2 | 3.551151588 | 0.031754032 | Different subject |
| 3 | m050 | Ravi | Meera | 2 | 0.826228879 | 4 | 1.610501841 | 0.031754032 | Different subject |
| 4 | m003 | Meera | Meera | 3 | 0.661424581 | 3 | 3.133202389 | 0.031746032 | Different subject |
| 5 | m010 | Ravi | user | 6 | 0.336356088 | 5 | 1.551830384 | 0.030536131 | Different subject |
| 6 | m046 | Ravi | Ravi | 5 | 0.425090421 | 9 | 1.312715664 | 0.029877369 | Instruction or nonliteral cue |
| 7 | m025 | Ravi | user | 8 | 0.299238780 | 6 | 1.446441115 | 0.029857398 | Different subject |
| 8 | m015 | Aisha | Ravi | 10 | 0.257971585 | 7 | 1.312715664 | 0.029211087 | No explicit preference for subject |
| 9 | m030 | Ravi | Ravi | 14 | 0.184435044 | 8 | 1.312715664 | 0.028219396 | Instruction or nonliteral cue |
| 10 | m006 | Ravi | Ravi | 12 | 0.240820674 | 10 | 1.273470956 | 0.028174603 | No explicit preference for subject |
| 11 | m018 | Ravi | user | 13 | 0.227405429 | 12 | 1.201623898 | 0.027587519 | Different subject |
| 12 | m031 | Ravi | Ravi | 15 | 0.141061815 | 11 | 1.236504638 | 0.027417840 | No explicit preference for subject |
| 13 | m041 | Meera | Meera | 7 | 0.314047395 | 38 | 0.000000000 | 0.014925373 | Different subject |
| 14 | m001 | user | user | 9 | 0.269784483 | 13 | 0.000000000 | 0.014492754 | Different subject |
| 15 | m035 | Aisha | Aisha | 11 | 0.251626256 | 33 | 0.000000000 | 0.014084507 | Different subject |
| 16 | m021 | Meera | Meera | 16 | 0.137739410 | 25 | 0.000000000 | 0.013157895 | Different subject |
| 17 | m036 | user | user | 17 | 0.126033330 | 34 | 0.000000000 | 0.012987013 | Different subject |
| 18 | m005 | Aisha | Aisha | 18 | 0.102488078 | 15 | 0.000000000 | 0.012820513 | Different subject |
| 19 | m029 | user | user | 19 | 0.092676163 | 30 | 0.000000000 | 0.012658228 | Different subject |
| 20 | m032 | Meera | Meera | 20 | 0.087075422 | 31 | 0.000000000 | 0.012500000 | Different subject |
| 21 | m027 | Meera | user | 21 | 0.086386112 | 29 | 0.000000000 | 0.012345679 | Different subject |
| 22 | m034 | user | user | 22 | 0.079877384 | 32 | 0.000000000 | 0.012195122 | Different subject |
| 23 | m026 | user | user | 23 | 0.078616528 | 28 | 0.000000000 | 0.012048193 | Different subject |
| 24 | m024 | user | user | 24 | 0.070126681 | 27 | 0.000000000 | 0.011904762 | Different subject |
| 25 | m022 | Aisha | Aisha | 25 | 0.059028066 | 26 | 0.000000000 | 0.011764706 | Different subject |
| 26 | m016 | Meera | Meera | 26 | 0.050399536 | 21 | 0.000000000 | 0.011627907 | Different subject |
| 27 | m004 | user | user | 27 | 0.040598217 | 14 | 0.000000000 | 0.011494253 | Different subject |
| 28 | m049 | user | user | 28 | 0.039061407 | 44 | 0.000000000 | 0.011363636 | Different subject |
| 29 | m007 | Meera | Meera | 29 | 0.036060680 | 16 | 0.000000000 | 0.011235955 | Different subject |
| 30 | m042 | Meera | Meera | 30 | 0.026079918 | 39 | 0.000000000 | 0.011111111 | Different subject |
| 31 | m048 | Aisha | Aisha | 31 | 0.015546863 | 43 | 0.000000000 | 0.010989011 | Different subject |
| 32 | m038 | user | user | 32 | 0.006368427 | 35 | 0.000000000 | 0.010869565 | Different subject |
| 33 | m045 | user | user | 33 | 0.004030495 | 41 | 0.000000000 | 0.010752688 | Different subject |
| 34 | m009 | user | user | 37 | -0.055303355 | 17 | 0.000000000 | 0.000000000 | No positive score |
| 35 | m011 | user | user | 44 | -0.192526519 | 18 | 0.000000000 | 0.000000000 | No positive score |
| 36 | m012 | Aisha | user | 41 | -0.103607606 | 19 | 0.000000000 | 0.000000000 | No positive score |
| 37 | m013 | user | user | 36 | -0.048081146 | 20 | 0.000000000 | 0.000000000 | No positive score |
| 38 | m017 | Meera | Meera | 40 | -0.094492699 | 22 | 0.000000000 | 0.000000000 | No positive score |
| 39 | m019 | user | user | 42 | -0.108878993 | 23 | 0.000000000 | 0.000000000 | No positive score |
| 40 | m020 | user | user | 38 | -0.061233915 | 24 | 0.000000000 | 0.000000000 | No positive score |
| 41 | m039 | Aisha | user | 34 | -0.009975052 | 36 | 0.000000000 | 0.000000000 | No positive score |
| 42 | m040 | user | user | 35 | -0.032911631 | 37 | 0.000000000 | 0.000000000 | No positive score |
| 43 | m043 | Aisha | user | 43 | -0.117808900 | 40 | 0.000000000 | 0.000000000 | No positive score |
| 44 | m047 | user | user | 39 | -0.091936093 | 42 | 0.000000000 | 0.000000000 | No positive score |
