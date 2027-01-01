# Frozen retrieval benchmark v1

Run `python -m chronis.evaluation` to regenerate this table and [per-question results](benchmark.jsonl). See the [frozen protocol](../docs/evaluation.md).

Each pair shares a snapshot fitted only on permitted records through the local day (UTC+05:30). The dense baseline orders positive LSA cosine scores. Hybrid fuses positive LSA and BM25 ranks with RRF (60). Both normalize verb forms, event terms and conditional cues in queries and documents.

| Ranking | Recall@1 | Recall@3 | Recall@5 | MRR | Abstention accuracy |
|---|---:|---:|---:|---:|---:|
| dense | 0.6176 | 0.9020 | 1.0000 | 0.8941 | 24/24 (100.00%) |
| hybrid | 0.6176 | 0.8922 | 1.0000 | 0.8745 | 24/24 (100.00%) |

Recall and MRR average 17 cases with gold evidence. Recall counts distinct required IDs, with full credit for either source in Q05. MRR uses the first gold hit in the full positive ranking and zero for a miss. Seven empty gold sets are excluded.

Abstention accuracy measures a retrieval decision across all 24 cases. For both rankings the gate abstains if no top-five candidate survives. For recognized historical questions, only active claims known by the cutoff qualify. This shared post-ranking test leaves both raw ranking orders intact. Recognized role questions use the attribution check. Other questions require two shared terms excluding participant names, or a shared hyphenated numeric identifier. The gate rejects selected command cues and conditional statements outside conditional queries. Questions about quitting require an explicit cessation statement.

A candidate can still be irrelevant or fail to support every part of a question. These measurements do not evaluate generated answers, temporal resolution or citation validity.

## Incorrect abstention decisions

| Method | Expected abstention, found candidate | Expected evidence, abstained |
|---|---|---|
| dense | None | None |
| hybrid | None | None |
