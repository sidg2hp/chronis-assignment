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

    def test_requires_exactly_the_eight_transcript_fields(self):
        for name in self.row:
            with self.subTest(missing=name), self.assertRaises(ValueError):
                Transcript.parse({k: v for k, v in self.row.items() if k != name})
        with self.assertRaises(ValueError):
            Transcript.parse({**self.row, "confidence": 0.5})

    def test_rejects_malformed_timestamps(self):
        for value in (
            "2026-01-01X12:00:00Z", "2026-01-01T10:00:00+05:60",
            "2026-02-29T00:00:00Z", "2026-01-01T24:00:00Z",
            "2026-01-01T12:60Z", "2026-01-01T12:00:60Z",
            "2026-01-01T12:00:00", "2026-01-01T12:00:00+24:00",
            "2026-01-01T00:00:00Z junk", "0001-01-01T00:00:00+01:00",
            None, 123, True,
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Transcript.parse({**self.row, "timestamp": value})

    def test_fractional_seconds_and_negative_offset(self):
        row = {**self.row, "timestamp": "2024-02-29T23:59:59.123456-03:00"}
        self.assertEqual(Transcript.parse(row).timestamp,
                         datetime(2024, 3, 1, 2, 59, 59, 123456, timezone.utc))

    def test_constructor_cannot_bypass_validation(self):
        valid = {**self.row, "timestamp": datetime(2026, 1, 1, tzinfo=timezone.utc)}
        for change in ({"off_record": "false"}, {"is_deleted": 0},
                       {"subject": 42}, {"timestamp": datetime(2026, 1, 1)}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                Transcript(**{**valid, **change})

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
