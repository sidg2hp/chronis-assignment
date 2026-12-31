"""Read a complete JSONL batch before releasing any permitted rows."""

import json
from collections.abc import Iterable, Set

from .consent import is_permitted
from .transcript import Transcript


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def load_permitted(
    lines: Iterable[str], *, tombstones: Set[str]
) -> tuple[Transcript, ...]:
    """Validate the full batch, including uniqueness across excluded records."""
    seen = set()
    active = []
    for number, line in enumerate(lines, start=1):
        try:
            row = Transcript.parse(json.loads(line, object_pairs_hook=_unique_keys))
        except (ValueError, RecursionError):
            raise ValueError(f"Invalid transcript on line {number}") from None
        if row.id in seen:
            raise ValueError(f"Duplicate transcript ID on line {number}")
        seen.add(row.id)
        if is_permitted(row, tombstones):
            active.append(row)
    return tuple(active)
