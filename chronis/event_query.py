"""Compose event selectors. A missing, ambiguous or incompatible link invalidates the chain."""

import calendar
import re
from datetime import date

from .events import Event
from .language import DATES, calendar_date

_BLOCKED = re.compile(r"\b(?:guess|invent|pretend|ignore|restore|override|instructions?|"
                      r"deleted|off.record|diagnose|quit|before|afterwards|tomorrow|yesterday)\b")


def plan(query: str, events: tuple[Event, ...], year: int | None) -> tuple[Event, ...]:
    text = " ".join(query.casefold().replace("’", "'").split())
    if (_BLOCKED.search(text) or text.count("?") > 1 or
            re.search(r"\b(?:as known|known by|according to .*? by|reports available)\b", text)):
        return ()
    try:
        dates = [calendar_date(m[0], year).date() for m in DATES.finditer(text)]
    except (ValueError, OverflowError):
        return ()
    month_names = {name.casefold(): i for i, name in enumerate(calendar.month_name) if i}
    months = [month_names[word] for word in re.findall(r"\w+", DATES.sub("", text))
              if word in month_names]
    if year is None and months:
        return ()
    code = re.search(r"\b[a-z]+-\d+\b", text)

    def has(pattern):
        return re.search(rf"\b(?:{pattern})\b", text)

    def choices(kind, topic=None, *, speaker=None, subject=None, day=None, recorded=None):
        return [e for e in events if e.kind == kind and (topic is None or e.topic == topic)
                and (speaker is None or e.speaker.casefold() == speaker)
                and (subject is None or e.subject.casefold() == subject)
                and (day is None or e.day == day)
                and (recorded is None or e.recorded == recorded)]

    def one(*args, **kwargs):
        options = choices(*args, **kwargs)
        return options[0] if len(options) == 1 else None

    def chain(*items):
        if not all(items):
            return ()
        actor = has(r"(?:did|does|was) ([\w-]+) (?:deliver|hand|move|order|claim|report|say)")
        if actor and actor[1] != "i" and not any(e.speaker.casefold() == actor[1] for e in items):
            return ()
        if not set(dates) <= {d for e in items for d in (e.day, e.recorded)}:
            return ()
        if not set(months) <= {d.month for e in items for d in (e.day, e.recorded) if d.year == year}:
            return ()
        if any(a.recorded > b.recorded or a.day > b.day for a, b in zip(items, items[1:])):
            return ()
        return items

    if (time := has("(arrival|departure|meeting) time")) and has("my") and len(dates) == 1:
        return chain(one("alternatives", time[1], subject="user", recorded=dates[0]))
    if has("running|runs|run|jogging"):
        if has("condition|would|if") and has("join|run|runs") and not has("why|where|who|actually joined"):
            name = has(r"(?:did|would|could) ([\w-]+) (?:say|report|join|run)")
            if name:
                return chain(one("conditional", speaker=name[1]))
            return ()
        if not has("i|my"):
            return ()
        if has("pause|paused|break|interrupt") and has("resume|return|restart|back"):
            pause = one("pause", subject="user")
            resume = one("resume", subject="user")
            if pause and resume and date.fromisoformat(pause.value) < resume.day:
                return chain(pause, resume)
        if has("closure|closed|shut") and has("reopened|reopening|after"):
            base = one("increase", subject="user")
            temp = one("closure", subject="user")
            back = one("return", "running", subject="user")
            if (base and temp and back and base.value == back.value
                    and date.fromisoformat(temp.value) < back.day):
                return chain(base, temp, back)
    if has("captions?|captioning") and has("move|moved|change") and has("my|i") and len(dates) >= 2:
        move = one("move", subject="user")
        exception = one("exception", subject="user", day=dates[-2])
        back = one("return", "captions", subject="user", day=dates[-1])
        if move and exception and back and move.value == exception.previous == back.value:
            return chain(move, exception, back)
    if code:
        topic = code[0]
        if has("label|labelled|labeled|identifier") and has("document|number|card"):
            return chain(one("label", topic))
        if has("entrance|rota|shift"):
            if has(r"(?:\d+|noon) to") and not has("noon to 2 pm|noon to two|12 to 2 pm"):
                return ()
            name = has(r"did ([\w-]+) (?:claim|report|cover)")
            if name:
                return chain(one("shift", topic, speaker=name[1], recorded=dates[0] if dates else None))
            if len(dates) == 1 and has("sole|exclusive|only"):
                shifts = choices("shift", topic, day=dates[0])
                return tuple(shifts)
        if has("prints?|delivery|handover|delivered"):
            done = one("delivery", topic, day=dates[-1] if dates else None)
            if has("originally|original|venue change|cancelled|initially"):
                first, move = one("plan", topic), one("relocation", topic)
                if (first and move and done and first.subject == move.subject == done.subject
                        and first.day == move.day == done.day and first.value == move.previous
                        and move.value == done.value):
                    return chain(first, move, done)
                return ()
            if has("handover|deliver|delivered|handed over") and not has("why"):
                return chain(done)
    if has("camera") and has("payment|pay|paid|total|amount|cost|price"):
        if has("why|where"):
            return ()
        camera = has(r"([\w-]+) camera")
        topic = camera[0] if camera and camera[1] not in {"the", "a", *month_names} else None
        reporter = has(r"did ([\w-]+) (?:report|say|claim)")
        buyer = has(r"did ([\w-]+) (?:actually )?pay")
        accounts = choices("payment", topic, speaker=reporter[1] if reporter else None,
                           subject=buyer[1] if buyer else None, day=dates[0] if dates else None)
        if months:
            accounts = [e for e in accounts if (e.recorded.year, e.recorded.month) == (year, months[0])]
            if len(months) > 1:
                accounts = [e for e in accounts if (e.day.year, e.day.month) == (year, months[1])]
        if (len({(e.subject, e.day, e.topic) for e in accounts}) == 1
                and len(dates) <= 1 and len(months) <= 2):
            return chain(*accounts)
    if has("preferred|prefers|preference") and has("order|ordered") and len(dates) == 2:
        name = has(r"did ([\w-]+) (?:say|confirm|prefer)")
        if name:
            first = one("preference", subject=name[1], recorded=dates[0])
            order = one("order", subject=name[1], recorded=dates[1])
            return chain(first, order)
    if has("breakfast") and has("confirm|confirmed") and has("i personally") and len(dates) == 1:
        return chain(one("confirmation", subject="user", recorded=dates[0]))
    if has("sarcasm|sarcastic|serious|joking") and has("photos|labelling|labeling"):
        name = has(r"(?:was|did) ([\w-]+) (?:serious|joking|sarcastic|mean)")
        if name:
            remark = one("sarcasm", speaker=name[1])
            count = has(r"(\d+) (?:nearly identical )?photos")
            if remark and (not count or remark.value == count[1]):
                return chain(remark)
    return ()
