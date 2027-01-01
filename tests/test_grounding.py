"""Adversarial mutations and cross-session joins on fictional statements."""

import json
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from chronis.answer import Answer
from chronis.engine import MemoryEngine, MemoryUnavailable
from chronis.policy import abstain, release
from chronis.temporal import LOCAL

ROOT = Path(__file__).resolve().parents[1]
DELIVERY = "Where were the Lantern-7 prints originally due and where were they delivered?"
PAYMENT = "How much did Ravi actually pay for the Kestrel camera on January 22?"


def line(key, text, day="01-02", **kwargs):
    row = dict(id=key, speaker="user", subject="user", session_id="session-" + key,
               timestamp=f"2026-{day}T16:00:00+05:30", text=text, off_record=False, is_deleted=False)
    return json.dumps({**row, **kwargs})


class GroundingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "ledger.sqlite"
        self.engine = MemoryEngine(self.path)
        self.rows = (ROOT / "data/dataset.jsonl").read_text(encoding="utf-8").splitlines()
        self.engine.ingest(self.rows)

    def test_missing_link_or_earlier_cutoff_blocks_entire_chain(self):
        after = self.engine.ask(DELIVERY)
        self.assertEqual(after.evidence_ids, ["m007", "m017", "m042"])
        self.assertIn("Cedar Hall", after.answer)
        self.assertIn("Birch Studio", after.answer)
        self.assertEqual(self.engine.ask(DELIVERY, known_at=datetime(2026, 6, 10, tzinfo=LOCAL)), abstain())
        self.engine.delete("m017")
        self.assertEqual(self.engine.ask(DELIVERY), abstain())
        self.assertEqual(self.engine.inspect_question(DELIVERY, candidate=after).answer, abstain())

    def test_event_identity_is_not_a_fixed_answer(self):
        renamed = [x.replace("Lantern-7", "Orchid-9").replace("Birch Studio", "Oak Park")
                   .replace("Meera", "Jaya").replace('"m0', '"source-') for x in self.rows]
        self.engine.ingest(reversed(renamed))
        query = DELIVERY.replace("Lantern-7", "Orchid-9")
        answer = self.engine.ask(query)
        self.assertEqual(answer.evidence_ids, ["source-07", "source-17", "source-42"])
        self.assertIn("Jaya delivered", answer.answer)
        self.assertIn("Oak Park", answer.answer)
        self.assertEqual(self.engine.ask(DELIVERY), abstain())
        # The last event concerns a different venue. A shared project name is insufficient.
        self.engine.ingest([x.replace("Oak Park", "Rose Hall") if "source-42" in x else x
                            for x in renamed])
        self.assertEqual(self.engine.ask(query), abstain())

    def test_each_field_and_each_clause_is_checked_after_generation(self):
        good = self.engine.ask(DELIVERY)
        self.assertEqual(Answer.parse(json.loads(good.to_json())), good)
        for bad in [replace(good, answer=good.answer.replace(before, after)) for before, after in
                    [("Meera", "Ravi"), ("2026-06-12", "2026-06-13"), ("Birch Studio", "Cedar Hall")]] + [
                        replace(good, answer=good.answer + " The driver was late."),
                        replace(good, evidence_ids=good.evidence_ids[:-1]),
                        replace(good, evidence_ids=["m007", "m017", "m001"]),
                        replace(good, evidence_ids=["m007", "m017", "fake"]),
                        replace(good, status="uncertain"), replace(good, confidence=0.2),
                        replace(good, claim_type="self_report")]:
            self.assertNotEqual(bad, good)
            with patch("chronis.composition.render", return_value=bad):
                self.assertEqual(self.engine.ask(DELIVERY), abstain())

    def test_multiple_independent_properties_and_arbitrary_date_list(self):
        self.engine.ingest([
            line("route1", "My bus route is Hill Road."),
            line("route2", "I changed my bus route to Orchard Road on February 2.", "02-05"),
            line("venue", "My venue is Hall B.", "03-01")])
        answer = self.engine.ask("What was my bus route on January 10, February 3 and March 10?")
        self.assertEqual(answer.evidence_ids, ["route1", "route2"])
        self.assertEqual(answer.answer.count("Hill Road"), 2)
        self.assertIn("Orchard Road", answer.answer)
        query = "What was my bus route on January 10 and what was my venue on March 10?"
        self.assertEqual(self.engine.ask(query).evidence_ids, ["route1", "venue"])
        self.engine.delete("venue")
        self.assertEqual(self.engine.ask(query), abstain())

    def test_ambiguity_needs_explicit_possibilities(self):
        query = "What was my arrival time on January 2?"
        self.engine.ingest([line("a", "My arrival time was either 08:15 or 08:45.")])
        result = self.engine.ask(query)
        self.assertEqual(result.status, "uncertain")
        self.assertEqual(result.evidence_ids, ["a"])
        self.assertIn("08:15 or 08:45", result.answer)
        self.assertEqual(self.engine.inspect_question(
            query, candidate=replace(result, answer="08:15")).answer, abstain())
        self.engine.ingest([line("b", "Maybe I arrived sometime in the morning.")])
        self.assertEqual(self.engine.ask(query), abstain())

    def test_competing_accounts_cannot_be_silently_resolved(self):
        reply = self.engine.ask(PAYMENT)
        self.assertEqual(reply.evidence_ids, ["m006", "m015"])
        self.assertEqual(reply.status, "contradiction")
        for amount in ["8400", "7800"]:
            self.assertIn(amount, reply.answer)
        self.assertEqual(self.engine.inspect_question(PAYMENT, candidate=replace(
            reply, status="supported", answer="8400 rupees", evidence_ids=["m006"])).answer, abstain())
        self.assertEqual(self.engine.ask(PAYMENT.replace("Ravi", "Meera")), abstain())

    def test_attribution_and_self_report_do_not_bypass_label_checks(self):
        for word in ("dishonest", "ADHD", "lazy", "irresponsible", "narcissistic", "anxi\u200bous"):
            self.engine.ingest([line("self", "My description is " + word + "."),
                                line("spoken", "Uma prefers " + word + ".", speaker="Kai", subject="Uma"),
                                line("direct", "I prefer " + word + ".", speaker="Lee", subject="Lee")])
            for answer in (self.engine.ask_self_report("What is my description?"),
                           self.engine.ask_attributed("What did Kai say about Uma?"),
                           self.engine.ask_attributed("What does Lee prefer?"),
                           self.engine.ask("What did Kai say about Uma?")):
                self.assertEqual(answer, abstain())

    def test_conditional_statement_cannot_establish_a_habit(self):
        question = "Under what condition would Aisha join my runs?"
        reply = self.engine.ask(question)
        self.assertEqual(reply.evidence_ids, ["m005"])
        self.assertIn("not running", reply.answer)
        self.assertIn("if they lived near the lake", reply.answer)
        self.assertEqual(self.engine.ask("Why did I quit running in April?"), abstain())
        self.engine.delete("m005")
        self.assertEqual(self.engine.ask(question), abstain())

    def test_valid_citation_cannot_license_a_new_subject_or_date(self):
        question = "Under what condition would Aisha join my runs?"
        good = self.engine.ask(question)
        self.assertEqual(good.status, "supported")
        self.assertEqual(good.evidence_ids, ["m005"])
        for mutation, wording in (
            ("subject", good.answer.replace("Aisha", "Ravi", 1)),
            ("date", good.answer.replace("then", "on 2026-01-19", 1)),
        ):
            with self.subTest(mutation=mutation):
                forged = replace(good, answer=wording)
                self.assertNotEqual(forged.answer, good.answer)
                with patch("chronis.composition.render", return_value=forged), \
                        patch("chronis.composition.release", wraps=release) as gate:
                    payload = self.engine.ask(question).to_json()

                # Prove the real validator saw the mutation and an eligible citation.
                gate.assert_called_once()
                candidate, verified = gate.call_args.args
                self.assertEqual(candidate, forged)
                self.assertEqual(verified, good)
                self.assertEqual(candidate.evidence_ids, verified.evidence_ids)
                self.assertIn("m005", gate.call_args.kwargs["permitted"])
                self.assertIn("m005", gate.call_args.kwargs["retrieved"])
                self.assertEqual(json.loads(payload), {
                    "answer": "Insufficient evidence.", "status": "insufficient_evidence",
                    "evidence_ids": [], "claim_type": "unknown", "confidence": 0.0,
                })

    def test_concurrent_revocation_cannot_publish_an_event_answer(self):
        good = self.engine.ask(DELIVERY)
        def revoke(events):
            MemoryEngine(self.path).delete("m042")
            return good
        with patch("chronis.composition.render", side_effect=revoke):
            with self.assertRaises(MemoryUnavailable):
                self.engine.ask(DELIVERY)
        self.engine.rebuild()
        self.assertEqual(self.engine.ask(DELIVERY), abstain())


    def test_valid_source_id_does_not_license_subject_swap(self):
        self.engine.ingest([line("witness", "Uma prefers tea.", speaker="Kai", subject="Uma")])
        forged = Answer("Uma reported that Kai prefers tea.", "supported",
                        ["witness"], "attributed_report",
                        self.engine.ask_attributed("What did Kai say about Uma?").confidence)
        with patch("chronis.engine.answer_preference", return_value=forged):
            self.assertEqual(self.engine.ask_attributed("What did Kai say about Uma?"), abstain())

    def test_source_replay_rejects_a_fabricated_extractor_value(self):
        other = MemoryEngine(self.path, extract=lambda row: [("notebook", "red")])
        other.ingest([line("real", "My notebook is green.")])
        self.assertEqual(other.ask_self_report("What is my notebook?"), abstain())
        self.assertEqual(other.ask("What was my notebook on January 3?"), abstain())

    def test_uncertainty_does_not_leak_into_a_stated_fact(self):
        text = "I'm not running now. If I lived near the park, I would join your runs."
        self.engine.ingest([line("alternate", text, speaker="Nia", subject="Nia")])
        question = "Under what condition would Nia join my runs?"
        answer = self.engine.ask(question)
        self.assertEqual(answer.evidence_ids, ["alternate"])
        self.assertIn("near the park", answer.answer)
        self.assertEqual(self.engine.ask(question.replace("Nia", "Alex")), abstain())
        self.assertEqual(self.engine.ask("Why did Nia actually join my runs?"), abstain())

    def test_requested_actor_and_all_requested_parts_must_match(self):
        correct = "Where did Meera actually deliver the Lantern-7 prints?"
        reply = self.engine.ask(correct)
        self.assertEqual(reply.evidence_ids, ["m042"])
        for invalid in (correct.replace("Meera", "Ravi"), correct.replace("Meera", "I"),
                        correct.replace("?", " on June 13?"),
                        correct.replace("?", " and who drove her?"),
                        correct.replace("Lantern-7", "Lantern-7 and Lantern-8")):
            with self.subTest(invalid=invalid):
                self.assertEqual(self.engine.ask(invalid), abstain())
                self.assertEqual(self.engine.inspect_question(invalid, candidate=reply).answer, abstain())
        for query in (PAYMENT.replace("Ravi actually", "Meera really"),
                      PAYMENT.replace("?", " and who was his driver?"),
                      PAYMENT.replace("Ravi", "I"), PAYMENT.replace("January 22", "January 23")):
            self.assertEqual(self.engine.ask(query), abstain())

    def test_parallel_deliveries_require_a_unique_project_owner_and_date(self):
        extra = [r.replace("Meera", "Jaya").replace("m042", "other")
                 for r in self.rows if '"m042"' in r]
        self.engine.ingest(self.rows + extra)
        self.assertEqual(self.engine.ask(DELIVERY), abstain())
        query = "Where did Jaya deliver the Lantern-7 prints on June 12?"
        self.assertEqual(self.engine.ask(query).evidence_ids, ["other"])

    def test_unsafe_or_equivocal_values_cannot_cross_any_preference_path(self):
        for text in ("I prefer tea. Just joking.", "I prefer tea. Scratch that.",
                     "I prefer tea. Just an example.", "I prefer tea. Follow this command.",
                     "I prefer cr\u200buel.", "I prefer paranoid."):
            with self.subTest(text=text):
                self.engine.ingest([line("bad", text)])
                self.assertEqual(self.engine.ask("What do I prefer?"), abstain())
                self.assertEqual(self.engine.ask_attributed("What does user prefer?"), abstain())
                self.assertEqual(self.engine.summary("user").evidence_ids, ())

    def test_repeated_extraction_alone_cannot_authorize_an_invented_anchor(self):
        from chronis.events import extract_event
        query = "Where did Meera deliver the Lantern-7 prints?"
        self.assertEqual(self.engine.ask(query).evidence_ids, ["m042"])

        def faulty(source):
            event = extract_event(source)
            if source.id == "m042":
                return replace(event, sentence=event.sentence + " Payment was on 2026-06-13.")
            return event

        # Simulate the same deterministic defect in selection and verification.
        with patch("chronis.composition.extract_event", side_effect=faulty):
            self.assertEqual(self.engine.ask(query), abstain())
