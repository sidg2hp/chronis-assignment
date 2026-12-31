import json
import tempfile
import unittest
from pathlib import Path

from chronis.engine import MemoryEngine


def record(speaker, subject, text, key="r"):
    return json.dumps(dict(id=key, speaker=speaker, subject=subject, text=text,
                           timestamp="2026-01-01T00:00:00Z", session_id="s",
                           is_deleted=False, off_record=False))


class AttributionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.engine = MemoryEngine(Path(temp.name) / "ledger.sqlite")
        self.report = record("Ravi", "Meera", "Ravi said Meera prefers tea.")
        self.engine.ingest([self.report])

    def reject(self, question, reason):
        hit, = self.engine.explain(question)
        self.assertEqual(hit.scores.rrf_rank, 1)
        self.assertGreater(hit.scores.rrf, 0)
        self.assertEqual(hit.reason, reason)
        self.assertEqual(self.engine.eligible(question), ())
        answer = self.engine.ask_attributed(question)
        self.assertEqual(answer.status, "insufficient_evidence")
        self.assertEqual(answer.evidence_ids, [])
        self.assertEqual(answer.confidence, 0.0)

    def test_speaker_does_not_inherit_subject_preference(self):
        query = "What did Ravi say about Meera?"
        self.assertEqual(self.engine.eligible(query), ("r",))
        answer = self.engine.ask_attributed(query)
        self.assertEqual(answer.answer, "Ravi reported that Meera prefers tea.")
        self.assertEqual(answer.evidence_ids, ["r"])
        self.reject("What does Ravi prefer?", "Different subject")

    def test_subject_does_not_become_source(self):
        self.reject("What did Meera say?", "Different speaker")
        self.reject("Which tea does Meera personally prefer?", "Different speaker")
        answer = self.engine.ask_attributed("What does Meera prefer?")
        self.assertEqual(answer.claim_type, "attributed_report")
        self.assertEqual(answer.answer, "Ravi reported that Meera prefers tea.")

    def test_reciprocal_reports_keep_distinct_sources(self):
        self.engine.ingest([self.report, record("Meera", "Ravi", "Ravi prefers coffee.", "m")])
        for name, other, key in [("Meera", "Ravi", "r"), ("Ravi", "Meera", "m")]:
            for q in (f"What does {name} prefer?", f"What did {other} say about {name}?"):
                self.assertEqual(self.engine.ask_attributed(q).evidence_ids, [key])
        self.engine.delete("r")
        self.assertEqual(self.engine.ask_attributed("What does Meera prefer?").evidence_ids, [])
        self.assertEqual(self.engine.ask_attributed("What does Ravi prefer?").evidence_ids, ["m"])

    def test_direct_report_and_mismatched_grammatical_owner(self):
        query = "What does Ravi prefer?"
        self.engine.ingest([record("Ravi", "Ravi", "Meera prefers tea.")])
        self.reject(query, "No explicit preference for subject")
        self.engine.ingest([record("Ravi", "Ravi", "I prefer coffee.")])
        self.assertEqual(self.engine.ask_attributed(query).answer, "Ravi prefers coffee.")
        self.reject("Which tea does Ravi personally prefer?", "Different topic")
