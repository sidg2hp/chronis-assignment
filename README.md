# Chronis Memory Engine

Chronis answers questions about changing preferences and events in fictional
conversations. It separates what was true on a date from what had been
recorded by then. Every answer includes a status, source IDs, claim type and
confidence. If the evidence is insufficient, the engine returns no citations.

[Architecture](design.md) · [Decisions](decisions.md) · [Benchmark](reports/benchmark.md) · [Retrieval comparison](reports/retrieval_signals.md)

## Quick start

Use Python 3.11 or newer in a fresh virtual environment. Run these commands
from the folder containing this README. NumPy powers local retrieval and
pytest runs the tests. No model download or API key is needed.

### Install

```sh
python -m pip install -r requirements.txt
```

### Ask one question

```sh
python -m chronis data/dataset.jsonl --ledger local/demo.sqlite --ask "What was my breakfast drink on March 25 as known April 10 at 08:47?"
```

On a fresh ledger the answer is **masala tea** from `m026`. Change only
`08:47` to `08:46` to get **filter coffee** from `m001` and `m019`.
The March 20 change was recorded at 08:47 on April 10 (UTC+05:30).

### Run all tests

```sh
python -m pytest -q
```

The suite includes [eight adversarial cases](reports/adversarial.md) and
[regressions for consent, time and startup failures](tests/test_contingency.py).
The file-only check `python -m chronis data/dataset.jsonl` admits 44 of 50
fictional records. It does not exercise retrieval.

## Check deletion and recovery

```sh
python -m chronis.demo_update
python -m chronis.demo_update --independent
python -m chronis.demo_deletion
```

Each demo uses temporary storage. With one tea source, deleting it restores
coffee. With two independent sources, tea survives until both have been
withdrawn. The last demo inspects the stores and asks a paraphrased question
after a process restart.

Keep each corpus with its own SQLite ledger and adjacent `.chronis-ledger`
marker. Deletion persists across reimports. It leaves the original file intact.

To exercise the CLI with a separate disposable ledger, run the following from
the repository root. This withdraws `m026` in that ledger only.

```sh
python -m chronis --ledger local/example.sqlite ingest data/dataset.jsonl ask "What was my breakfast drink on March 25 as known April 11?" delete m026 ask "What was my breakfast drink on March 25 as known April 11?"
```

## Reproduce the evaluation

```sh
python -m chronis.evaluation
python -m chronis.replay_answers
python -m chronis.audit
```

| Retrieval | Recall@1 | Recall@3 | Recall@5 | MRR | Abstention accuracy |
|---|---:|---:|---:|---:|---:|
| Dense LSA | 0.6176 | 0.9020 | 1.0000 | 0.8941 | 24/24 |
| BM25 + LSA with rank fusion | 0.6176 | 0.8922 | 1.0000 | 0.8745 | 24/24 |

Recall and mean reciprocal rank use the 17 questions with evidence targets.
All 24 count toward abstention accuracy. Both methods use the same permitted
snapshot and time cutoff. The rules were developed on this synthetic suite.
These results cannot establish performance on unseen conversations.

## Review the implementation

| What to inspect | Files |
|---|---|
| Design choices, failure modes and scaling | [Architecture](design.md) · [Decision memo](decisions.md) |
| Inputs and evaluation labels | [Dataset](data/dataset.jsonl) · [Questions](data/evaluation.jsonl) · [Scoring protocol](design.md#evaluation-protocol) |
| Privacy and time | [Ingestion](chronis/ingest.py) · [Tombstones](chronis/tombstones.py) · [Time intervals](chronis/temporal.py) |
| Ranking and evidence | [Retrieval](chronis/retrieval.py) · [Selection](chronis/selection.py) · [Validation](chronis/validator.py) |
| Results | [Benchmark](reports/benchmark.md) · [Per-question ranks](reports/benchmark.jsonl) · [Answer replay](reports/answers.md) · [Transfer audit](reports/transfer.md) |
| Adversarial tests | [Test code](tests/test_adversarial.py) · [Results and fixes](reports/adversarial.md) |

Use synthetic records only. Keep personal transcripts, recordings and
databases outside version control.
