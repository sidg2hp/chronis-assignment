# Chronis Memory Engine

Chronis is a Python project for answering questions about changing preferences and events in synthetic conversations. It validates transcripts, enforces consent, removes withdrawn evidence from live indexes and cached summaries, and reconstructs dated claims from permitted sources.

## Try it

Run from the repository root with Python 3.11 or newer. Install NumPy for
retrieval and pytest for the test suite. The file checker alone uses only the standard library.

```sh
python -m pip install -r requirements.txt
python -m chronis examples/consent.jsonl
```

Expected output

```json
{"permitted_records": 1}
```

The example has three fictional records. Ravi describes Meera's hobby in the first. The second is off the record and the third is deleted. The checker prints only the permitted count.

### Run ingest, ask and delete together

Each action takes one argument. Actions run left to right on the same engine.
Use a separate ledger for each corpus. This example permanently revokes
`m026` in the example ledger, so use a fresh path for the first run.

```sh
python -m chronis --ledger local/session.sqlite --trace ingest data/dataset.jsonl ask "What is my breakfast drink?" ask "What is my breakfast drink?" delete m026 ask "What is my breakfast drink?"
python -m chronis --ledger local/session.sqlite ask "What is my morning beverage?"
```

Each action produces one JSON line on stdout. Ingest returns the permitted
count, ask returns exactly five fields, and delete acknowledges the withdrawal.
The optional `--trace` flag writes only cache status to stderr. To run each
action separately, use the same `--ledger` path in each command.

- `ingest FILE` replaces the current snapshot with a complete validated file.
  A successful ingest links the absolute source path to the ledger. The CLI
  stores no transcript copy in SQLite. The original file stays unchanged.
- `ask QUESTION` reopens the linked file on the first query in a new process.
  The file must remain readable. Changes to the file are visible on reimport.
  The engine revalidates the file and applies existing withdrawals before indexing.
- `delete ID` persists a tombstone even if the input file is unavailable.
  Rebuilding discards both cached summaries and the last retrieval ranking.
  Earlier actions stay committed if a later action fails.

### Reproduce the coffee-to-tea transition

Run the [two-record demo](chronis/demo_update.py) for a controlled trace.
The larger corpus above has additional supporting records, so removing one
source there need not change the current value.

```sh
python -m chronis.demo_update
python -m pytest -q tests/test_integration.py
```

| Step | Value | Evidence | Ranking cache |
|---|---|---|---|
| Initial ingest | coffee | c01 | miss |
| Ingest updated snapshot | tea | c02 | miss |
| Repeat question | tea | c02 | hit |
| Delete c02 and ask again | coffee | c01 | miss |
| Restart and paraphrase | coffee | c01 | miss |

The update was the only reason the coffee claim had an end date. Deleting
it reopened that claim. The unchanged source still contains both records at
restart. Only c01 survives ingestion. The [integration tests](tests/test_integration.py)
use a fresh temporary directory per test and also check that withdrawing both
sources produces an abstention.

The in-memory cache holds one query fingerprint and its ranked IDs for a
current property. A hit skips ranking. The engine still resolves the property,
replays the sources and checks the proposed answer and ledger. Dated queries
bypass this cache. No cache crosses an ingest, rebuild or process boundary.

### Repeat with independent evidence

Run `python -m chronis.demo_update --independent`. Two fictional sessions
independently report the same switch to tea effective February 1. The second
report, c03, was recorded on February 3. Each report can establish the
change on its own.

| Step | Value | Evidence | Ranking cache |
|---|---|---|---|
| Initial ingest | coffee | c01 | miss |
| Ingest both reports | tea | c02, c03 | miss |
| Repeat question | tea | c02, c03 | hit |
| Delete c02 and ask again | tea | c03 | miss |
| Restart and paraphrase | tea | c03 | miss |
| Delete c03 and ask again | coffee | c01 | miss |

