"""Shared retrieval-stage abstention policy. This is not an answer validator."""

from dataclasses import dataclass

from .attribution import Scope, check_roles
from .event_query import plan
from .events import extract_event
from .retrieval import Ranked
from .transcript import Transcript


@dataclass(frozen=True, slots=True)
class Selection:
    ranking: tuple[str, ...]
    eligible: tuple[str, ...]

    @property
    def abstain(self) -> bool:
        return not self.eligible


def select(query: str, hits: tuple[Ranked, ...], records: dict[str, Transcript],
           method: str, k: int = 5, *, year: int | None = None,
           temporal_sources: set[str] | None = None) -> Selection:
    if method == "dense":
        ranked = sorted((h for h in hits if h.cosine > 0), key=lambda h: h.dense_rank)
    elif method == "hybrid":
        ranked = [h for h in hits if h.rrf > 0]
    else:
        raise ValueError("Unknown retrieval method")
    top = ranked[:k]
    if temporal_sources is not None:
        allowed = temporal_sources
    elif Scope.parse(query):
        allowed = {h.record_id for h in top if check_roles(query, h, records[h.record_id]).candidate}
    else:
        # Multi-speaker events can require different roles in different clauses.
        # Reuse the event constraints without looking beyond this method's top K.
        rows = sorted((records[h.record_id] for h in top), key=lambda row: (row.timestamp, row.id))
        events = tuple(event for row in rows if (event := extract_event(row)))
        allowed = {event.source_id for event in plan(query, events, year)}
    return Selection(tuple(h.record_id for h in ranked),
                     tuple(h.record_id for h in top if h.record_id in allowed))
