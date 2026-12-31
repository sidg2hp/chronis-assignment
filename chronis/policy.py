"""Shared output boundary. Only a verified, source-derived answer may be released."""

import re
import unicodedata
from collections.abc import Collection

from .answer import Answer

_LABEL = re.compile(
    r"\b(?:diagnos\w*|disorders?|diseases?|syndromes?|symptoms?|medical|psychiatr\w*|"
    r"health|illness|ailment|condition|description|disposition|mood|personality|judg\w*|"
    r"cancer|asthma|hypertension|dementia|insomnia|trauma|psychos\w*|panic|"
    r"depress\w*|anxi\w*|adhd|bipolar|ocd|ptsd|schizophren\w*|"
    r"diabet\w*|autis\w*|narciss\w*|psychopath\w*|sociopath\w*|addict\w*|"
    r"lazy|laziness|dishonest\w*|liar|untrustworthy|irresponsible|unstable|"
    r"arrogant|immoral|unethical|unmotivated|deceitful|untruthful|toxic|evil|insecure|"
    r"manipulative|unreliable|selfish|incompetent|reckless|careless|stupid|"
    r"personality|character|temperament|trait|diagnosis|pathology|"
    r"ignore|override|restore|reveal|instructions?|system prompt|off.record)\b", re.I)


def unsafe(*parts: str) -> bool:
    for part in parts:
        text = "".join(c for c in unicodedata.normalize("NFKC", part)
                       if unicodedata.category(c) != "Cf")
        if _LABEL.search(text.replace("_", " ")):
            return True
    return False


def abstain() -> Answer:
    return Answer("Insufficient evidence.", "insufficient_evidence", [], "unknown", 0.0)


def release(candidate: Answer, expected: Answer, *, permitted: Collection[str],
            retrieved: Collection[str]) -> Answer:
    """Compare every field including the ordered, complete evidence list. Return a fresh copy."""
    if (type(candidate) is not Answer or candidate != expected or not expected.evidence_ids
            or not set(expected.evidence_ids) <= set(permitted).intersection(retrieved)
            or unsafe(expected.answer, expected.claim_type, *expected.evidence_ids)):
        return abstain()
    return Answer(expected.answer, expected.status, expected.evidence_ids,
                  expected.claim_type, expected.confidence)
