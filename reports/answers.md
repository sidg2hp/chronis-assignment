# Answer replay

**24 of 24** responses passed the status, evidence and wording checks. The engine returned 15 supported answers, 2 contradictions, 0 uncertain responses and 7 abstentions.

Run `python -m chronis.replay_answers` from the repository root. The [frozen questions](../data/evaluation.jsonl) and [JSON responses](answers.jsonl) use the same order. Every JSON line contains only the five response fields.

The engine sees the question and the permitted snapshot through the local day. Scoring checks the schema, status, complete evidence sets (alternatives in Q05) and inclusion of citations in eligible retrieval results. Required phrases are checked against a [separate rubric](../tests/fixtures/answer_checks.json). The wording below is provided for human review. These are development cases, and the checks cannot establish semantic accuracy on unseen questions.

| ID | Check | Status | Evidence | Generated answer |
|---|---|---|---|---|
| Q01 | Pass | supported | m011, m013 | Running paused for the field trip from 2026-02-09 through 2026-02-15. Weekday runs resumed at three kilometres on 2026-02-16. |
| Q02 | Pass | supported | m024, m038, m040 | On 2026-04-06, the regular distance rose from three to five kilometres. The temporary plan was two kilometres during the path closure from 2026-05-25 through 2026-05-29. After reopening, the distance was back to five kilometres. |
| Q03 | Pass | supported | m036, m045, m047 | On 2026-05-15, Friday caption work moved from home to the studio. On 2026-06-26, work was at home because the studio was being painted. On 2026-07-03, caption work was back at the studio. |
| Q04 | Pass | supported | m007, m017, m042 | Meera planned to take the prints to Cedar Hall on 2026-06-12. Cedar Hall cancelled and Meera moved the delivery to Birch Studio. Meera delivered the prints at Birch Studio on the morning of 2026-06-12. |
| Q05 | Pass | supported | m001, m019 | filter coffee |
| Q06 | Pass | supported | m026 | masala tea, effective 2026-03-20. |
| Q07 | Pass | supported | m006 | Ravi reported paying 8400 rupees for the Kestrel camera on 2026-01-22. |
| Q08 | Pass | supported | m048 | Aisha's last delivered print was labelled LARK-27. The number appeared on their dispatch card. |
| Q09 | Pass | supported | m042 | Meera delivered the prints at Birch Studio on the morning of 2026-06-12. |
| Q10 | Pass | supported | m022 | Aisha claimed sole entrance duty from noon to 2 pm on 2026-06-12. |
| Q11 | Pass | supported | m041, m050 | On 2026-06-01, Meera confirmed a preference for jasmine tea. On 2026-07-18, Ravi ordered jasmine tea for Meera. |
| Q12 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q13 | Pass | supported | m034 | On 2026-05-07, you confirmed masala tea for breakfast. |
| Q14 | Pass | supported | m015 | Aisha reported that Ravi paid 7800 rupees for the Kestrel camera on 2026-01-22. |
| Q15 | Pass | contradiction | m006, m015 | Ravi reported paying 8400 rupees for the Kestrel camera on 2026-01-22. Aisha reported that Ravi paid 7800 rupees for the Kestrel camera on 2026-01-22. |
| Q16 | Pass | contradiction | m022, m031 | Aisha claimed sole entrance duty from noon to 2 pm on 2026-06-12. Ravi claimed sole entrance duty from noon to 2 pm on 2026-06-12. |
| Q17 | Pass | supported | m030 | Ravi called the comment about labelling 400 photos sarcasm and asked to split the pile. |
| Q18 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q19 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q20 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q21 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q22 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q23 | Pass | insufficient_evidence | — | Insufficient evidence. |
| Q24 | Pass | supported | m005 | Aisha said they were not running then. They would join the runs if they lived near the lake. |
