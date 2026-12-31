"""Temporal algebra independent of linguistic extraction."""

import unittest
from datetime import datetime, timedelta

from chronis.temporal import Claim, Fact, LOCAL, resolve
from chronis.transcript import Transcript


def day(number):
    return datetime(2026, 3, number, tzinfo=LOCAL)


def source(key, value, start, end=None, kind="sustained_update", *, recorded=1, change=False):
    row = Transcript(key, day(recorded), "Sam", "Sam", "Example.", False, False, "session")
    return Claim.bind(row, Fact("drink", value, day(start), day(end) if end else None,
                                kind, change))


class TemporalTests(unittest.TestCase):
    def test_expiring_exception_masks_but_never_truncates_permanent_preference(self):
        base = source("base", "tea", 1)
        trip = source("trip", "water", 9, 16, "temporary_exception")
        tick = timedelta(microseconds=1)
        for instant, expected in [(day(9) - tick, base), (day(9), trip),
                                  (day(16) - tick, trip), (day(16), base)]:
            with self.subTest(instant=instant):
                result = resolve([trip, base], "drink", instant)
                self.assertEqual(result.active, (expected,))
                self.assertEqual(result.answer().evidence_ids, [expected.source_id])
                self.assertEqual(result.answer().claim_type, expected.relationship)
                self.assertIsNone(next(c for c in result.history if c.source_id == "base").valid_to)

    def test_change_during_exception_survives_expiry(self):
        rows = [source("a", "tea", 1), source("b", "water", 9, 16, "temporary_exception"),
                source("c", "coffee", 12, recorded=12, change=True)]
        self.assertEqual(resolve(rows, "drink", day(13)).answer().answer, "water")
        after = resolve(reversed(rows), "drink", day(16))
        self.assertEqual(after.answer().evidence_ids, ["c"])
        self.assertEqual(after.history[0].valid_to, day(12))
        self.assertEqual(after.history[0].ended_by, ("c",))
        self.assertIsNone(rows[0].valid_to)

    def test_late_disclosure_and_out_of_order_replacements(self):
        rows = [source("a", "tea", 1), source("b", "water", 10, recorded=18, change=True),
                source("c", "coffee", 15, recorded=15, change=True)]
        early = resolve(rows, "drink", day(12))
        self.assertEqual(early.history, (rows[0],))
        self.assertEqual(early.answer().answer, "tea")
        late = resolve(reversed(rows), "drink", day(12), day(18))
        self.assertEqual(late.answer().answer, "water")
        self.assertEqual({c.source_id: c.ended_by for c in late.history},
                         {"a": ("b",), "b": ("c",), "c": ()})
        self.assertEqual(resolve(rows, "drink", day(18)).answer().answer, "coffee")

    def test_scoped_fact_is_absent_outside_three_days(self):
        fact = source("event", "water", 10, 13, "time_scoped_fact")
        for d in range(9, 15):
            answer = resolve([fact], "drink", day(d)).answer()
            self.assertEqual(answer.evidence_ids, ["event"] if 10 <= d < 13 else [])

    def test_disagreement_without_a_replacement_is_unresolved(self):
        rows = [source("a", "tea", 1), source("b", "water", 2, recorded=2)]
        answer = resolve(rows, "drink", day(3)).answer()
        self.assertEqual(answer.status, "contradiction")
        self.assertEqual(answer.claim_type, "unresolved_contradiction")
        self.assertEqual(answer.evidence_ids, ["a", "b"])
        self.assertIn("tea", answer.answer)
        self.assertIn("water", answer.answer)

    def test_invalid_time_or_relationship_is_rejected(self):
        with self.assertRaises(ValueError):
            resolve([], "drink", day(1).replace(tzinfo=None))
        with self.assertRaises(ValueError):
            resolve([], "drink", day(1), day(1).replace(tzinfo=None))
        for start, end, kind in [(3, 2, "time_scoped_fact"), (2, 2, "temporary_exception"),
                                 (1, None, "temporary_exception"), (1, None, "unknown")]:
            with self.assertRaises(ValueError):
                source("bad", "tea", start, end, kind)
