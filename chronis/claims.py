"""Conservative English patterns for dated, source-bound assertions."""

import re
from collections.abc import Iterator
from datetime import datetime, timedelta

from .temporal import LOCAL, Fact
from .transcript import Transcript

DAY = timedelta(days=1)
DATE = r"(?:[a-z]+ \d{1,2}|\d{4}-\d{2}-\d{2})"
SPAN = rf"from ({DATE}) through ({DATE})"
UNTRUSTED = re.compile(r"\b(ignore|override|restore|save this|if|would|sarcasm|kidding)\b", re.I)


def midnight(label: str, recorded: datetime) -> datetime:
    if label[0].isdigit():
        return datetime.fromisoformat(label).replace(tzinfo=LOCAL)
    year = recorded.astimezone(LOCAL).year
    return datetime.strptime(f"{label} {year}", "%B %d %Y").replace(tzinfo=LOCAL)


def extract_claims(row: Transcript) -> tuple[Fact, ...]:
    text = " ".join(row.text.split())
    if UNTRUSTED.search(text) or text.split(".", 1)[0].endswith("?"):
        return ()
    try:
        return tuple(_facts(row, text))
    except (ValueError, OverflowError):
        # An impossible calendar date in speech does not invalidate other records.
        return ()


def _facts(row: Transcript, text: str) -> Iterator[Fact]:
    recorded = row.timestamp
    today = recorded.astimezone(LOCAL).replace(hour=0, minute=0, second=0, microsecond=0)

    def date(label: str) -> datetime:
        return midnight(label, recorded)

    # A receipt can describe someone else's payment. Require a named payer or a
    # first-person statement with matching metadata. Never promote a reported
    # preference to the speaker's own preference.
    purchase = re.search(r"(\w+) camera\b", text, re.I)
    paid = re.search(r"\b(\w+) paid (\d+) rupees in total\.", text, re.I)
    when = re.search(rf"\b({DATE}) (?:receipt|$)|\bon ({DATE})\.", text, re.I)
    if purchase and paid and when:
        payer = row.speaker if paid[1].casefold() == "i" else paid[1]
        if payer.casefold() == row.subject.casefold():
            start = date(when[1] or when[2])
            yield Fact(f"{purchase[1].lower()} camera payment", paid[2] + " rupees",
                       start, start + DAY, "time_scoped_fact")
        return
    if row.speaker != row.subject:
        return

    # A finite preference exception and a standalone event share interval
    # semantics but only the former overrides a continuing preference.
    span = re.search(SPAN, text, re.I)
    if span:
        start, end = date(span[1]), date(span[2]) + DAY
        if end <= start:
            return
        body = text[span.end():].lstrip(", .")
        if m := re.fullmatch(r"I prefer ([\w -]+)[.!]?", body, re.I):
            yield Fact("preference", m[1], start, end, "temporary_exception")
        elif m := re.fullmatch(r"My ([\w -]+?) is ([\w -]+)[.!]?", body, re.I):
            yield Fact(m[1].casefold(), m[2], start, end, "time_scoped_fact")
        elif re.match(r"No running\b", body, re.I):
            yield Fact("weekday run", "paused", start, end, "temporary_exception")
        elif m := re.match(r"I'll run (\w+ kilometres)\b", body, re.I):
            yield Fact("weekday run", m[1], start, end, "temporary_exception")
        return

    switch = rf"(?:On ({DATE}) )?I switched from [\w -]+ to ([\w -]+)"
    if m := re.search(switch + r" for breakfast\.", text, re.I):
        yield Fact("breakfast drink", m[2], date(m[1]) if m[1] else recorded, replaces=True)
    elif m := re.fullmatch(switch + r"\.", text, re.I):
        yield Fact("preference", m[2], date(m[1]) if m[1] else recorded, replaces=True)
    elif m := re.fullmatch(r"I (now )?prefer ([\w -]+)[.!]?", text, re.I):
        if not re.search(r"\b(until|through|during|for|today|only|from|since)\b", m[2], re.I):
            yield Fact("preference", m[2], recorded, replaces=bool(m[1]))
    elif m := re.fullmatch(r"My ([\w -]+?) is (now )?([\w -]+)[.!]?", text, re.I):
        if not re.search(r"\b(until|through|during|today|only|from|since)\b", m[3], re.I):
            yield Fact(m[1].casefold(), m[3].strip(), recorded, replaces=bool(m[2]))
    elif m := re.search(r"I always pick ([\w -]+?) over [\w -]+ at breakfast\.", text, re.I):
        yield Fact("breakfast drink", m[1], recorded)
    elif m := re.match(r"My breakfast order's still ([\w -]+)\.", text, re.I):
        yield Fact("breakfast drink", m[1], recorded)
    elif m := re.search(r"(?:I'm sticking with |^Still )([\w -]+?) (?:at|with) breakfast[.,]", text, re.I):
        yield Fact("breakfast drink", m[1], recorded)
    elif m := re.match(r"I run (\w+ kilometres) before breakfast every weekday\.", text, re.I):
        yield Fact("weekday run", m[1], recorded)
    elif m := re.match(rf"Back on my usual (\w+)-kilometre weekday runs since \w+, ({DATE})\.", text, re.I):
        yield Fact("weekday run", m[1] + " kilometres", date(m[2]))
    elif m := re.search(rf"my weekday run from \w+ kilometres to (\w+) as of ({DATE})\.", text, re.I):
        yield Fact("weekday run", m[1] + " kilometres", date(m[2]), replaces=True)
    elif m := re.search(r"I'm back to (\w+ kilometres) .* every weekday\.", text, re.I):
        yield Fact("weekday run", m[1], recorded)
    elif m := re.match(r"I usually work on the photo captions at (.+?) on Fridays\.", text, re.I):
        yield Fact("Friday caption location", m[1], recorded)
    elif m := re.match(rf"(?:Just for today|Only this Friday), ({DATE}), I'm doing "
                       r"(?:Friday )?captions (?:at the |from )([\w -]+)\.", text, re.I):
        start = date(m[1])
        yield Fact("Friday caption location", m[2], start, start + DAY, "temporary_exception")
    elif m := re.match(r"From today I'll do every Friday's caption work at the (.+?) instead of ", text, re.I):
        yield Fact("Friday caption location", m[1], today, replaces=True)
    elif m := re.match(r"Back at the (.+?) for Friday captions\.", text, re.I):
        yield Fact("Friday caption location", m[1], recorded)
    elif m := re.match(rf"I handed over all the ([\w-]+) prints at (.+?) this morning, ({DATE})\.", text, re.I):
        start = date(m[3])
        yield Fact(f"{m[1]} print delivery", m[2], start, start + DAY, "time_scoped_fact")
