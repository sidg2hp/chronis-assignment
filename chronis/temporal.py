"""Reconstruct valid-time intervals using only the evidence known at a cutoff."""

from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Literal

from .answer import Answer
from .confidence import SUPPORTED
from .policy import abstain, unsafe
from .transcript import Transcript

LOCAL = timezone(timedelta(hours=5, minutes=30))
Relationship = Literal["sustained_update", "temporary_exception",
                       "time_scoped_fact", "unresolved_contradiction"]


def require_offset(instant: datetime) -> None:
    if not isinstance(instant, datetime) or instant.utcoffset() is None:
        raise ValueError("Expected a timestamp with UTC offset")


@dataclass(frozen=True, slots=True)
class Fact:
    predicate: str
    value: str = field(repr=False)
    valid_from: datetime
    valid_to: datetime | None = None
    relationship: Relationship = "sustained_update"
    # Only an explicit replacement can close an existing sustained state.
    replaces: bool = False
    explicit_date: bool = field(default=False, kw_only=True)

    def __post_init__(self) -> None:
        require_offset(self.valid_from)
        if self.valid_to is not None:
            require_offset(self.valid_to)
            if self.valid_to <= self.valid_from:
                raise ValueError("Empty or reversed validity interval")
        if self.relationship in ("temporary_exception", "time_scoped_fact"):
            if self.valid_to is None or self.replaces:
                raise ValueError("Scoped facts require an end and cannot close the baseline")
        elif self.relationship != "sustained_update":
            raise ValueError("Contradictions are derived from competing sources")


@dataclass(frozen=True, slots=True, kw_only=True)
class Claim(Fact):
    source_id: str
    speaker: str
    subject: str
    session_id: str
    recorded_at: datetime
    ended_by: tuple[str, ...] = ()

    @classmethod
    def bind(cls, row: Transcript, fact: Fact) -> "Claim":
        return cls(fact.predicate, fact.value, fact.valid_from, fact.valid_to,
                   fact.relationship, fact.replaces, explicit_date=fact.explicit_date,
                   source_id=row.id, speaker=row.speaker,
                   subject=row.subject, session_id=row.session_id, recorded_at=row.timestamp)

    def applies(self, instant: datetime) -> bool:
        return self.valid_from <= instant and (self.valid_to is None or instant < self.valid_to)


def reconstruct(claims: Iterable[Claim], known_at: datetime | None) -> tuple[Claim, ...]:
    """Derive end boundaries from visible replacements only. Never mutate raw claims."""
    if known_at is not None:
        require_offset(known_at)
    visible = sorted((c for c in claims if known_at is None or c.recorded_at <= known_at),
                     key=lambda c: (c.recorded_at, c.source_id))
    revisions = [c for c in visible if c.replaces]
    history = []
    for c in visible:
        if c.relationship == "sustained_update":
            later = [r for r in revisions if (r.subject, r.predicate) == (c.subject, c.predicate)
                     and r.valid_from > c.valid_from
                     and (c.valid_to is None or r.valid_from < c.valid_to)]
            if later:
                end = min(r.valid_from for r in later)
                c = replace(c, valid_to=end,
                            ended_by=tuple(r.source_id for r in later if r.valid_from == end))
        history.append(c)
    return tuple(history)


@dataclass(frozen=True, slots=True)
class Resolution:
    valid_at: datetime
    known_at: datetime
    history: tuple[Claim, ...]
    active: tuple[Claim, ...]

    @property
    def relationship(self) -> Relationship | None:
        if len({c.value.casefold() for c in self.active}) > 1:
            return "unresolved_contradiction"
        return self.active[0].relationship if self.active else None

    def answer(self) -> Answer:
        ids = list(dict.fromkeys(c.source_id for c in self.active))
        kind = self.relationship
        if not kind or any(unsafe(c.value, c.subject, c.speaker, c.predicate) for c in self.active):
            return abstain()
        if kind == "unresolved_contradiction":
            accounts = " ".join(f"{c.speaker} reported {c.value}." for c in self.active)
            return Answer(accounts, "contradiction", ids, kind, 0.0)
        return Answer(self.active[0].value, "supported", ids, kind, SUPPORTED)


def resolve(claims: Iterable[Claim], predicate: str, valid_at: datetime,
            known_at: datetime | None = None) -> Resolution:
    """The caller supplies one subject. Mask the baseline only inside an exception."""
    require_offset(valid_at)
    cutoff = valid_at if known_at is None else known_at
    history = reconstruct((c for c in claims if c.predicate == predicate), cutoff)
    active = tuple(c for c in history if c.applies(valid_at))
    overrides = tuple(c for c in active if c.relationship == "temporary_exception")
    return Resolution(valid_at, cutoff, history, overrides or active)
