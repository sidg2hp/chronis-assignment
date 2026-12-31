"""Pass only validated, permitted transcript text to an embedding function."""

from collections.abc import Callable, Iterable, Set
from typing import TypeVar

from .ingest import load_permitted

Vector = TypeVar("Vector")


def embed_permitted(
    lines: Iterable[str], *, tombstones: Set[str], embed: Callable[[str], Vector]
) -> dict[str, Vector]:
    """Finish validating the entire batch before the first encoder call."""
    records = load_permitted(lines, tombstones=tombstones)
    return {record.id: embed(record.text) for record in records}
