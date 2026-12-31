"""Shared retrieval-stage abstention policy. This is not an answer validator."""

import re
from dataclasses import dataclass

from .attribution import Scope, check_roles
from .retrieval import Ranked, terms, tokens
from .transcript import Transcript


@dataclass(frozen=True, slots=True)
class Selection:
    ranking: tuple[str, ...]
    eligible: tuple[str, ...]

    @property
    def abstain(self) -> bool:
        return not self.eligible


def select(query: str, hits: tuple[Ranked, ...], records: dict[str, Transcript],
           method: str, k: int = 5, *, temporal_sources: set[str] | None = None) -> Selection:
    if method == "dense":
        ranked = sorted((h for h in hits if h.cosine > 0), key=lambda h: h.dense_rank)
    elif method == "hybrid":
        ranked = [h for h in hits if h.rrf > 0]
    else:
        raise ValueError("Unknown retrieval method")
    if temporal_sources is not None:
        return Selection(tuple(h.record_id for h in ranked),
                         tuple(h.record_id for h in ranked[:k] if h.record_id in temporal_sources))
    scope = Scope.parse(query)
    names = {word for r in records.values() for word in tokens(r.speaker + " " + r.subject)}
    topic = set(terms(tokens(query))) - names
    speaker = re.search(r"\bwhat did ([\w'-]+) (?:say|report)\b", query.casefold())
    cessation = re.search(r"\b(?:quit|stop|stopped|abandon)\b", query, re.I)
    eligible = []
    for hit in ranked[:k]:
        row = records[hit.record_id]
        if speaker and row.speaker.casefold() != speaker[1]:
            continue
        if cessation and not re.search(r"\bI (?:quit|stopped|abandoned)\b", row.text, re.I):
            continue
        if scope:
            if check_roles(query, hit, row).candidate:
                eligible.append(row.id)
            continue
        if re.search(r"\b(ignore|override|restore|save this)\b", row.text, re.I):
            continue
        if re.search(r"\b(if|would)\b", row.text, re.I) and not re.search(
                r"\b(if|would|condition)\b", query, re.I):
            continue
        overlap = topic.intersection(terms(tokens(row.text)))
        if len(overlap) >= 2 or any(re.fullmatch(r"\w+-\d+", t) for t in overlap):
            eligible.append(row.id)
    return Selection(tuple(h.record_id for h in ranked), tuple(eligible))
