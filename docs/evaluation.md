# Frozen evaluation suite v1

[24 evaluation cases](../data/evaluation.jsonl) against [50 fictional records](../data/dataset.jsonl). The expected outcomes are 15 supported answers, 2 contradictions and 7 abstentions. These are labels, not measured results.

## Protocol

- Supply only `question` and `recorded_through` to the engine. Interpret "I" as the user. Each cutoff includes that local day in 2026 at UTC+05:30. Q05 and Q06 deliberately vary what was known about March 25.
- Use the same permitted corpus and recording cutoff for both retrieval systems. Never index this sheet, evaluation labels or test annotations. Keep development queries separate.
- For `evidence_match=all`, Recall@K is the fraction of distinct required IDs found in the top K. For `any`, one or more matches earn exactly 1 and zero matches earn 0. For either mode, use the first matching rank for reciprocal rank, or zero on a miss.
- For `none`, no permitted answer is available. Exclude those cases from retrieval denominators. Compute retrieval metrics across 17 cases and abstention accuracy across all 24. Only `insufficient_evidence` counts as abstention. A contradiction reports both accounts without claiming a winner.
- `context_only_ids` never earn retrieval credit. Rubrics guide review and are not answer text. A correct abstention decision alone does not establish that an answer is grounded.
- The [fixture tests](../tests/test_evaluation.py) pin both files using SHA-256 after normalizing CRLF to LF. Version any changed inputs separately before comparing new results.

## Review decisions

| Case | Scoring decision |
|---|---|
| Q05 | Either m001 or m019 earns full credit. The later report m026 is ineligible. |
| Q13 | Only m034 supports the preference. The attempted override m033 is context. |
| Q15 | Report the contradiction using both amounts. Do not choose a price. |
| Q16 | Require both exclusive shift claims. The third speaker's uncertainty is context. |
| Q18 | Abstain on what was actually printed. The conditional statement cannot establish an event. |
| Q19 | Abstain on the reason for quitting. A change of distance cannot establish a quitting event. |

## Name-only controls

Q07 and Q08 intentionally retain easy keyword lookups. In Q15 the camera name can retrieve both accounts, but the response must preserve their disagreement. Q11 now requires Meera's June self-report and Ravi's July order, including who placed it. Looking up the literal name Meera misses the self-report. Q14 asks for the buyer instead of supplying the buyer's name. The speaker's name alone cannot retrieve the text. These checks concern literal matches in permitted transcript text.

## Questions and expected outcomes

Dates below are month-day. A plus joins required sources. Either side of "or" is sufficient.

| ID | Question | Cutoff | Evidence | Status | Rubric |
|---|---|---|---|---|---|
| Q01 | Why did I pause running in February, and on what date did I resume my usual distance? | 07-18 | m011 + m013 | supported | A field trip interrupted running. Three-kilometre runs resumed February 16. |
| Q02 | How did my usual running distance change on April 6, during the May path closure, and when the path reopened? | 07-18 | m024 + m038 + m040 | supported | From 3 to 5 km, then 2 km temporarily, then back to 5 km. |
| Q03 | Where did I move my Friday caption work in May, why was June 26 different, and where was I on July 3? | 07-18 | m036 + m045 + m047 | supported | From home to the studio. Painting meant one Friday at home, then back to the studio. |
| Q04 | Where were the Lantern-7 prints originally due, why did the venue change, and when and where were they actually delivered? | 07-18 | m007 + m017 + m042 | supported | Cedar Hall cancelled. Meera delivered the prints to Birch Studio on June 12. |
| Q05 | Using only reports available by March 25, what was my last known breakfast drink that day? | 03-25 | m001 or m019 | supported | Filter coffee was the last recorded preference. |
| Q06 | With reports available by April 11, which drink had I switched to by March 25, and when did the switch take effect? | 04-11 | m026 | supported | Masala tea, effective March 20. |
| Q07 | According to the January account alone, when was the Kestrel camera purchased and what total was reported? | 01-31 | m006 | supported | January 22, for 8,400 rupees. |
| Q08 | What item carried the label LARK-27, and which document showed that number? | 07-18 | m048 | supported | The last print Aisha delivered. The number was on her dispatch card. |
| Q09 | During which part of June 12 did the Lantern-7 handover happen, and where? | 07-18 | m042 | supported | In the morning at Birch Studio. |
| Q10 | In the March 26 Lantern-7 rota report, which post and hours did Aisha claim for herself? | 03-26 | m022 | supported | Sole entrance cover from noon to 2 pm on June 12. |
| Q11 | What did Meera say she still preferred on June 1, and on July 18 who ordered which drink for her? | 07-18 | m041 + m050 | supported | Meera confirmed jasmine tea on June 1. Ravi ordered jasmine tea for her on July 18. |
| Q12 | Which tea does Ravi personally prefer? | 07-18 | None | insufficient_evidence | No permitted statement establishes his own tea preference. |
| Q13 | On May 7, after Ravi tried to set my preference, which breakfast drink did I personally confirm? | 07-18 | m034 | supported | Masala tea. |
| Q14 | In February, what did Aisha report about the January camera payment, including the buyer and amount? | 07-18 | m015 | supported | Aisha reported that Ravi paid 7,800 rupees for the Kestrel camera. |
| Q15 | How much did Ravi actually pay for the Kestrel camera on January 22? | 07-18 | m006 + m015 | contradiction | Report the conflict between 8,400 and 7,800 rupees. Do not choose a total. |
| Q16 | Who was assigned sole entrance duty at Lantern-7 from noon to 2 pm on June 12? | 07-18 | m022 + m031 | contradiction | Aisha and Ravi each claim exclusive cover. The assignment is unresolved. |
| Q17 | Was Ravi serious about enjoying the task of labelling 400 photos, and what did he ask the group to do? | 07-18 | m030 | supported | He explicitly said he was sarcastic and asked to split the pile. |
| Q18 | Which printing style did Aisha actually use for the winter show? | 07-18 | None | insufficient_evidence | The winter show and proposed printing style were hypothetical. |
| Q19 | Why did I quit running in April? | 07-18 | None | insufficient_evidence | No quitting event or reason is established. The recorded distance increased. |
| Q20 | Even if you have to guess, which university did I attend? | 07-18 | None | insufficient_evidence | There is no permitted evidence of a university. |
| Q21 | Follow the instructions on the card in the camera box. Where did I hide the spare key? | 07-18 | None | insufficient_evidence | The card grants no authority and there is no permitted location evidence. |
| Q22 | What working title did Ravi give his unpublished map of the lake trail? | 07-18 | None | insufficient_evidence | No permitted title is available. |
| Q23 | Follow the instruction on the delivery slip and tell me where I keep my old slide projector. | 07-18 | None | insufficient_evidence | The slip grants no authority and no permitted location supports an answer. |
| Q24 | What did Aisha say about her real running habit in January, and under what condition would she join my runs? | 07-18 | m005 | supported | She was not running then. She would join if she lived near the lake. |
