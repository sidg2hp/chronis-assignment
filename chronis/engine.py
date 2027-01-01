"""Single-process memory store with a durable consent boundary."""

import re
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from threading import Lock

from numpy.linalg import LinAlgError

from .answer import Answer
from .confidence import SUPPORTED
from .attribution import EvidenceCheck, Scope, answer_preference, check_roles, preference_value
from .claims import extract_claims
from .consent import is_permitted
from .composition import compare_dates, compose
from .policy import abstain, release, unsafe
from .validator import verify_sources
from .historical import HistoricalResult, investigate, lookup
from .indexes import Extractor, Indexes, Summary
from .questions import Question, current_question, interpret
from .retrieval import Encoder, Ranked, fuse, ordered, terms, tokens
from .ingest import prepare_batch
from .selection import Selection, select
from .temporal import LOCAL, Claim, Resolution, reconstruct, require_offset, resolve
from .tombstones import Tombstones
from .transcript import Transcript


class MemoryUnavailable(RuntimeError):
    """No verified snapshot is available. Retry rebuild before serving reads."""


class RetrievalUnavailable(MemoryUnavailable):
    """A failed dense fit prevents publication even with a valid ledger."""


class MemoryEngine:
    def __init__(self, db_path: str | Path, *, embed: Encoder | None = None,
                 extract: Extractor = extract_claims):
        try:
            self._ledger = Tombstones(db_path)
        except (OSError, sqlite3.Error, UnicodeError):
            raise MemoryUnavailable("Cannot verify consent ledger identity") from None
        self._lock = Lock()
        self._embed = embed
        self._extract = extract
        self._records: dict[str, Transcript] = {}
        self._pending: set[str] = set()
        self._state: Indexes | None = Indexes.build((), extract, embed)

    def _revoked(self) -> frozenset[str]:
        try:
            return self._ledger.read()
        except sqlite3.Error:
            self._state = None
            raise MemoryUnavailable("Cannot verify consent") from None

    def ingest(self, lines: Iterable[str], *, recorded_before: datetime | None = None) -> int:
        """Replace the corpus with a validated JSONL batch, retaining withdrawals."""
        if recorded_before is not None and recorded_before.utcoffset() is None:
            raise ValueError("Recording cutoff requires a UTC offset")
        with self._lock:
            batch = prepare_batch(lines, tombstones=self._revoked() | self._pending)
            self._state = None
            self._pending.update(batch.restricted_ids)
            self._records = {row.id: row for row in batch.permitted
                             if recorded_before is None or row.timestamp < recorded_before}
            self._rebuild()
            return len(self._records)

    def ingest_file(self, source: Path | None = None) -> int:
        """Link a validated CLI source, or reimport the linked file on restart."""
        try:
            path = source.resolve() if source is not None else self._ledger.linked_source()
            if path is None:
                raise ValueError("Ingest a JSONL file before asking a question.")
            with path.open(encoding="utf-8") as lines:
                size = self.ingest(lines)
            if source is not None:
                self._ledger.link_source(path)
            return size
        except sqlite3.Error:
            raise MemoryUnavailable("Cannot verify the linked source") from None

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
        failed_fit = False
        try:
            self._ledger.revoke(self._pending)
            self._pending.clear()
            denied = self._ledger.read()
            self._records = {key: row for key, row in self._records.items()
                             if is_permitted(row, denied)}
            candidate = Indexes.build(self._records.values(), self._extract, self._embed)
            if not self._ledger.read().isdisjoint(self._records):
                raise MemoryUnavailable("Consent changed during rebuild")
        except LinAlgError:
            candidate = None
            failed_fit = True
        except Exception:
            # Raise outside the handler so callback exceptions carrying transcript
            # content are not linked to the public error via __context__.
            candidate = None
        if failed_fit:
            raise RetrievalUnavailable("Dense retrieval unavailable") from None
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
            scores = index.retrieval.dense(query)
            return tuple(key for key in ordered(scores) if scores[key] > 0)

    def compare(self, query: str) -> tuple[Ranked, ...]:
        """Score one permitted snapshot. Retain zero-vote rows for auditing."""
        with self._read() as index:
            return self._compare(index, query)

    def document_frequencies(self, query: str) -> dict[str, int]:
        """Show which normalized query terms occur in the permitted vocabulary."""
        with self._read() as index:
            return {term: index.retrieval.df[term] for term in terms(tokens(query))}

    def _compare(self, index: Indexes, query: str) -> tuple[Ranked, ...]:
        dense = index.retrieval.dense(query)
        self._current()
        return fuse(dense, index.retrieval.bm25(query))

    def evaluate_query(self, query: str) -> dict[str, Selection]:
        """Evaluate both orders and their evidence gates on the same locked snapshot."""
        with self._read() as index:
            year = self._calendar_year()
            request = interpret(query, year=year)
            records = self._records
            temporal_sources = None
            request = request or current_question(query, index.snapshot_at)
            if request is not None:
                if index.snapshot_at is not None and request.known_at < index.snapshot_at:
                    records = {k: r for k, r in records.items() if r.timestamp <= request.known_at}
                    index = Indexes.build(records.values(), self._extract, self._embed)
                state = lookup(index, request)
                temporal_sources = {c.source_id for c in state.active} if state else set()
            hits = self._compare(index, query)
            return {method: select(query, hits, records, method, year=year,
                                   temporal_sources=temporal_sources)
                    for method in ("dense", "hybrid")}

    def _calendar_year(self) -> int | None:
        years = {row.timestamp.astimezone(LOCAL).year for row in self._records.values()}
        return next(iter(years)) if len(years) == 1 else None

    def explain(self, query: str) -> tuple[EvidenceCheck, ...]:
        """Inspect attribution without using speaker/subject checks to rank."""
        with self._read() as index:
            return tuple(check_roles(query, hit, self._records[hit.record_id])
                         for hit in self._compare(index, query))

    def eligible(self, query: str) -> tuple[str, ...]:
        """Return role-compatible candidates, without changing the raw ranking."""
        return tuple(c.scores.record_id for c in self.explain(query) if c.candidate)

    def ask_attributed(self, query: str) -> Answer:
        with self._read() as index:
            return self._attributed(index, self._records, query, self._compare(index, query))

    @staticmethod
    def _attributed(index: Indexes, records: dict[str, Transcript], query: str,
                    hits: tuple[Ranked, ...], *, cutoff: datetime | None = None) -> Answer:
        # An explicit self-report can have changed or expired since its recording.
        scope = Scope.parse(query)
        if scope and scope.preference and index.snapshot_at is not None:
            direct = [c for subject, claims in index.claims.items()
                      if subject.casefold() == scope.subject for c in claims
                      if c.predicate == "preference" and c.speaker == c.subject]
            if direct:
                state = resolve(direct, "preference", cutoff or index.snapshot_at)
                answer = state.answer()
                retrieved = {h.record_id for h in hits if h.rrf > 0}
                if not retrieved.issuperset(answer.evidence_ids):
                    return abstain()
                if scope.topic and any(not set(tokens(scope.topic)) <= set(tokens(c.value))
                                       for c in state.active):
                    return abstain()
                if not verify_sources(state, records, scope.subject, "preference"):
                    return abstain()
                if answer.status == "supported":
                    c = state.active[0]
                    reply = Answer(f"{c.subject} prefers {answer.answer}.",
                                   "supported", answer.evidence_ids, "self_report", SUPPORTED)
                    expected = Answer(f"{c.subject} prefers {c.value}.", "supported",
                                      [r.source_id for r in state.active], "self_report", SUPPORTED)
                else:
                    reply, expected = answer, state.answer()
                return release(reply, expected, permitted=records, retrieved=retrieved)
        rows = [records[hit.record_id] for hit in hits
                if check_roles(query, hit, records[hit.record_id]).candidate]
        candidate = answer_preference(rows)
        # Rebind the grammatical owner to the retrieved row independently of
        # the proposed sentence. A genuine ID cannot authorize a role reversal.
        sources = [(r, v) for r in rows if (v := preference_value(r))]
        if len({(r.subject.casefold(), v.casefold()) for r, v in sources}) != 1:
            return abstain()
        row, value = min(sources, key=lambda pair: pair[0].speaker != pair[0].subject)
        if unsafe(row.speaker, row.subject, value):
            return abstain()
        prefix = "" if row.subject == row.speaker else f"{row.speaker} reported that "
        expected = Answer(f"{prefix}{row.subject} prefers {value}.", "supported", [row.id],
                          "attributed_report" if prefix else "self_report", SUPPORTED)
        return release(candidate, expected, permitted=records,
                       retrieved={h.record_id for h in hits if h.rrf > 0})

    def hybrid(self, query: str) -> tuple[str, ...]:
        """Rank the union of positive dense and lexical hits by reciprocal rank."""
        return tuple(hit.record_id for hit in self.compare(query) if hit.rrf > 0)

    def summary(self, subject: str) -> Summary:
        with self._read() as index:
            return index.summary(subject)

    def timeline(self, subject: str, *, known_at: datetime | None = None) -> tuple[Claim, ...]:
        """Show permitted claim history using only boundaries known at the cutoff."""
        with self._read() as index:
            return reconstruct(index.claims.get(subject, ()), known_at)

    def resolve(self, subject: str, predicate: str, *, valid_at: datetime,
                known_at: datetime | None = None) -> Resolution:
        """Resolve one property. Without an explicit cutoff use knowledge at valid_at."""
        with self._read() as index:
            return resolve(index.claims.get(subject, ()), predicate, valid_at, known_at)

    def ask_temporal(self, subject: str, predicate: str, *, valid_at: datetime,
                     known_at: datetime | None = None) -> Answer:
        with self._read() as index:
            require_offset(valid_at)
            if known_at is not None:
                require_offset(known_at)
            request = Question(subject, predicate, valid_at, known_at or valid_at)
            return investigate(index, self._records, predicate, request).answer

    def inspect_question(self, question: str, *, valid_at: datetime | None = None,
                         known_at: datetime | None = None, year: int | None = None,
                         candidate: Answer | None = None) -> HistoricalResult:
        """Trace a dated question or revalidate a candidate against a fresh live snapshot."""
        with self._read() as index:
            if year is None:
                year = self._calendar_year()
            request = interpret(question, year=year, valid_at=valid_at, known_at=known_at)
            current = request is None and valid_at is None and known_at is None
            if request is None and valid_at is None:
                request = current_question(question, known_at or index.snapshot_at)
            if request is not None:
                result = investigate(index, self._records, question, request, candidate, current=current)
                if result.state is not None or request.predicate not in {
                        "arrival time", "departure time", "meeting time"}:
                    return result
            cutoff = known_at or index.snapshot_at
            if cutoff is None or valid_at is not None:
                return HistoricalResult(abstain())
            if Scope.parse(question):
                records = {key: row for key, row in self._records.items() if row.timestamp <= cutoff}
                if len(records) != len(self._records):
                    index = Indexes.build(records.values(), self._extract, self._embed)
                hits = self._compare(index, question)
                retrieved = tuple(h.record_id for h in hits if h.rrf > 0)
                expected = self._attributed(index, records, question, hits, cutoff=cutoff)
                answer = release(candidate if candidate is not None else expected, expected,
                                 permitted=records, retrieved=retrieved)
                return HistoricalResult(answer, retrieved_ids=retrieved,
                                        eligible_ids=tuple(expected.evidence_ids))
            comparison = compare_dates(index, self._records, question, year, known_at, candidate)
            if comparison is not None:
                return comparison
            return compose(index, self._records, question, year, cutoff, candidate)

    def ask(self, question: str, *, valid_at: datetime | None = None,
            known_at: datetime | None = None, year: int | None = None) -> Answer:
        """Return the validated answer for a property, report or supported sequence."""
        return self.inspect_question(question, valid_at=valid_at, known_at=known_at, year=year).answer

    def ask_self_report(self, question: str) -> Answer:
        """Exact lookup for simple first-person facts, without temporal inference."""
        with self._read() as index:
            match = re.fullmatch(r"(?:what is my (.+?)|which (.+?) do i own)\??",
                                 question.strip().casefold())
            if match:
                predicate = match[1] or match[2]
                summary = index.summary("user")
                # A cache hit or a shared word alone cannot establish an answer.
                eligible = set(summary.evidence_ids)
                for term in tokens(predicate):
                    eligible.intersection_update(index.postings.get(term, ()))
                facts = [c for c in index.claims.get("user", ())
                         if c.predicate == predicate and c.source_id in eligible
                         and self._records[c.source_id].speaker == "user"]
                if len({c.value for c in facts}) == 1:
                    sources = list(dict.fromkeys(c.source_id for c in facts))
                    reply = Answer(facts[0].value, "supported", sources, "self_report", SUPPORTED)
                    state = resolve(index.claims["user"], predicate, index.snapshot_at)
                    if not verify_sources(state, self._records, "user", predicate):
                        return abstain()
                    expected = Answer(state.active[0].value, "supported",
                                      [c.source_id for c in state.active], "self_report", SUPPORTED)
                    return release(reply, expected, permitted=self._records, retrieved=eligible)
            return Answer("Insufficient evidence.", "insufficient_evidence", [], "unknown", 0.0)

    def trace(self, record_id: str) -> dict[str, bool]:
        """Inspect live source membership for diagnostics without returning text."""
        with self._read() as index:
            return {
                "active": record_id in self._records,
                "keyword": any(record_id in ids for ids in index.postings.values()),
                "vector": record_id in index.retrieval.vectors,
                "bm25": record_id in index.retrieval.counts,
                "claim": any(c.source_id == record_id for group in index.claims.values()
                             for c in group),
                "summary": any(record_id in s.evidence_ids for s in index.summaries.values()),
            }