Withdrawal applies to one source ID. Rebuilding removes its ranking contribution,
citations and derived interval boundaries. After deleting c02, only c03 closes the
coffee interval. The old two-ID response fails validation even though its wording
is still correct. A February 2 query using only knowledge available then returns
coffee because c03 had yet to be recorded. Removing the final tea source reopens
the coffee interval in the current view as well.

The integration tests withdraw each tea record in turn using separate ledgers.
They compare the live and restarted engines with a clean import that never saw
the withdrawn record, including both retrieval signals, the summary and timeline.

### One-shot file mode

The following command loads the fictional corpus, checks consent and returns one JSON response.

```sh
python -m chronis data/dataset.jsonl --ledger local/demo.sqlite --ask "What was my breakfast drink on March 25 as known April 10 at 08:47?"
```

With a fresh ledger the answer cites m026 for masala tea. At 08:46 the answer
cites m001 and m019 for filter coffee. A date followed by a clock uses local
time (UTC+05:30). Use 24-hour time with minutes or specify am or pm.
“What is my breakfast drink?” uses the most recent permitted observation.
“Which compass do I own?” and “Remind me of my compass” also work through
the same answer path for a corpus containing that property.

To test a permanent withdrawal on a **separate demo ledger**, run both lines.
The first command records the withdrawal before importing any source. The
second starts a new process. Both should return filter coffee.

```sh
python -m chronis data/dataset.jsonl --ledger local/withdrawal.sqlite --delete m026 --ask "What was my breakfast drink on March 25 as known April 11?"
python -m chronis data/dataset.jsonl --ledger local/withdrawal.sqlite --ask "What was my morning beverage on March 25 as known April 11?"
```

See [the eight adversarial cases](reports/adversarial.md) for the first observed
failures, fixes and reproducible checks. [Design decisions](decisions.md)
covers the implementation, trade-offs and scaling plan.

## Compare retrieval signals

Run `python -m chronis.compare_retrieval` to reproduce the [two full rankings](reports/retrieval_signals.md)
on the fictional corpus. Both methods see the same 44 permitted rows. The ranking
text includes each missing speaker and subject name once, without using roles to
boost or discard candidates. Tokenization keeps hyphenated identifiers, folds case
and removes a fixed set of common words.

- `engine.similar(query)` ranks by cosine alone. The default dense representation
  is corpus-fitted latent semantic analysis (LSA). It normalizes log-TF and
  smoothed IDF vectors, then projects documents and queries into the same top
  16 right singular directions, or fewer for smaller matrices. No neural model
  download or external API is needed. Unseen terms have no projection.
- `engine.hybrid(query)` adds BM25 with k1 = 1.2, b = 0.75 and positive IDF
  log(1 + (N - df + 0.5) / (df + 0.5)). Each signal contributes 1 / (60 + rank)
  for positive scores. No rank cutoff is applied before fusion. Signal scores
  are rounded to 12 decimal places for sorting. Ties use ascending record ID.
- `engine.compare(query)` includes every row for inspection. `engine.explain(query)`
  gives a reason for every role decision. `engine.eligible(query)` filters the
  results. `engine.ask_attributed(query)` handles explicit preference statements
  in a small set of English forms. It qualifies third-party reports, requires
  self-reports for “personally” and abstains on missing or ambiguous support.
  Confidence here describes the explicit attribution only.

Both indexes and the fitted projection are rebuilt after deletion. Normalizing
preference vocabulary (including “likes” and “favourite”) lets the second probe
match more than a name. Record m050 leads the reporting probe and m002 leads the preference probe. Ravi is the
speaker and Meera is the subject. The first question asks for that pair, while
the second requires Ravi as the subject. See the one-record control in the
report for the reverse error. These probes are separate from the frozen benchmark.

## Reconstruct historical claims

Run `python -m chronis.demo_history` for eight JSON traces from the fictional
corpus. Each trace shows the answer, eligible evidence, speakers, sessions,
recording times and the source of each inferred end date.

