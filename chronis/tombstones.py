"""Durable, append-only ID exclusions for one memory corpus."""

import os
import sqlite3
import tempfile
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
                db.execute("BEGIN IMMEDIATE")
                count, = db.execute("SELECT COUNT(id) FROM revoked").fetchone()
                db.execute("CREATE TABLE IF NOT EXISTS ledger_identity "
                           "(slot INTEGER PRIMARY KEY CHECK(slot=1), token TEXT NOT NULL)")
                # Once initialized, the marker must never be silently regenerated.
                if db.execute("SELECT 1 FROM ledger_identity").fetchone() and not marker.exists():
                    raise sqlite3.OperationalError("Missing consent marker")
                db.execute("INSERT OR IGNORE INTO ledger_identity VALUES (1, ?)", (uuid4().hex,))
                token, = db.execute("SELECT token FROM ledger_identity WHERE slot=1").fetchone()
            try:
                with marker.open("x", encoding="ascii") as stream:
                    stream.write(f"{token}:{count}")
            except FileExistsError:
                pass
        self._marker = marker
        self._token = marker.read_text(encoding="ascii").partition(":")[0]
        with closing(sqlite3.connect(self._uri, uri=True)) as db:
            self._verify(db)

    def _verify(self, db: sqlite3.Connection) -> int:
        identity = db.execute("SELECT token FROM ledger_identity WHERE slot=1").fetchone()
        try:
            marker = self._marker.read_text(encoding="ascii")
        except (OSError, UnicodeError):
            raise sqlite3.OperationalError("Cannot read consent marker") from None
        token, separator, floor = marker.partition(":")
        if not self._token or token != self._token or identity != (token,):
            raise sqlite3.OperationalError("Unexpected consent ledger")
        # A legacy identity-only marker has no recorded lower bound yet.
        count, = db.execute("SELECT COUNT(*) FROM revoked").fetchone()
        if separator and (not floor.isdecimal() or len(floor) > 19 or count < int(floor)):
            raise sqlite3.OperationalError("Consent ledger is older than its marker")
        return count

    def _advance(self, count: int) -> None:
        # Publish the minimum count before SQLite commits. An interrupted commit
        # can block reads, but cannot authorize a rollback to fewer withdrawals.
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=self._marker.parent, delete=False) as f:
                tmp = Path(f.name)
                f.write(f"{self._token}:{count}".encode("ascii"))
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(self._marker)
        except OSError:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
            raise sqlite3.OperationalError("Cannot update consent marker") from None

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
            db.execute("BEGIN IMMEDIATE")
            before = self._verify(db)
            db.executemany("INSERT OR IGNORE INTO revoked(id) VALUES (?)",
                           ((key,) for key in keys))
            if db.total_changes:
                self._advance(before + db.total_changes)

    def link_source(self, source: Path) -> None:
        """Remember the CLI's input location without duplicating the transcript."""
        with closing(sqlite3.connect(self._uri, uri=True)) as db, db:
            self._verify(db)
            db.execute("CREATE TABLE IF NOT EXISTS cli_source "
                       "(slot INTEGER PRIMARY KEY CHECK(slot=1), path TEXT NOT NULL)")
            db.execute("INSERT OR REPLACE INTO cli_source VALUES(1, ?)", (str(source),))

    def linked_source(self) -> Path | None:
        with closing(sqlite3.connect(self._uri, uri=True)) as db:
            self._verify(db)
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                              "AND name='cli_source'").fetchone():
                return None
            row = db.execute("SELECT path FROM cli_source WHERE slot=1").fetchone()
            return Path(row[0]) if row else None
