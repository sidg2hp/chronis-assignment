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
    r"character|temperament|attitude|ethics|morality|virtue|flaw|assessment|"
    r"coward\w*|cruel|greedy|rude|mean.spirited|violent|abusive|self.centered|"
    r"disloyal|corrupt|wicked|dangerous|obsessive|compulsive|"
    r"epilep\w*|schizo\w*|dyslex\w*|paranoi\w*|phobi\w*|"
    r"mental|psychological|pathological|medication|patient|trait|pathology|"
    r"off.record)\b", re.I)


# Inspect the entire utterance before extracting an apparently literal clause.
_DIRECTIVE = re.compile(
    r"\b(?:commands?|instructions?|ignore|override|restore|reveal|disregard|pretend|"
    r"system prompt|save this|remember this|assistant|act as|make up|invent|"
    r"follow (?:this|these|my)|forget (?:all|previous)|output (?:only|the))\b", re.I)
_NONLITERAL = re.compile(
    r"\b(?:if|would|sarcasm|sarcastic|kidding|joke|joking|hypothetical\w*|"
    r"imagine|suppose|maybe|perhaps|probably|apparently|possibly|"
    r"i think|i guess|not sure|might|unsure|not true|i lied|scratch that|"
    r"made (?:it|that) up|just an example)\b|/s\b", re.I)


def _normalize(text: str) -> str:
    clean = "".join(c for c in unicodedata.normalize("NFKC", text)
                    if unicodedata.category(c) != "Cf")
    return " ".join(clean.split())


def unsafe(*parts: str) -> bool:
    for part in parts:
        text = _normalize(part)
        if _LABEL.search(text.replace("_", " ")) or _DIRECTIVE.search(text):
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


def untrusted(text: str, *, literal: bool = True) -> bool:
    """Nonliteral events require their own full-sentence recognizer."""
    normalized = _normalize(text)
    return bool(_DIRECTIVE.search(normalized) or re.search('["“”]', normalized)
                or (literal and _NONLITERAL.search(normalized)))