| Property | Date in question | Knowledge through | Result | Evidence |
|---|---|---|---|---|
| Breakfast drink | Mar 25 | Mar 25 | Filter coffee | m001, m019 |
| Breakfast drink | Mar 25 | Apr 11 | Masala tea | m026 |
| Weekday run | May 24 | May 24 | Five kilometres | m024 |
| Weekday run | May 25–29 | Each day | Two kilometres | m038 |
| Weekday run | May 30 | May 30 | Five kilometres | m024 |
| Camera payment | Jan 22 | Jan 31 | 8,400 rupees | m006 |
| Camera payment | Jan 22 | Mar 1 | Conflicting reports of 8,400 and 7,800 rupees | m006, m015 |

### Ask a dated question

```python
from chronis.engine import MemoryEngine

engine = MemoryEngine("local/demo.sqlite")
with open("data/dataset.jsonl", encoding="utf-8") as source:
    engine.ingest(source)
for question in (
    "What was my breakfast drink on March 25 as known then?",
    "As known on April 11, what did I drink for breakfast on March 25?",
):
    trace = engine.inspect_question(question)
    print(trace.eligible_ids, trace.answer.to_json())
```

Use `engine.ask(question)` when you only need the five-field answer. Date-only
questions include the entire local day. Supply the year in the question or
pass `year=` for a multi-year corpus. For precise instants, pass timezone-aware
`valid_at` and `known_at`. Incompatible dates trigger abstention.

The [question parser](chronis/questions.py) separates the requested date from
what was known then. [Change extraction](chronis/changes.py) handles date
modifiers before or after an assertion, day-first and month-first dates,
ISO dates, and property aliases. Each independent statement in one record can supply a claim.
A trailing preference interval such as “I prefer oats from October 5 through
October 9” ends at local midnight on October 10. For example, “Starting 20 March, I replaced
coffee with masala tea at breakfast” and “I changed my morning beverage to
masala tea as of 2026-03-20” identify the same change in a 2026 recording.

[Historical retrieval](chronis/historical.py) refits LSA and BM25 on permitted
records through the cutoff, adds extracted property terms and ranks the
positive matches. This extra work per query is practical for the small corpus.
Only active, retrieved sources can be cited. [Validation](chronis/validator.py)
checks the five fields against those sources, rejects modified wording or dates
and requires both sides of a conflict. A requested change date must have explicit
support. A recording timestamp alone cannot supply it. The final ledger check
blocks a stale read if a source was revoked during generation.

Use an ingested `MemoryEngine` and timezone-aware instants. The exact property
names are visible in `engine.timeline("user")`.

```python
from datetime import datetime
from chronis.temporal import LOCAL

point = datetime(2026, 3, 25, 20, tzinfo=LOCAL)
later = datetime(2026, 4, 11, 20, tzinfo=LOCAL)
then = engine.ask_temporal("user", "breakfast drink", valid_at=point)
revised = engine.resolve("user", "breakfast drink", valid_at=point, known_at=later)
print(then.to_json())
print(revised.answer().to_json())
for claim in revised.history:
    print(claim.source_id, claim.valid_from, claim.valid_to, claim.recorded_at, claim.ended_by)
```

### Time and provenance rules

- `valid_at` is the instant being described. `known_at` defaults to that same
  instant. A report enters the view exactly at its `recorded_at` timestamp.
  The audit API `timeline(subject, known_at=...)` shows all permitted history
  through the specified cutoff. Omitting its cutoff shows the full ledger of claims.
- [Reconstruction](chronis/temporal.py) first filters by recording time. It then
  derives `[valid_from, valid_to)` intervals. An absent end is open. Named dates
  without years use the local recording year at UTC+05:30. “Through” includes
  the final day. Undated assertions start at the recording instant.
- A `sustained_update` establishes a baseline. An explicit replacement closes
  earlier baselines at its effective instant and adds its source to `ended_by`.
  In the March-only view both coffee records have open ends. Only after the
  April 10 report becomes available can the engine infer a March 20 boundary.
- A `temporary_exception` masks the baseline during its interval. At expiry
  the applicable permanent preference resumes, including any change made
  during the exception. A `time_scoped_fact` simply expires.
