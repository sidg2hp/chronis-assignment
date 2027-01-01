"""Run the installed CLI entry point in separate processes with per-test storage."""

import json
import tempfile
import unittest
from pathlib import Path

from chronis.answer import Answer
from chronis.demo_update import PARAPHRASE, QUESTION, invoke, run_demo, write_snapshots
from chronis.engine import MemoryEngine
from chronis.policy import abstain
from chronis.tombstones import Tombstones


class UpdateTraceTests(unittest.TestCase):
    def test_query_cache_then_withdrawal_and_process_restart(self):
        # The demo creates and removes its own directory on every call.
        self.assertEqual(run_demo(), [
            dict(step="baseline", value="coffee", ids=["c01"], cache="miss"),
            dict(step="update", value="tea", ids=["c02"], cache="miss"),
            dict(step="repeat", value="tea", ids=["c02"], cache="hit"),
            dict(step="delete c02", value="coffee", ids=["c01"], cache="miss"),
            dict(step="restart", value="coffee", ids=["c01"], cache="miss"),
        ])


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.ledger = self.folder / "consent.sqlite"
        self.before, self.after = write_snapshots(self.folder)

    def cli(self, *args, ledger=None):
        proc = invoke(ledger or self.ledger, *args)
        self.assertEqual(proc.returncode, 0)
        data = list(map(json.loads, proc.stdout.splitlines()))
        answers = [Answer.parse(row) for row in data if "answer" in row]
        diagnostics = list(map(json.loads, proc.stderr.splitlines()))
        self.assertEqual(len(diagnostics), len(answers))
        for item in diagnostics:
            self.assertEqual(set(item), {"cache"})
            self.assertIn(item["cache"], {"miss", "hit", "bypass"})
        return data, answers

    def test_standalone_actions_reload_the_same_source_and_keep_ledgers_isolated(self):
        other = self.folder / "independent.sqlite"
        for ledger in (self.ledger, other):
            data, _ = self.cli("ingest", str(self.after), ledger=ledger)
            self.assertEqual(data, [{"permitted_records": 2}])
        _, (initial,) = self.cli("ask", QUESTION)
        self.assertEqual((initial.answer, initial.evidence_ids), ("tea", ["c02"]))
        self.assertEqual(self.cli("delete", "c02")[0], [{"revoked": True}])
        _, (after,) = self.cli("ask", PARAPHRASE)
        _, (untouched,) = self.cli("ask", QUESTION, ledger=other)
        self.assertEqual((after.answer, after.evidence_ids), ("coffee", ["c01"]))
        self.assertEqual(untouched, initial)
        self.assertEqual(Tombstones(self.ledger).read(), {"c02"})
        self.assertEqual(Tombstones(other).read(), set())
        self.assertNotIn(b"switched to tea", self.ledger.read_bytes())

    def test_date_lookup_and_cached_summary_reopen_after_deletion(self):
        engine = MemoryEngine(self.ledger)
        engine.ingest_file(self.after)
        previous = engine.ask("What was my breakfast drink on January 15?")
        self.assertEqual((previous.answer, previous.evidence_ids), ("coffee", ["c01"]))
        now = engine.ask(QUESTION)
        self.assertEqual(now.evidence_ids, ["c02"])
        self.assertIs(engine.inspect_question(QUESTION).cache_hit, True)
        summary = engine.summary("user")
        self.assertIs(summary, engine.summary("user"))
        self.assertEqual(summary.evidence_ids, ("c02",))
        self.assertTrue(all(engine.trace("c02").values()))
        self.assertEqual(engine.timeline("user")[0].ended_by, ("c02",))
        engine.delete("c02")
        for restart in (False, True):
            if restart:
                engine = MemoryEngine(self.ledger)
                self.assertEqual(engine.ingest_file(), 1)
            fresh = engine.inspect_question(PARAPHRASE if restart else QUESTION)
            self.assertIs(fresh.cache_hit, False)
            self.assertEqual(fresh.answer, previous)
            self.assertNotIn("c02", fresh.retrieved_ids)
            self.assertEqual(engine.inspect_question(QUESTION, candidate=now).answer, abstain())
            self.assertEqual(engine.summary("user").evidence_ids, ("c01",))
            self.assertNotIn("tea", engine.summary("user").text)
            self.assertFalse(any(engine.trace("c02").values()))
            self.assertEqual(engine.search("tea"), ())
            surviving, = engine.timeline("user")
            self.assertEqual((surviving.source_id, surviving.valid_to, surviving.ended_by),
                             ("c01", None, ()))

    def test_deleting_both_records_cannot_resurrect_either_after_restart(self):
        _, (empty,) = self.cli("ingest", str(self.after), "delete", "c02",
                               "delete", "c01", "ask", QUESTION)
        self.assertEqual(empty, abstain())
        _, (again,) = self.cli("ask", PARAPHRASE)
        self.assertEqual(again, abstain())

    def test_bad_import_keeps_prior_link_and_withdrawal_works_offline(self):
        self.cli("ingest", str(self.before))
        self.after.write_text("invalid-fixture", encoding="utf-8")
        bad = invoke(self.ledger, "ingest", str(self.after))
        self.assertEqual((bad.returncode, bad.stdout, bad.stderr),
                         (1, "", "Invalid transcript on line 1\n"))
        _, (old,) = self.cli("ask", QUESTION)
        self.assertEqual(old.evidence_ids, ["c01"])
        self.before.unlink()
        self.cli("delete", "c01")
        missing = invoke(self.ledger, "ask", QUESTION)
        self.assertEqual((missing.returncode, missing.stdout), (2, ""))
        write_snapshots(self.folder)
        _, (empty,) = self.cli("ask", QUESTION)
        self.assertEqual(empty, abstain())

    def test_invalid_action_sequence_has_no_partial_withdrawal(self):
        proc = invoke(self.ledger, "delete", "c02", "ask")
        self.assertEqual((proc.returncode, proc.stdout), (2, ""))
        self.assertFalse(self.ledger.exists())
