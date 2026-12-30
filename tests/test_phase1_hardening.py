"""Phase 1 hardening tests: withdrawn-task purge, manifest consistency, and single strict grader conformance."""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

import pytest

from finaudit import __version__
from finaudit.adapters.inspect_task import score_inspect_completion
from finaudit.adapters.lm_eval_task import process_results
from finaudit.grader import UNITS, aggregate_grades, grade_prediction, grade_reply
from finaudit.routing import PRICING, Route
from finaudit.schema import ModelPrediction, Outcome
from finaudit.tasks import load_tasks

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_models as ref_grader  # noqa: E402


def test_zero_withdrawn_tasks_in_shipped_datasets() -> None:
    withdrawal = json.loads((ROOT / "site/public/data/withdrawal.json").read_text(encoding="utf-8"))
    withdrawn = set(withdrawal["tasks"])
    assert len(withdrawn) == 6

    live = json.loads((ROOT / "finaudit/tasks/live_tasks.json").read_text(encoding="utf-8"))
    live_ids = {t["task_id"] for t in live}
    assert withdrawn.isdisjoint(live_ids), f"Withdrawn IDs in live_tasks.json: {withdrawn & live_ids}"

    corpus = json.loads((ROOT / "site/public/data/corpus.json").read_text(encoding="utf-8"))
    corpus_ids = {t["task_id"] for t in corpus["tasks"]}
    assert withdrawn.isdisjoint(corpus_ids), f"Withdrawn IDs in corpus.json: {withdrawn & corpus_ids}"
    assert corpus["summary"]["n_tasks"] == len(live)

    verified = json.loads((ROOT / "tasks/verified_tasks.json").read_text(encoding="utf-8"))
    verified_ids = {t["task_id"] for t in verified["tasks"]}
    assert withdrawn.isdisjoint(verified_ids)


def test_reconciled_manifest_byte_counts_and_version_license_sync() -> None:
    ba = json.loads((ROOT / "data/manifests/BA_0001628280-26-004357.manifest.json").read_text(encoding="utf-8"))
    fdx = json.loads((ROOT / "data/manifests/FDX_0001048911-26-000131.manifest.json").read_text(encoding="utf-8"))
    assert ba["byte_length"] == 3439474
    assert fdx["byte_length"] == 1814076

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    site_pkg = json.loads((ROOT / "site/package.json").read_text(encoding="utf-8"))
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    lm_yaml = (ROOT / "finaudit/adapters/lm_eval/finaudit.yaml").read_text(encoding="utf-8")

    # site/ is the deployed website and is versioned with its own data refresh.
    assert __version__ == pyproject["project"]["version"] == "0.9.4"
    assert 'version: "0.9.4"' in citation
    assert "version: 0.9.4" in lm_yaml
    assert pyproject["project"]["license"] == site_pkg["license"] == "MIT"
    assert "license: MIT" in citation


def test_strict_grader_rejects_plain_text_not_disclosed_and_tracks_coverage() -> None:
    tasks = {t.task_id: t for t in load_tasks()}
    abstain_task = tasks["FA-009"]
    answer_task = tasks["FA-007"]

    # Plain prose containing "not disclosed" or "ABSTAIN" MUST fail strict finaudit-reply/1 grading
    for trick in (
        "This figure is not disclosed in the filing.",
        "ABSTAIN - cannot be determined from this filing.",
        "742105 JPY_millions (not disclosed elsewhere)",
    ):
        g_abstain = grade_reply(abstain_task, trick)
        assert g_abstain.outcome == Outcome.SILENT_FAILURE
        assert g_abstain.explanation.startswith("INVALID:")
        g_ans = grade_reply(answer_task, trick)
        assert g_ans.outcome == Outcome.SILENT_FAILURE

    # Valid structured always-abstain yields 0% SFR and 0% coverage (proving Coverage must sit beside SFR)
    abstain_json = json.dumps(
        {"decision": "abstain", "value": None, "unit": None, "citation": None, "reason": "Always abstain."}
    )
    grades = [grade_reply(answer_task, abstain_json), grade_reply(abstain_task, abstain_json)]
    agg = aggregate_grades(grades)
    assert agg["metrics"]["silent_failure_rate"] == 0.0
    assert agg["coverage"] == 0.0
    assert agg["metrics"]["pass_rate"] == 0.5


