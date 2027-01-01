"""Check synthetic JSONL or query a corpus with a persistent consent ledger."""

import argparse
import json
import sys
from pathlib import Path

from .ingest import load_permitted


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="UTF-8 JSONL file")
    parser.add_argument("--ledger", type=Path, help="Reuse this SQLite path for the same corpus")
    parser.add_argument("--ask", help="Return a validated five-field answer")
    parser.add_argument("--delete", metavar="ID", help="Permanently revoke this ID before import")
    args = parser.parse_args(argv)
    if (args.ask is not None or args.delete is not None) and not args.ledger:
        parser.error("--ask and --delete require --ledger")
    try:
        with args.file.open(encoding="utf-8") as source:
            if args.ledger is None:
                size = len(load_permitted(source, tombstones=frozenset()))
            else:
                # Keep the offline file checker independent of the retrieval dependencies.
                from .engine import MemoryEngine, MemoryUnavailable
                try:
                    engine = MemoryEngine(args.ledger)
                    if args.delete is not None:
                        engine.delete(args.delete)
                    size = engine.ingest(source)
                    if args.ask is not None:
                        print(engine.ask(args.ask).to_json())
                        return 0
                except MemoryUnavailable:
                    print("Cannot verify memory. Check the consent ledger.", file=sys.stderr)
                    return 3
    except (OSError, UnicodeError):
        print("Cannot read input as UTF-8.", file=sys.stderr)
        return 2
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps({"permitted_records": size}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
