"""Measure transfer to independent records without fitting on their labels."""

import json
import tempfile
from pathlib import Path
from statistics import mean

from .answer import Answer
from .confidence import SUPPORTED, smoothed_precision
from .engine import MemoryEngine
from .replay_answers import ROOT, replay


def transfer():
    fixture = json.loads((ROOT / "tests/fixtures/transfer.json").read_text(encoding="utf-8"))
    records = []
    for key, day, speaker, subject, text, *flags in fixture["rows"]:
        row = dict(id=key, timestamp=day + "T20:30:00+05:30", speaker=speaker, subject=subject,
                   session_id="session-" + key, text=text, off_record=False, is_deleted=False)
        records.append(json.dumps({**row, **(flags[0] if flags else {})}))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        engine = MemoryEngine(Path(tmp) / "transfer.sqlite")
        engine.ingest(records)
        for question, status, ids, wording in fixture["cases"]:
            # No expected answers, dates, aliases or IDs enter the query.
            trace = engine.inspect_question(question)
            answer = Answer.parse(json.loads(trace.answer.to_json()))
            passed = ((answer.status, answer.evidence_ids, answer.answer) == (status, ids, wording)
                      and set(ids) <= set(trace.eligible_ids) <= set(trace.retrieved_ids))
            results.append((question, answer, passed))
    return results


def audit():
    development = [r for r in replay() if r["response"]["status"] == "supported"]
    count = sum(r["passed"] for r in development)
    fitted = smoothed_precision(count, len(development))
    results = transfer()
    supported = [(a, passed) for _, a, passed in results if a.status == "supported"]
    if not supported or fitted != SUPPORTED or any(a.confidence != fitted for a, _ in supported):
        raise ValueError("Check the frozen supported score against the development replay")
    precision = mean(int(passed) for _, passed in supported)
    brier = mean((a.confidence - int(passed)) ** 2 for a, passed in supported)
    passed = sum(ok for _, _, ok in results)
    lines = [
        "# Transfer and confidence audit", "",
        f"**{passed}/{len(results)}** questions matched exact wording, status and evidence on "
        "a [separate synthetic corpus](../tests/fixtures/transfer.json). The questions include "
        "new owners, objects, projects and dates. This is a small authored test of familiar "
        "linguistic patterns. It cannot establish accuracy on arbitrary conversations.", "",
        "## Supported responses", "",
        f"The [development replay](answers.md) passed {count}/{len(development)} supported cases "
        "under its evidence, status and required-phrase checks. A uniform Beta(1, 1) prior "
        f"gives a pooled score of ({count} + 1) / ({len(development)} + 2) = {fitted:.4f}. "
        "The engine uses this frozen estimate without reading either set of test labels.", "",
        f"On the separate corpus, {len(supported)} responses were supported. Their exact-match "
        f"precision was {precision:.4f}, the absolute gap was {abs(precision - fitted):.4f} "
        f"and the mean squared probability error (Brier score) was {brier:.4f}. "
        f"Always predicting 1.0 on those responses gives {1 - precision:.4f}. "
        "Smoothing limits certainty on small samples. It can increase error on a perfect sample.",
        "", "This measures response agreement with a rubric. It does not estimate whether a speaker "
        "told the truth. Only supported responses enter this calculation. The other statuses "
        "retain policy scores because they select no single value.", "",
        "| Question | Status | Evidence | Check |", "|---|---|---|---|"]
    for query, answer, ok in results:
        ids = ", ".join(answer.evidence_ids) or "—"
        lines.append(f"| {query} | {answer.status} | {ids} | {'Pass' if ok else 'Review'} |")
    return "\n".join(lines) + "\n", passed == len(results)


if __name__ == "__main__":
    report, ok = audit()
    (ROOT / "reports/transfer.md").write_text(report, encoding="utf-8", newline="\n")
    print(report, end="")
    raise SystemExit(0 if ok else 1)
