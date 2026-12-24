"""Data schema 1.1.0 is the published 1.0.0 plus optional fields, and nothing else."""

import contextlib
import copy
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT

_spec = importlib.util.spec_from_file_location("build_data_schema", ROOT / "tools" / "build_data_schema.py")
builder = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = builder
_spec.loader.exec_module(builder)

BASE = json.loads(builder.BASE.read_text(encoding="utf-8"))
NEW = json.loads(builder.DEFAULT_OUT.read_text(encoding="utf-8"))


def validator(schema):
    import jsonschema

    return jsonschema.validators.validator_for(schema)(schema, format_checker=jsonschema.FormatChecker())


def part(name):
    return {"$schema": NEW["$schema"], "$ref": f"#/$defs/{name}", "$defs": NEW["$defs"]}


class AdditionsOnlyTests(unittest.TestCase):
    def test_the_committed_file_is_what_the_tool_writes(self):
        self.assertEqual(builder.DEFAULT_OUT.read_text(encoding="utf-8"), builder.render())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(builder.main(["--check"]), 0)

    def test_a_stale_file_fails_the_check(self):
        with tempfile.TemporaryDirectory() as directory:
            stale = Path(directory) / "schema.json"
            stale.write_text("{}\n", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(builder.main(["--check", "--out", str(stale)]), 1)
                self.assertEqual(builder.main(["--check", "--out", str(Path(directory) / "absent.json")]), 1)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(builder.main(["--out", str(stale)]), 0)
            self.assertEqual(stale.read_text(encoding="utf-8"), builder.render())

    def test_nothing_is_removed_and_nothing_new_is_required(self):
        for name, definition in BASE["$defs"].items():
            new = NEW["$defs"][name]
            self.assertEqual(new.get("required"), definition.get("required"), name)
            self.assertEqual(new.get("additionalProperties"), definition.get("additionalProperties"), name)
            self.assertLessEqual(set(definition.get("properties", {})), set(new.get("properties", {})), name)
        for key in BASE:
            if key != "$defs":
                self.assertEqual(NEW[key], BASE[key], key)

    def test_existing_properties_keep_their_constraints(self):
        changed = []
        for name, definition in BASE["$defs"].items():
            for field, rule in definition.get("properties", {}).items():
                new_rule = copy.deepcopy(NEW["$defs"][name]["properties"][field])
                old_rule = copy.deepcopy(rule)
                new_rule.pop("description", None)
                old_rule.pop("description", None)
                if new_rule != old_rule:
                    changed.append(f"{name}.{field}")
        self.assertEqual(changed, [])

    def test_the_additions_are_the_ones_the_tool_documents(self):
        added = {
            name: sorted(set(NEW["$defs"][name]["properties"]) - set(definition.get("properties", {})))
            for name, definition in BASE["$defs"].items()
            if set(NEW["$defs"][name].get("properties", {})) - set(definition.get("properties", {}))
        }
        self.assertEqual(
            added,
            {
                "Excerpt": ["accession_number"],
                "Filing": ["sha256_basis"],
                "ModelResult": ["confidence_intervals"],
                "ResultsFile": ["evidence_class", "withdrawals"],
                "Trace": ["additional_filings"],
            },
        )
        self.assertEqual(sorted(set(NEW["$defs"]) - set(BASE["$defs"])), ["Interval", "RateIntervals", "Withdrawal"])

    def test_the_tool_refuses_a_base_that_already_has_a_field(self):
        with self.assertRaisesRegex(ValueError, "already defines sha256_basis"):
            builder.build(NEW)


class ValidationTests(unittest.TestCase):
    def setUp(self):
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            self.skipTest("jsonschema is not installed")

    def errors(self, name, value):
        return [error.message for error in validator(part(name)).iter_errors(value)]

    def test_the_schema_is_itself_valid(self):
        import jsonschema

        jsonschema.validators.validator_for(NEW).check_schema(NEW)

    def test_files_valid_under_1_0_0_are_valid_under_1_1_0(self):
        files = [ROOT / "site" / "public" / "data" / "results.json", ROOT / "site" / "public" / "data" / "traces.json"]
        checked = 0
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("kind") not in ("finaudit.results", "finaudit.traces"):
                continue
            checked += 1
            base_data = {k: v for k, v in data.items() if k not in ("evidence_class", "withdrawals")}
            if "models" in base_data:
                base_data["models"] = [
                    {k: v for k, v in m.items() if k != "confidence_intervals"}
                    for m in base_data["models"]
                ]
            if "traces" in base_data:
                base_data["traces"] = [
                    {
                        **{k: v for k, v in t.items() if k != "additional_filings"},
                        "filing": {k: v for k, v in t["filing"].items() if k != "sha256_basis"},
                        "excerpts": [
                            {k: v for k, v in ex.items() if k != "accession_number"}
                            for ex in t.get("excerpts", [])
                        ],
                    }
                    for t in base_data["traces"]
                ]
            self.assertEqual([error.message for error in validator(BASE).iter_errors(base_data)], [], path.name)
            self.assertEqual([error.message for error in validator(NEW).iter_errors(data)], [], path.name)
        self.assertGreaterEqual(checked, 2)

    def test_a_digest_basis_must_be_one_edgar_can_reproduce(self):
        filing = {
            "company": "Example Corp",
            "ticker": "EXM",
            "form": "10-K",
            "filing_date": "2026-02-17",
            "period_of_report": "2025-12-31",
            "document": "example-20251231.htm",
            "sha256": "0" * 64,
            "is_fixture": False,
        }
        self.assertEqual(self.errors("Filing", filing), [])
        self.assertEqual(self.errors("Filing", {**filing, "sha256_basis": "edgar_submission"}), [])
        self.assertEqual(len(self.errors("Filing", {**filing, "sha256_basis": "text_capture"})), 1)

    def test_intervals_need_a_method_a_confidence_and_a_bound(self):
        intervals = {
            "confidence": 0.95,
            "method": "wilson",
            "silent_failure_rate": {"low": 0.0, "high": 0.3903},
            "silent_failure_upper_bound": 0.393,
        }
        self.assertEqual(self.errors("RateIntervals", intervals), [])
        self.assertEqual(len(self.errors("RateIntervals", {**intervals, "method": "normal"})), 1)
        self.assertEqual(len(self.errors("RateIntervals", {**intervals, "confidence": 1})), 1)
        self.assertEqual(len(self.errors("RateIntervals", {**intervals, "silent_failure_rate": {"low": 0.0, "high": 1.2}})), 1)
        without = {key: value for key, value in intervals.items() if key != "silent_failure_upper_bound"}
        self.assertEqual(len(self.errors("RateIntervals", without)), 1)

    def test_a_withdrawal_names_its_runs_and_its_reason(self):
        withdrawal = {
            "withdrawn_at": "2026-12-24T03:45:00Z",
            "reason": "The tasks do not pass the pin gate.",
            "runs": [{"run_id": "run-1", "model_id": "model-1"}],
            "tasks": ["FA-001"],
        }
        self.assertEqual(self.errors("Withdrawal", withdrawal), [])
        self.assertEqual(len(self.errors("Withdrawal", {**withdrawal, "runs": []})), 1)
        self.assertEqual(len(self.errors("Withdrawal", {**withdrawal, "reason": ""})), 1)
        self.assertEqual(len(self.errors("Withdrawal", {**withdrawal, "results_sha256": "abc"})), 1)


if __name__ == "__main__":
    unittest.main()
