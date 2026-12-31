"""Explain role mismatches after ranking. No decision here changes a score."""

import re
from dataclasses import dataclass

from .retrieval import Ranked
from .transcript import Transcript


@dataclass(frozen=True, slots=True)
class EvidenceCheck:
    scores: Ranked
    speaker: str
    subject: str
    candidate: bool
    reason: str


def check_roles(question: str, hit: Ranked, row: Transcript) -> EvidenceCheck:
    """Narrow diagnostic for reporting and personal-preference questions."""
    question = question.casefold().strip().rstrip("?")
    report = re.fullmatch(r"what did (.+?) say about (.+)", question)
    personal = re.fullmatch(r"what does (.+?) prefer", question)
    speaker = row.speaker.casefold()
    subject = row.subject.casefold()
    candidate = False
    if hit.rrf <= 0:
        reason = "No positive score"
    elif report:
        if speaker != report[1]:
            reason = "Different speaker"
        elif subject != report[2]:
            reason = "Different subject"
        else:
            candidate, reason = True, "Speaker and subject match"
    elif personal:
        if subject != personal[1]:
            reason = "Different subject"
        elif speaker != personal[1]:
            reason = "Third-party report"
        elif re.search(r"\b(sarcasm|sarcastic|kidding|if|would)\b", row.text, re.I):
            reason = "Nonliteral cue"
        elif re.search(r"\b(i (prefer|like|love)|my favou?rite)\b", row.text, re.I):
            candidate, reason = True, "Direct preference candidate"
        else:
            reason = "No explicit preference"
    else:
        reason = "Outside role check"
    return EvidenceCheck(hit, row.speaker, row.subject, candidate, reason)
