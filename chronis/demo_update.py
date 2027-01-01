"""Exercise the CLI with fictional records and a fresh temporary ledger."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

QUESTION = "What is my breakfast drink?"
PARAPHRASE = "What is my morning beverage?"


def write_snapshots(folder: Path, *, independent: bool = False) -> tuple[Path, Path]:
    before = folder / "before.jsonl"
    after = folder / "after.jsonl"
    update = ("I switched to tea at breakfast on February 1." if independent
              else "I switched to tea at breakfast.")
    records = [("c01", "2026-01-01", "My breakfast drink is coffee."),
               ("c02", "2026-02-01", update)]
    if independent:
        # A separate session reports the same effective change in its own words.
        records.append(("c03", "2026-02-03", "My breakfast drink changed to tea on February 1."))
    rows = []
    for key, date, text in records:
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


def run_demo(*, independent: bool = False):
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        ledger = folder / "consent.sqlite"
        before, after = write_snapshots(folder, independent=independent)
        first = invoke(ledger, "ingest", str(before), "ask", QUESTION,
                       "ingest", str(after), "ask", QUESTION, "ask", QUESTION,
                       "delete", "c02", "ask", QUESTION)
        first.check_returncode()
        # The first process has exited. The unchanged linked file still includes c02.
        steps = ["baseline", "update", "repeat", "delete c02", "restart"]
        actions = ["ask", PARAPHRASE]
        if independent:
            # Removing the remaining support is a control against stale tea answers.
            actions.extend(["delete", "c03", "ask", QUESTION])
            steps.append("delete c03")
        restart = invoke(ledger, *actions)
        restart.check_returncode()
        runs = (first, restart)
        operations = [json.loads(line) for run in runs for line in run.stdout.splitlines()]
        cache = [json.loads(line)["cache"] for run in runs for line in run.stderr.splitlines()]
        replies = [item for item in operations if "answer" in item]
        return [dict(step=step, value=reply["answer"], ids=reply["evidence_ids"], cache=state)
                for step, reply, state in zip(steps, replies, cache, strict=True)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--independent", action="store_true", help="Add a second source for tea")
    for row in run_demo(independent=parser.parse_args().independent):
        print(json.dumps(row))
