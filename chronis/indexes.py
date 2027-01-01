"""Disposable in-memory indexes. All entries share one publication boundary."""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime

from .policy import unsafe
from .retrieval import Encoder, RetrievalIndex, document_terms, tokens
from .temporal import Claim, Fact, resolve
from .transcript import Transcript

Extractor = Callable[[Transcript], Iterable[tuple[str, str] | Fact]]


def extract_self_report(row: Transcript) -> tuple[tuple[str, str], ...]:
    """Conservative first-person examples for testing source-linked summaries."""
    if row.speaker != row.subject:
        return ()
    match = re.fullmatch(r"My ([\w -]+?) is ([\w -]+)[.!]?", row.text.strip(), re.I)
    if match:
        return ((match[1].casefold(), match[2].strip()),)
    return ()


@dataclass(frozen=True, slots=True)
class Summary:
    text: str = field(repr=False)
    evidence_ids: tuple[str, ...]


@dataclass(slots=True)
class Indexes:
    retrieval: RetrievalIndex
    postings: dict[str, set[str]] = field(default_factory=dict)
    claims: dict[str, list[Claim]] = field(default_factory=dict)
    snapshot_at: datetime | None = None
    summaries: dict[str, Summary] = field(default_factory=dict)
    # One current-property ranking per snapshot. Disposed on every rebuild.
    current_ranking: tuple[bytes, tuple[str, ...]] | None = field(default=None, repr=False)

    @classmethod
    def build(cls, records: Iterable[Transcript], extract: Extractor, embed: Encoder | None) -> "Indexes":
        counts, texts, claims, postings = {}, {}, {}, {}
        latest = None
        for row in records:
            if latest is None or row.timestamp > latest:
                latest = row.timestamp
            for item in extract(row):
                fact = item if isinstance(item, Fact) else Fact(*item, row.timestamp)
                claim = Claim.bind(row, fact)
                claims.setdefault(row.subject, []).append(claim)
            words = tokens(row.text)
            for term in words:
                postings.setdefault(term, set()).add(row.id)
            # Speech often omits names. Add each missing participant once,
            # identically for LSA and BM25. Preserve the roles for later checks.
            counts[row.id] = document_terms(words, row.speaker, row.subject)
            texts[row.id] = row.text
        return cls(RetrievalIndex(counts, texts, embed), postings, claims, latest)

    def summary(self, subject: str) -> Summary:
        if subject not in self.summaries:
            # Summarize the last observed state. Historical reads bypass this cache.
            history = self.claims.get(subject, ())
            selected = set()
            if self.snapshot_at is not None:
                for key in {c.predicate for c in history}:
                    state = resolve(history, key, self.snapshot_at)
                    selected.update((c.source_id, c.predicate, c.value) for c in state.active
                                    if not unsafe(c.speaker, c.subject, c.predicate, c.value))
            facts = [c for c in history if (c.source_id, c.predicate, c.value) in selected]
            lines = dict.fromkeys(f"{c.predicate}: {c.value}" for c in facts)
            sources = tuple(dict.fromkeys(c.source_id for c in facts))
            self.summaries[subject] = Summary("\n".join(lines), sources)
        return self.summaries[subject]
