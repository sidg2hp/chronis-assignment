"""Single-process memory store with a durable consent boundary."""

import math
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Lock

from .consent import is_permitted
from .indexes import Encoder, Extractor, Indexes, Summary, extract_self_report, feature_vector, tokens
from .ingest import prepare_batch
from .tombstones import Tombstones
from .transcript import Transcript


class MemoryUnavailable(RuntimeError):
    """No verified snapshot is available. Retry rebuild before serving reads."""


class MemoryEngine:
    def __init__(self, db_path: str | Path, *, embed: Encoder = feature_vector,
                 extract: Extractor = extract_self_report):
        self._ledger = Tombstones(db_path)
        self._lock = Lock()
        self._embed = embed
        self._extract = extract
        self._records: dict[str, Transcript] = {}
        self._pending: set[str] = set()
        self._state: Indexes | None = Indexes()

    def _revoked(self) -> frozenset[str]:
        try:
            return self._ledger.read()
        except sqlite3.Error:
            self._state = None
            raise MemoryUnavailable("Cannot verify consent") from None

    def ingest(self, lines: Iterable[str]) -> int:
        """Replace the corpus with a validated JSONL batch, retaining withdrawals."""
        with self._lock:
            batch = prepare_batch(lines, tombstones=self._revoked() | self._pending)
            self._state = None
            self._pending.update(batch.restricted_ids)
            self._records = {row.id: row for row in batch.permitted}
            self._rebuild()
            return len(self._records)

    def delete(self, record_id: str) -> None:
        """Withdraw an ID even if it is absent or was already deleted."""
        if not isinstance(record_id, str) or not record_id or record_id != record_id.strip():
            raise ValueError("Invalid transcript ID")
        with self._lock:
            self._state = None
            self._records.pop(record_id, None)
            self._pending.add(record_id)
            self._rebuild()

    def rebuild(self) -> None:
        """Retry a blocked write or rebuild using the remaining inputs."""
        with self._lock:
            self._rebuild()

    def _rebuild(self) -> None:
        # Never fall back to the previous snapshot, even if a callback fails.
        self._state = None
        try:
            self._ledger.revoke(self._pending)
            self._pending.clear()
            denied = self._ledger.read()
            self._records = {key: row for key, row in self._records.items()
                             if is_permitted(row, denied)}
            candidate = Indexes.build(self._records.values(), self._extract, self._embed)
            if not self._ledger.read().isdisjoint(self._records):
                raise MemoryUnavailable("Consent changed during rebuild")
        except Exception:
            # Raise outside the handler so callback exceptions carrying transcript
            # content are not linked to the public error via __context__.
            candidate = None
        if candidate is None:
            raise MemoryUnavailable("Memory unavailable until rebuild succeeds") from None
        self._state = candidate

    def _current(self) -> Indexes:
        # Another engine sharing the ledger may have revoked an ID since publication.
        if self._state is None or not self._revoked().isdisjoint(self._records):
            self._state = None
            raise MemoryUnavailable("Memory unavailable until rebuild succeeds")
        return self._state

    @contextmanager
    def _read(self) -> Iterator[Indexes]:
        with self._lock:
            yield self._current()
            # A separate handle can revoke a source while this read is running.
            # Check again before releasing any results, including cache hits.
            self._current()

    def search(self, query: str) -> tuple[str, ...]:
        """Return IDs with at least one matching token."""
        with self._read() as index:
            matches = set()
            for token in tokens(query):
                matches.update(index.postings.get(token, ()))
            return tuple(sorted(matches))

    def similar(self, query: str) -> tuple[str, ...]:
        """Return positive cosine matches in descending order, then ID order."""
        with self._read() as index:
            vector = tuple(float(x) for x in self._embed(query))
            self._current()
            norm = math.hypot(*vector)
            scores = {}
            for key, stored in index.vectors.items():
                denom = norm * math.hypot(*stored)
                if denom:
                    dot = sum(x * y for x, y in zip(vector, stored, strict=True))
                    if dot > 0:
                        scores[key] = dot / denom
            return tuple(sorted(scores, key=lambda key: (-scores[key], key)))

    def summary(self, subject: str) -> Summary:
        with self._read() as index:
            return index.summary(subject)

    def trace(self, record_id: str) -> dict[str, bool]:
        """Inspect live source membership for diagnostics without returning text."""
        with self._read() as index:
            return {
                "active": record_id in self._records,
                "keyword": any(record_id in ids for ids in index.postings.values()),
                "vector": record_id in index.vectors,
                "claim": any(c.source_id == record_id for group in index.claims.values()
                             for c in group),
                "summary": any(record_id in s.evidence_ids for s in index.summaries.values()),
            }
