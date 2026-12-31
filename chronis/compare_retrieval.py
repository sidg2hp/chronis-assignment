"""Reproduce the two role probes on the public synthetic corpus only."""

import json
import tempfile
from pathlib import Path

from .engine import MemoryEngine
from .retrieval import B, DIMENSIONS, K1, RRF_K

QUESTIONS = ("What did Ravi say about Meera?", "What does Ravi prefer?")


def report() -> str:
    corpus = Path(__file__).resolve().parents[1] / "data" / "dataset.jsonl"
    with tempfile.TemporaryDirectory() as tmp:
        engine = MemoryEngine(Path(tmp) / "consent.sqlite")
        with corpus.open(encoding="utf-8") as source:
            size = engine.ingest(source)
        lines = [
            "# Retrieval signal comparison",
            "",
            f"Both questions use the same {size} permitted records. "
            "The input is the fictional transcript corpus only. No evaluation rubrics enter the index.",
            "",
            f"Dense rank is the standalone cosine baseline using {DIMENSIONS}-dimensional "
            f"latent semantic analysis. BM25 uses k1 = {K1} and b = {B}. "
            "Both signals use the same tokens with missing participant names added once.",
            "",
            f"Each positive score contributes 1 / ({RRF_K} + rank). "
            "Nonpositive scores contribute zero. All ranks are one-based positions "
            "including the nonmatching tail for audit purposes. Ties use ascending record ID. "
            "Rank on unrounded fusion sums. Display scores to nine decimal places.",
            "",
            "The role check filters evidence after scoring. Preference terms include "
            "likes, favourite and preference. The final answer requires an explicit preference.",
            "", "## One-record attribution control", "",
            "The only record has speaker Ravi, subject Meera and text “Ravi said Meera prefers tea.” "
            "Each probe retrieves it first. The metadata stays fixed as the requested roles change.",
            "",
            "| Question | Role check | Answer | Evidence |",
            "|---|---|---|---|",
        ]
        control = MemoryEngine(Path(tmp) / "control.sqlite")
        control.ingest([json.dumps(dict(
            id="r", speaker="Ravi", subject="Meera", text="Ravi said Meera prefers tea.",
            timestamp="2026-01-01T00:00:00Z", session_id="s", off_record=False, is_deleted=False,
        ))])
        for query in (*QUESTIONS, "What did Meera say?", "What does Meera prefer?",
                      "What does Meera personally prefer?"):
            check, = control.explain(query)
            answer = control.ask_attributed(query)
            lines.append(f"| {query} | {check.reason} | {answer.answer} "
                         f"| {', '.join(answer.evidence_ids) or 'none'} |")
        for query in QUESTIONS:
            rows = engine.explain(query)
            frequencies = ", ".join(f"{word} = {count}" for word, count in
                                    engine.document_frequencies(query).items())
            candidates = [r.scores.record_id for r in rows if r.candidate]
            answer = engine.ask_attributed(query)
            top = rows[0].scores
            parts = [f"1 / ({RRF_K} + {rank})" for rank, score in (
                (top.dense_rank, top.cosine), (top.bm25_rank, top.bm25)) if score > 0]
            lines.extend([
                "", f"## {query}", "",
                f"Document frequencies after tokenization and stopword removal: {frequencies}.",
                "",
                "Role candidates: " + (", ".join(candidates) or "none") + ".",
                "",
                f"{answer.answer} Evidence IDs {answer.evidence_ids}.",
                "",
                f"First row: {top.record_id} = " + " + ".join(parts) + f" = {top.rrf:.9f}.",
                "",
                "| RRF rank | ID | Speaker | Subject | Dense rank | Cosine | BM25 rank | BM25 | RRF | Role check |",
                "|---:|---|---|---|---:|---:|---:|---:|---:|---|",
            ])
            for row in rows:
                s = row.scores
                lines.append(
                    f"| {s.rrf_rank} | {s.record_id} | {row.speaker} | {row.subject} "
                    f"| {s.dense_rank} | {s.cosine:.9f} | {s.bm25_rank} | {s.bm25:.9f} "
                    f"| {s.rrf:.9f} | {row.reason} |"
                )
        return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(report(), end="")
