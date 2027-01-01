"""Parse independent date, topic, action and value slots in self-reports."""

import re

from .language import DATE, DATES, calendar_date, property_name
from .temporal import LOCAL, Fact
from .transcript import Transcript

_MODIFIER = rf"(?:as of|effective(?: from)?|starting(?: on)?|since|on|from|beginning) (?:the )?({DATE})\b"
_MEAL = r"(?:at|for|with) breakfast"
_UNCERTAIN = re.compile(
    r"\b(?:maybe|might|could|should|probably|possibly|hypothetically|apparently|"
    r"never|not|only|until|unless|tomorrow|yesterday|last|next|temporarily|instead)\b", re.I)
_VALUE = r"[\w-]+(?: [\w-]+){0,6}"


def change(row: Transcript, text: str) -> Fact | None:
    """Recognize an explicit replacement without guessing an unmentioned start date."""
    for clause in re.split(r"[.!]\s+", text.replace("’", "'")):
        clause = clause.rstrip(".!").strip()
        clause = re.sub(r"\bI['’]ve (switched|changed|replaced)\b", r"I \1", clause, flags=re.I)
        clause = re.sub(r"\bI (now )?go with\b", r"I \1prefer", clause, flags=re.I)
        clause = re.sub(r"^My ([\w -]+?)'s (now )?", r"My \1 is \2", clause, flags=re.I)
        if not re.search(r"\b(?:switched|changed|replaced|started|prefer|like|"
                         r"having|drinking|drink|beverage|order|is)\b", clause, re.I):
            continue
        if _UNCERTAIN.search(clause) or any(mark in clause for mark in ('"', "?", "“", "”")):
            continue
        dates = list(DATES.finditer(clause))
        modifier = re.search(rf"\b{_MODIFIER}", clause, re.I)
        start = row.timestamp
        if dates:
            if len(dates) != 1 or not modifier:
                continue
            start = calendar_date(modifier[1], row.timestamp.astimezone(LOCAL).year)
            clause = (clause[:modifier.start()].strip(" ,") + " " +
                      clause[modifier.end():].strip(" ,")).strip()
        # Move the meal context out of the value, wherever the speaker put it.
        meal = re.search(rf"\b{_MEAL}\b", clause, re.I)
        if meal:
            clause = (clause[:meal.start()].strip(" ,") + " " +
                      clause[meal.end():].strip(" ,")).strip()
        key = "breakfast drink" if meal else "preference"
        replaced = True
        if m := re.fullmatch(rf"I (?:have |now )?(?:switched|changed)"
                             rf"(?: from {_VALUE})? to ({_VALUE})", clause, re.I):
            value = m[1]
        elif m := re.fullmatch(rf"I replaced {_VALUE} with ({_VALUE})", clause, re.I):
            value = m[1]
        elif m := re.fullmatch(rf"I (?:changed|switched) my ([\w -]+?) (?:from {_VALUE} )?to ({_VALUE})",
                               clause, re.I):
            key, value = property_name(m[1]), m[2]
        elif m := re.fullmatch(rf"My ([\w -]+?) (is now|changed to|switched to|is) ({_VALUE})",
                               clause, re.I):
            key, value = property_name(m[1]), m[3]
            replaced = m[2].casefold() != "is" or bool(dates)
        elif m := re.fullmatch(rf"I(?:'ve been| have been| started| now| usually| always)? "
                               rf"(?:prefer|like|drink|drinking|having|have) ({_VALUE})", clause, re.I):
            if not meal and not re.search(r"\b(?:prefer|like) ", clause, re.I):
                continue
            value = m[1]
            replaced = bool(dates or re.search(r"\b(?:started|now)\b", clause, re.I))
        else:
            continue
        if re.search(r"\b(?:from|to|through|on|since|during|for|because|and|or|but|every|"
                     r"today|before|after|ago|this|while|over|now|still|in|at)\b", value, re.I):
            continue
        return Fact(key, value, start, replaces=replaced, explicit_date=bool(dates))
    return None
