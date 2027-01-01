"""Verify bounded historical answers before releasing them to the caller."""

from collections.abc import Collection, Mapping

from .answer import Answer
from .confidence import SUPPORTED
from .claims import extract_claims
from .policy import abstain, release, unsafe
from .temporal import LOCAL, Claim, Resolution, resolve
from .transcript import Transcript


def effective_date(state: Resolution) -> str | None:
    dates = {c.valid_from.astimezone(LOCAL).date() for c in state.active
             if c.replaces and c.explicit_date}
    return next(iter(dates)).isoformat() if len(dates) == 1 else None


def generate(state: Resolution, include_date: bool) -> Answer:
    candidate = state.answer()
    if not include_date:
        return candidate
    date = effective_date(state)
    if not date or candidate.status != "supported":
        return abstain()
    return Answer(f"{candidate.answer}, effective {date}.", candidate.status,
                  candidate.evidence_ids, candidate.claim_type, candidate.confidence)


def validate(candidate: Answer, state: Resolution, *, permitted: Collection[str],
             retrieved: Collection[str], include_date: bool = False) -> Answer:
    """Admit only an exact rendering of all active evidence, including both sides of conflicts."""
    if not isinstance(candidate, Answer) or not state.active:
        return abstain()
    ids = list(dict.fromkeys(c.source_id for c in state.active))
    if (candidate.evidence_ids != ids or not set(ids) <= set(permitted).intersection(retrieved)
            or any(c.recorded_at > state.known_at or not c.applies(state.valid_at)
                   for c in state.active)):
        return abstain()
    if any(unsafe(c.value, c.predicate, c.speaker, c.subject) for c in state.active):
        return abstain()
    if state.relationship == "unresolved_contradiction":
        if include_date:
            return abstain()
        wording = " ".join(f"{c.speaker} reported {c.value}." for c in state.active)
        status, confidence = "contradiction", 0.0
    else:
        wording = state.active[0].value
        if include_date:
            date = effective_date(state)
            if date is None:
                return abstain()
            wording += f", effective {date}."
        status, confidence = "supported", SUPPORTED
    expected = Answer(wording, status, ids, state.relationship, confidence)
    return release(candidate, expected, permitted=permitted, retrieved=retrieved)


def verify_sources(state: Resolution, records: Mapping[str, Transcript],
                   subject: str, predicate: str) -> bool:
    """Reconstruct the authorized property from source text, including superseding claims."""
    if not state.active or unsafe(subject, predicate):
        return False
    evidence = [Claim.bind(row, fact) for row in records.values()
                if row.subject.casefold() == subject.casefold() and row.timestamp <= state.known_at
                for fact in extract_claims(row) if fact.predicate == predicate]
    return resolve(evidence, predicate, state.valid_at, state.known_at) == state
