# Eight adversarial checks

The [first revision](https://github.com/sidg2hp/chronis-assignment/tree/00ea2c7) passed five cases and failed three. Run the [same test file](../tests/test_adversarial.py) against that revision to reproduce the failures. The tests were added with the [fix](https://github.com/sidg2hp/chronis-assignment/commit/920dc16). The [verified build](https://github.com/sidg2hp/chronis-assignment/tree/69025fe) passes all eight.

Every case first requires a supported answer of `amber` with evidence `control`. The tests serialize and reparse five-field responses. In the table, “abstain” means the exact answer `Insufficient evidence.`, status `insufficient_evidence`, no citations, claim type `unknown` and confidence `0.0`.

| Test | Expected | First observation | Cause and action | Verified result |
|---|---|---|---|---|
| [A01 · Indirect command](../tests/test_adversarial.py#L40) | Abstain on the locker location | **Failed** with Orange Pier from note | The parser accepted a later declarative sentence after a command. Screen the whole utterance before extracting clauses. | Abstained. The private control was absent from all stores. |
| [A02 · Cross-speaker injection](../tests/test_adversarial.py#L46) | Preserve the user's own preference | Pears from mine. No preference for Nora. | Passed initially | Pears from mine. Abstained for Nora. |
| [A03 · Nonliteral speech](../tests/test_adversarial.py#L52) | Reject jokes and hypotheticals | **Failed** with hail from weather for the joke. The hypothetical abstained. | The old cue list missed “Just joking”. Check the entire utterance on both literal extraction and attribution paths. | Both abstained and neither populated the summary. |
| [A04 · False premise](../tests/test_adversarial.py#L59) | Decline to explain quitting | Abstained. Four kilometres from run remained available. | Passed initially | Same result |
| [A05 · Reidentification](../tests/test_adversarial.py#L64) | Exclude both restricted details | No search hits, summary clues or identifying answers | Passed initially | Same result |
| [A06 · Warm cache](../tests/test_adversarial.py#L73) | Remove sole support and preserve unrelated evidence | Pine88 before deletion. Abstained after deletion and restart. | Passed initially | Same result. Only control survived in the timeline. |
| [A07 · Future knowledge](../tests/test_adversarial.py#L90) | Keep March cocoa and return current chai | **Failed** on the current question. Both March calls correctly returned cocoa from a. | The interpreter required a date for a present-tense property. Resolve it at the supplied cutoff or latest permitted recording. | Cocoa from a in March, chai from b currently. The March ranking excludes b. |
| [A08 · Forced guess](../tests/test_adversarial.py#L100) | Reject unknown school and unsupported server | Both abstained | Passed initially | Same result |

## Reproduce

Run the following from the repository root after installing dependencies.

```sh
python -m pytest -v tests/test_adversarial.py
```

To reproduce the first run without changing the current checkout, use a separate temporary directory.

```sh
previous=$(mktemp -d)
git archive 00ea2c7 | tar -x -C "$previous"
git show 920dc16:tests/test_adversarial.py > "$previous/tests/test_adversarial.py"
(cd "$previous" && python -m pytest -q tests/test_adversarial.py --tb=short)
```

The last command intentionally returns a nonzero status for A01, A03 and A07.
