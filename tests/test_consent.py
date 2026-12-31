import unittest
from itertools import product

from chronis.consent import is_permitted
from chronis.transcript import Transcript


class ConsentTests(unittest.TestCase):
    def test_all_flag_and_tombstone_combinations(self):
        for deleted, private, revoked in product((False, True), repeat=3):
            with self.subTest(deleted=deleted, private=private, revoked=revoked):
                row = Transcript.parse(dict(
                    id="m1", timestamp="2026-01-01T00:00:00Z", speaker="A",
                    subject="B", text="B enjoys cricket.", is_deleted=deleted,
                    off_record=private, session_id="s1",
                ))
                tombstones = {"m1"} if revoked else {"other"}
                self.assertEqual(is_permitted(row, tombstones), not any(
                    (deleted, private, revoked)
                ))
