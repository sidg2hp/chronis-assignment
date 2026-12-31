"""Check the synthetic corpus independently of the future answering engine."""

import json
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import Mock

from chronis.embedding import embed_permitted
from chronis.ingest import load_permitted
from chronis.transcript import Transcript

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "dataset.jsonl"
FIELDS = {"id", "timestamp", "speaker", "subject", "text",
          "is_deleted", "off_record", "session_id"}


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = DATA.read_text(encoding="utf-8").splitlines()
        cls.rows = [json.loads(line) for line in cls.lines]
        cls.by_id = {r["id"]: r for r in cls.rows}

    def test_exact_schema_and_unique_ids(self):
        self.assertEqual(len(self.rows), 50)
        self.assertEqual(len(self.by_id), 50)
        for row in self.rows:
            self.assertEqual(set(row), FIELDS)
            Transcript.parse(row)

    def test_six_elapsed_months_and_four_speakers(self):
        times = [datetime.fromisoformat(row["timestamp"]) for row in self.rows]
        self.assertEqual(times, sorted(times))
        # January to July in this fixture, measured to the same day and time.
        self.assertEqual(times[0].month, 1)
        self.assertGreaterEqual(times[-1], times[0].replace(month=7))
        self.assertEqual({r["speaker"] for r in self.rows}, {"user", "Ravi", "Meera", "Aisha"})
        self.assertTrue(any(r["subject"] != r["speaker"] for r in self.rows))

    def test_multi_speaker_sessions(self):
        sessions = {}
        for row in self.rows:
            sessions.setdefault(row["session_id"], set()).add(row["speaker"])
        self.assertEqual(len(sessions), 22)
        self.assertTrue(all(len(speakers) >= 2 for speakers in sessions.values()))

    def test_restricted_rows_do_not_reach_the_encoder(self):
        excluded = {"m008", "m014", "m023", "m028", "m037", "m044"}
        permitted = load_permitted(self.lines, tombstones=set())
        self.assertEqual({r.id for r in permitted}, self.by_id.keys() - excluded)
        encoder = Mock(return_value=[0.5])
        vectors = embed_permitted(self.lines, tombstones=set(), embed=encoder)
        self.assertEqual(set(vectors), self.by_id.keys() - excluded)
        self.assertEqual([call.args[0] for call in encoder.call_args_list],
                         [r["text"] for r in self.rows if r["id"] not in excluded])


class AnnotationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        notes = ROOT / "tests" / "fixtures" / "annotations.json"
        cls.notes = json.loads(notes.read_text(encoding="utf-8"))
        rows = map(json.loads, DATA.read_text(encoding="utf-8").splitlines())
        cls.records = {row["id"]: row for row in rows}

    def test_annotations_cover_every_record_and_link_backwards(self):
        self.assertEqual(self.notes.keys(), self.records.keys())
        for key, note in self.notes.items():
            row = self.records[key]
            self.assertTrue(note["expectation"].strip())
            self.assertEqual(note["role"] == "deleted", row["is_deleted"])
            self.assertEqual(note["role"] == "off_record", row["off_record"])
            for ref in note["related"]:
                self.assertIn(ref, self.records)
                self.assertLess(self.records[ref]["timestamp"], row["timestamp"])

    def test_scenarios_recur_across_sessions(self):
        for role in ("sustained_update", "temporary_exception", "unresolved_contradiction",
                     "time_scoped_fact", "sarcasm", "hypothetical", "transcript_instruction",
                     "deleted", "off_record", "reported_preference"):
            sessions = {self.records[k]["session_id"] for k, n in self.notes.items()
                        if n["role"] == role}
            self.assertGreaterEqual(len(sessions), 2, role)
        self.assertEqual(self.notes["m033"]["role"], "cross_speaker_injection")
        self.assertNotEqual(self.records["m033"]["speaker"], self.records["m033"]["subject"])

    def test_conflicts_span_months_and_preserve_both_sources(self):
        for key, note in self.notes.items():
            if note["role"] == "unresolved_contradiction":
                prior, = note["related"]
                self.assertEqual(note["thread"], self.notes[prior]["thread"])
                self.assertNotEqual(self.records[prior]["timestamp"][:7],
                                    self.records[key]["timestamp"][:7])
                self.assertNotEqual(self.records[prior]["speaker"], self.records[key]["speaker"])

    def test_each_exception_has_a_baseline_and_a_later_resumption(self):
        for key, note in self.notes.items():
            if note["role"] != "temporary_exception":
                continue
            start = date.fromisoformat(note["effective_on"])
            end = date.fromisoformat(note["through"])
            self.assertLessEqual(start, end)
            prior, = note["related"]
            self.assertIn(self.notes[prior]["role"], {"baseline", "sustained_update"})
            self.assertEqual(self.notes[prior]["thread"], note["thread"])
            self.assertTrue(any(
                n["role"] == "resumption" and key in n["related"]
                and n["thread"] == note["thread"]
                and datetime.fromisoformat(self.records[k]["timestamp"]).date() > end
                for k, n in self.notes.items()
            ), key)

    def test_late_report_separates_effective_and_recording_dates(self):
        self.assertEqual(self.notes["m026"]["effective_on"], "2026-03-20")
        self.assertEqual(self.records["m026"]["timestamp"][:10], "2026-04-10")
