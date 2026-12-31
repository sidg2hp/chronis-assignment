"""Regression checks for invalid consent flags at the ingestion boundary."""

import io
import json
import logging
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from chronis.__main__ import main
from chronis.ingest import load_permitted


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        self.marker = uuid4().hex
        self.row = dict(
            id="m1", timestamp="2026-01-01T08:00:00Z", speaker="A",
            subject="A", text=self.marker, is_deleted=False,
            off_record="false", session_id="s1",
        )
        self.invalid = json.dumps(self.row)

    def test_rejected_row_never_reaches_consent_or_exception_log(self):
        logger = logging.getLogger("test.ingestion")
        with patch("chronis.ingest.is_permitted") as gate:
            with self.assertLogs(level="DEBUG") as logs:
                try:
                    load_permitted([self.invalid], tombstones=set())
                except ValueError as error:
                    logger.exception("Batch rejected")
                    self.assertEqual(error.args, ("Invalid transcript on line 1",))
                    self.assertIsNone(error.__cause__)
                    self.assertIsNone(error.__context__)
                else:
                    self.fail("The loader accepted a string privacy flag")
            gate.assert_not_called()
        self.assertEqual(len(logs.records), 1)
        formatted = logs.output[0]
        self.assertIn("ValueError: Invalid transcript on line 1", formatted)
        self.assertNotIn(self.marker, formatted)

    def test_cli_reports_only_line_number_and_emits_no_log_records(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.jsonl"
            path.write_text(self.invalid, encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with self.assertNoLogs(level="DEBUG"), redirect_stdout(stdout), redirect_stderr(stderr):
                code = main([str(path)])
        self.assertEqual(code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "Invalid transcript on line 1\n")
