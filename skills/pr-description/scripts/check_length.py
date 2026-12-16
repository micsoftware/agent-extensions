#!/usr/bin/env python3
"""Check a PR body against a maximum with a 50-character reserve."""

import argparse
from pathlib import Path
import sys


RESERVE = 50


def measure(text: str) -> int:
    """Count UTF-16 code units, including whitespace and line endings."""
    return len(text.encode("utf-16-le")) // 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-characters", type=int, required=True)
    parser.add_argument("body", nargs="?", help="UTF-8 PR body file; omit to read stdin")
    args = parser.parse_args(argv)

    if args.max_characters <= RESERVE:
        parser.error(f"--max-characters must exceed {RESERVE} to leave the required reserve")

    try:
        data = Path(args.body).read_bytes() if args.body else sys.stdin.buffer.read()
        body = data.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        parser.error(f"Cannot read UTF-8 PR body: {exc}")

    count = measure(body)
    budget = args.max_characters - RESERVE
    print(f"body={count} budget={budget} reserve={args.max_characters - count}")
    if count > budget:
        print(f"PR body exceeds its budget by {count - budget} character(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
