"""Run the deletion and reimport in independent Python processes."""

import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from .engine import MemoryEngine
from .tombstones import Tombstones

ORIGINAL = "What is my compass?"
PARAPHRASE = "Which compass do I own?"
MARKER = "ZephyrMint739"


def _inspect(engine: MemoryEngine) -> dict:
    # Check the paraphrase first, before any original-query lookup in this snapshot.
    answer = engine.ask_self_report(PARAPHRASE)
    summary = engine.summary("user")
    timeline = engine.timeline("user")
    return {
        "paraphrase": json.loads(answer.to_json()),
        "original": json.loads(engine.ask_self_report(ORIGINAL).to_json()),
        "target_stores": engine.trace("target"),
        "keyword_hits": engine.search(PARAPHRASE),
        "vector_hits": engine.similar(PARAPHRASE),
        "marker_hits": engine.search(MARKER),
        "summary_sources": summary.evidence_ids,
        "timeline": [(c.source_id, c.predicate, c.recorded_at.isoformat()) for c in timeline],
        "marker_in_derived_text": MARKER in summary.text or any(MARKER in c.value for c in timeline),
        "control": json.loads(engine.ask_self_report("What is my notebook?").to_json()),
    }


def _worker(path: Path, delete: bool) -> dict:
    # Recreate the unchanged input, including the withdrawn row, in each process.
    rows = [
        json.dumps(dict(id=key, timestamp=when, speaker="user",
                        subject="user", text=text, is_deleted=False,
                        off_record=False, session_id="demo"))
        for key, when, text in (
            ("target", "2026-01-02T10:00:00Z", f"My compass is {MARKER}."),
            ("control", "2026-01-01T10:00:00Z", "My notebook is green."),
        )
    ]
    engine = MemoryEngine(path)
    count = engine.ingest(rows)
    report = {"pid": os.getpid(), "admitted": count}
    if delete:
        engine.ask_self_report(ORIGINAL)
        warm = engine.summary("user")
        report["cache_hit"] = warm is engine.summary("user")
        report["before"] = _inspect(engine)
        engine.delete("target")
        report["after_delete"] = _inspect(engine)
    else:
        report["after_restart"] = _inspect(engine)
    report["tombstones"] = sorted(Tombstones(path).read())
    return report


def run_demo() -> dict:
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "withdrawals.sqlite"
        report = {"original": ORIGINAL, "paraphrase": PARAPHRASE}
        for label, delete in (("first_run", True), ("restart", False)):
            # Close the first worker completely before starting the next one.
            with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
                report[label] = pool.submit(_worker, path, delete).result()
        return report


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
