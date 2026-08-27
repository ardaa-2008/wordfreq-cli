"""Command line entry point for the word frequency counter."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .counter import count_files, rank, summarize
from .store import RunStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wordfreq",
        description="Count words in text files and print the top N.",
    )
    parser.add_argument("paths", nargs="+", type=Path, help="text files to read")
    parser.add_argument(
        "--top",
        type=int,
        default=20,
        help="how many words to print (default: 20)",
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    parser.add_argument("--db", type=Path, default=None, help="sqlite file used to keep past runs")
    parser.add_argument("--label", default="cli", help="name stored with the run in --db")
    return parser


def format_table(rows) -> str:
    """Render ranked rows as a right aligned count plus the word."""
    if not rows:
        return ""
    width = max(len(str(hits)) for _, hits in rows)
    return "\n".join(f"{hits:>{width}}  {word}" for word, hits in rows)


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.top < 0:
        parser.error("--top must be zero or greater")

    try:
        counts = count_files(args.paths)
    except FileNotFoundError as exc:
        print(f"wordfreq: {exc}", file=sys.stderr)
        return 2

    rows = rank(counts, args.top)
    stats = summarize(counts)

    if args.json:
        payload = {"words": [{"word": word, "count": hits} for word, hits in rows], **stats}
        print(json.dumps(payload, indent=2))
    else:
        table = format_table(rows)
        if table:
            print(table)
        print(
            f"{stats['unique']} unique words, {stats['total']} tokens",
            file=sys.stderr,
        )

    if args.db is not None:
        with RunStore(args.db) as store:
            run_id = store.save_run(args.label, rows)
        print(f"saved run {run_id} to {args.db}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
