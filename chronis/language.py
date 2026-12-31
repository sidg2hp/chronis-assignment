"""Shared calendar and property normalization for transcripts and questions."""

import calendar
import re
from datetime import datetime, time

from .temporal import LOCAL

_MONTHS = {name.casefold(): i for names in (calendar.month_name, calendar.month_abbr)
           for i, name in enumerate(names) if name}
_MONTH = "(?:" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + ")"
_DAY = r"\d{1,2}(?:st|nd|rd|th)?"
DATE = rf"(?:\d{{4}}-\d{{2}}-\d{{2}}|(?:{_MONTH} {_DAY}|{_DAY} (?:of )?{_MONTH})(?:,? \d{{4}})?)"
DATES = re.compile(rf"\b{DATE}\b", re.I)


def calendar_date(label: str, year: int | None, *, at_end: bool = False) -> datetime:
    """Reject impossible dates and yearless dates with no calendar context."""
    if "-" in label:
        result = datetime.fromisoformat(label).replace(tzinfo=LOCAL)
    else:
        parts = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", label.casefold()).replace(",", "")
        parts = parts.replace(" of ", " ").split()
        if len(parts) == 3:
            year = int(parts.pop())
        if year is None:
            raise ValueError("Calendar year required")
        if parts[0].isdigit():
            parts.reverse()
        result = datetime(year, _MONTHS[parts[0]], int(parts[1]), tzinfo=LOCAL)
    return datetime.combine(result.date(), time.max, LOCAL) if at_end else result


def property_name(label: str) -> str:
    label = re.sub(r"^(?:usual|regular|daily|normal|preferred|favorite|favourite) ", "",
                   label.strip().casefold())
    if re.fullmatch(r"(?:morning|breakfast) (?:drink|beverage|order|drink of choice)", label):
        return "breakfast drink"
    if label in {"running distance", "weekday running distance", "weekday run", "run distance"}:
        return "weekday run"
    if label in {"friday caption location", "friday caption workplace"}:
        return "Friday caption location"
    return label
