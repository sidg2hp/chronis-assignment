"""Strict input boundary for synthetic conversation records."""

from dataclasses import dataclass, field, fields
from datetime import datetime, timezone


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

    @classmethod
    def parse(cls, row: object) -> "Transcript":
        if not isinstance(row, dict) or row.keys() != {f.name for f in fields(cls)}:
            raise ValueError("Unexpected transcript fields")
        for name in ("id", "speaker", "subject", "text", "session_id", "timestamp"):
            if not isinstance(row[name], str) or not row[name].strip():
                raise ValueError(f"Invalid {name}")
        if row["id"] != row["id"].strip():
            raise ValueError("Whitespace around id")
        for name in ("is_deleted", "off_record"):
            if type(row[name]) is not bool:
                raise ValueError(f"Expected a boolean for {name}")

        try:
            timestamp = datetime.fromisoformat(row["timestamp"])
            if timestamp.tzinfo is None:
                raise ValueError
            utc = timestamp.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            raise ValueError("Expected a timestamp with UTC offset") from None
        return cls(**{**row, "timestamp": utc})
