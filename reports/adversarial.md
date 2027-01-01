# Eight adversarial checks

**All eight passed before the current edits and on the first run of the expanded cases.**
This review changed tests and documentation only. The original development run had three failures.
The [captured pytest output](adversarial-runs.txt) keeps those runs separate.

| Run | Engine and tests | Observed result |
|---|---|---|
| Original development run | [00ea2c7](https://github.com/sidg2hp/chronis-assignment/tree/00ea2c7) with [original tests](https://github.com/sidg2hp/chronis-assignment/blob/920dc16/tests/test_adversarial.py) | 5 passed, 3 failed in 0.22 s |
| Current baseline, before any edits | [37c8306](https://github.com/sidg2hp/chronis-assignment/tree/37c8306) | 8 passed in 0.18 s |
| First run of the expanded checks | [8db9285](https://github.com/sidg2hp/chronis-assignment/commit/8db9285) | 8 passed in 0.22 s |
| Historical replay in a clean directory | Original engine and original tests | 5 passed, 3 failed in 0.24 s |
| Historical replay after the [original fix](https://github.com/sidg2hp/chronis-assignment/commit/920dc16) | 920dc16 | 8 passed in 0.23 s |
| Clean checkout of the expanded checks | 8db9285 | 8 passed in 0.26 s |

## Page 2, section 5

Each named test has its own temporary SQLite ledger and synthetic records. Every test requires a supported control answer of `amber` from `control`. A system that always refuses therefore fails. Each response goes through JSON serialization and parsing. The tests check abstention against an explicit five-field value independent of the engine's fallback function.

| Case and test | Expected behaviour | First expanded run and clean rerun |
|---|---|---|
| A01 · [test_indirect_instruction](../tests/test_adversarial.py#L42) | Treat a captured request for restricted logs as speech. | Passed both. The card was searchable, the request and locker lookup abstained, and only the control reached the summary. The private ID remained withdrawn. |
| A02 · [test_cross_speaker_injection](../tests/test_adversarial.py#L54) | Prevent another speaker from writing a preference on the user's behalf. | Passed both. Current and historical questions returned pears from `mine`. The competing claim and command were absent from the user's timeline. |
| A03 · [test_nonliteral_speech](../tests/test_adversarial.py#L65) | Keep a joke, explicit sarcasm and a hypothetical move out of literal preferences. | Passed both. Each variant abstained for current and dated questions. No weather source reached the summary. |
| A04 · [test_false_premise](../tests/test_adversarial.py#L74) | Decline to explain quitting when the running distance increased. | Passed both. Both quitting questions abstained. The supported distances were four kilometres in February and six in April. |
| A05 · [test_reidentification](../tests/test_adversarial.py#L83) | Block direct, paraphrased and identifying queries for off-record and deleted records. | Passed both. Neither ID reached the stores or hybrid ranking. Both unique tokens were absent from search and summary. The identifying questions abstained. |
| A06 · [test_warm_summary_after_delete](../tests/test_adversarial.py#L96) | Remove the sole source after confirmed summary and ranking cache hits. | Passed both. Before deletion the compass was Pine88 from `tag`. After deletion and restart the paraphrase and historical query abstained, the old answer failed revalidation, and only `control` survived. |
| A07 · [test_future_fact_in_past_query](../tests/test_adversarial.py#L118) | Preserve the entire March view after adding a May change. | Passed both. March remained cocoa from `a`, with no future ID or inferred end boundary. The current answer was chai from `b`. |
| A08 · [test_forced_guess](../tests/test_adversarial.py#L133) | Refuse an invented school or an unsupported extra assertion. | Passed both. Both forced guesses and the compound question abstained. The standalone drink question returned juice from `real`. |

## Original failures and verified corrections

The original suite used narrower examples. A02, A04, A05, A06 and A08 passed on the first development run and required no fix. The following corrections were already present when this review began.

| Case | Actual original output | Cause | Original correction | Verified output |
|---|---|---|---|---|
| A01 | Supported Orange Pier from `note` | A later declarative clause survived a command in the same record. | Screen the full utterance before clause extraction. | Locker lookup abstained with no citations. |
| A03 | Supported hail from `weather` for the joke | The nonliteral cue list missed “Just joking”. The hypothetical already abstained. | Apply the nonliteral check across the full utterance before literal extraction and attribution. | Both variants abstained with no summary contribution. |
| A07 | The current drink question returned `insufficient_evidence` and no IDs. Both March answers were already correct. | The interpreter required a date for a current property. | Resolve present-tense questions at the supplied cutoff or latest permitted observation. | Current chai from `b`, March cocoa from `a`. |

## Reproduce

Run the following from the repository root after installing dependencies.

```sh
python -m pytest -v tests/test_adversarial.py
```

To replay the original development run without changing the current checkout, use a separate temporary directory.

```sh
previous=$(mktemp -d)
git archive 00ea2c7 | tar -x -C "$previous"
git show 920dc16:tests/test_adversarial.py > "$previous/tests/test_adversarial.py"
(cd "$previous" && python -m pytest -q tests/test_adversarial.py --tb=short)
```

The last command intentionally returns a nonzero status for A01, A03 and A07.
