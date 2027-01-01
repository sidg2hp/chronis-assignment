"""Failure regressions using only temporary ledgers and fictional inputs."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import numpy as np

from chronis.__main__ import main
from chronis.engine import MemoryEngine, MemoryUnavailable
from chronis.temporal import LOCAL
from chronis.tombstones import Tombstones

ROOT = Path(__file__).resolve().parents[1]


def record(key, text, day="01-01", who="user"):
    return json.dumps(dict(id=key, timestamp=f"2026-{day}T08:00:00+05:30",
                           speaker=who, subject=who, session_id="s-" + key,
                           text=text, off_record=False, is_deleted=False))


class ContingencyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "demo.sqlite"
        self.src = self.root / "records.jsonl"
        self.src.write_text(record("x", "My compass is amber."), encoding="utf-8")
        self.args = [str(self.src), "--ledger", str(self.db), "--ask", "What is my compass?"]

    def cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def offline(self, *args):
        return subprocess.run([sys.executable, "-S", "-m", "chronis", *args],
                              cwd=ROOT, capture_output=True, text=True, timeout=15)

    def test_older_database_cannot_revive_withdrawn_id(self):
        engine = MemoryEngine(self.db)
        engine.ingest_file(self.src)
        self.assertEqual(engine.summary("user").evidence_ids, ("x",))
        old = self.db.read_bytes()
        engine.delete("x")
        current = self.db.read_bytes()
        self.db.write_bytes(old)  # Only the database is rolled back. The marker is current.
        with self.assertRaises(MemoryUnavailable):
            MemoryEngine(self.db).ingest_file()
        with self.assertRaises(MemoryUnavailable):
            engine.ingest_file()
        self.db.write_bytes(current)
        self.assertEqual(MemoryEngine(self.db).ingest_file(), 0)

    def test_one_shot_withdrawal_precedes_open(self):
        self.assertEqual(json.loads(self.cli(self.args)[1])["evidence_ids"], ["x"])
        missing = [str(self.root / "missing.jsonl"), *self.args[1:], "--delete", "x"]
        self.assertEqual(self.cli(missing)[:2], (2, ""))
        self.assertEqual(json.loads(self.cli(self.args)[1])["evidence_ids"], [])

    def test_delete_without_numpy(self):
        engine = MemoryEngine(self.db)
        engine.ingest_file(self.src)
        self.assertEqual(engine.ask("What is my compass?").evidence_ids, ["x"])
        proc = self.offline("--ledger", str(self.db), "delete", "x")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), {"revoked": True})
        self.assertEqual(Tombstones(self.db).read(), {"x"})
        with self.assertRaises(MemoryUnavailable):
            engine.summary("user")
        self.assertEqual(MemoryEngine(self.db).ingest_file(), 0)

    def test_named_exception_uses_requested_cutoff(self):
        engine = MemoryEngine(self.db)
        engine.ingest([record("a", "I prefer coffee.", who="Ravi"),
                       record("b", "From February 1 through February 5, I prefer tea.",
                              "01-30", "Ravi"),
                       record("c", "I now prefer water.", "02-08", "Ravi")])
        for day, key in [(3, "b"), (5, "b"), (6, "a"), (8, "c")]:
            cutoff = datetime(2026, 2, day, 12, tzinfo=LOCAL)
            result = engine.inspect_question("What does Ravi prefer?", known_at=cutoff)
            self.assertEqual(result.answer.evidence_ids, [key], day)
            if day < 8:
                self.assertNotIn("c", result.retrieved_ids)

    def test_missing_numpy_has_setup_hint(self):
        self.assertEqual(self.offline(str(self.src)).returncode, 0)
        proc = self.offline(*self.args)
        self.assertEqual((proc.returncode, proc.stdout), (4, ""))
        self.assertIn("python -m pip install -r requirements.txt", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)

    def test_fit_failure_identifies_retrieval(self):
        real = np.linalg.svd
        for fail_at in (1, 2):
            calls = 0

            def fail(matrix, **kwargs):
                nonlocal calls
                if matrix.size:
                    calls += 1
                    if calls == fail_at:
                        raise np.linalg.LinAlgError("synthetic-private-error")
                return real(matrix, **kwargs)

            with self.subTest(fail_at=fail_at), patch.object(np.linalg, "svd", fail):
                code, out, err = self.cli(self.args)
                self.assertEqual((code, out), (4, ""))
                self.assertIn("retrieval", err.lower())
                self.assertNotIn("synthetic-private-error", err)
                self.assertNotIn("ledger", err.lower())
        self.assertEqual(json.loads(self.cli(self.args)[1])["evidence_ids"], ["x"])

    def test_event_gate_keeps_both_roles(self):
        engine = MemoryEngine(self.db)
        order = json.loads(record("order", "And a mint tea for Mira, please. That's her usual.",
                                  "04-08", "Sam"))
        order["subject"] = "Mira"
        engine.ingest([record("pref", "I'm still a mint tea person, in case you're ordering "
                              "after the run.", "04-01", "Mira"), json.dumps(order)])
        query = ("What did Mira say she still preferred on April 1, "
                 "and on April 8 who ordered which drink for her?")
        for method in engine.evaluate_query(query).values():
            self.assertCountEqual(method.eligible, ["pref", "order"])
        engine.delete("order")
        self.assertTrue(all(m.abstain for m in engine.evaluate_query(query).values()))

    def test_event_gate_respects_confirmation_date(self):
        engine = MemoryEngine(self.db)
        engine.ingest([record("old", "My breakfast drink is cocoa.", "02-02"),
                       record("new", "I'm sticking with coffee at breakfast.", "03-07")])
        query = "On March 7, which breakfast drink did I personally confirm?"
        for method in engine.evaluate_query(query).values():
            self.assertEqual(method.eligible, ("new",))
        self.assertEqual(engine.ask(query).evidence_ids, ["new"])
        engine.delete("new")
        self.assertEqual(engine.ask(query).status, "insufficient_evidence")
        self.assertTrue(all(m.abstain for m in engine.evaluate_query(query).values()))

    def test_missing_marker_blocks_restart(self):
        engine = MemoryEngine(self.db)
        engine.ingest_file(self.src)
        engine.delete("x")
        marker = Path(str(self.db) + ".chronis-ledger")
        saved = marker.read_bytes()
        marker.unlink()
        with self.assertRaises(MemoryUnavailable):
            MemoryEngine(self.db)
        self.assertFalse(marker.exists())
        marker.write_bytes(saved)
        self.assertEqual(MemoryEngine(self.db).ingest_file(), 0)

    def test_marker_write_failure_blocks_reads_until_retry(self):
        engine = MemoryEngine(self.db)
        engine.ingest_file(self.src)
        with patch("chronis.tombstones.os.fsync", side_effect=OSError):
            with self.assertRaises(MemoryUnavailable):
                engine.delete("x")
        with self.assertRaises(MemoryUnavailable):
            engine.ask("What is my compass?")
        engine.rebuild()
        self.assertEqual(MemoryEngine(self.db).ingest_file(), 0)
