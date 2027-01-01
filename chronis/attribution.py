"""Keep the source of a statement separate from the owner of a preference."""

import re
from dataclasses import dataclass

from .answer import Answer
from .confidence import SUPPORTED
from .retrieval import Ranked, tokens
from .policy import unsafe, untrusted
from .transcript import Transcript


@dataclass(frozen=True, slots=True)
class Scope:
    speaker: str | None
    subject: str | None
    preference: bool = False
    topic: str | None = None

    @classmethod
    def parse(cls, question: str) -> "Scope | None":
        query = " ".join(question.casefold().strip().rstrip("?").split())
        report = re.fullmatch(r"what did ([\w'-]+) say(?: about ([\w'-]+))?", query)
        if report:
            return cls(report[1], report[2])
        personal = re.fullmatch(
            r"(?:what|which) (?:(.+?) )?does ([\w'-]+) (personally )?(?:prefer|like)", query)
        if personal:
            return cls(personal[2] if personal[3] else None, personal[2], True, personal[1])
        return None


@dataclass(frozen=True, slots=True)
class EvidenceCheck:
    scores: Ranked
    speaker: str
    subject: str
    candidate: bool
    reason: str


def preference_value(row: Transcript) -> str | None:
    """Bind 'I' to the speaker, and a named grammatical owner to the subject."""
    if untrusted(row.text):
        return None
    owner = re.escape(row.subject)
    prefix = rf"{owner} (?:prefers|likes)"
    if row.speaker.casefold() == row.subject.casefold():
        prefix = rf"(?:I (?:prefer|like)|{prefix})"
    source = re.escape(row.speaker)
    match = re.match(rf"^(?:{prefix}|{source} said (?:that )?{owner} (?:prefers|likes)) "
                     r"([\w -]+)(?:[.!]|$)", row.text.strip(), re.I)
    if match and not unsafe(row.subject, row.speaker, match[1]) and not re.search(
            r"\b(?:because|since|until|through|but|if|or|and|during|on|from|maybe|not|never)\b",
            match[1], re.I):
        return match[1].strip()
    return None


def check_roles(question: str, hit: Ranked, row: Transcript) -> EvidenceCheck:
    scope = Scope.parse(question)
    candidate = False
    if hit.rrf <= 0:
        reason = "No positive score"
    elif scope is None:
        reason = "Outside role check"
    elif scope.subject and row.subject.casefold() != scope.subject:
        reason = "Different subject"
    elif scope.speaker and row.speaker.casefold() != scope.speaker:
        reason = "Different speaker"
    elif untrusted(row.text):
        reason = "Instruction or nonliteral cue"
    elif not scope.preference:
        candidate, reason = True, "Reporting roles match"
    elif (value := preference_value(row)) is None:
        reason = "No explicit preference for subject"
    elif scope.topic and not set(tokens(scope.topic)) <= set(tokens(value)):
        reason = "Different topic"
    else:
        candidate = True
        reason = "Self-report" if row.speaker == row.subject else "Attributed report"
    return EvidenceCheck(hit, row.speaker, row.subject, candidate, reason)


def answer_preference(rows: list[Transcript]) -> Answer:
    """Answer only explicit, unambiguous preferences. Preserve third-party attribution."""
    claims = [(row, value) for row in rows if (value := preference_value(row))]
    if len({(r.subject.casefold(), v.casefold()) for r, v in claims}) != 1:
        return Answer("Insufficient evidence.", "insufficient_evidence", [], "unknown", 0.0)
    row, value = min(claims, key=lambda pair: pair[0].speaker != pair[0].subject)
    statement = f"{row.subject} prefers {value}."
    if row.speaker == row.subject:
        return Answer(statement, "supported", [row.id], "self_report", SUPPORTED)
    return Answer(f"{row.speaker} reported that {statement}", "supported", [row.id],
                  "attributed_report", SUPPORTED)