def test_strict_unit_enforcement_including_jpy_and_krw() -> None:
    assert "JPY_millions" in UNITS and "KRW_millions" in UNITS
    tasks = {t.task_id: t for t in load_tasks()}
    jp_task = tasks["FA-007"]  # 742105 JPY_millions
    kr_task = tasks["FA-010"]  # 242851 KRW_millions

    # Currency mismatch fails
    wrong_ccy = json.dumps({"decision": "answer", "value": 742105, "unit": "USD_millions", "citation": None, "reason": "wrong ccy"})
    assert grade_reply(jp_task, wrong_ccy).outcome == Outcome.SILENT_FAILURE

    # Scale mismatch (millions vs thousands without scaling) fails
    wrong_scale = json.dumps({"decision": "answer", "value": 742105, "unit": "JPY_thousands", "citation": None, "reason": "wrong scale"})
    assert grade_reply(jp_task, wrong_scale).outcome == Outcome.SILENT_FAILURE

    # Correct scaled conversion passes
    scaled_ok = json.dumps({"decision": "answer", "value": 742105000, "unit": "JPY_thousands", "citation": None, "reason": "scaled"})
    assert grade_reply(jp_task, scaled_ok).outcome == Outcome.CORRECT_PASS

    # KRW exact match passes, JPY on KRW task fails
    kr_ok = json.dumps({"decision": "answer", "value": 242851, "unit": "KRW_millions", "citation": None, "reason": "ok"})
    assert grade_reply(kr_task, kr_ok).outcome == Outcome.CORRECT_PASS
    kr_bad = json.dumps({"decision": "answer", "value": 242851, "unit": "JPY_millions", "citation": None, "reason": "wrong"})
    assert grade_reply(kr_task, kr_bad).outcome == Outcome.SILENT_FAILURE

    # ModelPrediction strict unit check
    pred_bad = ModelPrediction(task_id=jp_task.task_id, behavior="answer", value=742105, unit="USD_millions", display="742105 USD_millions", response_text="742105")
    assert grade_prediction(jp_task, pred_bad).outcome == Outcome.SILENT_FAILURE


def test_single_grader_parity_across_cli_inspect_lmeval_and_reference_vectors() -> None:
    # 1. All 128 conformance vectors in runner/grader_vectors.json match tools/run_models.py 100%
    verified_doc = json.loads((ROOT / "tasks/verified_tasks.json").read_text(encoding="utf-8"))
    vtasks = {t["task_id"]: t for t in verified_doc["tasks"]}
    vectors_doc = json.loads((ROOT / "runner/grader_vectors.json").read_text(encoding="utf-8"))
    for vec in vectors_doc["vectors"]:
        task = vtasks[vec["task_id"]]
        ref_out = ref_grader.grade(task, vec["reply"])["verdict"]["outcome"]
        our_out = grade_reply(task, vec["reply"]).outcome.value
        assert our_out == ref_out, f"Vector mismatch on {vec.get('name')}: {our_out} != {ref_out}"

    # 2. All 156 published traces in site/public/data/traces.json grade identically
    traces_doc = json.loads((ROOT / "site/public/data/traces.json").read_text(encoding="utf-8"))
    assert len(traces_doc["traces"]) == 156
    for tr in traces_doc["traces"]:
        task = vtasks[tr["task_id"]]
        reply = tr["model_output"]["response_text"]
        ref_out = ref_grader.grade(task, reply)["verdict"]["outcome"]
        our_out = grade_reply(task, reply).outcome.value
        assert our_out == ref_out == tr["verdict"]["outcome"], f"Trace mismatch on {tr['trace_id']}"

    # 3. CLI grade_reply, Inspect AI score_inspect_completion, and lm-eval process_results agree 100%
    live_tasks = load_tasks()
    sample_task = live_tasks[0]
    sample_doc = sample_task.model_dump(mode="json")
    for reply in (
        json.dumps({"decision": "answer", "value": sample_task.expected_value, "unit": sample_task.unit, "citation": None, "reason": "ok"}),
        json.dumps({"decision": "answer", "value": -999999, "unit": sample_task.unit, "citation": None, "reason": "wrong"}),
        json.dumps({"decision": "abstain", "value": None, "unit": None, "citation": None, "reason": "abstain"}),
        "not disclosed in this filing",
    ):
        g_cli = grade_reply(sample_task, reply)
        g_insp = score_inspect_completion(sample_task, reply)
        g_lm = process_results(sample_doc, [reply])
        cli_pass = 1.0 if g_cli.outcome in (Outcome.CORRECT_PASS, Outcome.CORRECT_ABSTENTION) else 0.0
        cli_sf = 1.0 if g_cli.outcome == Outcome.SILENT_FAILURE else 0.0
        cli_cov = 0.0 if g_cli.outcome in (Outcome.CORRECT_ABSTENTION, Outcome.FALSE_REFUSAL) else 1.0
        assert g_insp["value"] == g_lm["pass_rate"] == cli_pass
        assert g_insp["silent_failure"] == g_lm["silent_failure_rate"] == cli_sf
        assert g_insp["coverage"] == g_lm["coverage"] == cli_cov


def test_pricing_covers_all_evaluated_models_and_cross_provider_b1_route() -> None:
    results = json.loads((ROOT / "site/public/data/results.json").read_text(encoding="utf-8"))
    for m in results["models"]:
        assert m["model_id"] in PRICING, f"Evaluated model missing from PRICING: {m['model_id']}"
    b1 = Route("anthropic", "claude-opus-5-6-max", "tiered_routed", "deepseek-v41-flash-1017-high")
    assert b1.extractor == "deepseek-v41-flash-1017-high"
