"""Withdrawal of published runs: what leaves the files, what stays, and what the record says."""

import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("withdraw_runs", ROOT / "tools" / "withdraw_runs.py")
tool = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = tool
_spec.loader.exec_module(tool)

WHEN = "2026-12-24T06:00:00Z"
REASON = "The tasks do not pass the pin gate."


def model(name):
    return {
        "model_id": name,
        "display_name": name.upper(),
        "run": {"run_id": f"run-{name}", "date": "2026-12-24"},
        "counts": {"n_tasks": 2, "correct_pass": 2, "correct_abstention": 0, "false_refusal": 0, "silent_failure": 0},
    }


def trace(task, name):
    return {"trace_id": f"{task}::{name}", "task_id": task, "model_id": name, "run_id": f"run-{name}"}


RESULTS = {
    "kind": "finaudit.results",
    "schema_version": "1.0.0",
    "dataset_status": "live",
    "generated_at": "2026-12-24T02:52:14Z",
    "benchmark": {"name": "example", "version": "1.0.0"},
    "failure_modes": [{"id": "restatements", "n_tasks": 2}],
    "models": [model("a"), model("b")],
}
TRACES = {
    "kind": "finaudit.traces",
    "schema_version": "1.0.0",
    "dataset_status": "live",
    "generated_at": "2026-12-24T02:52:14Z",
    "benchmark_version": "1.0.0",
    "traces": [trace("FA-001", "a"), trace("FA-002", "a"), trace("FA-001", "b"), trace("FA-002", "b")],
}


class WithdrawTests(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.root = Path(self._dir.name)
        self.published = self.root / "published"
        self.published.mkdir()
        self.results = self.write("results.json", RESULTS)
        self.traces = self.write("traces.json", TRACES)
        self.out = self.root / "out"

    def write(self, name, data):
        path = self.published / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def run_tool(self, *extra, results=None, traces=None, out=None):
        argv = ["--results", str(results or self.results), "--traces", str(traces or self.traces), "--out", str(out or self.out)]
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = tool.main([*argv, "--withdrawn-at", WHEN, *extra])
        return status, stdout.getvalue(), stderr.getvalue()

    def read(self, name):
        return json.loads((self.out / name).read_text(encoding="utf-8"))

    def test_every_run_is_withdrawn_by_default_and_nothing_else_changes(self):
        status, out, _ = self.run_tool("--reason", REASON)
        self.assertEqual(status, 0)
        self.assertIn("2 run(s) withdrawn; 0 run(s) and 0 trace(s) remain", out)
        results, traces = self.read("results.json"), self.read("traces.json")
        self.assertEqual(results, {**RESULTS, "generated_at": WHEN, "models": []})
        self.assertEqual(traces, {**TRACES, "generated_at": WHEN, "traces": []})
        self.assertEqual(list(results), list(RESULTS))

    def test_the_record_identifies_what_was_published(self):
        self.run_tool("--reason", f"  {REASON} ")
        record = self.read("withdrawal.json")
        self.assertEqual(record["kind"], "finaudit.withdrawal")
        self.assertEqual(record["withdrawn_at"], WHEN)
        self.assertEqual(record["reason"], REASON)
        self.assertEqual(record["published"]["results_sha256"], hashlib.sha256(self.results.read_bytes()).hexdigest())
        self.assertEqual(record["published"]["traces_sha256"], hashlib.sha256(self.traces.read_bytes()).hexdigest())
        self.assertEqual(record["published"]["results_generated_at"], "2026-12-24T02:52:14Z")
        self.assertEqual(record["published"]["benchmark_version"], "1.0.0")
        self.assertEqual([run["run_id"] for run in record["runs"]], ["run-a", "run-b"])
        self.assertEqual(record["runs"][0]["counts"], RESULTS["models"][0]["counts"])
        self.assertEqual([run["traces"] for run in record["runs"]], [2, 2])
        self.assertEqual(record["tasks"], ["FA-001", "FA-002"])

    def test_one_run_can_be_withdrawn_and_the_other_kept(self):
        status, out, _ = self.run_tool("--reason", REASON, "--run-id", "run-b", "--run-id", "run-b")
        self.assertEqual(status, 0)
        self.assertIn("1 run(s) withdrawn; 1 run(s) and 2 trace(s) remain", out)
        self.assertEqual([m["model_id"] for m in self.read("results.json")["models"]], ["a"])
        self.assertEqual([t["trace_id"] for t in self.read("traces.json")["traces"]], ["FA-001::a", "FA-002::a"])
        self.assertEqual([run["run_id"] for run in self.read("withdrawal.json")["runs"]], ["run-b"])

    def test_the_published_files_are_never_written_to(self):
        before = (self.results.read_bytes(), self.traces.read_bytes())
        self.run_tool("--reason", REASON)
        self.assertEqual((self.results.read_bytes(), self.traces.read_bytes()), before)
        status, _, err = self.run_tool("--reason", REASON, out=self.published)
        self.assertEqual(status, 2)
        self.assertIn("--out must not be the directory of the published files", err)
        self.assertEqual((self.results.read_bytes(), self.traces.read_bytes()), before)

    def test_an_unknown_run_is_an_input_error_and_nothing_is_written(self):
        status, _, err = self.run_tool("--reason", REASON, "--run-id", "run-z")
        self.assertEqual(status, 2)
        self.assertIn("not in the results file: run-z (published: run-a, run-b)", err)
        self.assertFalse(self.out.exists())

    def test_a_file_without_runs_is_an_input_error(self):
        empty = self.write("empty.json", {**RESULTS, "models": []})
        status, _, err = self.run_tool("--reason", REASON, results=empty)
        self.assertEqual(status, 2)
        self.assertIn("there is nothing to withdraw", err)

    def test_files_of_the_wrong_kind_are_refused(self):
        status, _, err = self.run_tool("--reason", REASON, results=self.traces)
        self.assertEqual(status, 2)
        self.assertIn('expected a file of kind "finaudit.results"', err)
        status, _, _ = self.run_tool("--reason", REASON, traces=self.root / "absent.json")
        self.assertEqual(status, 2)

    def test_a_reason_and_a_utc_time_are_required(self):
        status, _, err = self.run_tool("--reason", "   ")
        self.assertEqual(status, 2)
        self.assertIn("states its reason", err)
        with self.assertRaises(tool.InputError):
            tool.withdraw(RESULTS, TRACES, run_ids=None, reason=REASON, withdrawn_at="24 December", digests={"results": "", "traces": ""})

    def test_a_row_without_a_run_identifier_is_refused(self):
        broken = self.write("broken.json", {**RESULTS, "models": [model("a"), {"model_id": "c"}]})
        status, _, err = self.run_tool("--reason", REASON, results=broken)
        self.assertEqual(status, 2)
        self.assertIn("run.run_id", err)


if __name__ == "__main__":
    unittest.main()
