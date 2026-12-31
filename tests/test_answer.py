import json
import unittest

from chronis.answer import Answer


class AnswerTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(answer="Meera enjoys chess.", status="supported",
                        evidence_ids=["m1"], claim_type="sustained_update",
                        confidence=0.85)

    def test_all_four_statuses_round_trip_as_five_json_fields(self):
        for status, answer, ids, kind, confidence in (
            ("supported", "Meera enjoys chess.", ["m1"], "sustained_update", 1.0),
            ("uncertain", "The timing is unclear.", ["m2"], "time_scoped_fact", 0.5),
            ("insufficient_evidence", "Insufficient evidence.", [], "unknown", 0.0),
            ("contradiction", "The reports conflict.", ["m1", "m3"],
             "unresolved_contradiction", 0.8),
        ):
            with self.subTest(status=status):
                row = dict(answer=answer, status=status, evidence_ids=ids,
                           claim_type=kind, confidence=confidence)
                result = json.loads(Answer.parse(row).to_json())
                self.assertEqual(result, row)
                self.assertIs(type(result["confidence"]), float)

    def test_rejects_missing_and_extra_fields(self):
        for key in self.row:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                Answer.parse({k: v for k, v in self.row.items() if k != key})
        with self.assertRaises(ValueError):
            Answer.parse({**self.row, "debug": "internal"})

    def test_invalid_status_is_never_coerced(self):
        for value in ("unknown", "SUPPORTED", "supported ", "", True, None, []):
            row = {**self.row, "status": value}
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "status"):
                Answer.parse(row)
            with self.assertRaises(ValueError):
                Answer(**row)

    def test_rejects_wrong_or_empty_text_fields(self):
        for field in ("answer", "claim_type"):
            for value in (None, False, 1, [], "", " "):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    Answer.parse({**self.row, field: value})

    def test_confidence_requires_a_finite_float_in_range(self):
        for value in (0, 1, True, "0.8", None, -0.1, 1.1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Answer.parse({**self.row, "confidence": value})

    def test_rejects_invalid_or_duplicate_evidence_ids(self):
        for ids in ("m1", ("m1",), [1], [None], [""], [" m1"], ["m1", "m1"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                Answer.parse({**self.row, "evidence_ids": ids})

    def test_evidence_list_is_copied_and_rechecked_before_serialization(self):
        response = Answer.parse(self.row)
        self.row["evidence_ids"].append("m2")
        self.assertEqual(response.evidence_ids, ["m1"])
        response.evidence_ids.append("m1")
        with self.assertRaisesRegex(ValueError, "Duplicate evidence ID"):
            response.to_json()
