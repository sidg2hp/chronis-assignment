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


def _recall(ids: tuple[str, ...], gold: set[str], mode: str) -> float:
    """Fraction of distinct required IDs, or one hit for interchangeable sources."""
    count = len(gold.intersection(ids))
    return float(count > 0) if mode == "any" else count / len(gold)


def score(result: Selection, case: dict) -> dict:
    gold = set(case["expected_evidence_ids"])
    correct = result.abstain == case["should_abstain"]
    ranks = {key: i for i, key in enumerate(result.ranking, 1) if key in gold}
    row = {"abstention_correct": correct, "gold_ranks": ranks}
    if gold:
        for k in K:
            row[f"recall_{k}"] = _recall(result.ranking[:k], gold, case["evidence_match"])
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
            # Labels are attached only after both rankings and decisions are final.
            gold = set(case["expected_evidence_ids"])
            mode = case["evidence_match"]
            for method, result in decisions.items():
                output.append(dict(
                    id=case["id"], question=case["question"], recorded_through=day,
                    corpus_size=size, method=method, ranking=result.ranking, eligible=result.eligible,
                    abstain=result.abstain, should_abstain=case["should_abstain"],
                    expected_evidence_ids=case["expected_evidence_ids"], evidence_match=mode,
                    eligible_recall=_recall(result.eligible, gold, mode) if gold else None,
                    **score(result, case)))
    return output


def report(rows: list[dict]) -> str:
    lines = [
        "# Frozen retrieval benchmark v1", "",
        "Run `python -m chronis.evaluation` to regenerate this table and "
        "[per-question results](benchmark.jsonl). See the [frozen protocol](../design.md#evaluation-protocol).",
        "",
        "Each pair shares a snapshot fitted only on permitted records through the local day "
        "(UTC+05:30). The dense baseline orders positive LSA cosine scores. Hybrid fuses "
        "positive LSA and BM25 ranks with RRF (60). Both normalize verb forms, event terms and conditional cues in queries and documents.",
        "",
        "| Ranking | Recall@1 | Recall@3 | Recall@5 | MRR | Abstention accuracy |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    by_method = {method: {r["id"]: r for r in rows if r["method"] == method}
                 for method in ("dense", "hybrid")}
    dense, hybrid = by_method["dense"], by_method["hybrid"]
    if dense.keys() != hybrid.keys() or len(rows) != 2 * len(dense):
        raise ValueError("Expected one dense and one hybrid result per question")
    for method, cases in by_method.items():
        subset = cases.values()
        scored = [r for r in subset if "rr" in r]
        metrics = [mean(r[key] for r in scored) for key in ("recall_1", "recall_3", "recall_5", "rr")]
        correct = sum(r["abstention_correct"] for r in subset)
        lines.append(f"| {method} | " + " | ".join(f"{x:.4f}" for x in metrics)
                     + f" | {correct}/{len(subset)} ({correct/len(subset):.2%}) |")
    empty = [key for key, r in dense.items() if not r["expected_evidence_ids"]]
    n = len(dense) - len(empty)
    lines += [
        "", "## Scoring", "",
        f"- **Recall@K** averages {n} per-question scores before filtering. Each score is "
        "the number of distinct required IDs in the first K ranks divided by the number "
        "required. Q05 earns one point for either allowed source. Context IDs earn no credit.",
        f"- **MRR** averages the reciprocal of the first relevant rank across the same {n} "
        "questions. Search the full positive ranking and use zero for a miss.",
        f"- **Empty gold sets** ({', '.join(empty)}) have no ranking target. Their JSONL "
        "rows omit recall and reciprocal rank and use null for eligible recall. They still "
        "count towards abstention accuracy.",
        f"- **Abstention accuracy** divides correct decisions by all {len(dense)} questions. "
        "The shared gate abstains if no top-five candidate survives. Contradictions require "
        "evidence and count as non-abstentions.",
        "", "## Evidence after filtering", "",
        "A correct decision to proceed can still rely on an irrelevant candidate. "
        "This diagnostic applies the same recall rule to the surviving top-five IDs. "
        "The answer engine can search beyond these candidates.", "",
        "| Ranking | Correct abstentions | Correct non-abstentions | Mean recall after filtering | Incomplete evidence |",
        "|---|---:|---:|---:|---|",
    ]
    for method, cases in by_method.items():
        positives = [r for r in cases.values() if not r["should_abstain"]]
        negatives = [r for r in cases.values() if r["should_abstain"]]
        missing = [r["id"] for r in positives if r["eligible_recall"] < 1]
        lines.append(f"| {method} | {sum(r['abstain'] for r in negatives)}/{len(negatives)} "
                     f"| {sum(not r['abstain'] for r in positives)}/{len(positives)} "
                     f"| {mean(r['eligible_recall'] for r in positives):.4f} "
                     f"| {', '.join(missing) or 'None'} |")
    lines += [
        "", "## Per-question comparison", "",
        "Ranks follow the evidence IDs in the order shown. A plus requires all listed IDs. "
        "A dash means there is no gold set. The last two columns show the actual decisions. "
        "The [JSONL results](benchmark.jsonl) include the questions, full rankings, "
        "surviving IDs and individual scores.", "",
        "| ID | Gold IDs | Dense ranks | Hybrid ranks | Expected | Dense | Hybrid |",
        "|---|---|---|---|---|---|---|",
    ]

    def decision(abstain):
        return "Abstain" if abstain else "Proceed"

    for key, d in dense.items():
        h = hybrid[key]
        ids = d["expected_evidence_ids"]
        joiner = " or " if d["evidence_match"] == "any" else " + "
        ranks = [", ".join(str(r["gold_ranks"].get(i, "miss")) for i in ids) or "—"
                 for r in (d, h)]
        lines.append(f"| {key} | {joiner.join(ids) or '—'} | {ranks[0]} | {ranks[1]} "
                     f"| {decision(d['should_abstain'])} | {decision(d['abstain'])} "
                     f"| {decision(h['abstain'])} |")
    lines += [
        "", "## Interpretation", "",
        "Rankings share permitted inputs, recording cutoffs and token normalization. "
        "The [gate](../chronis/selection.py) checks temporal availability or roles for direct "
        "lookups. For event queries it applies the shared event rules only to each method’s "
        "top five. This tests a rule-assisted filter on development cases. The scores describe retrieval "
        "on this suite and do not establish answer correctness or performance on new data.",
    ]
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
