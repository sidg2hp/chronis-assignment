"""Strict input boundary for synthetic conversation records."""

import re
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone

# Keep the same clock and offset rules across Python versions, including 24:00.
_TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]"
    r"(?::[0-5][0-9](?:\.[0-9]{1,6})?)?"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):?[0-5][0-9])"
)


@dataclass(frozen=True, slots=True)
class Transcript:
    id: str
    timestamp: datetime
    speaker: str
    subject: str
    text: str = field(repr=False)
    is_deleted: bool
    off_record: bool
    session_id: str

    def __post_init__(self) -> None:
        for name in ("id", "speaker", "subject", "text", "session_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid {name}")
        if self.id != self.id.strip():
            raise ValueError("Whitespace around id")
        for name in ("is_deleted", "off_record"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"Expected a boolean for {name}")
        if not isinstance(self.timestamp, datetime) or self.timestamp.utcoffset() is None:
            raise ValueError("Expected a timestamp with UTC offset")
        try:
            utc = self.timestamp.astimezone(timezone.utc)
        except OverflowError:
            raise ValueError("Timestamp outside UTC range") from None
        object.__setattr__(self, "timestamp", utc)

    @classmethod
    def parse(cls, row: object) -> "Transcript":
        if not isinstance(row, dict) or row.keys() != {f.name for f in fields(cls)}:
            raise ValueError("Unexpected transcript fields")
        value = row["timestamp"]
        if not isinstance(value, str) or not _TIMESTAMP.fullmatch(value):
            raise ValueError("Expected an ISO-8601 timestamp with UTC offset")
        try:
            timestamp = datetime.fromisoformat(value)
        except ValueError:
            raise ValueError("Invalid calendar date or time") from None
        return cls(**{**row, "timestamp": timestamp})
