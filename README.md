# Chronis Memory Engine

Chronis is a Python project for answering questions about changing preferences and events in synthetic conversations. The first working component validates transcripts and filters out records that cannot be used.

## Try it

Run from the repository root with Python 3.11 or newer. The checker uses only the standard library.

```sh
python -m chronis examples/consent.jsonl
```

Expected output

```json
{"permitted_records": 1}
```

The example has three fictional records. Ravi describes Meera's hobby in the first. The second is off the record and the third is deleted. The checker prints only the permitted count.

## Input contract

Each UTF-8 JSONL line must have a unique `id`, a timezone-aware ISO 8601 `timestamp`, `speaker`, `subject`, `text`, `session_id`, and two JSON booleans, `is_deleted` and `off_record`. Timestamps are normalized to UTC. The speaker identifies who said something. The subject identifies whom it concerns.

The loader rejects the entire batch for duplicate IDs, repeated JSON keys or malformed records. An error identifies the line without printing the transcript. The CLI exits with 1 for invalid records and 2 for unreadable files or invalid UTF-8.

The [transcript parser](chronis/transcript.py) accepts exactly those eight fields. The project's timestamp format uses a calendar date, uppercase `T`, hours (`00`–`23`) and minutes, optional seconds with up to six decimal places, and a required zone (`Z`, `+05:30` or `-0300`, for example). Use `Transcript.parse(row)` for decoded JSON. Direct Python construction requires an aware `datetime`. String booleans such as `"false"` are invalid.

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

## Test

Install the test runner once with `python -m pip install -r requirements.txt`, then run the suite.

```sh
python -m pytest -q
```

The current tests also run with the standard library.

```sh
python -m unittest discover -s tests -v
```

## Scope

The Python loader accepts a caller-supplied set of revoked IDs. The offline checker reads only file flags and has no persistent deletion state. A live store, dynamic deletion, retrieval, temporal reasoning and answering remain to be implemented.

Use fictional examples only. Never commit recordings, personal transcripts or local databases.
