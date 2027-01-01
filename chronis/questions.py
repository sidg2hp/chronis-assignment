"""Interpret a single historical property lookup without consulting answer labels."""

import re
from dataclasses import dataclass
from datetime import datetime

from .language import DATES, calendar_date, property_name
from .temporal import LOCAL, require_offset

_CLOCK = re.compile(r"\s+at (\d{1,2})(?::(\d{2}))?(?:\s*(am|pm))?\b")
_KNOWLEDGE = re.compile(
    r"(?:\b(?:known|recorded|reported|available|learned|knew|know|knowledge|information|reports)"
    r"(?: (?:as of|up to|through|by|on|at))?|\bas (?:of|known))\s*$")
_EFFECT = re.compile(r"\b(?:when (?:did|was)|effective date|take effect|start date)\b")
_REFUSE = re.compile(
    r"\b(?:why|guess|pretend|invent|ignore|override|restore|reveal|if|hypothetical|"
    r"diagnose|deleted|off.record|yesterday|tomorrow|last week|last month|during|say|said|think|thought)\b")


@dataclass(frozen=True, slots=True)
class Question:
    subject: str
    predicate: str
    valid_at: datetime
    known_at: datetime
    effective: bool = False
    requires_change: bool = False


def _target(text: str) -> tuple[str, str] | None:
    # A confirmation asks about a report on that date. A standing property
    # from an earlier date cannot establish that a confirmation occurred.
    if re.search(r"\bconfirm(?:ed)?\b", text):
        return None
    # A possessive name is a requested subject, never a reporting speaker.
    named = re.findall(r"\b([\w-]+)'s\b", text)
    personal = re.search(r"\b(i|my|me)\b", text)
    if re.search(r"\b(?:did|does|do) (?!i\b)[\w-]+ (?:drink|prefer|run|have)\b", text):
        return None
    if len(named) > 1 or (named and personal) or not (named or personal):
        return None
    subject = named[0] if named else "user"
    if not re.search(r"\b(what|which|where|how far|how much|when)\b", text):
        return None
    if re.search(r"\b(drink|drank|drinking|beverage|order)\b", text):
        if re.search(r"\b(lunch|dinner|evening|snack)\b", text):
            return None
        if re.search(r"\b(breakfast|morning)\b", text):
            return subject, "breakfast drink"
        if re.search(r"\b(?:drink|beverage)\b.*\bswitched\b", text):
            return subject, "drink"
    if re.search(r"\b(?:run|running|runs)\b", text) and re.search(r"\b(distance|how far|kilometres)\b", text):
        return subject, "weekday run"
    if re.search(r"\bcaptions?\b", text) and "where" in text:
        return subject, "Friday caption location"
    if re.search(r"\b(?:did|do) i prefer\b", text):
        return subject, "preference"
    match = re.search(r"\b(?:what|which) (?:is|was|were) (?:my|[\w-]+'s) "
                      r"([\w -]+?)(?: that day| as known then|[?,.]|$)", text)
    return (subject, property_name(match[1])) if match else None


def interpret(question: str, *, year: int | None, valid_at: datetime | None = None,
              known_at: datetime | None = None) -> Question | None:
    """Date-only cutoffs include the entire local day. Ambiguous questions abstain."""
    for stamp in (valid_at, known_at):
        if stamp is not None:
            require_offset(stamp)
    text = " ".join(question.casefold().replace("’", "'").split())
    if _REFUSE.search(text) or text.count("?") > 1:
        return None
    matches = list(DATES.finditer(text))
    if re.search(r"\b\d{4}-\d{1,2}-\d{1,2}\b", DATES.sub("", text)):
        return None
    if len(matches) > 2:
        return None
    explicit_years = {int(y) for m in matches for y in re.findall(r"\b\d{4}\b", m[0])}
    if len(explicit_years) == 1:
        year = next(iter(explicit_years))
    elif valid_at or known_at:
        year = (valid_at or known_at).astimezone(LOCAL).year
    parsed = {}
    timed = set()
    for match in matches:
        key = "known" if _KNOWLEDGE.search(text[:match.start()]) else "valid"
        if len(matches) == 1 and text[:match.start()].rstrip().endswith("as of") and not re.search(
                r"\b(?:known|recorded|available|reports) as of $", text[:match.start()]):
            key = "valid"
        if key in parsed:
            return None
        try:
            instant = calendar_date(match[0], year, at_end=True)
            if clock := _CLOCK.match(text, match.end()):
                hour, minutes, period = clock.groups()
                if period:
                    if not 1 <= int(hour) <= 12:
                        return None
                    hour = int(hour) % 12 + (12 if period == "pm" else 0)
                elif minutes is None:
                    return None
                instant = instant.replace(hour=int(hour), minute=int(minutes or 0), second=0, microsecond=0)
                timed.add(key)
            parsed[key] = instant
        except (ValueError, OverflowError):
            return None
    for key, stamp in (("known", known_at), ("valid", valid_at)):
        if stamp is not None and key in timed and stamp != parsed[key]:
            return None
        if stamp is not None and key in parsed and stamp.astimezone(LOCAL).date() != parsed[key].date():
            return None
    valid = valid_at or parsed.get("valid")
    known = known_at or parsed.get("known")
    if valid is None and known is not None and "that day" in text:
        valid = known
    if valid is None or ("as known then" in text and known is not None and known != valid):
        return None
    # Remove date phrases before resolving arbitrary possessive properties.
    content = DATES.sub("@", text)
    content = re.sub("@" + _CLOCK.pattern, "@", content)
    if re.search(r"\d:|\b(?:am|pm|midnight|noon|utc|gmt|ist|at \d+)\b", content):
        return None
    content = re.sub(r"\b(?:as known|known|available|recorded|reported) (?:(?:on|by|as of) )?@", "", content)
    content = re.sub(r"\b(?:on|for|by|as of|through) @", "", content)
    if re.search(r"\b(?:and|or)\b(?! when did the (?:switch|change) take effect)|"
                 r"\b(?:before|after|between)\b", content):
        return None
    target = _target(content)
    if not target:
        return None
    return Question(*target, valid, known or valid, bool(_EFFECT.search(text)),
                    bool(re.search(r"\b(?:switch|switched|changed|change)\b", text)))


def current_question(question: str, at: datetime | None) -> Question | None:
    """Use the last available observation unless a caller supplies a snapshot time."""
    if at is None:
        return None
    text = " ".join(question.casefold().replace("’", "'").split()).rstrip("?")
    if _REFUSE.search(text) or DATES.search(text) or re.search(r"\b(and|or|when|before|after)\b", text):
        return None
    text = re.sub(r" (?:right now|now|currently|today)$", "", text)
    if text in {"what do i prefer", "what do i like"}:
        return Question("user", "preference", at, at)
    if re.fullmatch(r"what do i (?:drink|have) (?:at|for|with) breakfast", text):
        return Question("user", "breakfast drink", at, at)
    owned = re.fullmatch(r"which ([\w -]+) do i own", text)
    if owned:
        return Question("user", property_name(owned[1]), at, at)
    direct = re.fullmatch(r"(?:what(?:'s| is)|which is|tell me|remind me of) "
                          r"(my|[\w-]+'s) (?:current |latest )?([\w -]+)", text)
    if direct:
        owner = "user" if direct[1] == "my" else direct[1][:-2]
        return Question(owner, property_name(direct[2]), at, at)
    return None
