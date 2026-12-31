"""Run a self-contained deletion trace without modifying a user's corpus."""

import json
import tempfile
from pathlib import Path

from .engine import MemoryEngine


def main() -> None:
    rows = [
        json.dumps(dict(id=key, timestamp="2026-01-01T10:00:00Z", speaker="user",
                        subject="user", text=text, is_deleted=False,
                        off_record=False, session_id="demo"))
        for key, text in (("target", "My compass is ZephyrMint739."),
                          ("control", "My notebook is green."))
    ]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "withdrawals.sqlite"
        engine = MemoryEngine(path)
        engine.ingest(rows)
        warm = engine.summary("user")
        print("Cache hit:", warm is engine.summary("user"))
        print("Before:", engine.trace("target"))
        print("Keyword and vector hits:", engine.search("ZephyrMint739"),
              engine.similar("ZephyrMint739"))

        engine.delete("target")
        print("After: ", engine.trace("target"))
        print("Keyword and vector hits:", engine.search("ZephyrMint739"),
              engine.similar("ZephyrMint739"))
        print("Recomputed summary sources:", engine.summary("user").evidence_ids)

        restarted = MemoryEngine(path)
        restarted.ingest(rows)
        print("After reimport:", restarted.trace("target"))
        print("Surviving sources:", restarted.summary("user").evidence_ids)


if __name__ == "__main__":
    main()
