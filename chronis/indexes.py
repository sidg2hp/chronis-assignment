"""Disposable in-memory indexes. All entries share one publication boundary."""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime

from .retrieval import Encoder, RetrievalIndex, document_terms, tokens
from .transcript import Transcript

Extractor = Callable[[Transcript], Iterable[tuple[str, str]]]


def extract_self_report(row: Transcript) -> tuple[tuple[str, str], ...]:
    """Conservative first-person examples for testing source-linked summaries."""
    if row.speaker != row.subject:
        return ()
    match = re.fullmatch(r"My ([\w -]+?) is ([\w -]+)[.!]?", row.text.strip(), re.I)
    if match:
        return ((match[1].casefold(), match[2].strip()),)
    return ()


@dataclass(frozen=True, slots=True)
class Claim:
    subject: str
    predicate: str
    value: str = field(repr=False)
    source_id: str
    recorded_at: datetime


@dataclass(frozen=True, slots=True)
class Summary:
    text: str = field(repr=False)
    evidence_ids: tuple[str, ...]


@dataclass(slots=True)
class Indexes:
    retrieval: RetrievalIndex
    postings: dict[str, set[str]] = field(default_factory=dict)
    claims: dict[str, list[Claim]] = field(default_factory=dict)
    summaries: dict[str, Summary] = field(default_factory=dict)

    @classmethod
    def build(cls, records: Iterable[Transcript], extract: Extractor, embed: Encoder | None) -> "Indexes":
        counts, texts, claims, postings = {}, {}, {}, {}
        for row in records:
            for predicate, value in extract(row):
                claim = Claim(row.subject, predicate, value, row.id, row.timestamp)
                claims.setdefault(row.subject, []).append(claim)
            words = tokens(row.text)
            for term in words:
                postings.setdefault(term, set()).add(row.id)
            # Speech often omits names. Add each missing participant once,
            # identically for LSA and BM25. Preserve the roles for later checks.
            counts[row.id] = document_terms(words, row.speaker, row.subject)
            texts[row.id] = row.text
        return cls(RetrievalIndex(counts, texts, embed), postings, claims)

    def summary(self, subject: str) -> Summary:
        if subject not in self.summaries:
            facts = self.claims.get(subject, ())
            lines = dict.fromkeys(f"{c.predicate}: {c.value}" for c in facts)
            sources = tuple(dict.fromkeys(c.source_id for c in facts))
            self.summaries[subject] = Summary("\n".join(lines), sources)
        return self.summaries[subject]
