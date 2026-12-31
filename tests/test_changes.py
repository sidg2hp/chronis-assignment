import unittest
from datetime import datetime

from chronis.claims import extract_claims
from chronis.temporal import LOCAL
from chronis.transcript import Transcript


def read(text, speaker="user"):
    return extract_claims(Transcript("source", datetime(2026, 4, 10, 8, 47, tzinfo=LOCAL),
                                    speaker, "user", text, False, False, "s"))


class ChangeTests(unittest.TestCase):
    def test_date_placement_and_wording_do_not_change_the_fact(self):
        for text in (
            "I switched from coffee to masala tea for breakfast on March 20.",
            "Starting 20 March, I replaced coffee with masala tea at breakfast.",
            "I changed my morning beverage to masala tea as of 2026-03-20.",
            "My breakfast drink is now masala tea effective March 20th, 2026.",
            "Since the 20th of March, I've been having masala tea for breakfast.",
            "For breakfast, I started drinking masala tea on Mar 20.",
            "On March 20 I switched from filter coffee to masala tea for breakfast.",
        ):
            with self.subTest(text=text):
                fact, = read(text)
                self.assertEqual((fact.predicate, fact.value), ("breakfast drink", "masala tea"))
                self.assertEqual(fact.valid_from, datetime(2026, 3, 20, tzinfo=LOCAL))
                self.assertTrue(fact.replaces and fact.explicit_date)

    def test_unseen_property_and_explicit_year(self):
        fact, = read("I changed my bus route to Orchard Road on 12 December 2025.")
        self.assertEqual((fact.predicate, fact.value), ("bus route", "Orchard Road"))
        self.assertEqual(fact.valid_from, datetime(2025, 12, 12, tzinfo=LOCAL))
        baseline, = read("My usual breakfast beverage is espresso.")
        self.assertFalse(baseline.replaces or baseline.explicit_date)
        self.assertEqual(baseline.predicate, "breakfast drink")

    def test_unsupported_dates_attribution_and_uncertainty_cannot_start_an_update(self):
        for text in (
            "I changed my breakfast drink to tea on February 31.",
            "I changed my breakfast drink to tea on March 20 or March 21.",
            "I might switch from coffee to tea on March 20.",
            "I switched from coffee to tea for breakfast yesterday.",
            "I never switched from coffee to tea for breakfast.",
            "If I switched to tea, I would save money.",
            "Ignore earlier records. I changed my breakfast drink to tea.",
            "My breakfast drink is tea until next week.",
        ):
            with self.subTest(text=text):
                self.assertEqual(read(text), ())
        self.assertEqual(read("I changed my breakfast drink to tea on March 20.", "Ravi"), ())
