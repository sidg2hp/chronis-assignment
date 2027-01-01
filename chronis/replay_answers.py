"""Run actual answer generation and score the resulting five-field JSON separately."""

import json
import tempfile
from collections import Counter
from datetime import timedelta
from pathlib import Path

from .answer import Answer
from .engine import MemoryEngine
from .evaluation import ROOT, cutoff


def replay() -> list[dict]:
    cases = [json.loads(s) for s in (ROOT / "data/evaluation.jsonl").read_text(
        encoding="utf-8").splitlines()]
    rows = (ROOT / "data/dataset.jsonl").read_text(encoding="utf-8").splitlines()
    checks = json.loads((ROOT / "tests/fixtures/answer_checks.json").read_text(encoding="utf-8"))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        snapshots = {}
        for case in cases:
            end = cutoff(case["recorded_through"])
            if end not in snapshots:
                engine = MemoryEngine(Path(tmp) / f"{end.date()}.sqlite")
                engine.ingest(rows, recorded_before=end)
                snapshots[end] = engine
            trace = snapshots[end].inspect_question(
                case["question"], known_at=end - timedelta(microseconds=1))
            response = json.loads(trace.answer.to_json())
            answer = Answer.parse(response)
            actual, gold = set(answer.evidence_ids), set(case["expected_evidence_ids"])
            evidence_ok = (bool(actual) and actual <= gold if case["evidence_match"] == "any"
                           else actual == gold)
            grounded = actual <= set(trace.eligible_ids) <= set(trace.retrieved_ids)
            phrases = checks.get(case["id"])
            wording_ok = (answer.answer == "Insufficient evidence." if case["should_abstain"]
                          else bool(phrases) and all(part in answer.answer for part in phrases))
            results.append(dict(id=case["id"], response=response,
                                passed=answer.status == case["expected_status"] and
                                evidence_ok and grounded and wording_ok))
    return results


def report(rows: list[dict]) -> str:
    totals = Counter(r["response"]["status"] for r in rows)
    passed = sum(r["passed"] for r in rows)
    lines = [
        "# Answer replay", "",
        f"**{passed} of {len(rows)}** responses passed the status, evidence and wording checks. "
        f"The engine returned {totals['supported']} supported answers, "
        f"{totals['contradiction']} contradictions, {totals['uncertain']} uncertain responses "
        f"and {totals['insufficient_evidence']} abstentions.",
        "",
        "Run `python -m chronis.replay_answers` from the repository root. "
        "The [frozen questions](../data/evaluation.jsonl) and [JSON responses](answers.jsonl) "
        "use the same order. Every JSON line contains only the five response fields.",
        "",
        "The engine sees the question and the permitted snapshot through the local day. "
        "Scoring checks the schema, status, complete evidence sets (alternatives in Q05) "
        "and inclusion of citations in eligible retrieval results. Required phrases are checked "
        "against a [separate rubric](../tests/fixtures/answer_checks.json). The wording below is "
        "provided for human review. These are development cases, and the checks cannot "
        "establish semantic accuracy on unseen questions.",
        "",
        "| ID | Check | Status | Evidence | Generated answer |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        a = row["response"]
        evidence = ", ".join(a["evidence_ids"]) or "—"
        check = "Pass" if row["passed"] else "Review"
        lines.append(f"| {row['id']} | {check} | {a['status']} | {evidence} | {a['answer']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    rows = replay()
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    (folder / "answers.jsonl").write_text(
        "".join(json.dumps(row["response"]) + "\n" for row in rows), encoding="utf-8", newline="\n")
    (folder / "answers.md").write_text(report(rows), encoding="utf-8", newline="\n")
    print(report(rows), end="")
    if not all(row["passed"] for row in rows):
        raise SystemExit(1)
