import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
HEADERS = ("task_id", "task_name", "owner", "status", "due_date")


class BriefBotTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "tracker.xlsx"

    def write_tracker(self, headers, *tasks):
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(headers)
        for task in tasks:
            sheet.append(task)
        workbook.save(self.path)
        workbook.close()

    def run_cli(self, path=None):
        return subprocess.run(
            [sys.executable, str(ROOT / "briefbot.py"), "blocked", str(path or self.path)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_sample_tracker(self):
        result = self.run_cli(ROOT / "data" / "project_tasks.xlsx")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout, "WD-001 | Review homepage copy | Maya | 2026-11-30\n"
        )

    def test_reordered_columns(self):
        self.write_tracker(
            ("status", "due_date", "owner", "task_name", "task_id"),
            ("Blocked", None, "Maya", "Review copy", "WD-001"),
            ("Complete", date(2026, 12, 2), "Alex", "Draft labels", "WD-002"),
        )
        before = self.path.read_bytes()
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "WD-001 | Review copy | Maya | No due date\n")
        self.assertEqual(self.path.read_bytes(), before)

    def test_no_blocked_tasks(self):
        self.write_tracker(HEADERS, ("WD-002", "Draft labels", "Alex", "Complete", None))
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "No blocked tasks found.\n")

    def test_missing_status_header(self):
        self.write_tracker(("task_id", "task_name", "owner", "due_date"))
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Missing required column: status", result.stderr)

    def test_duplicate_status_header(self):
        self.write_tracker((*HEADERS, "status"))
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Duplicate required column: status", result.stderr)

    def test_invalid_task_fields_report_the_excel_row(self):
        cases = [
            (0, 123, "task_id"),
            (1, " ", "task_name"),
            (2, None, "owner"),
            (3, "Blockd", "status"),
            (4, "2026-02-30", "due_date"),
        ]
        for index, value, field in cases:
            with self.subTest(field=field):
                valid = ("WD-001", "Review copy", "Maya", "Blocked", None)
                invalid = list(valid)
                invalid[index] = value
                self.write_tracker(HEADERS, valid, invalid)
                result = self.run_cli()
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(f"Row 3, {field}:", result.stderr)

    def test_blank_row_and_iso_date(self):
        self.write_tracker(
            (*HEADERS, "extra"),
            (None, None, None, None, None, "not part of the task schema"),
            ("WD-001", "Review copy", "Maya", "Blocked", "2026-11-30"),
        )
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "WD-001 | Review copy | Maya | 2026-11-30\n")

    def test_missing_workbook(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Workbook not found", result.stderr)

    def test_invalid_workbook(self):
        self.path.write_text("This is not an Excel workbook.")
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Could not read Excel workbook", result.stderr)

    def test_unsupported_file_type(self):
        result = self.run_cli(self.path.with_suffix(".csv"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("Expected an .xlsx workbook", result.stderr)
