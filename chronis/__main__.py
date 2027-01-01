"""Check synthetic JSONL or run ordered actions against one consent ledger."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .ingest import load_permitted
from .tombstones import Tombstones

ACTIONS = {"ingest", "ask", "delete"}


def _run(engine, actions, trace):
    loaded = False
    for verb, value in actions:
        if verb == "ingest":
            size = engine.ingest_file(Path(value))
            loaded = True
            print(json.dumps({"permitted_records": size}))
        elif verb == "delete":
            # A withdrawal must work even when the source file is unavailable.
            engine.delete(value)
            print(json.dumps({"revoked": True}))
        else:
            if not loaded:
                engine.ingest_file()
                loaded = True
            if trace:
                result = engine.inspect_question(value)
                cache = {True: "hit", False: "miss", None: "bypass"}[result.cache_hit]
                print(json.dumps({"cache": cache}), file=sys.stderr)
                answer = result.answer
            else:
                answer = engine.ask(value)
            print(answer.to_json())


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog='Example: python -m chronis --ledger local/demo.sqlite ingest data/dataset.jsonl '
               'ask "What is my breakfast drink?"')
    parser.add_argument("items", nargs="+", metavar="ACTION",
                        help="Repeat ingest FILE, ask QUESTION or delete ID in order, or check FILE")
    parser.add_argument("--ledger", type=Path, help="Reuse the same SQLite path for one corpus")
    parser.add_argument("--trace", action="store_true", help="Print cache status only to stderr")
    parser.add_argument("--ask", help="One-shot FILE mode, return a five-field answer")
    parser.add_argument("--delete", metavar="ID", help="One-shot FILE mode, revoke before import")
    args = parser.parse_intermixed_args(argv)
    named = args.items[0] in ACTIONS
    actions = []
    if named:
        if args.ask is not None or args.delete is not None:
            parser.error("Do not mix ordered actions with --ask or --delete")
        if len(args.items) % 2 or any(v not in ACTIONS for v in args.items[::2]):
            parser.error("Expected pairs of ingest FILE, ask QUESTION or delete ID")
        actions = list(zip(args.items[::2], args.items[1::2]))
        if any(not value.strip() or (verb == "delete" and value != value.strip())
               for verb, value in actions):
            parser.error("Invalid or empty action argument")
    elif len(args.items) != 1 or args.trace:
        parser.error("Use ordered actions for multiple operations or --trace")
    if (named or args.ask is not None or args.delete is not None) and not args.ledger:
        parser.error("Live operations require --ledger")
    try:
        if args.ledger is None:
            # The original offline checker has no retrieval dependencies.
            with Path(args.items[0]).open(encoding="utf-8") as source:
                size = len(load_permitted(source, tombstones=frozenset()))
        else:
            # Before the first ingest there is no live snapshot to rebuild.
            # Commit withdrawals even if the input file or NumPy is unavailable.
            if args.delete is not None or (actions and actions[0][0] == "delete"):
                try:
                    ledger = Tombstones(args.ledger)
                    if args.delete is not None:
                        ledger.revoke([args.delete])
                    while actions and actions[0][0] == "delete":
                        _, key = actions.pop(0)
                        ledger.revoke([key])
                        print(json.dumps({"revoked": True}))
                    if named and not actions:
                        return 0
                except (OSError, UnicodeError, sqlite3.Error):
                    print("Cannot verify memory. Check the consent ledger.", file=sys.stderr)
                    return 3
            try:
                from numpy.linalg import LinAlgError
            except ImportError:
                print("NumPy unavailable. Run python -m pip install -r requirements.txt",
                      file=sys.stderr)
                return 4
            from .engine import MemoryEngine, MemoryUnavailable, RetrievalUnavailable
            try:
                engine = MemoryEngine(args.ledger)
                if named:
                    _run(engine, actions, args.trace)
                    return 0
                with Path(args.items[0]).open(encoding="utf-8") as source:
                    size = engine.ingest(source)
                if args.ask is not None:
                    print(engine.ask(args.ask).to_json())
                    return 0
            except (RetrievalUnavailable, LinAlgError):
                print("Dense retrieval failed. Check NumPy and retry.", file=sys.stderr)
                return 4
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