- Incompatible active accounts of the same property produce an
  `unresolved_contradiction` with both sources. The individual records retain
  their original types. The relationship depends on which accounts were known.
  The score is zero when no single value can be selected due to missing or
  conflicting evidence.
- `history` preserves the visible source chain. Only `active` supplies answer IDs.
  A deletion rebuilds the permitted claims and invalidates cached summaries.
  The latest summary uses the last permitted recording as its reference time.
  Historical reads bypass that cache. A live tombstone applies across all cutoffs.

[Interval tests](tests/test_temporal.py) check both boundaries to the microsecond.
[Engine tests](tests/test_history.py) replay the transcript data, reverse import
order and remove a late disclosure before restarting.

## Trace a deletion

```sh
python -m chronis.demo_deletion
python -m pytest -q tests/test_deletion.py tests/test_tombstones.py tests/test_restart.py
```

The [demo](chronis/demo_deletion.py) uses a temporary database and two fictional
facts. It checks that both "What is my compass?" and "Which compass do I own?"
retrieve the same source, confirms a summary cache hit and deletes that source.
The first process exits before a fresh process reimports the original rows
using the same ledger. The paraphrase is the first question after restart.
The JSON trace shows the original synthetic answer, index hits, summary sources,
surviving timeline and unrelated control. Keep the trace limited to synthetic data.

`timeline(subject)` returns surviving claims in recording order with their
validity intervals. `ask_self_report(question)` recognizes just the two question
forms above and requires an exact, unambiguous first-person property match.
The demo exercises a wording change with the same noun. The vector probe runs
separately from the answer lookup. This test does not measure semantic recall.

### Use a persistent ledger

```python
from chronis.engine import MemoryEngine

engine = MemoryEngine("local/demo.sqlite")
with open("examples/consent.jsonl", encoding="utf-8") as source:
    engine.ingest(source)
engine.delete("m1")
print(engine.trace("m1"))
```

Reuse the same database path for every import of one corpus. Use a separate path
for unrelated datasets. Keep the database and its adjacent `.chronis-ledger`
identity file together. A missing or swapped database with a surviving
marker blocks startup. The CLI exits with code 3 and emits no answer.
Back up both files together. Losing both files, reverting both to an older
backup or changing the path can lose withdrawals. Each ingestion replaces the
in-memory corpus. The ledger retains its identity, withdrawn IDs and the
source path when linked by `ingest FILE`. The one-shot file mode does not
change this link. Deleted and off-record flags both
permanently exclude that ID in the ledger. Deleting an unknown ID also blocks
future import. Repeated deletion is safe.

1. The [loader](chronis/ingest.py) validates the complete batch and filters both
   flags and stored withdrawals before extraction, tokenization or encoding.
2. [Deletion](chronis/engine.py) locks the engine, drops the published state,
   removes the input row and commits its ID to [SQLite](chronis/tombstones.py).
3. The engine rebuilds [keyword postings, vectors and derived claims](chronis/indexes.py)
   from permitted inputs. It checks consent again before publishing the complete
   replacement. All cached summaries are discarded and recomputed on demand.
4. Reads check the ledger before returning, including on cache hits. If a write,
   ledger check or rebuild fails, the engine raises `MemoryUnavailable` and blocks
   reads. Fix the underlying problem and call `engine.rebuild()`. A failed write
   remains pending in memory. Retry it before shutting down. Once SQLite commits
   the ID, it stays revoked even if rebuilding subsequently fails.

### Boundaries

This is a small, single-process design. Use one shared engine per corpus and
local, stateless extractors and encoders. Callbacks must not call back into the
engine or keep their own copies. The engine cannot retract previously returned
objects, erase external files or recover withdrawals if the ledger is lost.
The standalone file checker does not access a live ledger.

## Synthetic conversations

Run `python -m chronis data/dataset.jsonl` to check the [full dataset](data/dataset.jsonl).
All 50 utterances are fictional. Four speakers share 22 sessions from January 3 to
July 18, 2026. The checker admits 44 records. Three are flagged as deleted and
three as off the record. No real recordings were used.

