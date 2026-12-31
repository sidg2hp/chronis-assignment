"""Decide which validated records may enter downstream processing."""

from collections.abc import Set

from .transcript import Transcript


def is_permitted(record: Transcript, tombstones: Set[str]) -> bool:
    """Reject withdrawn records even if the original input is imported again."""
    return (
        record.is_deleted is False
        and record.off_record is False
        and record.id not in tombstones
    )
