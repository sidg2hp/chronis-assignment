"""Validate frozen v1 inputs independently of any retrieval engine."""

import json
import re
import unittest
from collections import Counter
from datetime import date, timedelta, timezone
from hashlib import sha256
from pathlib import Path

from chronis.ingest import load_permitted

ROOT = Path(__file__).resolve().parents[1]
LOCAL_TIME = timezone(timedelta(hours=5, minutes=30))
FROZEN = {
    "evaluation.jsonl": "d04bdc5c3b5891d12796a5f22fa1356af0a6e989e84aef99af7b2b58aa9d5abf",
    "dataset.jsonl": "29f235a262b3bbe256234b2064ea6a4625a0fe40495f1ca032e07e7f44f5f83a",
}


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "data" / "evaluation.jsonl"
        cls.items = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        cls.by_id = {q["id"]: q for q in cls.items}
        with (ROOT / "data" / "dataset.jsonl").open(encoding="utf-8") as source:
            cls.records = {r.id: r for r in load_permitted(source, tombstones=set())}

    def test_frozen_inputs(self):
        for filename, digest in FROZEN.items():
            data = (ROOT / "data" / filename).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(sha256(data).hexdigest(), digest, filename)

    def test_reviewed_scoring_rules(self):
        self.assertEqual(Counter(q["expected_status"] for q in self.items),
                         {"supported": 15, "contradiction": 2, "insufficient_evidence": 7})
        decisions = {
            "Q05": ("any", ["m001", "m019"]),
            "Q11": ("all", ["m041", "m050"]),
            "Q13": ("all", ["m034"]),
            "Q14": ("all", ["m015"]),
            "Q15": ("all", ["m006", "m015"]),
            "Q16": ("all", ["m022", "m031"]),
            "Q18": ("none", []),
            "Q19": ("none", []),
        }
        for key, rule in decisions.items():
            q = self.by_id[key]
            self.assertEqual((q["evidence_match"], q["expected_evidence_ids"]), rule, key)

    def test_one_literal_person_name_cannot_supply_all_required_sources(self):
        for key in ("Q11", "Q14"):
            q = self.by_id[key]
            names = re.findall(r"\b(?:Aisha|Meera|Ravi)\b", q["question"])
            self.assertTrue(names)
            self.assertNotIn("Ravi", names)
            for name in names:
                matches = {r.id for r in self.records.values()
                           if name.casefold() in r.text.casefold()}
                self.assertFalse(set(q["expected_evidence_ids"]) <= matches, key)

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
                mode = "none" if not gold else "any" if q["id"] == "Q05" else "all"
                self.assertEqual(q["evidence_match"], mode)
                self.assertNotIn("review", q)
                self.assertIn(status, {"supported", "uncertain", "contradiction",
                                       "insufficient_evidence"})
                self.assertIs(q["should_abstain"], status == "insufficient_evidence")
                self.assertIs(q["should_abstain"], not gold)
                if status == "contradiction":
                    self.assertGreaterEqual(len(gold), 2)
                if q["category"] == "multi_hop":
                    self.assertGreaterEqual(len({self.records[k].session_id for k in gold}), 2)

    def test_published_answers_match_frozen_suite(self):
        reports = ROOT / "reports"
        sheet = (reports / "answers.md").read_text(encoding="utf-8")
        answers = (reports / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(answers), len(self.items))
        for q, line in zip(self.items, answers, strict=True):
            with self.subTest(question=q["id"]):
                answer = json.loads(line)
                ids = answer["evidence_ids"]
                gold = q["expected_evidence_ids"]
                if q["evidence_match"] == "any":
                    self.assertTrue(ids and set(ids) <= set(gold))
                else:
                    self.assertCountEqual(ids, gold)
                self.assertEqual(answer["status"], q["expected_status"])
                evidence = ", ".join(ids) or "—"
                self.assertIn(f"| {q['id']} | Pass | {q['expected_status']} | "
                              f"{evidence} | {answer['answer']} |", sheet)
