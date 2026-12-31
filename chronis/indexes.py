"""Disposable in-memory indexes. All entries share one publication boundary."""

import math
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from zlib import crc32

from .transcript import Transcript

Encoder = Callable[[str], Sequence[float]]
Extractor = Callable[[Transcript], Iterable[tuple[str, str]]]


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+(?:-\w+)*", text.casefold())


def feature_vector(text: str) -> list[float]:
    """Offline token counts for testing vector lifecycle, not semantic inference."""
    vector = [0.0] * 256
    for term in tokens(text):
        vector[crc32(term.encode()) % len(vector)] += 1.0
    return vector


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
    postings: dict[str, set[str]] = field(default_factory=dict)
    vectors: dict[str, tuple[float, ...]] = field(default_factory=dict)
    claims: dict[str, list[Claim]] = field(default_factory=dict)
    summaries: dict[str, Summary] = field(default_factory=dict)

    @classmethod
    def build(cls, records: Iterable[Transcript], extract: Extractor, embed: Encoder) -> "Indexes":
        state = cls()
        width = None
        for row in records:
            for predicate, value in extract(row):
                claim = Claim(row.subject, predicate, value, row.id, row.timestamp)
                state.claims.setdefault(row.subject, []).append(claim)
            for term in tokens(row.text):
                state.postings.setdefault(term, set()).add(row.id)
            vector = tuple(float(x) for x in embed(row.text))
            if width is None:
                width = len(vector)
            if not vector or len(vector) != width or not all(map(math.isfinite, vector)):
                raise ValueError("Invalid embedding")
            state.vectors[row.id] = vector
        return state

    def summary(self, subject: str) -> Summary:
        if subject not in self.summaries:
            facts = self.claims.get(subject, ())
            lines = dict.fromkeys(f"{c.predicate}: {c.value}" for c in facts)
            sources = tuple(dict.fromkeys(c.source_id for c in facts))
            self.summaries[subject] = Summary("\n".join(lines), sources)
        return self.summaries[subject]
