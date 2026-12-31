"""Retrieve permitted, known evidence and validate historical answers."""

from dataclasses import dataclass

from .answer import Answer
from .indexes import Indexes
from .questions import Question
from .retrieval import RetrievalIndex, document_terms, fuse, tokens
from .temporal import Resolution, resolve
from .transcript import Transcript
from .validator import abstain, generate, validate, verify_sources


@dataclass(frozen=True, slots=True)
class HistoricalResult:
    answer: Answer
    state: Resolution | None = None
    retrieved_ids: tuple[str, ...] = ()
    eligible_ids: tuple[str, ...] = ()


def lookup(index: Indexes, question: Question) -> Resolution | None:
    """Disambiguate a property against only the history visible at the requested cutoff."""
    subjects = [key for key, rows in index.claims.items()
                if key.casefold() == question.subject.casefold()
                and any(c.recorded_at <= question.known_at for c in rows)]
    if len(subjects) != 1:
        return None
    claims = index.claims[subjects[0]]
    names = {c.predicate for c in claims if c.recorded_at <= question.known_at
             and (c.predicate.casefold() == question.predicate.casefold()
                  or (question.predicate == "drink" and c.predicate.endswith(" drink")))}
    if len(names) != 1:
        return None
    state = resolve(claims, next(iter(names)), question.valid_at, question.known_at)
    if question.requires_change and not any(c.replaces for c in state.active):
        return None
    return state


def investigate(index: Indexes, records: dict[str, Transcript], query: str,
                question: Question | None, candidate: Answer | None = None) -> HistoricalResult:
    if question is None:
        return HistoricalResult(abstain())
    state = lookup(index, question)
    if not state or not state.active:
        return HistoricalResult(abstain(), state)

    # Refit both signals on the cutoff snapshot. Predicate terms let a paraphrase
    # match the same historical property even when no literal name appears.
    visible = {key: row for key, row in records.items() if row.timestamp <= question.known_at}
    terms, texts = {}, {}
    for key, row in visible.items():
        terms[key] = document_terms(tokens(row.text), row.speaker, row.subject)
        texts[key] = row.text
    for group in index.claims.values():
        for claim in group:
            if claim.source_id in terms:
                terms[claim.source_id].update(tokens(claim.predicate))
    view = RetrievalIndex(terms, texts, index.retrieval.embed)
    search = query + " " + state.active[0].predicate
    ranked = fuse(view.dense(search), view.bm25(search))
    retrieved = tuple(h.record_id for h in ranked if h.rrf > 0)
    eligible = tuple(dict.fromkeys(c.source_id for c in state.active if c.source_id in retrieved))
    if candidate is None:
        candidate = generate(state, question.effective)
    if not verify_sources(state, visible, question.subject, state.active[0].predicate):
        return HistoricalResult(abstain())
    answer = validate(candidate, state, permitted=visible, retrieved=retrieved,
                      include_date=question.effective)
    return HistoricalResult(answer, state, retrieved, eligible)
