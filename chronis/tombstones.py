"""Durable, append-only ID exclusions for one memory corpus."""

import sqlite3
from collections.abc import Iterable
from contextlib import closing
from pathlib import Path


class Tombstones:
    def __init__(self, path: str | Path):
        path = Path(path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._uri = path.as_uri() + "?mode=rw"
        if not path.exists():
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS revoked (id TEXT PRIMARY KEY NOT NULL)")

    def read(self) -> frozenset[str]:
        # A missing database during operation is a failure, never an empty list.
        with closing(sqlite3.connect(self._uri, uri=True)) as db:
            return frozenset(key for key, in db.execute("SELECT id FROM revoked"))

    def revoke(self, ids: Iterable[str]) -> None:
        keys = tuple(ids)
        if any(not isinstance(k, str) or not k or k != k.strip() for k in keys):
            raise ValueError("Invalid transcript ID")
        if not keys:
            return
        with closing(sqlite3.connect(self._uri, uri=True)) as db, db:
            db.executemany("INSERT OR IGNORE INTO revoked(id) VALUES (?)",
                           ((key,) for key in keys))
