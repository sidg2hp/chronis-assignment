import unittest
from datetime import datetime, timezone

from chronis.transcript import Transcript


class TranscriptTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(
            id="m1", timestamp="2026-01-01T00:30:00+05:30", speaker="Ravi",
            subject="Meera", text="Meera likes tea.", is_deleted=False,
            off_record=False, session_id="s1",
        )

    def test_preserves_attribution_and_normalizes_time(self):
        item = Transcript.parse(self.row)
        self.assertEqual((item.speaker, item.subject), ("Ravi", "Meera"))
        self.assertEqual(item.timestamp, datetime(2025, 12, 31, 19, tzinfo=timezone.utc))
        self.assertNotIn(self.row["text"], repr(item))

    def test_rejects_ambiguous_or_malformed_input(self):
        for change in ({"id": " m1"}, {"text": " "}, {"timestamp": "2026-03-01"},
                       {"speaker": None}, {"extra": "unexpected"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                Transcript.parse({**self.row, **change})

    def test_privacy_flags_are_required_and_strict(self):
        for field in ("is_deleted", "off_record"):
            for value in (None, 0, 1, "false", "true"):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    Transcript.parse({**self.row, field: value})
            with self.assertRaises(ValueError):
                Transcript.parse({k: v for k, v in self.row.items() if k != field})
