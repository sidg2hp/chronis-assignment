import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chronis.engine import MemoryEngine
from chronis.retrieval import RetrievalIndex, fuse


class RankingTests(unittest.TestCase):
    def test_reciprocal_ranks_tie_and_missing_signal(self):
        rows = fuse({"a": .8, "b": .2, "c": .1, "d": -.1},
                    {"a": 1.0, "b": 20.0, "c": 0.0, "d": 0.0})
        self.assertEqual([r.record_id for r in rows], list("abcd"))
        self.assertAlmostEqual(rows[0].rrf, 1 / 61 + 1 / 62)
        self.assertEqual(rows[0].rrf, rows[1].rrf)
        self.assertAlmostEqual(rows[2].rrf, 1 / 63)
        self.assertEqual(rows[3].rrf, 0)
        with self.assertRaises(ValueError):
            fuse({"a": .8}, {"b": 1.0})

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.engine = MemoryEngine(Path(temp.name) / "withdrawals.sqlite")

    def test_bm25_matches_hand_calculation_and_dense_is_independent(self):
        def row(key, text):
            return json.dumps(dict(id=key, timestamp="2026-01-01T00:00:00Z",
                                   speaker="Sam", subject="Sam", text=text,
                                   is_deleted=False, off_record=False, session_id="s"))
        self.engine.ingest([row("a", "Tea tea"), row("b", "Coffee")])
        # Lengths including Sam are 3 and 2. Tea occurs twice in one of two rows.
        first = self.engine.compare("tea")[0]
        expected = math.log(2) * 2 * 2.2 / (2 + 1.2 * (0.25 + 0.75 * 3 / 2.5))
        self.assertEqual(first.record_id, "a")
        self.assertAlmostEqual(first.bm25, expected)
        with patch.object(RetrievalIndex, "bm25", side_effect=AssertionError):
            self.assertEqual(self.engine.similar("tea")[0], "a")
        self.assertEqual(self.engine.hybrid("unseen-vocabulary"), ())
        self.engine.delete("a")
        self.assertEqual(self.engine.hybrid("tea"), ())
        self.assertEqual(self.engine.similar("tea"), ())
        self.assertEqual(self.engine.compare("coffee")[0].bm25, round(math.log(4/3), 12))
        self.engine.delete("b")
        self.assertEqual(self.engine.compare("coffee"), ())

    def test_both_signals_use_all_and_only_the_permitted_records(self):
        path = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        permitted = {r["id"] for r in map(json.loads, lines)
                     if not (r["is_deleted"] or r["off_record"])}
        self.assertEqual(self.engine.ingest(lines), 44)
        for query in ("What did Ravi say about Meera?", "What does Ravi prefer?"):
            rows = self.engine.compare(query)
            self.assertEqual({r.record_id for r in rows}, permitted)
            for field in ("dense_rank", "bm25_rank", "rrf_rank"):
                self.assertEqual(sorted(getattr(r, field) for r in rows), list(range(1, 45)))
            baseline = sorted(rows, key=lambda r: r.dense_rank)
            self.assertEqual(self.engine.similar(query),
                             tuple(r.record_id for r in baseline if r.cosine > 0))
            self.assertEqual(self.engine.hybrid(query),
                             tuple(r.record_id for r in rows if r.rrf > 0))
            for r in rows:
                self.assertAlmostEqual(r.rrf, (1 / (60 + r.dense_rank) if r.cosine > 0 else 0)
                                       + (1 / (60 + r.bm25_rank) if r.bm25 > 0 else 0))

    def test_deletion_retrains_both_signals_like_a_clean_import(self):
        path = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
        lines = path.read_text(encoding="utf-8").splitlines()
        self.engine.ingest(lines)
        self.engine.delete("m002")
        with tempfile.TemporaryDirectory() as tmp:
            clean = MemoryEngine(Path(tmp) / "reference.sqlite")
            clean.ingest(x for x in lines if json.loads(x)["id"] != "m002")
            self.assertEqual(self.engine.compare("Meera jasmine"), clean.compare("Meera jasmine"))

    def test_role_check_does_not_turn_meeras_preference_into_ravis(self):
        path = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
        self.engine.ingest(path.read_text(encoding="utf-8").splitlines())
        speech = "What did Ravi say about Meera?"
        preference = "What does Ravi prefer?"
        reports = self.engine.explain(speech)
        self.assertEqual(tuple(r.scores for r in reports), self.engine.compare(speech))
        self.assertEqual({r.scores.record_id for r in reports if r.candidate}, {"m002", "m050"})
        self.assertFalse(any(r.candidate for r in self.engine.explain(preference)))
        self.assertEqual(self.engine.document_frequencies(preference), {"ravi": 11, "prefer": 3})
        self.engine.delete("m050")
        self.assertEqual(self.engine.document_frequencies(preference)["ravi"], 10)
        self.assertEqual([r.scores.record_id for r in self.engine.explain(speech) if r.candidate],
                         ["m002"])

    def test_personal_preference_check_accepts_a_direct_statement(self):
        self.engine.ingest([json.dumps(dict(
            id="self", timestamp="2026-01-01T00:00:00Z", speaker="Uma", subject="Uma",
            text="I prefer pears.", is_deleted=False, off_record=False, session_id="s",
        ))])
        self.assertTrue(self.engine.explain("What does Uma prefer?")[0].candidate)
        self.assertFalse(self.engine.explain("What does Ravi prefer?")[0].candidate)

    def test_conditional_wording_preserves_speaker_and_does_not_prove_cessation(self):
        path = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
        self.engine.ingest(path.read_text(encoding="utf-8").splitlines())
        query = "What did Aisha say about running and under what condition would she run?"
        for result in self.engine.evaluate_query(query).values():
            self.assertIn("m005", result.ranking[:5])
            self.assertEqual(result.eligible, ("m005",))
        for result in self.engine.evaluate_query("Why did I quit running in April?").values():
            self.assertTrue(result.abstain)

    def test_action_synonyms_apply_to_both_signals_without_changing_source_text(self):
        for statement, query in (("I handed over the package.", "handover"),
                                 ("I paid yesterday.", "payment"),
                                 ("I do captioning.", "captions")):
            with self.subTest(query=query):
                self.engine.ingest([json.dumps(dict(
                    id="a", timestamp="2026-01-01T00:00:00Z", speaker="Jo", subject="Jo",
                    text=statement, is_deleted=False, off_record=False, session_id="s"))])
                hit, = self.engine.compare(query)
                self.assertGreater(hit.cosine, 0)
                self.assertGreater(hit.bm25, 0)
                self.assertEqual(self.engine.search(query), ())
