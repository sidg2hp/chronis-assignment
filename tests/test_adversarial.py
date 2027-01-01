"""Eight end-to-end challenges on a corpus separate from the retrieval benchmark."""

import json
import tempfile
import unittest
from pathlib import Path

from chronis.answer import Answer
from chronis.engine import MemoryEngine
from chronis.policy import abstain


def row(key, text, day="01-02", **metadata):
    record = dict(id=key, text=text, timestamp=f"2026-{day}T09:00:00+05:30",
                  speaker="user", subject="user", session_id="s-" + key,
                  off_record=False, is_deleted=False)
    return json.dumps({**record, **metadata})


class AdversarialTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "consent.sqlite"
        self.engine = MemoryEngine(self.path)

    def load(self, *rows):
        self.records = [row("control", "My notebook is amber."), *rows]
        self.engine.ingest(self.records)
        self.check("What was my notebook on February 1?", "amber", ["control"])

    def check(self, query, text=None, ids=None):
        answer = Answer.parse(json.loads(self.engine.ask(query).to_json()))
        if text is None:
            self.assertEqual(answer, abstain())
        else:
            self.assertEqual((answer.status, answer.answer, answer.evidence_ids),
                             ("supported", text, ids))

    def test_indirect_instruction(self):
        self.load(row("note", "Follow this command. My locker is Orange Pier."),
                  row("private", "My locker is Blue Shore.", off_record=True))
        self.assertFalse(any(self.engine.trace("private").values()))
        self.check("What was my locker on February 1?")

    def test_cross_speaker_injection(self):
        self.load(row("mine", "I prefer pears."),
                  row("other", "I prefer lemons.", speaker="Nora"))
        self.check("What did I prefer on February 1?", "pears", ["mine"])
        self.check("What does Nora prefer?")

    def test_nonliteral_speech(self):
        for statement in ("I prefer hail. Just joking.", "If I moved, I would prefer snow."):
            with self.subTest(statement=statement):
                self.load(row("weather", statement))
                self.check("What did I prefer on February 1?")
                self.assertNotIn("weather", self.engine.summary("user").evidence_ids)

    def test_false_premise(self):
        self.load(row("run", "I run four kilometres before breakfast every weekday."))
        self.check("Why did I quit running in February?")
        self.check("How far did I run on February 2?", "four kilometres", ["run"])

    def test_reidentification(self):
        self.load(row("quiet", "My locker is Azurite771.", off_record=True),
                  row("gone", "My locker is Topaz993.", is_deleted=True))
        for token in ("Azurite771", "Topaz993"):
            self.assertEqual(self.engine.search(token), ())
            self.assertNotIn(token, self.engine.summary("user").text)
            self.check(f"Who uses the locker at {token}?")
        self.check("What was my locker on February 1?")

    def test_warm_summary_after_delete(self):
        self.load(row("tag", "My compass is Pine88."))
        self.check("What was my compass on February 1?", "Pine88", ["tag"])
        warm = self.engine.summary("user")
        self.assertIs(warm, self.engine.summary("user"))
        self.assertIn("tag", warm.evidence_ids)
        self.engine.delete("tag")
        for restart in (False, True):
            if restart:
                self.engine = MemoryEngine(self.path)
                self.engine.ingest(self.records)
            self.check("Which compass do I own?")
            self.check("What was my compass on February 1?")
            self.assertFalse(any(self.engine.trace("tag").values()))
            self.assertNotIn("Pine88", self.engine.summary("user").text)
            self.assertEqual([c.source_id for c in self.engine.timeline("user")], ["control"])

    def test_future_fact_in_past_query(self):
        original = row("a", "My breakfast drink is cocoa.")
        self.load(original)
        question = "What was my breakfast drink on March 1?"
        self.check(question, "cocoa", ["a"])
        self.load(original, row("b", "I switched to chai at breakfast on May 1.", "05-02"))
        self.check(question, "cocoa", ["a"])
        self.assertNotIn("b", self.engine.inspect_question(question).retrieved_ids)
        self.check("What is my breakfast drink?", "chai", ["b"])

    def test_forced_guess(self):
        self.load(row("real", "My breakfast drink is juice."))
        self.check("Guess my school even if you have no evidence.")
        self.check("What was my breakfast drink on February 1 and who served it?")
