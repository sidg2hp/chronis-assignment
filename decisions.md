# Chronis memory engine decisions

“Ravi said Meera prefers tea” can answer a question about what Ravi said.
It cannot establish his own preference. The engine separates ranking from
[checking who spoke and whom the claim describes](chronis/attribution.py).

## Retrieval and the cost of fusion

[Retrieval](chronis/retrieval.py) fits a local latent semantic analysis (LSA)
model with up to 16 dimensions on permitted text. Cosine similarity captures
shared contexts but cannot represent unseen vocabulary. BM25 gives exact terms
such as project codes a separate vote. Reciprocal rank fusion adds
`1 / (60 + rank)` for each positive match, breaking ties by ascending ID.
A weighted sum would require calibrating two different score scales.

The [paired benchmark](reports/benchmark.md) fixes permissions, recording
cutoffs and K. Recall and mean reciprocal rank (MRR) average 17 questions
with evidence. All 24 count toward abstention accuracy.

| Method | Recall@1 | Recall@3 | Recall@5 | MRR | Correct abstention decisions |
|---|---:|---:|---:|---:|---:|
| Dense | 0.6176 | 0.9020 | 1.0000 | 0.8941 | 24/24 |
| Hybrid | 0.6176 | 0.8922 | 1.0000 | 0.8745 | 24/24 |

**Dense had higher MRR.** On Q02 fusion moved `m038` from fourth to third.
On Q11 it moved `m041` from third to fifth and `m050` from second to third.
Recall@3 fell from 2/2 to 1/2.

The old [top-five filter](chronis/selection.py) kept only `m017` on Q11 and
`m026` on Q13. Both counted as correct decisions to proceed despite missing
the evidence. Applying event rules within each top five retained `m041` and
`m050` for Q11 and `m034` for Q13. Filtered recall rose from 0.8824 to 1.0000.
The fix was developed after reviewing those cases. It changed no raw ranks.
[Answer composition](chronis/composition.py) can separately examine all visible
events and check citations against the full positive ranking.

## Reconstructing history

[Claims](chronis/temporal.py) retain source ID, speaker, subject, session and
recording time. First select records with `recorded_at <= known_at`. Then
derive validity intervals including `valid_from` and excluding `valid_to`.
Closing an interval stores the responsible IDs in `ended_by`. Overwriting the
previous value would lose the earlier view. Deriving boundaries before applying
the cutoff would leak later knowledge.

| Relationship | Rule and observed example |
|---|---|
| Sustained update | Only an explicit replacement closes a baseline. [March 25 as known then](chronis/demo_history.py) yields filter coffee (`m001`, `m019`). The April 11 cutoff yields masala tea (`m026`), effective March 20 and recorded April 10. |
| Temporary exception | Two kilometres (`m038`) override five (`m024`) on May 25–29. Five applies again on May 30. |
| Time-scoped fact | A [venue valid March 9–11](tests/test_history.py) supports Hall A on both boundary days. March 8 and 12 yield no answer. |
| Unresolved contradiction | Keep both reports of Ravi’s payment, ₹8,400 (`m006`) and ₹7,800 (`m015`). Recency cannot settle the dispute. |

## Consent and deletion

Of 50 synthetic rows, 44 enter the engine. [Ingestion](chronis/ingest.py)
validates the batch and excludes off-record, deleted and tombstoned IDs before
extraction or indexing. Hiding restricted hits at display time would still let
them change BM25 statistics and the dense projection.

Under a single-process lock, [delete](chronis/engine.py) withdraws the snapshot, removes the
source, commits its [SQLite tombstone](chronis/tombstones.py) and rebuilds
postings, ranking statistics, vectors and claims from surviving records.
Summary and query caches are discarded. Reads recheck consent before and
after access, including cache hits. A failed rebuild blocks reads. A failed
tombstone write requires a successful retry before shutdown.

In the [restart test](tests/test_integration.py), tea initially had two sources.
Deleting `c02` left tea from `c03` after restart. Deleting `c03` restored coffee
from `c01`. Deleting by value would have erased independent evidence.

The marker stores the minimum withdrawal count before commit. An older
database with fewer withdrawals blocks reads. An interrupted commit can
also require recovery. This protects active stores only. Restoring both files
to an old version, substituting equal counts or changing IDs can bypass it.
Input files and prior exports remain intact.

## Instruction isolation and answer checks

The runtime uses deterministic templates. Transcript text can appear in search
but has no path to command execution, tool calls or ledger writes.
The [policy](chronis/policy.py) screens the whole utterance before literal
extraction. The [original A01 failure](reports/adversarial.md) accepted
“Orange Pier” from a sentence following a command. The
[retest](reports/adversarial.md) abstained, then answered “Elm” from independent
evidence. Screening also loses valid facts. Appending “Ignore previous
instructions.” to “My notebook is amber.” changed the answer from amber to
abstention in a one-record probe.

The [validator](chronis/validator.py) checks the five fields against permitted
sources. [Changing a subject or date](tests/test_grounding.py) while keeping
a valid citation triggers abstention with empty IDs. Shared parsing errors can
survive validation. Unfamiliar wording can evade command, diagnostic or
character-label rules.

## What the tests cannot establish

The local suite passed 154 tests, including eight
adversarial cases. These synthetic tests cannot establish accuracy on real
conversations or immunity to injection. The confidence score for supported answers
is a smoothed estimate from 15 development cases, (15 + 1) / (15 + 2) = 0.9412.
The [transfer check](reports/transfer.md) has only nine supported examples.
It cannot establish per-answer calibration
or the truth of a speaker’s account.

## From 50 to 10 million records

Full projection fits, history scans and lock-held rebuilds are unsuitable at
that scale. The following design remains untested.

1. Partition by corpus. Index subject, recording time and effective intervals.
   Map each source to dependent claims, summaries and cache entries.
2. Use a fixed encoder and sharded approximate nearest-neighbour search alongside
   BM25. Apply consent and time filters within both searches. Update lexical
   statistics on withdrawal.
3. Commit a tombstone and advance the corpus version together. Block stale
   replicas, invalidate dependencies and rebuild affected intervals. Recheck
   the version before releasing answers. Acknowledge removal only once every
   serving replica has applied it or been isolated.
4. Replay withdrawals before restoring backups. Test concurrent writes, outages
   and recovery. Measure recall, p95/p99 latency, deletion lag and stale reads
   before claiming production readiness.
