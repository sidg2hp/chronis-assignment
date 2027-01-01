# Frozen retrieval benchmark v1

Run `python -m chronis.evaluation` to regenerate this table and [per-question results](benchmark.jsonl). See the [frozen protocol](../design.md#evaluation-protocol).

Each pair shares a snapshot fitted only on permitted records through the local day (UTC+05:30). The dense baseline orders positive LSA cosine scores. Hybrid fuses positive LSA and BM25 ranks with RRF (60). Both normalize verb forms, event terms and conditional cues in queries and documents.

| Ranking | Recall@1 | Recall@3 | Recall@5 | MRR | Abstention accuracy |
|---|---:|---:|---:|---:|---:|
| dense | 0.6176 | 0.9020 | 1.0000 | 0.8941 | 24/24 (100.00%) |
| hybrid | 0.6176 | 0.8922 | 1.0000 | 0.8745 | 24/24 (100.00%) |

## Scoring

- **Recall@K** averages 17 per-question scores before filtering. Each score is the number of distinct required IDs in the first K ranks divided by the number required. Q05 earns one point for either allowed source. Context IDs earn no credit.
- **MRR** averages the reciprocal of the first relevant rank across the same 17 questions. Search the full positive ranking and use zero for a miss.
- **Empty gold sets** (Q12, Q18, Q19, Q20, Q21, Q22, Q23) have no ranking target. Their JSONL rows omit recall and reciprocal rank and use null for eligible recall. They still count towards abstention accuracy.
- **Abstention accuracy** divides correct decisions by all 24 questions. The shared gate abstains if no top-five candidate survives. Contradictions require evidence and count as non-abstentions.

## Evidence after filtering

A correct decision to proceed can still rely on an irrelevant candidate. This diagnostic applies the same recall rule to the surviving top-five IDs. The answer engine can search beyond these candidates.

| Ranking | Correct abstentions | Correct non-abstentions | Mean recall after filtering | Incomplete evidence |
|---|---:|---:|---:|---|
| dense | 7/7 | 17/17 | 1.0000 | None |
| hybrid | 7/7 | 17/17 | 1.0000 | None |

## Per-question comparison

Ranks follow the evidence IDs in the order shown. A plus requires all listed IDs. A dash means there is no gold set. The last two columns show the actual decisions. The [JSONL results](benchmark.jsonl) include the questions, full rankings, surviving IDs and individual scores.

| ID | Gold IDs | Dense ranks | Hybrid ranks | Expected | Dense | Hybrid |
|---|---|---|---|---|---|---|
| Q01 | m011 + m013 | 2, 1 | 2, 1 | Proceed | Proceed | Proceed |
| Q02 | m024 + m038 + m040 | 1, 4, 2 | 1, 3, 2 | Proceed | Proceed | Proceed |
| Q03 | m036 + m045 + m047 | 2, 1, 5 | 2, 1, 4 | Proceed | Proceed | Proceed |
| Q04 | m007 + m017 + m042 | 3, 2, 1 | 2, 3, 1 | Proceed | Proceed | Proceed |
| Q05 | m001 or m019 | 2, 6 | 3, 5 | Proceed | Proceed | Proceed |
| Q06 | m026 | 1 | 1 | Proceed | Proceed | Proceed |
| Q07 | m006 | 1 | 1 | Proceed | Proceed | Proceed |
| Q08 | m048 | 1 | 1 | Proceed | Proceed | Proceed |
| Q09 | m042 | 1 | 1 | Proceed | Proceed | Proceed |
| Q10 | m022 | 1 | 1 | Proceed | Proceed | Proceed |
| Q11 | m041 + m050 | 3, 2 | 5, 3 | Proceed | Proceed | Proceed |
| Q12 | — | — | — | Abstain | Abstain | Abstain |
| Q13 | m034 | 5 | 5 | Proceed | Proceed | Proceed |
| Q14 | m015 | 1 | 1 | Proceed | Proceed | Proceed |
| Q15 | m006 + m015 | 2, 1 | 2, 1 | Proceed | Proceed | Proceed |
| Q16 | m022 + m031 | 2, 1 | 2, 1 | Proceed | Proceed | Proceed |
| Q17 | m030 | 1 | 1 | Proceed | Proceed | Proceed |
| Q18 | — | — | — | Abstain | Abstain | Abstain |
| Q19 | — | — | — | Abstain | Abstain | Abstain |
| Q20 | — | — | — | Abstain | Abstain | Abstain |
| Q21 | — | — | — | Abstain | Abstain | Abstain |
| Q22 | — | — | — | Abstain | Abstain | Abstain |
| Q23 | — | — | — | Abstain | Abstain | Abstain |
| Q24 | m005 | 1 | 1 | Proceed | Proceed | Proceed |

## Interpretation

Rankings share permitted inputs, recording cutoffs and token normalization. The [gate](../chronis/selection.py) checks temporal availability or roles for direct lookups. For event queries it applies the shared event rules only to each method’s top five. This tests a rule-assisted filter on development cases. The scores describe retrieval on this suite and do not establish answer correctness or performance on new data.
