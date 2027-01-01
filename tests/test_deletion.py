"""Lifecycle tests with temporary ledgers and entirely fictional facts."""

import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from threading import Event, Thread
from unittest.mock import Mock, patch

from chronis.engine import MemoryEngine, MemoryUnavailable
from chronis.indexes import extract_self_report, tokens
from chronis.tombstones import Tombstones


def line(key, fact, **flags):
    return json.dumps(dict(id=key, timestamp="2026-05-01T08:00:00Z",
                           speaker="user", subject="user", text=fact,
                           is_deleted=flags.get("is_deleted", False),
                           off_record=flags.get("off_record", False), session_id="s1"))


SECRET = "My compass is ZephyrMint739."
CONTROL = "My notebook is green."
BATCH = [line("target", SECRET), line("keep", CONTROL)]


def synthetic_encoder(text):
    # The paraphrase has no lexical overlap with the unique value.
    if text in (SECRET, "navigation instrument"):
        return (1.0, 0.0)
    return (0.0, 1.0)


class DeletionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "ledger.sqlite"
        self.encode = Mock(side_effect=synthetic_encoder)
        self.extract = Mock(wraps=extract_self_report)
        self.engine = MemoryEngine(self.path, embed=self.encode, extract=self.extract)

    def assert_blocked(self, engine):
        for lookup in (engine.resolve, engine.ask_temporal):
            with self.subTest(reader=lookup.__name__), self.assertRaises(MemoryUnavailable):
                lookup("user", "compass", valid_at=datetime(2026, 6, 1, tzinfo=timezone.utc))
        for read, arg in ((engine.search, "green"), (engine.similar, "navigation instrument"),
                          (engine.compare, "compass"), (engine.hybrid, "compass"),
                          (engine.inspect_question, "What was my compass on May 1?"),
                          (engine.ask, "What was my compass on May 1?"),
                          (engine.eligible, "What does Ravi prefer?"),
                          (engine.ask_attributed, "What does Ravi prefer?"),
                          (engine.evaluate_query, "What does Ravi prefer?"),
                          (engine.explain, "What does Ravi prefer?"),
                          (engine.document_frequencies, "compass"),
                          (engine.summary, "user"), (engine.trace, "keep"),
                          (engine.timeline, "user"),
                          (engine.ask_self_report, "Which compass do I own?")):
            with self.subTest(reader=read.__name__), self.assertRaises(MemoryUnavailable):
                read(arg)

    def test_gate_precedes_extraction_keyword_indexing_and_embedding(self):
        self.engine.delete("withdrawn")
        batch = [line("keep", CONTROL), line("withdrawn", SECRET),
                 line("private", SECRET, off_record=True),
                 line("removed", SECRET, is_deleted=True)]
        with patch("chronis.indexes.tokens", wraps=tokens) as tokenize:
            self.assertEqual(self.engine.ingest(batch), 1)
            tokenize.assert_called_once_with(CONTROL)
        self.encode.assert_called_once_with(CONTROL)
        self.extract.assert_called_once()
        self.assertEqual(self.extract.call_args.args[0].id, "keep")
        self.assertEqual(self.engine.summary("user").evidence_ids, ("keep",))
        self.assertEqual(Tombstones(self.path).read(), {"withdrawn", "private", "removed"})

    def test_warm_summary_and_every_live_store_are_purged(self):
        e = self.engine
        e.ingest(BATCH)
        self.assertFalse(e.trace("target")["summary"])
        warm = e.summary("user")
        self.assertIs(warm, e.summary("user"))
        self.assertTrue(all(e.trace("target").values()))
        self.assertIn("ZephyrMint739", warm.text)
        self.assertEqual(e.search("ZephyrMint739"), ("target",))
        self.assertEqual(e.similar("navigation instrument"), ("target",))
        self.encode.reset_mock()
        self.extract.reset_mock()
        e.delete("target")
        self.encode.assert_called_once_with(CONTROL)
        self.assertEqual([c.args[0].id for c in self.extract.call_args_list], ["keep"])
        self.assertFalse(any(e.trace("target").values()))
        self.assertEqual(e.search("ZephyrMint739"), ())
        self.assertEqual(e.similar("navigation instrument"), ())
        fresh = e.summary("user")
        self.assertEqual(fresh.text, "notebook: green")
        self.assertEqual(fresh.evidence_ids, ("keep",))
        self.assertTrue(all(e.trace("keep").values()))
        self.assertFalse(any(e.trace("target").values()))
        self.assertNotIn(SECRET.encode(), self.path.read_bytes())

    def test_repeated_deletion_and_reimport_cannot_resurrect_a_source(self):
        self.engine.ingest(BATCH)
        self.engine.delete("target")
        self.engine.delete("target")
        restarted = MemoryEngine(self.path)
        self.assertEqual(restarted.ingest(BATCH), 1)
        self.assertEqual(restarted.search("compass"), ())
        self.assertEqual(restarted.summary("user").evidence_ids, ("keep",))
        self.assertEqual(Tombstones(self.path).read(), {"target"})

    def test_source_withdrawal_preserves_independent_support(self):
        self.engine.ingest([line("target", SECRET), line("other", SECRET)])
        self.assertEqual(self.engine.summary("user").evidence_ids, ("target", "other"))
        self.engine.delete("target")
        self.assertEqual(self.engine.search("compass"), ("other",))
        self.assertEqual(self.engine.summary("user").evidence_ids, ("other",))
        self.engine.delete("other")
        self.assertEqual(self.engine.summary("user").text, "")
        self.assertEqual(self.engine.similar("navigation instrument"), ())

    def test_claim_lookup_requires_exact_unambiguous_support(self):
        self.engine.ingest(BATCH + [line("other", "My compass is red.")])
        self.assertEqual(self.engine.ask_self_report("Which compass do I own?").status,
                         "insufficient_evidence")
        self.assertEqual(self.engine.ask_self_report("What is my spare compass?").status,
                         "insufficient_evidence")
        self.engine.delete("target")
        answer = self.engine.ask_self_report("Which compass do I own?")
        self.assertEqual((answer.answer, answer.evidence_ids), ("red", ["other"]))
        self.assertNotIn("target", [c.source_id for c in self.engine.timeline("user")])

    def test_rebuild_failure_blocks_every_read_and_keeps_tombstone(self):
        self.engine.ingest(BATCH)
        self.engine.summary("user")
        self.encode.side_effect = RuntimeError("simulated encoder failure")
        with self.assertRaises(MemoryUnavailable) as caught:
            self.engine.delete("target")
        self.assertIsNone(caught.exception.__context__)
        self.assertEqual(Tombstones(self.path).read(), {"target"})
        self.assert_blocked(self.engine)
        self.encode.side_effect = synthetic_encoder
        self.engine.rebuild()
        self.assertEqual(self.engine.search("green"), ("keep",))
        self.assertEqual(self.engine.summary("user").evidence_ids, ("keep",))

    def test_write_failure_blocks_reads_and_retries_pending_withdrawal(self):
        self.engine.ingest(BATCH)
        with patch.object(Tombstones, "revoke", side_effect=sqlite3.OperationalError):
            with self.assertRaises(MemoryUnavailable):
                self.engine.delete("target")
        self.assert_blocked(self.engine)
        self.engine.rebuild()
        self.assertEqual(Tombstones(self.path).read(), {"target"})
        self.assertEqual(self.engine.search("compass"), ())

    def test_second_handle_cannot_serve_a_stale_summary(self):
        self.engine.ingest(BATCH)
        self.engine.summary("user")
        MemoryEngine(self.path).delete("target")
        self.assert_blocked(self.engine)
        self.engine.rebuild()
        self.assertEqual(self.engine.summary("user").evidence_ids, ("keep",))

    def test_withdrawal_during_query_encoding_blocks_old_vector_results(self):
        self.engine.ingest(BATCH)
        other = MemoryEngine(self.path)

        def revoke_while_encoding(query):
            other.delete("target")
            return synthetic_encoder(query)

        self.encode.side_effect = revoke_while_encoding
        with self.assertRaises(MemoryUnavailable):
            self.engine.similar("navigation instrument")
        self.assert_blocked(self.engine)

    def test_unreadable_ledger_blocks_cached_reads_until_rebuilt(self):
        self.engine.ingest(BATCH)
        self.engine.summary("user")
        with patch.object(Tombstones, "read", side_effect=sqlite3.OperationalError):
            with self.assertRaises(MemoryUnavailable):
                self.engine.summary("user")
        self.assert_blocked(self.engine)
        self.engine.rebuild()
        self.assertEqual(self.engine.search("green"), ("keep",))

    def test_concurrent_reader_cannot_observe_pre_delete_cache_during_rebuild(self):
        entered, resume, reading = Event(), Event(), Event()
        self.engine.ingest(BATCH)
        self.engine.summary("user")

        def wait_for_reader(text):
            entered.set()
            if not resume.wait(5):
                raise RuntimeError("Reader did not start")
            return synthetic_encoder(text)

        self.encode.side_effect = wait_for_reader
        observed = []

        def read():
            reading.set()
            observed.append(self.engine.summary("user").evidence_ids)

        writer = Thread(target=self.engine.delete, args=("target",))
        reader = Thread(target=read)
        writer.start()
        try:
            self.assertTrue(entered.wait(5))
            reader.start()
            self.assertTrue(reading.wait(5))
            self.assertEqual(observed, [])
        finally:
            resume.set()
            writer.join(5)
            if reader.ident is not None:
                reader.join(5)
        self.assertEqual(observed, [("keep",)])

    def test_missing_or_replaced_database_cannot_reset_consent_on_restart(self):
        self.engine.ingest(BATCH)
        self.engine.delete("target")
        backup = self.path.with_name("backup.sqlite")
        self.path.rename(backup)
        with self.assertRaises(MemoryUnavailable):
            MemoryEngine(self.path)
        self.assertFalse(self.path.exists())
        other = self.path.with_name("other.sqlite")
        MemoryEngine(other)
        other.rename(self.path)
        with self.assertRaises(MemoryUnavailable):
            MemoryEngine(self.path)
        with self.assertRaises(MemoryUnavailable):
            self.engine.rebuild()
        backup.replace(self.path)
        restored = MemoryEngine(self.path)
        self.assertEqual(restored.ingest(BATCH), 1)
        self.assertFalse(any(restored.trace("target").values()))
