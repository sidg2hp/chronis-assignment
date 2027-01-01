import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from chronis.__main__ import main


class CommandTests(unittest.TestCase):
    def run_check(self, contents):
        stdout, stderr = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.jsonl"
            path.write_bytes(contents)
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main([str(path)])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_reports_only_permitted_count(self):
        row = (b'{"id":"x","timestamp":"2026-01-01T00:00:00Z","speaker":"A",'
               b'"subject":"A","text":"Do not print me","is_deleted":false,'
               b'"off_record":true,"session_id":"s"}')
        allowed = row.replace(b'"x"', b'"y"').replace(b'true', b'false')
        self.assertEqual(self.run_check(row + b'\n' + allowed),
                         (0, '{"permitted_records": 1}\n', ''))

    def test_invalid_files_fail_without_displaying_data(self):
        self.assertEqual(self.run_check(b'secret'), (1, '', 'Invalid transcript on line 1\n'))
        self.assertEqual(self.run_check(b'\xff'), (2, '', 'Cannot read input as UTF-8.\n'))

    def test_live_queries_reuse_deletions_and_fail_closed_on_lost_ledger(self):
        import json
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "test.jsonl"
            ledger = Path(folder) / "live.sqlite"
            source.write_text(json.dumps(dict(
                id="x", timestamp="2026-01-01T10:00:00Z", speaker="user", subject="user",
                text="My notebook is indigo.", session_id="first", is_deleted=False,
                off_record=False)), encoding="utf-8")

            def run(*more):
                stdout = io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(io.StringIO()):
                    code = main([str(source), "--ledger", str(ledger),
                                 "--ask", "What is my notebook?", *more])
                return code, stdout.getvalue()

            self.assertEqual(json.loads(run()[1])["answer"], "indigo")
            for args in (("--delete", "x"), ()):
                code, data = run(*args)
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(data)["status"], "insufficient_evidence")
                self.assertNotIn("indigo", data)
            ledger.unlink()
            self.assertEqual(run(), (3, ""))
