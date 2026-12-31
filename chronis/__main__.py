"""Validate a synthetic input file without storing or displaying its contents."""

import argparse
import json
import sys
from pathlib import Path

from .ingest import load_permitted


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="UTF-8 JSONL file")
    args = parser.parse_args(argv)
    try:
        with args.file.open(encoding="utf-8") as source:
            # Offline input check only. This command has no live memory store.
            records = load_permitted(source, tombstones=frozenset())
    except (OSError, UnicodeError):
        print("Cannot read input as UTF-8.", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps({"permitted_records": len(records)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
