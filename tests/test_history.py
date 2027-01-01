"""Exercise the normal transcript, consent, extraction and historical read paths."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from chronis.engine import MemoryEngine
from chronis.temporal import LOCAL


def at(day, clock="12:00:00"):
    return datetime.fromisoformat(f"2026-{day}T{clock}").replace(tzinfo=LOCAL)


def line(key, day, text, **flags):
    return json.dumps(dict(id=key, speaker="Uma", subject="Uma", text=text, session_id="s",
                           timestamp=at(day).isoformat(), off_record=flags.get("off_record", False),
                           is_deleted=flags.get("is_deleted", False)))


class HistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "ledger.sqlite"
        self.engine = MemoryEngine(self.path)
        data = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
        self.rows = data.read_text(encoding="utf-8").splitlines()

    def breakfast(self, known):
        return self.engine.resolve("user", "breakfast drink", valid_at=at("03-25"), known_at=known)

    def test_future_fact_in_past_query(self):
        self.engine.ingest(reversed(self.rows))
        early = self.breakfast(at("03-25"))
        self.assertEqual(early.answer().answer, "filter coffee")
        self.assertEqual(early.answer().evidence_ids, ["m001", "m019"])
        self.assertTrue(all(c.valid_to is None and not c.ended_by for c in early.history))
        self.assertEqual(early, self.engine.resolve("user", "breakfast drink", valid_at=at("03-25")))
        self.assertEqual(early.answer(), self.breakfast(at("04-10", "08:46:59")).answer())
        late = self.breakfast(at("04-11"))
        self.assertEqual(late.answer().evidence_ids, ["m026"])
        self.assertEqual(late.answer().answer, "masala tea")
        change, = late.active
        self.assertEqual(change.valid_from, at("03-20", "00:00:00"))
        self.assertEqual(change.recorded_at, at("04-10", "08:47:00"))
        self.assertEqual(self.breakfast(change.recorded_at).active, (change,))
        self.assertEqual([c.source_id for c in late.history], ["m001", "m019", "m026"])
        for c in late.history[:2]:
            self.assertEqual(c.ended_by, ("m026",))
            self.assertEqual(c.valid_to, change.valid_from)
        self.assertEqual(self.engine.ask_temporal(
            "user", "breakfast drink", valid_at=change.valid_from - timedelta(microseconds=1),
            known_at=late.known_at).answer, "filter coffee")
        # An early query must be identical even if later rows were never ingested.
        self.engine.ingest(self.rows, recorded_before=at("03-26", "00:00:00"))
        self.assertEqual(self.breakfast(at("03-25")), early)

    def test_delete_late_report_reopens_prior_intervals_even_after_restart(self):
        self.engine.ingest(self.rows)
        self.assertIn("m026", self.engine.summary("user").evidence_ids)
        self.engine.delete("m026")
        for restart in (False, True):
            if restart:
                self.engine = MemoryEngine(self.path)
                self.engine.ingest(self.rows)
            self.assertFalse(any(self.engine.trace("m026").values()))
            self.assertEqual(self.breakfast(at("04-11")).answer().answer, "filter coffee")
            self.assertEqual(self.breakfast(at("04-11")).history,
                             self.breakfast(at("03-25")).history)
            self.assertNotIn("m026", self.engine.summary("user").evidence_ids)
            for c in self.engine.timeline("user"):
                self.assertNotIn("m026", c.ended_by)

    def test_expiry_without_a_resumption_record_and_with_a_warm_summary(self):
        rows = [line("base", "01-01", "I prefer tea."),
                line("update", "02-01", "I now prefer coffee."),
                line("trip", "03-01", "From March 9 through March 15, I prefer water."),
                line("later", "03-17", "The bus arrived."),
                line("private", "03-10", "I now prefer soda.", off_record=True),
                line("deleted", "03-11", "I now prefer juice.", is_deleted=True)]
        self.engine.ingest(reversed(rows))
        self.assertEqual(self.engine.summary("Uma").evidence_ids, ("update",))
        for day, value, key in [("01-31", "tea", "base"), ("03-08", "coffee", "update"),
                                ("03-09", "water", "trip"), ("03-15", "water", "trip"),
                                ("03-16", "coffee", "update")]:
            answer = self.engine.ask_temporal("Uma", "preference", valid_at=at(day, "00:00:00"))
            self.assertEqual((answer.answer, answer.evidence_ids), (value, [key]))
        self.assertEqual(self.engine.ask_attributed("What does Uma prefer?").answer,
                         "Uma prefers coffee.")
        self.assertEqual([c.source_id for c in self.engine.timeline("Uma")],
                         ["base", "update", "trip"])
        self.engine.delete("trip")
        self.assertEqual(self.engine.ask_temporal(
            "Uma", "preference", valid_at=at("03-10")).evidence_ids, ["update"])

    def test_contradiction_is_derived_only_when_both_accounts_are_known(self):
        self.engine.ingest(self.rows)
        def receipt(day):
            return self.engine.resolve("Ravi", "kestrel camera payment",
                                       valid_at=at("01-22"), known_at=at(day))
        self.assertEqual(receipt("01-31").answer().evidence_ids, ["m006"])
        both = receipt("03-01")
        self.assertEqual(both.relationship, "unresolved_contradiction")
        self.assertEqual(both.answer().status, "contradiction")
        self.assertEqual(both.answer().evidence_ids, ["m006", "m015"])
        self.assertEqual([(c.speaker, c.subject, c.value) for c in both.active],
                         [("Ravi", "Ravi", "8400 rupees"), ("Aisha", "Ravi", "7800 rupees")])
        self.assertTrue(all(c.session_id for c in both.active))
        self.engine.delete("m015")
        self.assertEqual(receipt("03-01").answer(), receipt("01-31").answer())

    def test_actual_routines_and_single_day_exceptions(self):
        self.engine.ingest(self.rows)
        for key, day, expected in [
            ("weekday run", "02-10", "paused"),
            ("weekday run", "02-16", "three kilometres"),
            ("weekday run", "04-06", "five kilometres"),
            ("weekday run", "05-29", "two kilometres"),
            ("weekday run", "05-30", "five kilometres"),
            ("Friday caption location", "03-13", "library"),
            ("Friday caption location", "03-20", "home"),
            ("Friday caption location", "06-26", "home"),
            ("Friday caption location", "07-03", "studio"),
        ]:
            with self.subTest(key=key, day=day):
                self.assertEqual(self.engine.ask_temporal(
                    "user", key, valid_at=at(day, "20:00:00")).answer, expected)

    def test_time_scoped_fact_never_becomes_an_open_ended_state(self):
        self.engine.ingest([line("a", "03-01", "From March 9 through March 11, my venue is Hall A."),
                            line("bad", "03-02", "From February 31 through March 3, my venue is Hall B.")])
        self.assertEqual(len(self.engine.timeline("Uma")), 1)
        for day in ("03-08", "03-09", "03-11", "03-12"):
            result = self.engine.ask_temporal("Uma", "venue", valid_at=at(day, "00:00:00"))
            if day in ("03-09", "03-11"):
                self.assertEqual(result.claim_type, "time_scoped_fact")
                self.assertEqual(result.evidence_ids, ["a"])
            else:
                self.assertEqual(result.status, "insufficient_evidence")
                self.assertEqual(result.evidence_ids, [])

    def test_multiple_properties_and_successive_changes_in_one_record(self):
        self.engine.ingest([line("one", "04-15",
                                 "My bus route is Hill Road and my notebook is violet. "
                                 "I've changed my bus route to Elm Street on April 20.")])
        for predicate, day, expected in (("bus route", "04-16", "Hill Road"),
                                         ("notebook", "04-16", "violet"),
                                         ("bus route", "04-21", "Elm Street")):
            result = self.engine.ask_temporal("Uma", predicate, valid_at=at(day))
            self.assertEqual((result.answer, result.evidence_ids), (expected, ["one"]))
        self.engine.delete("one")
        self.assertEqual(self.engine.timeline("Uma"), ())

    def test_simultaneous_incompatible_accounts_in_one_row_remain_unresolved(self):
        self.engine.ingest([line("same", "01-01", "My route is Cedar. My route is Oak.")])
        result = self.engine.ask("What is Uma's route?")
        self.assertEqual(result.status, "contradiction")
        self.assertEqual(result.evidence_ids, ["same"])
        self.assertIn("Cedar", result.answer)
        self.assertIn("Oak", result.answer)

    def test_trailing_interval_does_not_replace_preference_permanently(self):
        self.engine.ingest([line("usual", "01-01", "I like pears."),
                            line("week", "01-05", "I prefer plums from January 6 to January 12.")])
        for day, value in (("01-05", "pears"), ("01-12", "plums"), ("01-13", "pears")):
            self.assertEqual(self.engine.ask_temporal(
                "Uma", "preference", valid_at=at(day)).answer, value)
