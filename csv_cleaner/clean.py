"""Cleaning rules for messy CSV files.

Each rule exists because a real file broke a real script: duplicated rows that
double a total, headers with trailing spaces that never match a column name,
cells holding a non-breaking space that looks empty and is not.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from io import StringIO


@dataclass
class CleanReport:
    rows_in: int = 0
    rows_out: int = 0
    empty_rows: int = 0
    duplicate_rows: int = 0
    empty_columns: list[str] = field(default_factory=list)
    renamed_headers: dict[str, str] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "rows_in": self.rows_in, "rows_out": self.rows_out,
            "empty_rows": self.empty_rows, "duplicate_rows": self.duplicate_rows,
            "empty_columns": self.empty_columns, "renamed_headers": self.renamed_headers,
        }


def sniff_delimiter(sample: str) -> str:
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def normalize_header(name: str) -> str:
    cleaned = name.replace("\ufeff", "").strip().strip('"').strip()
    return re.sub(r"\s+", "_", cleaned).lower()


def _clean_cell(value: str) -> str:
    return value.replace("\u00a0", " ").replace("\u200b", "").strip()


def clean_rows(text: str, delimiter: str | None = None, dedupe: bool = True) -> tuple[list[dict], CleanReport]:
    """Parse CSV text and return cleaned rows plus a report of what changed."""
    report = CleanReport()
    if not text.strip():
        return [], report
    delimiter = delimiter or sniff_delimiter(text[:4096])
    reader = csv.reader(StringIO(text), delimiter=delimiter)
    try:
        raw_headers = next(reader)
    except StopIteration:
        return [], report

    headers: list[str] = []
    for raw in raw_headers:
        normalized = normalize_header(raw)
        if normalized != raw.strip():
            report.renamed_headers[raw.strip()] = normalized
        headers.append(normalized)

    rows: list[dict] = []
    seen: set[tuple] = set()
    for raw_row in reader:
        report.rows_in += 1
        cells = [_clean_cell(cell) for cell in raw_row]
        if not any(cells):
            report.empty_rows += 1
            continue
        cells += [""] * (len(headers) - len(cells))
        row = dict(zip(headers, cells[: len(headers)]))
        key = tuple(row.values())
        if dedupe and key in seen:
            report.duplicate_rows += 1
            continue
        seen.add(key)
        rows.append(row)

    report.empty_columns = [h for h in headers if all(not row.get(h) for row in rows)]
    for row in rows:
        for header in report.empty_columns:
            row.pop(header, None)
    report.rows_out = len(rows)
    return rows, report


def to_csv(rows: list[dict], delimiter: str = ",") -> str:
    if not rows:
        return ""
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()), delimiter=delimiter, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()
