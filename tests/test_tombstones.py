import json
import tempfile
import unittest
from pathlib import Path

from chronis.ingest import prepare_batch
from chronis.tombstones import Tombstones


class TombstoneTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "memory store" / "withdrawn.sqlite"
        self.store = Tombstones(self.path)

    def test_restrictions_survive_reopening_without_persisting_text(self):
        secret = "synthetic-marker-88722"
        row = dict(id="hidden", timestamp="2026-01-03T09:00:00Z", speaker="A",
                   subject="A", text=secret, is_deleted=False, off_record=True,
                   session_id="s1")
        batch = prepare_batch([json.dumps(row)], tombstones=self.store.read())
        self.assertEqual(batch.permitted, ())
        self.assertEqual(batch.restricted_ids, {"hidden"})
        self.store.revoke(batch.restricted_ids)
        self.store.revoke(["hidden", "second"])
        self.assertEqual(Tombstones(self.path).read(), {"hidden", "second"})
        self.assertNotIn(secret.encode(), self.path.read_bytes())

    def test_invalid_id_does_not_partially_commit(self):
        with self.assertRaises(ValueError):
            self.store.revoke(["good", " "])
        self.assertEqual(self.store.read(), set())
