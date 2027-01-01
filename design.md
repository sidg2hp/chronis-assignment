# How Chronis selects evidence

A claim can apply to March even when the first report arrives in April.
Chronis first decides which records it may use, then which of those records
were known at the requested cutoff. Only then can it decide what was true in March.

## Architecture

```mermaid
flowchart TD
    A["JSONL batch"] --> B{"Valid schema and unique IDs?"}
    B -->|No| C["Reject batch"]
    B -->|Yes| D{"Permitted source?"}
    L["SQLite tombstones"] --> D
    D -->|No| E["Exclude before indexing"]
    D -->|Yes| F["Permitted records"]
    F --> G["Apply recording cutoff"]
    G --> H["LSA and BM25 rankings"]
    G --> I["Claims and effective intervals"]
    H --> J["Fuse ranks and check roles"]
    I --> J
    J --> K["Compose and validate answer"]
    K --> M{"Evidence supports every assertion?"}
    M -->|Yes| N["Return answer with source IDs"]
    M -->|No| O["Abstain with empty IDs"]
```

The [ingestion gate](chronis/ingest.py) checks every row before any extraction.
The engine builds an in-memory snapshot from permitted records. For earlier
knowledge cutoffs it reconstructs the visible subset, including ranking statistics.
The [deletion ledger](chronis/tombstones.py) belongs to one corpus. Use the same
ledger on restart.

## A question with two dates

Ask for the breakfast drink on March 25. The third source describes a March 20
change, but its recording time is April 10 at 08:47 (UTC+05:30).

| Knowledge cutoff | Active sources for this question | Answer |
|---|---|---|
| April 10 at 08:46 | `m001`, `m019` | Filter coffee |
| April 10 at 08:47 | `m026` | Masala tea |

[Reconstruction](chronis/temporal.py) includes the start of each validity
interval and excludes its end. A temporary exception overrides a baseline
only during its interval. The original sources remain available for earlier views.

## What happens on withdrawal

1. [The engine](chronis/engine.py) locks access and withdraws the current snapshot.
2. It removes the ID, records the withdrawal and rebuilds the indexes, claims and caches from surviving sources.
3. It checks consent before publishing the replacement and again around each read. If a check or rebuild fails, reads stop.
4. On restart, it rechecks the original input against the ledger. Deleting a record does not erase the input file or prior exports.

The [integration tests](tests/test_integration.py) distinguish withdrawing a
source from removing a value. If two records support tea, removing one leaves
the other as the sole citation.

## Evaluation protocol

[24 questions](data/evaluation.jsonl) exercise the [50-record corpus](data/dataset.jsonl).
Only the question and recording cutoff enter a run. The evaluation labels and
test annotations are excluded from indexing. Each cutoff includes the specified
local day at UTC+05:30. Both methods use the same permitted snapshot.

- Recall at 1, 3 and 5 averages 17 questions with evidence. For `all`, divide the number of distinct required IDs retrieved by the number required. For `any`, one match earns full credit.
- Mean reciprocal rank uses the first relevant position for each of those 17 questions. A miss earns zero.
- Seven questions have empty gold sets. They count only toward abstention accuracy, which measures the decision to answer or abstain on all 24 questions.
- The [benchmark](reports/benchmark.md) separates raw ranks from the evidence retained in the top five. The [answer replay](reports/answers.md) separately checks final responses. Answer composition can inspect additional ranked evidence.

See [decisions.md](decisions.md) for the trade-offs, failure modes and scaling plan.
