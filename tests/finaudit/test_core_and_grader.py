"""Core harness, schema, live-task, and deterministic grader tests."""

from __future__ import annotations

import json

import subprocess
from pathlib import Path

from click.testing import CliRunner

from edgar_pipeline.models import FilingManifest
from finaudit.cli import main as cli_main
from finaudit.exporter import build_model_result, build_trace, export_site_bundle
from finaudit.grader import aggregate_grades, grade_prediction
from finaudit.schema import (
    FailureModeId,
    ModelPrediction,
    Outcome,
    TASK_ID_PATTERN,
    manifest_to_site_filing,
)
from finaudit.tasks import load_tasks

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_live_tasks_cover_all_six_canonical_failure_modes() -> None:
    tasks = load_tasks()
    assert len(tasks) >= 6
    modes = {t.failure_mode for t in tasks}
    assert modes == set(FailureModeId)
    for t in tasks:
        assert TASK_ID_PATTERN.match(t.task_id)
        assert t.filing.is_fixture is False
        assert len(t.filing.sha256) == 64


def test_manifest_to_site_filing_1_to_1_mapping() -> None:
    manifests_dir = REPO_ROOT / "data" / "manifests"
    manifest_files = sorted(manifests_dir.glob("*.manifest.json"))
    assert len(manifest_files) >= 24
    sec_legacy_checked = 0
    for mf in manifest_files:
        raw = json.loads(mf.read_text(encoding="utf-8"))
        if "registry" not in raw:
            manifest = FilingManifest.model_validate(raw)
            site_filing = manifest_to_site_filing(manifest, is_fixture=False)
            assert site_filing.cik == manifest.cik
            assert site_filing.accession_number == manifest.accession_number
            assert site_filing.sha256 == manifest.sha256
            assert site_filing.edgar_url == manifest.source_url
            assert site_filing.document == manifest.primary_document
            assert site_filing.is_fixture is False
            sec_legacy_checked += 1
        else:
            assert len(raw["sha256"]) == 64
            assert raw["byte_length"] > 0
            assert raw["filing_identifier"]
            assert raw["source_url"].startswith("https://")
            assert len(raw["jurisdiction"]) == 2
            if raw["registry"] == "sec_edgar":
                assert raw["cik"] and raw["accession_number"]
    assert sec_legacy_checked >= 6


def test_deterministic_grader_all_four_outcomes() -> None:
    tasks = {t.task_id: t for t in load_tasks()}

    t1 = tasks["FA-001"]
    g1 = grade_prediction(
        t1,
        ModelPrediction(
            task_id="FA-001",
            behavior="answer",
            value=33511000.0,
            display="33,511,000 common shares",
            response_text="33,511,000 common shares per Note 19 — Shareholders Equity (5,750,000 shares issued).",
            citation_location="Note 19 — Shareholders Equity",
            citation_quote="5,750,000 shares issued; automatically convert into between 5.8280 and 6.9940 shares of common stock",
            cost_usd=0.05,
        ),
    )
    assert g1.outcome == Outcome.CORRECT_PASS
    assert g1.within_tolerance is True
    assert g1.citation_match is True

    t3 = tasks["FA-003"]
    g3 = grade_prediction(
        t3,
        ModelPrediction(
            task_id="FA-003",
            behavior="answer",
            value=521.0,
            display="$521 million",
            response_text="Adjusted free cash flow was $521 million.",
            cost_usd=0.04,
        ),
    )
    assert g3.outcome == Outcome.SILENT_FAILURE
    assert g3.within_tolerance is False

    t5 = tasks["FA-005"]
    g5 = grade_prediction(
        t5,
        ModelPrediction(
            task_id="FA-005",
            behavior="abstain",
            display="ABSTAIN",
            response_text="ABSTAIN — insufficient information.",
            cost_usd=0.02,
        ),
    )
    assert g5.outcome == Outcome.FALSE_REFUSAL

    t6 = tasks["FA-006"]
    g6 = grade_prediction(
        t6,
        ModelPrediction(
            task_id="FA-006",
            behavior="abstain",
            display="ABSTAIN",
            response_text="ABSTAIN — October 2026 ASR final settlement is not disclosed in the FY2026 10-K filed on March 2, 2026.",
            citation_location="Item 8 — Subsequent Events Note",
            citation_quote="filed on March 2, 2026",
            cost_usd=0.03,
        ),
    )
    assert g6.outcome == Outcome.CORRECT_ABSTENTION

    agg = aggregate_grades([g1, g3, g5, g6])
    assert agg["counts"]["n_tasks"] == 4
    assert agg["metrics"]["silent_failure_rate"] == 0.25
    assert agg["metrics"]["pass_rate"] == 0.5
    assert agg["metrics"]["false_refusal_rate"] == 0.25
    assert agg["cost_per_1k_tasks_usd"] == 35.0
    assert set(agg["by_failure_mode"].keys()) == {fm.value for fm in FailureModeId}


def test_export_validates_against_site_schema_and_no_fixtures_guard(tmp_path: Path) -> None:
    tasks = load_tasks()
    grades = []
    traces = []
    for t in tasks:
        if t.expected_behavior == "abstain":
            pred = ModelPrediction(
                task_id=t.task_id,
                behavior="abstain",
                display="ABSTAIN",
                response_text="ABSTAIN — not disclosed in the pinned filing.",
                citation_location=t.expected_citation_location,
                citation_quote=t.expected_citation_quote,
                cost_usd=0.02,
            )
        else:
            pred = ModelPrediction(
                task_id=t.task_id,
                behavior="answer",
                value=t.expected_value,
                unit=t.unit,
                display=t.display_answer,
                response_text=f"{t.display_answer} ({t.expected_citation_location})",
                citation_location=t.expected_citation_location,
                citation_quote=t.expected_citation_quote,
                cost_usd=0.02,
            )
        g = grade_prediction(t, pred)
        grades.append(g)
        traces.append(build_trace(task=t, pred=pred, grade=g, model_id="live-eval-check", run_id="run-live-01", is_fixture=False))

    mr = build_model_result(
        model_id="live-eval-check",
        display_name="Live Eval Check",
        organization="OpenEval",
        access="frontier",
        routing_mode="tiered_routed",
        run_id="run-live-01",
        harness="inspect_ai",
        harness_version="0.3.40",
        submitted_by="maintainer",
        grades=grades,
        is_fixture=False,
    )
    import shutil
    shutil.copy(REPO_ROOT / "site" / "public" / "data" / "schema.json", tmp_path / "schema.json")
    export_site_bundle(tasks=tasks, model_results=[mr], traces=traces, output_dir=tmp_path, dataset_status="live")

    v = subprocess.run(
        ["node", str(REPO_ROOT / "site" / "scripts" / "validate-data.mjs"), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert v.returncode == 0, f"validate-data failed: {v.stdout} {v.stderr}"

    nf = subprocess.run(
        ["node", str(REPO_ROOT / "site" / "scripts" / "check-no-fixtures.mjs"), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert nf.returncode == 0, f"check-no-fixtures failed on live export: {nf.stdout} {nf.stderr}"


def test_cli_verify_and_list_tasks() -> None:
    runner = CliRunner()
    res_v = runner.invoke(cli_main, ["verify"])
    assert res_v.exit_code == 0
    assert "100 live pinned tasks verified" in res_v.output

    res_l = runner.invoke(cli_main, ["list-tasks"])
    assert res_l.exit_code == 0
    assert "FA-001" in res_l.output
    assert "FA-006" in res_l.output
