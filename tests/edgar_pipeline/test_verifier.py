"""Unit tests for safe AST formula evaluation, citation matching, and deterministic verification."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from edgar_pipeline.models import BenchmarkTask, EvidenceItem
from edgar_pipeline.verifier import (
    FormulaEvaluationError,
    FormulaSecurityError,
    TaskVerifier,
    eval_formula,
    verify_quote_in_document,
)
from conftest import SAMPLE_10K_HTML


def test_eval_formula_multi_step_financial_calculations() -> None:
    # Adjusted leverage
    leverage = eval_formula(
        "(total_debt + lease_liabilities - cash) / adjusted_ebitda",
        {
            "total_debt": 2480.0,
            "lease_liabilities": 240.0,
            "cash": 620.0,
            "adjusted_ebitda": 840.0,
        },
    )
    assert leverage == pytest.approx(2.5, abs=1e-12)

    # Non-GAAP bridge delta
    bridge_delta = eval_formula(
        "adjusted_ebitda - (net_income + interest + tax + da)",
        {
            "adjusted_ebitda": 840.0,
            "net_income": 412.5,
            "interest": 118.5,
            "tax": 104.0,
            "da": 165.0,
        },
    )
    assert bridge_delta == pytest.approx(40.0, abs=1e-12)

    # Whitelisted math functions
    assert eval_formula("round(safe_div(abs(a - b), sqrt(c)), 4)", {"a": 10, "b": 15, "c": 4}) == 2.5
    assert eval_formula("max(0, min(a, b)) + sum([1, 2, 3])", {"a": 5, "b": 3}) == 9.0


@pytest.mark.parametrize(
    "malicious_expr",
    [
        "__import__('os').system('echo pwned')",
        "().__class__.__bases__[0].__subclasses__()",
        "open('/etc/passwd').read()",
        "(lambda x: x + 1)(5)",
        "[x for x in [1, 2, 3]]",
        "a.real",
        "a[0]",
        "2 ** 10000",
        "True + 1",
        "'abc'",
        "eval('1+1')",
    ],
)
def test_eval_formula_blocks_unsafe_ast(malicious_expr: str) -> None:
    with pytest.raises((FormulaSecurityError, FormulaEvaluationError)):
        eval_formula(malicious_expr, {"a": 1.0})


def test_eval_formula_error_cases() -> None:
    with pytest.raises(FormulaEvaluationError, match="Division"):
        eval_formula("a / b", {"a": 10.0, "b": 0.0})
    with pytest.raises(FormulaEvaluationError, match="Undefined variable"):
        eval_formula("a + missing_var", {"a": 1.0})
    with pytest.raises(FormulaSecurityError, match="Illegal variable"):
        eval_formula("a + 1", {"__builtins__": 1.0})


def test_verify_quote_exact_and_whitespace_normalized() -> None:
    # Exact match
    r1 = verify_quote_in_document(
        "maximum permitted Consolidated Net Leverage Ratio is 4.50x.",
        SAMPLE_10K_HTML,
    )
    assert r1.matched is True
    assert r1.match_mode == "exact_raw"

    # Whitespace-normalized match (extra newlines & spaces)
    r2 = verify_quote_in_document(
        "maximum   permitted\n\tConsolidated   Net Leverage Ratio is 4.50x.",
        SAMPLE_10K_HTML,
    )
    assert r2.matched is True
    assert r2.match_mode == "whitespace_normalized"

    # HTML entity / curly apostrophe match
    r3 = verify_quote_in_document(
        "Management's Discussion and Analysis of Financial Condition",
        SAMPLE_10K_HTML,
    )
    assert r3.matched is True

    # Non-existent fabricated quote must fail
    r4 = verify_quote_in_document(
        "Consolidated Net Leverage Ratio is 9.99x under Section 99.",
        SAMPLE_10K_HTML,
    )
    assert r4.matched is False


def test_verifier_passes_valid_tasks_and_writes_report(
    pinned_filing_env: dict[str, Any],
    sample_valid_tasks: list[BenchmarkTask],
    tmp_path: Path,
) -> None:
    report_path = tmp_path / "verification_report.json"
    verifier = TaskVerifier(data_dir=pinned_filing_env["data_dir"])
    report = verifier.verify_tasks(sample_valid_tasks, report_path=report_path)

    assert report.total_tasks == 2
    assert report.passed_tasks == 2
    assert report.failed_tasks == 0
    assert report.pass_rate == 1.0
    assert report_path.exists()

    loaded = json.loads(report_path.read_text(encoding="utf-8"))
    assert loaded["passed_tasks"] == 2
    assert all(r["passed"] for r in loaded["results"])


def test_verifier_catches_intentional_answer_key_bugs(
    pinned_filing_env: dict[str, Any],
    sample_valid_tasks: list[BenchmarkTask],
) -> None:
    verifier = TaskVerifier(data_dir=pinned_filing_env["data_dir"])
    base = sample_valid_tasks[0]

    # Bug 1: Arithmetic answer-key bug (off by 0.01 > 1e-6)
    bad_math = base.model_copy(deep=True, update={"task_id": "BUG-MATH", "ground_truth_value": 2.01})
    res_math = verifier.verify_task(bad_math)
    assert res_math.passed is False
    assert any("Arithmetic mismatch" in e for e in res_math.errors)

    # Bug 2: Fabricated verbatim quote
    bad_quote = base.model_copy(
        deep=True,
        update={
            "task_id": "BUG-QUOTE",
            "evidence": [
                EvidenceItem(
                    source_type="html_quote",
                    verbatim_quote="This fabricated sentence does not appear anywhere in the 10-K.",
                )
            ],
        },
    )
    res_quote = verifier.verify_task(bad_quote)
    assert res_quote.passed is False
    assert any("verbatim quote not found" in e for e in res_quote.errors)

    # Bug 3: Unpinned / stale accession number
    bad_acc = base.model_copy(
        deep=True,
        update={"task_id": "BUG-ACC", "accession_number": "0001999999-24-000001"},
    )
    res_acc = verifier.verify_task(bad_acc)
    assert res_acc.passed is False
    assert any("Pinned filing verification failed" in e for e in res_acc.errors)

    # Bug 4: Ambiguous unit ("dollars" without scale)
    bad_unit = base.model_copy(
        deep=True,
        update={"task_id": "BUG-UNIT", "expected_unit": "dollars"},
    )
    res_unit = verifier.verify_task(bad_unit)
    assert res_unit.passed is False
    assert any("Ambiguous or unsupported expected_unit" in e for e in res_unit.errors)

    # Bug 5: Missing provenance evidence
    bad_prov = base.model_copy(
        deep=True,
        update={"task_id": "BUG-NO-EVIDENCE", "evidence": []},
    )
    res_prov = verifier.verify_task(bad_prov)
    assert res_prov.passed is False
    assert any("at least one verifiable evidence item" in e for e in res_prov.errors)

    # Bug 6: XBRL expected_value mismatch
    bad_xbrl_ev = base.evidence[0].model_copy(update={"expected_value": 9999999999.0})
    bad_xbrl = base.model_copy(
        deep=True,
        update={"task_id": "BUG-XBRL", "evidence": [bad_xbrl_ev]},
    )
    res_xbrl = verifier.verify_task(bad_xbrl)
    assert res_xbrl.passed is False
    assert any("XBRL fact LongTermDebtNoncurrent value" in e for e in res_xbrl.errors)

    # Bug 7: Tampered raw filing breaks manifest SHA-256 integrity
    pinned_filing_env["doc_path"].write_bytes(pinned_filing_env["html_bytes"] + b"\n<!--tamper-->")
    res_tamper = verifier.verify_task(base)
    assert res_tamper.passed is False
    assert any("SHA-256 mismatch" in e for e in res_tamper.errors)
