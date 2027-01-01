"""Exercise the CLI with two fictional records and a fresh temporary ledger."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

QUESTION = "What is my breakfast drink?"
PARAPHRASE = "What is my morning beverage?"


def write_snapshots(folder: Path) -> tuple[Path, Path]:
    before = folder / "before.jsonl"
    after = folder / "after.jsonl"
    rows = []
    for key, date, text in (("c01", "2026-01-01", "My breakfast drink is coffee."),
                            ("c02", "2026-02-01", "I switched to tea at breakfast.")):
        rows.append(json.dumps(dict(id=key, timestamp=date + "T08:00:00+05:30", text=text,
                                    speaker="user", subject="user", session_id="s-" + key,
                                    is_deleted=False, off_record=False)) + "\n")
    before.write_text(rows[0], encoding="utf-8")
    after.write_text("".join(rows), encoding="utf-8")
    return before, after


def invoke(ledger: Path, *actions: str):
    return subprocess.run(
        [sys.executable, "-m", "chronis", "--ledger", str(ledger), "--trace", *actions],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=30)


def run_demo():
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        ledger = folder / "consent.sqlite"
        before, after = write_snapshots(folder)
        first = invoke(ledger, "ingest", str(before), "ask", QUESTION,
                       "ingest", str(after), "ask", QUESTION, "ask", QUESTION,
                       "delete", "c02", "ask", QUESTION)
        first.check_returncode()
        # The first process has exited. The unchanged linked file still includes c02.
        restart = invoke(ledger, "ask", PARAPHRASE)
        restart.check_returncode()
        operations = [json.loads(line) for run in (first, restart) for line in run.stdout.splitlines()]
        cache = [json.loads(line)["cache"] for run in (first, restart) for line in run.stderr.splitlines()]
        replies = [item for item in operations if "answer" in item]
        steps = ("baseline", "update", "repeat", "delete c02", "restart")
        return [dict(step=step, value=reply["answer"], ids=reply["evidence_ids"], cache=state)
                for step, reply, state in zip(steps, replies, cache, strict=True)]


if __name__ == "__main__":
    for row in run_demo():
        print(json.dumps(row))
