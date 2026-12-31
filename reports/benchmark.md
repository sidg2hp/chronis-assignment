# Frozen retrieval benchmark v1

Run `python -m chronis.evaluation` to regenerate this table and [per-question results](benchmark.jsonl). See the [frozen protocol](../docs/evaluation.md).

Each pair shares a snapshot fitted only on permitted records through the local day (UTC+05:30). The dense baseline orders positive LSA cosine scores. Hybrid fuses positive LSA and BM25 ranks with RRF (60). Both use the same normalized vocabulary.

| Ranking | Recall@1 | Recall@3 | Recall@5 | MRR | Abstention accuracy |
|---|---:|---:|---:|---:|---:|
| dense | 0.5000 | 0.8725 | 0.9216 | 0.8163 | 23/24 (95.83%) |
| hybrid | 0.5000 | 0.8333 | 0.9412 | 0.7836 | 23/24 (95.83%) |

Recall and MRR average 17 cases with gold evidence. Recall counts distinct required IDs, with full credit for either source in Q05. MRR uses the first gold hit in the full positive ranking and zero for a miss. Seven empty gold sets are excluded.

Abstention accuracy measures a retrieval decision across all 24 cases. For both rankings the gate abstains if no top-five candidate survives. For recognized historical questions, only active claims known by the cutoff qualify. This shared post-ranking test leaves both raw ranking orders intact. Recognized role questions use the attribution check. Other questions require two shared terms excluding participant names, or a shared hyphenated numeric identifier. The gate rejects selected command cues and conditional statements outside conditional queries.

A candidate can still be irrelevant or fail to support every part of a question. These measurements do not evaluate generated answers, temporal resolution or citation validity.

## Incorrect abstention decisions

| Method | Expected abstention, found candidate | Expected evidence, abstained |
|---|---|---|
| dense | None | Q24 |
| hybrid | None | Q24 |
