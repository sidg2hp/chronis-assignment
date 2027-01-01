"""Run the frozen retrieval benchmark with a fresh consent ledger per cutoff."""

import json
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from statistics import mean

from .engine import MemoryEngine
from .selection import Selection

ROOT = Path(__file__).resolve().parents[1]
K = (1, 3, 5)
LOCAL = timezone(timedelta(hours=5, minutes=30))


def cutoff(day: str) -> datetime:
    return datetime.combine(date.fromisoformat(day) + timedelta(days=1), time.min, LOCAL)


def score(result: Selection, case: dict) -> dict:
    gold = set(case["expected_evidence_ids"])
    correct = result.abstain == case["should_abstain"]
    ranks = {key: i for i, key in enumerate(result.ranking, 1) if key in gold}
    row = {"abstention_correct": correct, "gold_ranks": ranks}
    if gold:
        for k in K:
            count = len(gold.intersection(result.ranking[:k]))
            row[f"recall_{k}"] = (float(count > 0) if case["evidence_match"] == "any"
                                  else count / len(gold))
        row["rr"] = 1 / min(ranks.values()) if ranks else 0.0
    return row


def benchmark() -> list[dict]:
    data = ROOT / "data"
    lines = (data / "dataset.jsonl").read_text(encoding="utf-8").splitlines()
    cases = list(map(json.loads, (data / "evaluation.jsonl").read_text(encoding="utf-8").splitlines()))
    output = []
    with tempfile.TemporaryDirectory() as tmp:
        snapshots = {}
        for case in cases:
            day = case["recorded_through"]
            if day not in snapshots:
                engine = MemoryEngine(Path(tmp) / f"{day}.sqlite")
                size = engine.ingest(lines, recorded_before=cutoff(day))
                snapshots[day] = engine, size
            engine, size = snapshots[day]
            decisions = engine.evaluate_query(case["question"])
            for method, result in decisions.items():
                output.append(dict(id=case["id"], recorded_through=day, corpus_size=size,
                                   method=method, ranking=result.ranking, eligible=result.eligible,
                                   abstain=result.abstain, **score(result, case)))
    return output


def report(rows: list[dict]) -> str:
    lines = [
        "# Frozen retrieval benchmark v1", "",
        "Run `python -m chronis.evaluation` to regenerate this table and "
        "[per-question results](benchmark.jsonl). See the [frozen protocol](../docs/evaluation.md).",
        "",
        "Each pair shares a snapshot fitted only on permitted records through the local day "
        "(UTC+05:30). The dense baseline orders positive LSA cosine scores. Hybrid fuses "
        "positive LSA and BM25 ranks with RRF (60). Both normalize verb forms, event terms and conditional cues in queries and documents.",
        "",
        "| Ranking | Recall@1 | Recall@3 | Recall@5 | MRR | Abstention accuracy |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for method in ("dense", "hybrid"):
        subset = [r for r in rows if r["method"] == method]
        scored = [r for r in subset if "rr" in r]
        metrics = [mean(r[key] for r in scored) for key in ("recall_1", "recall_3", "recall_5", "rr")]
        correct = sum(r["abstention_correct"] for r in subset)
        lines.append(f"| {method} | " + " | ".join(f"{x:.4f}" for x in metrics)
                     + f" | {correct}/{len(subset)} ({correct/len(subset):.2%}) |")
    lines += [
        "",
        "Recall and MRR average 17 cases with gold evidence. Recall counts distinct required "
        "IDs, with full credit for either source in Q05. MRR uses the first gold hit in the "
        "full positive ranking and zero for a miss. Seven empty gold sets are excluded.",
        "",
        "Abstention accuracy measures a retrieval decision across all 24 cases. For both "
        "rankings the gate abstains if no top-five candidate survives. For recognized "
        "historical questions, only active claims known by the cutoff qualify. "
        "This shared post-ranking test leaves both raw ranking orders intact. Recognized role "
        "questions use the attribution check. Other questions require two shared terms "
        "excluding participant names, or a shared hyphenated numeric identifier. The gate "
        "rejects selected command cues and conditional statements outside conditional queries. Questions about quitting require an explicit cessation statement.",
        "",
        "A candidate can still be irrelevant or fail to support every part of a question. "
        "These measurements do not evaluate generated answers, temporal resolution or citation validity.",
        "",
        "## Incorrect abstention decisions", "",
        "| Method | Expected abstention, found candidate | Expected evidence, abstained |",
        "|---|---|---|",
    ]
    for method in ("dense", "hybrid"):
        errors = [r for r in rows if r["method"] == method and not r["abstention_correct"]]
        columns = [", ".join(r["id"] for r in errors if r["abstain"] == a) or "None"
                   for a in (False, True)]
        lines.append(f"| {method} | " + " | ".join(columns) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    rows = benchmark()
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    (folder / "benchmark.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    table = report(rows)
    (folder / "benchmark.md").write_text(table, encoding="utf-8", newline="\n")
    print(table, end="")