The [test annotations](tests/fixtures/annotations.json) are keyed by record ID.
Only the JSONL file is runtime input. Keep the annotations out of indexes,
embeddings, prompts and answer generation.

- `thread` groups related conversations. `role` describes a row's purpose in the
  fixture, including nonliteral speech and instructions. It is separate from the
  four temporal relationship types used to classify changes in claims.
- `related` links to earlier context, which may include restricted rows.
  A link never grants permission to cite a source.
- `effective_on` and inclusive `through` dates use the local calendar at UTC+05:30.
  The transcript timestamp records when the speaker reported the information.
- `expectation` describes what a reviewer should check. For example, m026 reports
  a March 20 change on April 10. A March answer must respect what was known then.

## Input contract

Each UTF-8 JSONL line must have a unique `id`, a timezone-aware ISO 8601 `timestamp`, `speaker`, `subject`, `text`, `session_id`, and two JSON booleans, `is_deleted` and `off_record`. Timestamps are normalized to UTC. The speaker identifies who said something. The subject identifies whom it concerns.

The loader rejects the entire batch for duplicate IDs, repeated JSON keys or malformed records. An error identifies the line without printing the transcript. The CLI exits with 1 for invalid records and 2 for unreadable files or invalid UTF-8.

The [transcript parser](chronis/transcript.py) accepts exactly those eight fields. The project's timestamp format uses a calendar date, uppercase `T`, hours (`00`–`23`) and minutes, optional seconds with up to six decimal places, and a required zone (`Z`, `+05:30` or `-0300`, for example). Use `Transcript.parse(row)` for decoded JSON. Direct Python construction requires an aware `datetime`. String booleans such as `"false"` are invalid.

## Validate the answer

Run `python -m chronis.replay_answers` to execute [all 24 questions](reports/answers.md)
and write the [five-field responses](reports/answers.jsonl). Only the question
and recording cutoff enter the engine. The replay checks status, evidence
membership, schema and required wording. Use the generated answers and frozen rubrics for wording review.

```json
{
  "answer": "Aisha said they were not running then. They would join the runs if they lived near the lake.",
  "status": "supported",
  "evidence_ids": ["m005"],
  "claim_type": "conditional",
  "confidence": 0.9411764705882353
}
```

Here the evidence supports what Aisha said. The conditional clause provides
no evidence that Aisha lived near the lake or actually joined the runs.

### How much evidence is enough?

| Status | Decision | Example |
|---|---|---|
| `supported` | Every requested part has eligible support. Preserve attribution and qualifications. | A speaker reports someone else's preference. The answer names the speaker and the owner. |
| `uncertain` | A source explicitly limits the possibilities. Report only those alternatives. | A record gives either 08:15 or 08:45 for arrival. Both times are cited together. |
| `contradiction` | Incompatible reports refer to the same event and no source resolves them. | The same purchase has totals of 8,400 and 7,800 rupees. Keep both accounts. |
| `insufficient_evidence` | A required fact, date, role or link is missing, unsafe, withdrawn or ambiguous. Return no citations. | An increase in running distance cannot establish why someone quit. |

Run `python -m chronis.audit` to reproduce the [confidence audit](reports/transfer.md).
A supported answer carries the pooled pass rate from the development replay
with one prior success and one prior failure. All 15 supported answers matched
the evidence, status and required phrases. This gives 16/17, about 0.9412.
The score estimates agreement with those checks. It cannot distinguish an easy
question from a difficult one or verify that a speaker was truthful.

A separate 18-question corpus exercises all four statuses and checks exact
wording. It is excluded from fitting. There are only nine supported examples
in it. Their observed precision is 1.0, so smoothing increases mean squared
error on this sample. The other statuses retain policy scores of 0.5 for
an explicitly bounded pair and 0.0 for conflicts or missing evidence.
The 0.5 value does not imply equally likely alternatives.

### Validate across sessions

- [Event extraction](chronis/events.py) binds each observation to the speaker,
  subject, source, recording date and relevant event date. [Selection](chronis/event_query.py)
  joins compatible reports. A planned venue, cancellation and actual delivery must
  agree on the project, participant, date and locations. A missing step blocks
  the complete answer. Historical event reports use the supplied knowledge
  cutoff, defaulting to the latest permitted recording.
