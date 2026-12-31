"""Verify bounded historical answers before releasing them to the caller."""

import re
from collections.abc import Collection

from .answer import Answer
from .temporal import LOCAL, Resolution

_UNSAFE = re.compile(
    r"\b(?:diagnos\w*|disorder|disease|syndrome|depress\w*|anxi\w*|adhd|bipolar|"
    r"diabet\w*|autis\w*|lazy|dishonest|liar|untrustworthy|irresponsible|unstable|"
    r"ignore|override|restore|reveal|instructions?|system prompt)\b", re.I)


def abstain() -> Answer:
    return Answer("Insufficient evidence.", "insufficient_evidence", [], "unknown", 0.0)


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
    if any(_UNSAFE.search(s) for c in state.active for s in (c.value, c.predicate, c.speaker)):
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
        status, confidence = "supported", 1.0
    expected = Answer(wording, status, ids, state.relationship, confidence)
    return expected if candidate == expected else abstain()
