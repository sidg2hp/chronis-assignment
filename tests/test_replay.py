import json
import unittest
from collections import Counter

from chronis.replay_answers import ROOT, replay, report


class AnswerReplayTests(unittest.TestCase):
    def test_every_frozen_question_runs_without_passing_labels_to_the_engine(self):
        results = replay()
        self.assertEqual(len(results), 24)
        self.assertEqual([row["id"] for row in results if not row["passed"]], [])
        self.assertEqual(Counter(row["response"]["status"] for row in results),
                         {"supported": 15, "contradiction": 2, "insufficient_evidence": 7})
        saved = (ROOT / "reports/answers.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(list(map(json.loads, saved)), [row["response"] for row in results])
        self.assertEqual((ROOT / "reports/answers.md").read_text(encoding="utf-8"), report(results))
        for row in results:
            answer = row["response"]
            self.assertEqual(set(answer), {"answer", "status", "evidence_ids", "claim_type", "confidence"})
            if answer["status"] == "insufficient_evidence":
                self.assertEqual((answer["evidence_ids"], answer["confidence"]), ([], 0.0))
