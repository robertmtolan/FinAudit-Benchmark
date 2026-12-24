"""Review sheets for the published task records."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_review_sheets as tool  # noqa: E402

TASKS_FILE = ROOT / "tasks" / "verified_tasks.json"
SHEETS_FILE = TASKS_FILE.with_name("review_sheets.md")


def call(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        status = tool.main(list(argv))
    return status, out.getvalue()


class ReviewSheetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = json.loads(TASKS_FILE.read_text(encoding="utf-8"))["tasks"]
        cls.text = tool.render(TASKS_FILE)

    def test_the_committed_sheets_are_the_generated_ones(self):
        status, out = call("--tasks", str(TASKS_FILE), "--out", str(SHEETS_FILE), "--check")
        self.assertEqual(status, 0, out)

    def test_every_task_has_a_sheet_with_its_question_key_and_filings(self):
        for task in self.tasks:
            start = self.text.index(f"## {task['task_id']}: ")
            end = self.text.find("\n## ", start + 1)
            sheet = self.text[start : end if end != -1 else None]
            self.assertIn(task["question"], sheet)
            self.assertIn(task["ground_truth"]["display"], sheet)
            self.assertIn(task["trap_summary"], sheet)
            for filing in [task["filing"], *task.get("additional_filings", [])]:
                self.assertIn(filing["accession_number"], sheet)
            self.assertEqual(sheet.count("- [ ] "), 5)
            if task["ground_truth"]["expected_behavior"] == "answer":
                self.assertIn("**Recomputed.** The arithmetic gives ", sheet)
                self.assertIn(", which rounds to the key.", sheet)
            self.assertEqual(sheet.count("Read and agreed"), 1)

    def test_every_input_names_an_excerpt_that_prints_it(self):
        rows = [line for line in self.text.splitlines() if line.startswith("| ") and "| Form " in line]
        self.assertEqual(len(rows), sum(len(task["ground_truth"]["inputs"]) for task in self.tasks))
        for row in rows:
            self.assertRegex(row.split("|")[-2].strip(), r"^\d+(, \d+)*$", row)

    def test_the_header_binds_the_sheets_to_the_task_file(self):
        import hashlib

        self.assertIn(f"SHA-256 `{hashlib.sha256(TASKS_FILE.read_bytes()).hexdigest()}`", self.text)
        self.assertIn(f"{len(self.tasks)} tasks of ", self.text)

    def test_a_changed_task_file_makes_the_sheets_out_of_date(self):
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        data["tasks"][0]["question"] += " "
        with tempfile.TemporaryDirectory() as directory:
            changed = Path(directory) / TASKS_FILE.name
            changed.write_text(json.dumps(data), encoding="utf-8")
            status, out = call("--tasks", str(changed), "--out", str(SHEETS_FILE), "--check")
            self.assertEqual(status, 1, out)
            written = Path(directory) / "sheets.md"
            self.assertEqual(call("--tasks", str(changed), "--out", str(written))[0], 0)
            self.assertEqual(call("--tasks", str(changed), "--out", str(written), "--check")[0], 0)

    def test_a_file_that_is_not_a_task_file_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.json"
            other.write_text("{}", encoding="utf-8")
            status, out = call("--tasks", str(other), "--out", str(Path(directory) / "sheets.md"))
            self.assertEqual(status, 2, out)
            self.assertIn("error:", out)


if __name__ == "__main__":
    unittest.main()
