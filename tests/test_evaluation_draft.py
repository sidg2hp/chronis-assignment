"""Validate draft fixture integrity without grading the unfinished engine."""

import json
import unittest
from datetime import date, timedelta, timezone
from pathlib import Path

from chronis.ingest import load_permitted

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
LOCAL_TIME = timezone(timedelta(hours=5, minutes=30))


class EvaluationDraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = FIXTURES / "evaluation_draft.jsonl"
        cls.items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        with (ROOT / "data" / "dataset.jsonl").open(encoding="utf-8") as source:
            cls.records = {r.id: r for r in load_permitted(source, tombstones=set())}

    def test_distinct_questions_and_category_coverage(self):
        self.assertEqual(len(self.items), 24)
        self.assertEqual(len({q["id"] for q in self.items}), 24)
        self.assertEqual(len({q["question"].strip().casefold() for q in self.items}), 24)
        categories = {q["category"] for q in self.items}
        self.assertTrue({"multi_hop", "exact_keyword", "attribution", "unanswerable",
                         "temporal", "privacy", "conflict"} <= categories)

    def test_every_reference_is_permitted_and_recorded_by_cutoff(self):
        for q in self.items:
            with self.subTest(question=q["id"]):
                refs = q["expected_evidence_ids"] + q["context_only_ids"]
                self.assertEqual(len(refs), len(set(refs)))
                cutoff = date.fromisoformat(q["recorded_through"])
                for key in refs:
                    self.assertIn(key, self.records)
                    recorded = self.records[key].timestamp.astimezone(LOCAL_TIME)
                    self.assertLessEqual(recorded.date(), cutoff)

    def test_abstention_is_separate_from_conflict_and_context(self):
        for q in self.items:
            with self.subTest(question=q["id"]):
                status = q["expected_status"]
                gold = q["expected_evidence_ids"]
                self.assertIn(status, {"supported", "uncertain", "contradiction",
                                       "insufficient_evidence"})
                self.assertIs(q["should_abstain"], status == "insufficient_evidence")
                self.assertIs(q["should_abstain"], not gold)
                if status == "contradiction":
                    self.assertGreaterEqual(len(gold), 2)
                if q["category"] == "multi_hop":
                    self.assertGreaterEqual(len({self.records[k].session_id for k in gold}), 2)

    def test_review_sheet_matches_draft(self):
        sheet = (FIXTURES / "evaluation_review.md").read_text(encoding="utf-8")
        for q in self.items:
            with self.subTest(question=q["id"]):
                key = q["id"] + (" \u2020" if q["review"] else "")
                evidence = ", ".join(q["expected_evidence_ids"]) or "\u2014"
                abstain = "Yes" if q["should_abstain"] else "No"
                self.assertIn(f"| {key} | {q['question']} | {q['recorded_through'][5:]} "
                              f"| {evidence} | {abstain} |", sheet)
