"""Validate answer structure independently of evidence and retrieval checks."""

import json
import math
from dataclasses import dataclass, fields
from typing import Literal, get_args

Status = Literal["supported", "uncertain", "insufficient_evidence", "contradiction"]


@dataclass(frozen=True, slots=True)
class Answer:
    answer: str
    status: Status
    evidence_ids: list[str]
    claim_type: str
    confidence: float

    def __post_init__(self) -> None:
        for name in ("answer", "claim_type"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid {name}")
        if not isinstance(self.status, str) or self.status not in get_args(Status):
            raise ValueError("Invalid status")
        if type(self.confidence) is not float or not math.isfinite(self.confidence):
            raise ValueError("Expected a finite float for confidence")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Confidence outside [0, 1]")
        object.__setattr__(self, "evidence_ids", self._copy_ids())

    def _copy_ids(self) -> list[str]:
        if type(self.evidence_ids) is not list:
            raise ValueError("Expected a list of evidence IDs")
        ids = self.evidence_ids.copy()
        if any(not isinstance(i, str) or not i or i != i.strip() for i in ids):
            raise ValueError("Invalid evidence ID")
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate evidence ID")
        return ids

    @classmethod
    def parse(cls, row: object) -> "Answer":
        if not isinstance(row, dict) or row.keys() != {f.name for f in fields(cls)}:
            raise ValueError("Unexpected answer fields")
        return cls(**row)

    def to_json(self) -> str:
        # A frozen dataclass still permits mutation of a nested list.
        return json.dumps({
            "answer": self.answer,
            "status": self.status,
            "evidence_ids": self._copy_ids(),
            "claim_type": self.claim_type,
            "confidence": self.confidence,
        }, allow_nan=False)
