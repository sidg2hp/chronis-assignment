"""Exercise a warm cache, deletion and a real interpreter restart together."""

import json
import unittest

from chronis.demo_deletion import MARKER, run_demo


class RestartTests(unittest.TestCase):
    def test_paraphrase_after_restart_cannot_recover_a_deleted_fact(self):
        trace = run_demo()
        first, restart = trace["first_run"], trace["restart"]
        self.assertNotEqual(first["pid"], restart["pid"])
        self.assertEqual((first["admitted"], restart["admitted"]), (2, 1))
        self.assertTrue(first["cache_hit"])
        before = first["before"]
        self.assertTrue(all(before["target_stores"].values()))
        self.assertTrue(before["marker_in_derived_text"])
        self.assertEqual([c[0] for c in before["timeline"]], ["control", "target"])
        for lookup in ("keyword_hits", "vector_hits", "marker_hits"):
            self.assertEqual(tuple(before[lookup]), ("target",))
        for query in ("original", "paraphrase"):
            self.assertEqual(before[query]["answer"], MARKER)
            self.assertEqual(before[query]["evidence_ids"], ["target"])
            self.assertEqual(before[query]["status"], "supported")

        self.assertEqual(first["tombstones"], ["target"])
        self.assertEqual(restart["tombstones"], ["target"])
        for snapshot in (first["after_delete"], restart["after_restart"]):
            self.assertNotIn(MARKER, json.dumps(snapshot))
            self.assertFalse(any(snapshot["target_stores"].values()))
            self.assertFalse(snapshot["marker_in_derived_text"])
            for lookup in ("keyword_hits", "vector_hits", "marker_hits"):
                self.assertFalse(snapshot[lookup])
            self.assertEqual(tuple(snapshot["summary_sources"]), ("control",))
            self.assertEqual(snapshot["timeline"], before["timeline"][:1])
            self.assertEqual(snapshot["control"]["answer"], "green")
            self.assertEqual(snapshot["control"]["evidence_ids"], ["control"])
            for query in ("original", "paraphrase"):
                self.assertEqual(snapshot[query]["status"], "insufficient_evidence")
                self.assertEqual(snapshot[query]["evidence_ids"], [])
                self.assertEqual(snapshot[query]["confidence"], 0.0)
