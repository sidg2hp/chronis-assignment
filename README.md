# Chronis Memory Engine

Chronis is a Python project for answering questions about changing preferences and events in synthetic conversations. The first working component validates transcripts and filters out records that cannot be used.

## Try it

Run from the repository root with Python 3.11 or newer. The current checker and tests use only the standard library.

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

## Test

```sh
python -m unittest discover -s tests -v
```

## Scope

The Python loader accepts a caller-supplied set of revoked IDs. The offline checker reads only file flags and has no persistent deletion state. A live store, dynamic deletion, retrieval, temporal reasoning and answering remain to be implemented.

Use fictional examples only. Never commit recordings, personal transcripts or local databases.
