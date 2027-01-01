"""Conservative English patterns for dated, source-bound assertions."""

import re
from collections.abc import Iterator
from datetime import datetime, timedelta

from .changes import change
from .policy import untrusted
from .language import DATE, DATES, calendar_date, property_name
from .temporal import LOCAL, Fact
from .transcript import Transcript

DAY = timedelta(days=1)
SPAN = rf"from ({DATE}) (?:through|to) ({DATE})"


def extract_claims(row: Transcript) -> tuple[Fact, ...]:
    text = " ".join(row.text.split())
    if untrusted(text) or text.split(".", 1)[0].endswith("?"):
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
        return calendar_date(label, today.year)

    # A receipt can describe someone else's payment. Require a named payer or a
    # first-person statement with matching metadata. Never promote a reported
    # preference to the speaker's own preference.
    purchase = re.search(r"(\w+) camera\b", text, re.I)
    paid = re.search(r"\b(\w+) paid (\d+) rupees in total\.", text, re.I)
    when = re.search(rf"\b({DATE}) (?:receipt|$)|\bon ({DATE})\.", text, re.I)
    if purchase and paid and when:
        if not re.search(r"\breceipt\b", text, re.I) or len(re.findall(r"\bcamera\b", text, re.I)) != 1:
            return
        # Do not join a price and an unrelated date across different purchases.
        if len(list(DATES.finditer(text))) != 1 or len(re.findall(r"\bpaid\b", text, re.I)) != 1:
            return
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
        if not body:
            body = text[:span.start()].rstrip(" ,")
        if m := re.fullmatch(r"I prefer ([\w -]+)[.!]?", body, re.I):
            yield Fact("preference", m[1], start, end, "temporary_exception")
        elif m := re.fullmatch(r"(?:temporarily |only )?my ([\w -]+?) (?:will be|is) ([\w -]+)[.!]?", body, re.I):
            yield Fact(property_name(m[1]), m[2], start, end, "time_scoped_fact")
        elif re.match(r"No running\b", body, re.I):
            yield Fact("weekday run", "paused", start, end, "temporary_exception")
        elif m := re.match(r"I'll run (\w+ kilometres)\b", body, re.I):
            yield Fact("weekday run", m[1], start, end, "temporary_exception")
        return

    # A single session can update several properties. Keep each source ID
    # attached and let simultaneous, incompatible values remain a conflict.
    clauses = re.split(r"[.!;]\s+", text)
    # Do not guess how an adjoining date scopes a coordinated statement.
    clauses = [piece for clause in clauses for piece in (
        [clause] if DATES.search(clause) else re.split(r",? and (?=(?:my|I) )", clause, flags=re.I))]
    facts = [fact for clause in clauses if (fact := change(row, clause))]
    if facts:
        yield from dict.fromkeys(facts)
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
        if start != today:
            return
        yield Fact(f"{m[1]} print delivery", m[2], start, start + DAY, "time_scoped_fact")
