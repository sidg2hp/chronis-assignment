import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

from chronis.engine import MemoryEngine
from chronis.evaluation import ROOT, benchmark, cutoff, report, score
from chronis.selection import Selection


class MetricsTests(unittest.TestCase):
    def test_partial_credit_alternatives_and_misses(self):
        hits = Selection(("x", "a", "y", "z", "b"), ("a",))
        case = dict(expected_evidence_ids=["a", "b"], evidence_match="all", should_abstain=False)
        self.assertEqual(score(hits, case), dict(
            abstention_correct=True, gold_ranks={"a": 2, "b": 5},
            recall_1=0, recall_3=.5, recall_5=1, rr=.5))
        self.assertEqual(score(hits, dict(case, evidence_match="any"))["recall_3"], 1)
        miss = score(Selection(("x",), ()), case)
        self.assertEqual(miss["rr"], 0)
        self.assertEqual(miss["recall_5"], 0)
        self.assertFalse(miss["abstention_correct"])

    def test_empty_gold_contributes_only_to_abstention(self):
        case = dict(expected_evidence_ids=[], evidence_match="none", should_abstain=True)
        self.assertEqual(score(Selection(("x",), ()), case),
                         dict(gold_ranks={}, abstention_correct=True))
        self.assertFalse(score(Selection(("x",), ("x",)), case)["abstention_correct"])

    def test_midnight_boundary_applies_before_extraction_and_indexing(self):
        def line(key, stamp, text):
            return json.dumps(dict(id=key, timestamp=stamp, speaker="Ada", subject="Ada",
                                   text=text, session_id="s", off_record=False, is_deleted=False))
        rows = [line("old", "2026-03-25T18:29:59.999999Z", "early"),
                line("new", "2026-03-25T18:30:00Z", "future")]
        with tempfile.TemporaryDirectory() as tmp:
            embed, extract = Mock(return_value=[1.0]), Mock(return_value=())
            engine = MemoryEngine(Path(tmp) / "ledger.sqlite", embed=embed, extract=extract)
            self.assertEqual(engine.ingest(rows, recorded_before=cutoff("2026-03-25")), 1)
            embed.assert_called_once_with("early")
            self.assertEqual([c.args[0].id for c in extract.call_args_list], ["old"])
            self.assertEqual(engine.document_frequencies("future"), {"future": 0})
            self.assertFalse(any(engine.trace("new").values()))
            with self.assertRaises(ValueError):
                engine.ingest(rows, recorded_before=datetime(2026, 3, 26))

    def test_replay_uses_both_methods_on_matching_snapshots(self):
        rows = benchmark()
        self.assertEqual(len(rows), 48)
        for dense, hybrid in zip(rows[::2], rows[1::2], strict=True):
            self.assertEqual((dense["method"], hybrid["method"]), ("dense", "hybrid"))
            for key in ("id", "corpus_size", "recorded_through"):
                self.assertEqual(dense[key], hybrid[key])
            for row in (dense, hybrid):
                self.assertTrue(set(row["eligible"]) <= set(row["ranking"][:5]))
                self.assertEqual(row["abstain"], not row["eligible"])
                if row["id"] == "Q05":
                    self.assertNotIn("m026", row["ranking"])
                if row["id"] == "Q12":
                    self.assertTrue(row["abstain"])
        self.assertEqual(sum("rr" in row for row in rows), 34)
        self.assertEqual(report(rows), (ROOT / "reports/benchmark.md").read_text(encoding="utf-8"))
        stored = (ROOT / "reports/benchmark.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(json.dumps(rows)), list(map(json.loads, stored)))