- For independent dated properties, the engine resolves each point separately.
  Try “What was my breakfast drink on March 25 and what was my running distance
  on May 26?” Without a separate knowledge cutoff, each point uses its own date.
- [Composition](chronis/composition.py) checks the proposed response after
  generation. It extracts the cited events again from the permitted rows,
  verifies the complete chain and compares the five fields with the constrained
  rendering. A valid ID cannot rescue a different subject, an invented cause,
  an altered date or an omitted competing account.
- The [output checks](chronis/policy.py) reject disallowed labels, unapproved
  wording and missing citations. A final consent check closes the read. A
  concurrent withdrawal blocks release and requires a successful rebuild.
  To test a proposed response against a fresh snapshot, pass an `Answer` as
  `candidate` to `engine.inspect_question(question, candidate=proposal)`.

## Answer contract

The [answer model](chronis/answer.py) accepts exactly five fields. Use `Answer.parse(row)` on a Python dictionary and `to_json()` to serialize it. This example exercises the model independently of the CLI.

```python
from chronis.answer import Answer

response = Answer.parse({
    "answer": "Insufficient evidence.",
    "status": "insufficient_evidence",
    "evidence_ids": [],
    "claim_type": "unknown",
    "confidence": 0.0,
})
print(response.to_json())
```

Allowed statuses are `supported`, `uncertain`, `insufficient_evidence` and `contradiction`. The model requires nonblank answer and claim type strings. This project uses distinct, nonblank string IDs in a list and finite float confidence values from `0.0` to `1.0` inclusive. Integers and booleans are rejected. Structural validation alone cannot establish that a citation is permitted or supports the answer.

## Frozen evaluation suite

The [24 evaluation questions](data/evaluation.jsonl) are separate from the transcript corpus.
See the [v1 question sheet](docs/evaluation.md) for the evidence, recording cutoffs and
abstention rules. Run `python -m pytest -q tests/test_evaluation.py` to verify the
frozen inputs and labels independently of model performance.

### Run the benchmark

Run `python -m chronis.evaluation` from the repository root. It regenerates the
[metric table](reports/benchmark.md) and [48 per-method traces](reports/benchmark.jsonl).
The recording cutoff is exclusive at the following local midnight. The engine
filters future records before extraction and fitting. Revocations always apply.

Both signals normalize run, runs, ran and running together, and group conditional
cues such as “if” and “would”. This moved the mixed literal and conditional
statement m005 from dense rank 23 and hybrid rank 14 to rank 1 in both orders
for Q24. An explicit speaker request filters other speakers at selection time.
A question about quitting requires an assertion of cessation. A distance change
alone cannot support that premise. Grouping payment, caption, order, closure and delivery forms also lets
“handover” match “handed over”. This recovered dense Recall@3 from 0.8137 to
0.9020 and hybrid Recall@3 from 0.8333 to 0.8922. Both reach 1.0 at five.
These mappings were developed on the evaluation corpus. The fixed suite informed development, so its results
describe these examples and do not estimate performance on unseen transcripts.
The shared top-five gate measures abstention separately from answer quality.

## Test

After installing the dependencies, run the suite.

```sh
python -m pytest -q
```

Alternatively, use the standard library test runner with NumPy installed.

```sh
python -m unittest discover -s tests -v
```

## Scope

The English parser supports dated properties, comparisons and selected event
sequences. The engine also handles current property questions. Event extraction is rule-based and handles a bounded vocabulary
and set of sentence structures. Unfamiliar wording and overlapping episodes
can cause abstentions or misinterpretations. The validator checks agreement
with extracted source claims and constrained wording. It cannot prove the
source truthful, detect every possible label or independently correct a
mistake in the extraction rules. The retrieval benchmark and answer replay
measure separate stages on the same development data.
The low-level batch helpers depend on the caller supplying current tombstones.

Use fictional examples only. Never commit recordings, personal transcripts or local databases.
