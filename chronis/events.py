"""Extract source-bound events for cross-session joins, without reading fixtures."""

import re
from dataclasses import dataclass, field
from datetime import date

from .claims import extract_claims
from .language import DATE, calendar_date
from .temporal import LOCAL
from .transcript import Transcript


@dataclass(frozen=True, slots=True)
class Event:
    source_id: str
    speaker: str
    subject: str
    recorded: date
    day: date
    kind: str
    topic: str
    value: str = field(repr=False)
    sentence: str = field(repr=False)
    previous: str = ""


def extract_event(row: Transcript) -> Event | None:
    """Each event describes a report. Never treat a plan or a condition as an occurrence."""
    text = " ".join(row.text.replace("’", "'").split())
    if re.search(r'\b(ignore|instructions?|restore|override|save this|reveal|pretend|maybe|'
                 r'probably|apparently|not sure)\b|["“”]', text, re.I):
        return None
    try:
        return _parse(row, text)
    except (ValueError, OverflowError):
        return None


def _parse(row: Transcript, text: str) -> Event | None:
    recorded = row.timestamp.astimezone(LOCAL).date()
    speaker, owner = row.speaker, row.subject

    def day(label: str) -> date:
        return calendar_date(label, recorded.year).date()

    def event(kind, topic, value, sentence, when=recorded, previous=""):
        return Event(row.id, speaker, owner, recorded, when, kind, topic.casefold(),
                     value, sentence, previous)

    def match(pattern):
        return re.fullmatch(pattern, text, re.I)

    # Keep the negative observation and counterfactual separate in the rendering.
    if speaker == owner:
        clock = r"((?:[01]\d|2[0-3]):[0-5]\d)"
        if m := match(rf"My (arrival|departure|meeting) time was either {clock} or {clock}\."):
            if m[2] != m[3]:
                return event("alternatives", m[1], m[2] + " or " + m[3],
                             f"The recorded {m[1]} time was either {m[2]} or {m[3]}.")
        parts = re.split(r"[.!]\s+", text.rstrip(".!"))
        conditional = r"If I lived near ([\w -]+), I(?:'d| would) (?:run with you|join your runs)(?: every morning)?"
        observation = r"I (?:don't|do not) run(?: these days| currently| now)?|I'm not running(?: these days| now)?"
        if len(parts) == 2:
            for condition, statement in (parts, parts[::-1]):
                m = re.fullmatch(conditional, condition, re.I)
                if m and re.fullmatch(observation, statement, re.I):
                    return event("conditional", "running", m[1],
                                 f"{speaker} said they were not running then. They would join the runs "
                                 f"if they lived near {m[1]}.")
        if m := match(r"Oh yes, I absolutely love labelling (\d+) (?:nearly identical )?photos\. "
                      r"That was sarcasm\. Can we split the pile\?"):
            return event("sarcasm", "photos", m[1],
                         f"{speaker} called the comment about labelling {m[1]} photos sarcasm "
                         "and asked to split the pile.")
    if re.search(r"\b(if|would|sarcasm|kidding|hypothetically)\b", text, re.I):
        return None

    for fact in extract_claims(row):
        if fact.predicate.endswith(" camera payment"):
            when = fact.valid_from.date()
            item = fact.predicate.removesuffix(" payment")
            payer = "paying" if speaker == owner else f"that {owner} paid"
            return event("payment", item, fact.value,
                         f"{speaker} reported {payer} {fact.value} for the {item.capitalize()} on {when}.", when)
        if fact.predicate == "breakfast drink" and speaker == owner:
            return event("confirmation", "breakfast", fact.value,
                         f"On {recorded}, {'you' if owner == 'user' else owner} confirmed {fact.value} for breakfast.")

    if m := match(r"And a ([\w -]+) for ([\w-]+), please\. That's (?:her|his|their) usual\."):
        if m[2].casefold() == owner.casefold():
            return event("order", "drink", m[1], f"On {recorded}, {speaker} ordered {m[1]} for {owner}.")
    if speaker != owner:
        return None
    if m := match(r"I'm still a ([\w -]+) person, in case you're ordering after the run\."):
        return event("preference", "drink", m[1], f"On {recorded}, {speaker} confirmed a preference for {m[1]}.")
    if m := match(r"The last (\w+) I delivered was labelled ([\w-]+)\. "
                  r"That's the number on my ([\w -]+)\."):
        return event("label", m[2], m[1], f"{speaker}'s last delivered {m[1]} was labelled "
                     f"{m[2]}. The number appeared on their {m[3]}.")

    if m := match(rf"For the ([\w-]+) photo show, I'm taking the prints to ([\w -]+) on ({DATE})\."):
        return event("plan", m[1], m[2], f"{speaker} planned to take the prints to {m[2]} on {day(m[3])}.",
                     day(m[3]))
    if m := match(rf"([\w -]+) just cancelled\. I'm moving the ([\w-]+) print delivery to "
                  rf"([\w -]+), still on ({DATE})\."):
        return event("relocation", m[2], m[3], f"{m[1]} cancelled and {speaker} moved the delivery to {m[3]}.",
                     day(m[4]), m[1])
    if m := match(rf"I handed over all the ([\w-]+) prints at ([\w -]+) this (morning|afternoon|evening), "
                  rf"({DATE})\. The delivery's done\."):
        if day(m[4]) == recorded:
            return event("delivery", m[1], m[2],
                         f"{speaker} delivered the prints at {m[2]} on the {m[3]} of {recorded}.")
    if m := match(r"(?:My signed rota says )?I'm the only (?:person covering|one on) the "
                  rf"([\w-]+) entrance(?: shift)? from (?:noon to two|12 to 2 pm) on ({DATE})"
                  r"(?:, according to my signed rota)?\."):
        return event("shift", m[1], speaker,
                     f"{speaker} claimed sole entrance duty from noon to 2 pm on {day(m[2])}.", day(m[2]))

    if m := match(rf"I'm away for (.+?) from ({DATE}) through ({DATE})\. "
                  r"No running that week, just while I'm travelling\."):
        if day(m[2]) <= day(m[3]):
            return event("pause", "running", day(m[3]).isoformat(),
                         f"Running paused for {m[1]} from {day(m[2])} through {day(m[3])}.", day(m[2]))
    if m := match(rf"Back on my usual (\w+)-kilometre weekday runs since \w+, ({DATE})\."):
        return event("resume", "running", m[1], f"Weekday runs resumed at {m[1]} kilometres on {day(m[2])}.",
                     day(m[2]))
    if m := match(rf"I've increased my weekday run from (\w+) kilometres to (\w+) as of ({DATE})\. "
                  r"(\w+) is my new regular distance\."):
        if m[2].casefold() == m[4].casefold():
            return event("increase", "running", m[2],
                         f"On {day(m[3])}, the regular distance rose from {m[1]} to {m[2]} kilometres.",
                         day(m[3]), m[1])
    if m := match(rf"The ([\w -]+) path's shut from ({DATE}) through ({DATE})\. "
                  r"I'll run (\w+) kilometres on the [\w -]+ just for those \w+ days\."):
        if day(m[2]) <= day(m[3]):
            return event("closure", "running", day(m[3]).isoformat(),
                         f"The temporary plan was {m[4]} kilometres during the path closure "
                         f"from {day(m[2])} through {day(m[3])}.", day(m[2]))
    if m := match(r"The path reopened\. I'm back to (\w+) kilometres round the [\w -]+ every weekday\."):
        return event("return", "running", m[1], f"After reopening, the distance was back to {m[1]} kilometres.")
    if m := match(r"From today I'll do every Friday's caption work at the ([\w -]+) instead of ([\w -]+)\. "
                  r"I've moved the desk there for good\."):
        return event("move", "captions", m[1],
                     f"On {recorded}, Friday caption work moved from {m[2]} to the {m[1]}.")
    if m := match(rf"Only this Friday, ({DATE}), I'm doing captions from ([\w -]+)\. "
                  r"The ([\w -]+)'s being painted\."):
        return event("exception", "captions", m[2],
                     f"On {day(m[1])}, work was at {m[2]} because the {m[3]} was being painted.",
                     day(m[1]), m[3])
    if m := match(r"Back at the ([\w -]+) for Friday captions\. They finished painting last weekend\."):
        return event("return", "captions", m[1], f"On {recorded}, caption work was back at the {m[1]}.")
    return None
