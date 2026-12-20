"""CLI: clean a CSV file and print what changed."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .clean import clean_rows, to_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="csv-cleaner", description="نظّف ملف CSV")
    parser.add_argument("input")
    parser.add_argument("--out", default="clean.csv")
    parser.add_argument("--report", default="clean-report.json")
    parser.add_argument("--no-dedupe", action="store_true")
    args = parser.parse_args(argv)

    path = Path(args.input)
    if not path.exists():
        print(f"الملف مش موجود: {path}", file=sys.stderr)
        return 2
    rows, report = clean_rows(path.read_text(encoding="utf-8", errors="replace"), dedupe=not args.no_dedupe)
    if not rows:
        print("مفيش صفوف صالحة في الملف.", file=sys.stderr)
        return 1
    Path(args.out).write_text(to_csv(rows), encoding="utf-8")
    Path(args.report).write_text(json.dumps(report.as_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report.as_dict(), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
