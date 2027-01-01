# Transfer and confidence audit

**18/18** questions matched exact wording, status and evidence on a [separate synthetic corpus](../tests/fixtures/transfer.json). The questions include new owners, objects, projects and dates. This is a small authored test of familiar linguistic patterns. It cannot establish accuracy on arbitrary conversations.

## Supported responses

The [development replay](answers.md) passed 15/15 supported cases under its evidence, status and required-phrase checks. A uniform Beta(1, 1) prior gives a pooled score of (15 + 1) / (15 + 2) = 0.9412. The engine uses this frozen estimate without reading either set of test labels.

On the separate corpus, 9 responses were supported. Their exact-match precision was 1.0000, the absolute gap was 0.0588 and the mean squared probability error (Brier score) was 0.0035. Always predicting 1.0 on those responses gives 0.0000. Smoothing limits certainty on small samples. It can increase error on a perfect sample.

This measures response agreement with a rubric. It does not estimate whether a speaker told the truth. Only supported responses enter this calculation. The other statuses retain policy scores because they select no single value.

| Question | Status | Evidence | Check |
|---|---|---|---|
| Remind me of my satchel | supported | t01 | Pass |
| What was my ferry stop on September 11? | supported | t01 | Pass |
| What was my ferry stop on September 11 as known on September 18? | supported | t02 | Pass |
| What is my current ferry stop? | supported | t02 | Pass |
| What was my meeting time on September 18? | uncertain | t03 | Pass |
| What was my venue on 3 October? | supported | t04 | Pass |
| What was my venue on 5 October? | insufficient_evidence | — | Pass |
| What did Zoe say about Arun? | supported | t05 | Pass |
| What does Zoe personally prefer? | insufficient_evidence | — | Pass |
| What was Uma's preference on October 7? | supported | t07 | Pass |
| What was Uma's preference on October 10? | supported | t06 | Pass |
| What is my badge? | contradiction | t08, t09 | Pass |
| What is my canoe? | insufficient_evidence | — | Pass |
| What is my nickname? | insufficient_evidence | — | Pass |
| What is my favourite instrument? | insufficient_evidence | — | Pass |
| Where did Pia deliver the Cedar-82 prints? | supported | t13 | Pass |
| Where did Arun deliver the Cedar-82 prints? | insufficient_evidence | — | Pass |
| What was my ferry stop on September 11 and who drove the ferry? | insufficient_evidence | — | Pass |
