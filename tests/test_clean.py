import json
import tempfile
import unittest
from pathlib import Path

from csv_cleaner import clean_rows, normalize_header, sniff_delimiter
from csv_cleaner.clean import to_csv
from csv_cleaner.cli import main

MESSY = """Name , Age ,City
  مؤمن , 66 , القاهرة

سارة , 30 , الإسكندرية
  مؤمن , 66 , القاهرة
,,
"""


class TestHelpers(unittest.TestCase):
    def test_sniff_comma(self):
        self.assertEqual(sniff_delimiter("a,b,c\n1,2,3"), ",")

    def test_sniff_semicolon(self):
        self.assertEqual(sniff_delimiter("a;b;c\n1;2;3"), ";")

    def test_header_normalized(self):
        self.assertEqual(normalize_header(" First Name "), "first_name")

    def test_bom_removed(self):
        self.assertEqual(normalize_header("\ufeffid"), "id")


class TestCleaning(unittest.TestCase):
    def test_counts(self):
        rows, report = clean_rows(MESSY)
        self.assertEqual(report.rows_in, 5)
        self.assertEqual(report.empty_rows, 2)  # the blank line and the ",," row
        self.assertEqual(report.duplicate_rows, 1)
        self.assertEqual(len(rows), 2)

    def test_headers_and_cells(self):
        rows, report = clean_rows(MESSY)
        self.assertIn("name", rows[0])
        self.assertIn("Name", report.renamed_headers)
        self.assertEqual(rows[0]["name"], "مؤمن")

    def test_empty_column_dropped(self):
        rows, report = clean_rows("a,b,c\n1,2,\n3,4,\n")
        self.assertIn("c", report.empty_columns)
        self.assertNotIn("c", rows[0])

    def test_dedupe_optional(self):
        rows, report = clean_rows(MESSY, dedupe=False)
        self.assertEqual(report.duplicate_rows, 0)
        self.assertEqual(len(rows), 3)

    def test_empty_input(self):
        rows, report = clean_rows("")
        self.assertEqual((rows, report.rows_in), ([], 0))

    def test_nbsp_cleaned(self):
        rows, _ = clean_rows("a\n x\u00a0y \n")
        self.assertEqual(rows[0]["a"], "x y")

    def test_round_trip(self):
        rows, _ = clean_rows(MESSY)
        again, _ = clean_rows(to_csv(rows))
        self.assertEqual(again[0]["name"], rows[0]["name"])


class TestCli(unittest.TestCase):
    def test_clean_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "in.csv"
            source.write_text(MESSY, encoding="utf-8")
            out = Path(tmp) / "out.csv"
            report = Path(tmp) / "r.json"
            self.assertEqual(main([str(source), "--out", str(out), "--report", str(report)]), 0)
            self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["rows_out"], 2)
            self.assertTrue(out.read_text(encoding="utf-8").startswith("name"))

    def test_missing_file(self):
        self.assertEqual(main(["/tmp/no-such.csv"]), 2)


if __name__ == "__main__":
    unittest.main()
