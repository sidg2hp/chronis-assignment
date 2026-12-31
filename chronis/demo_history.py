"""Print reproducible historical decisions on fictional data only."""

import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from .engine import MemoryEngine
from .temporal import LOCAL


def instant(month_day: str) -> datetime:
    return datetime.fromisoformat(f"2026-{month_day}T23:59:59.999999").replace(tzinfo=LOCAL)


def trace(engine, subject, predicate, day, cutoff, question=None):
    if question:
        result = engine.inspect_question(question)
        state, answer = result.state, result.answer
    else:
        state = engine.resolve(subject, predicate, valid_at=instant(day), known_at=instant(cutoff))
        answer = engine.ask_temporal(subject, predicate, valid_at=instant(day), known_at=instant(cutoff))
    return {
        "subject": subject,
        "predicate": predicate,
        "valid_at": state.valid_at.isoformat(),
        "known_at": state.known_at.isoformat(),
        "visible_property_ids": [c.source_id for c in state.history],
        "eligible_ids": list(result.eligible_ids) if question else answer.evidence_ids,
        "result": json.loads(answer.to_json()),
        "history": [
            dict(id=c.source_id, speaker=c.speaker, subject=c.subject, session=c.session_id,
                 valid_from=c.valid_from.astimezone(LOCAL).isoformat(),
                 valid_to=c.valid_to.astimezone(LOCAL).isoformat() if c.valid_to else None,
                 recorded_at=c.recorded_at.astimezone(LOCAL).isoformat(),
                 relationship=c.relationship, ended_by=c.ended_by, eligible=c in state.active)
            for c in state.history
        ],
    }


def run_demo():
    corpus = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
    with TemporaryDirectory() as folder:
        engine = MemoryEngine(Path(folder) / "demo.sqlite")
        with corpus.open(encoding="utf-8") as rows:
            engine.ingest(rows)
        results = [
            trace(engine, "user", "breakfast drink", "03-25", "03-25",
                  "What was my breakfast drink on March 25 as known then?"),
            trace(engine, "user", "breakfast drink", "03-25", "04-11",
                  "As known on April 11, what did I drink for breakfast on March 25?"),
        ]
        results.extend(trace(engine, "user", "weekday run", day, day)
                       for day in ("05-24", "05-25", "05-29", "05-30"))
        results.extend(trace(engine, "Ravi", "kestrel camera payment", "01-22", cutoff)
                       for cutoff in ("01-31", "03-01"))
        return results


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
