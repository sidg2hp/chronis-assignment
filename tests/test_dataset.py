"""Check the synthetic corpus independently of the future answering engine."""

import json
import unittest
from datetime import datetime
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
