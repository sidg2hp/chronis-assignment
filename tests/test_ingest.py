import json
import unittest

from chronis.ingest import load_permitted


def record(identifier, **overrides):
    row = dict(
        id=identifier, timestamp="2026-01-01T08:00:00Z", speaker="A",
        subject="B", text="B enjoys chess.", is_deleted=False,
        off_record=False, session_id="s1",
    )
    return json.dumps({**row, **overrides})


class IngestionTests(unittest.TestCase):
    def test_only_allowed_records_leave_the_loader(self):
        batch = [record("a"), record("b", off_record=True), record("c"),
                 record("d", is_deleted=True), record("e")]
        result = load_permitted(iter(batch), tombstones={"c"})
        self.assertEqual([item.id for item in result], ["a", "e"])

    def test_duplicate_id_cannot_override_consent_in_either_order(self):
        rows = [record("shared", off_record=True), record("shared")]
        for batch in (rows, rows[::-1]):
            with self.assertRaisesRegex(ValueError, "Duplicate transcript ID on line 2"):
                load_permitted(batch, tombstones=set())

    def test_duplicate_ids_reject_the_entire_batch(self):
        batch = [record("a"), record("b"), record("a", text="A different fact")]
        with self.assertRaisesRegex(ValueError, "Duplicate transcript ID on line 3"):
            load_permitted(batch, tombstones=set())

    def test_string_booleans_rejected_before_consent(self):
        for flag in ("is_deleted", "off_record"):
            for value in ("false", "true"):
                with self.subTest(flag=flag, value=value), self.assertRaisesRegex(
                    ValueError, "Invalid transcript on line 1"
                ):
                    load_permitted([record("a", **{flag: value})], tombstones=set())

    def test_repeated_privacy_key_cannot_override_the_first_value(self):
        ambiguous = '{"off_record": true, ' + record("a")[1:]
        with self.assertRaisesRegex(ValueError, "Invalid transcript on line 1"):
            load_permitted([ambiguous], tombstones=set())

    def test_malformed_tail_rejects_batch_without_including_input_in_errors(self):
        for invalid in ("", "sensitive text", record("b", off_record="sensitive")):
            with self.assertRaises(ValueError) as caught:
                load_permitted([record("a"), invalid], tombstones=set())
            self.assertEqual(str(caught.exception), "Invalid transcript on line 2")
