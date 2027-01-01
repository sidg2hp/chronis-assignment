"""Build a complete event answer, then verify it from the retrieved source rows."""

import re
from datetime import datetime

from .answer import Answer
from .confidence import SUPPORTED
from .event_query import plan
from .events import Event, extract_event
from .historical import HistoricalResult, investigate
from .indexes import Indexes
from .language import DATE, DATES, calendar_date
from .temporal import LOCAL
from .questions import interpret
from .policy import abstain, release, unsafe
from .retrieval import RetrievalIndex, document_terms, fuse, tokens
from .transcript import Transcript


def canonical(events: tuple[Event, ...]) -> Answer:
    if not events:
        return abstain()
    ids = list(dict.fromkeys(e.source_id for e in events))
    wording = " ".join(e.sentence for e in events)
    kind = events[0].kind
    if kind == "alternatives":
        return Answer(wording, "uncertain", ids, "time_scoped_fact", 0.5)
    if kind in {"payment", "shift"} and len({e.value for e in events}) > 1:
        return Answer(wording, "contradiction", ids, "unresolved_contradiction", 0.0)
    return Answer(wording, "supported", ids, "event_sequence" if len(events) > 1 else kind, SUPPORTED)


def render(events: tuple[Event, ...]) -> Answer:
    """Generation seam for a proposed answer. Validation replays the evidence."""
    return canonical(events)


def source_matches(event: Event, source: Transcript) -> bool:
    """Check provenance and date anchors independently of the event parser."""
    recorded = source.timestamp.astimezone(LOCAL).date()
    if (event.source_id, event.subject, event.speaker, event.recorded) != (
            source.id, source.subject, source.speaker, recorded):
        return False
    try:
        stated = {calendar_date(m[0], recorded.year).date() for m in DATES.finditer(source.text)}
        used = {calendar_date(m[0], recorded.year).date() for m in DATES.finditer(event.sentence)}
    except (ValueError, OverflowError):
        return False
    if event.day not in stated | {recorded} or not used <= stated | {recorded}:
        return False
    # The recording date alone cannot establish a purchase, plan or duty date.
    if event.kind in {"payment", "plan", "relocation", "shift", "delivery"} and event.day not in stated:
        return False
    if event.kind in {"payment", "order", "preference", "conditional", "delivery", "plan",
                      "relocation", "sarcasm", "shift", "label"}:
        if not re.search(rf"(?<!\w){re.escape(source.speaker)}(?!\w)", event.sentence):
            return False
        if source.subject != source.speaker and source.subject not in event.sentence:
            return False
    return True


def compose(index: Indexes, records: dict[str, Transcript], query: str,
            year: int | None, cutoff: datetime, candidate: Answer | None) -> HistoricalResult:
    visible = {k: r for k, r in records.items() if r.timestamp <= cutoff}
    events = tuple(event for row in sorted(visible.values(), key=lambda r: (r.timestamp, r.id))
                   if (event := extract_event(row)))
    # Index the known actions and topics symmetrically. Rank with the original
    # question before selecting an event chain, without using answers as queries.
    terms = {k: document_terms(tokens(r.text), r.speaker, r.subject) for k, r in visible.items()}
    for event in events:
        terms[event.source_id].update(tokens(event.kind + " " + event.topic))
    view = RetrievalIndex(terms, {k: r.text for k, r in visible.items()}, index.retrieval.embed)
    ranked = fuse(view.dense(query), view.bm25(query))
    retrieved = tuple(hit.record_id for hit in ranked if hit.rrf > 0)
    # Check all known reports for disagreements even if retrieval missed one.
    selected = plan(query, events, year)
    if not selected:
        return HistoricalResult(abstain(), retrieved_ids=retrieved)
    if candidate is None:
        candidate = render(selected)

    # Re-derive each assertion after generation. A matching ID alone is insufficient.
    verified = []
    for event in selected:
        source = visible.get(event.source_id)
        if not source or event.source_id not in retrieved:
            return HistoricalResult(abstain())
        check = extract_event(source)
        if (check != event or not source_matches(event, source)
                or unsafe(event.speaker, event.subject, event.topic, event.value)
                or not re.fullmatch(r"[\w'-]+(?: [\w'-]+)*", event.speaker)):
            return HistoricalResult(abstain())
        verified.append(check)
    # Compare to the independently re-extracted sentences, never to a copy of
    # the generator output. Every requested part must have its own backing row.
    if tuple(verified) != plan(query, events, year):
        return HistoricalResult(abstain())
    expected = canonical(tuple(verified))
    if expected.answer != " ".join(e.sentence for e in verified):
        return HistoricalResult(abstain())
    answer = release(candidate, expected, permitted=visible, retrieved=retrieved)
    return HistoricalResult(answer, retrieved_ids=retrieved,
                            eligible_ids=tuple(expected.evidence_ids))


def compare_dates(index: Indexes, records: dict[str, Transcript], query: str,
                  year: int | None, known_at: datetime | None, candidate: Answer | None
                  ) -> HistoricalResult | None:
    """Expand a list of dates or independently dated questions into point queries."""
    text = " ".join(query.strip().rstrip("?").split())
    if len(DATES.findall(text)) < 2 or not re.search(r"\b(?:and|versus|vs)\b", text, re.I):
        return None
    parts = re.split(r"\s+and\s+(?=(?:what|where|which|how far)\b)", text, flags=re.I)
    if len(parts) == 1:
        match = re.fullmatch(rf"(.+? on )({DATE}(?:(?:, |,? (?:and|versus|vs) )(?:on )?{DATE})+)", text, re.I)
        if not match:
            return None
        parts = [match[1] + label for label in DATES.findall(match[2])]
    results = []
    for part in parts:
        if len(DATES.findall(part)) != 1:
            return None
        request = interpret(part, year=year, known_at=known_at)
        if not request:
            return None
        result = investigate(index, records, part, request)
        if result.answer.status != "supported":
            return HistoricalResult(abstain())
        results.append((request, result))
    ids = list(dict.fromkeys(key for _, r in results for key in r.answer.evidence_ids))
    retrieved = tuple(dict.fromkeys(key for _, r in results for key in r.retrieved_ids))
    lines = []
    for q, result in results:
        owner = "your" if q.subject == "user" else result.state.active[0].subject + "'s"
        lines.append(f"On {q.valid_at.date()}, {owner} {q.predicate} was {result.answer.answer}.")
    expected = Answer(" ".join(lines), "supported", ids, "event_sequence", SUPPORTED)
    answer = release(expected if candidate is None else candidate, expected,
                     permitted=records, retrieved=retrieved)
    return HistoricalResult(answer, retrieved_ids=retrieved, eligible_ids=tuple(ids))
