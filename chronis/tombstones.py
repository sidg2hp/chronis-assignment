"""Durable, append-only ID exclusions for one memory corpus."""

import sqlite3
from collections.abc import Iterable
from contextlib import closing
from pathlib import Path
from uuid import uuid4


class Tombstones:
    def __init__(self, path: str | Path):
        path = Path(path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._uri = path.as_uri() + "?mode=rw"
        marker = path.with_name(path.name + ".chronis-ledger")
        if not path.exists() and not marker.exists():
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS revoked (id TEXT PRIMARY KEY NOT NULL)")

        # A marker identifies the ledger without storing IDs or transcript data.
        # Existing pre-marker ledgers are upgraded only after checking their schema.
        if not marker.exists():
            with closing(sqlite3.connect(self._uri, uri=True)) as db, db:
                db.execute("SELECT id FROM revoked LIMIT 0")
                db.execute("CREATE TABLE IF NOT EXISTS ledger_identity "
                           "(slot INTEGER PRIMARY KEY CHECK(slot=1), token TEXT NOT NULL)")
                db.execute("INSERT OR IGNORE INTO ledger_identity VALUES (1, ?)", (uuid4().hex,))
                token, = db.execute("SELECT token FROM ledger_identity WHERE slot=1").fetchone()
            try:
                with marker.open("x", encoding="ascii") as stream:
                    stream.write(token)
            except FileExistsError:
                pass
        self._token = marker.read_text(encoding="ascii")
        with closing(sqlite3.connect(self._uri, uri=True)) as db:
            self._verify(db)

    def _verify(self, db: sqlite3.Connection) -> None:
        identity = db.execute("SELECT token FROM ledger_identity WHERE slot=1").fetchone()
        if not self._token or identity != (self._token,):
            raise sqlite3.OperationalError("Unexpected consent ledger")

    def read(self) -> frozenset[str]:
        # A missing database during operation is a failure, never an empty list.
        with closing(sqlite3.connect(self._uri, uri=True)) as db:
            self._verify(db)
            return frozenset(key for key, in db.execute("SELECT id FROM revoked"))

    def revoke(self, ids: Iterable[str]) -> None:
        keys = tuple(ids)
        if any(not isinstance(k, str) or not k or k != k.strip() for k in keys):
            raise ValueError("Invalid transcript ID")
        if not keys:
            return
        with closing(sqlite3.connect(self._uri, uri=True)) as db, db:
            self._verify(db)
            db.executemany("INSERT OR IGNORE INTO revoked(id) VALUES (?)",
                           ((key,) for key in keys))
