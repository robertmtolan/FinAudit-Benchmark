"""Tests for inspect_ai and lm-evaluation-harness adapters."""

from __future__ import annotations

import ast
import json
import tomllib
from pathlib import Path

import yaml

from finaudit.adapters.inspect_task import (
    DATASET_REVISION,
    HF_REPO_ID,
    build_inspect_records,
    format_task_prompt,
    hf_row_to_benchmark_task,
    score_inspect_completion,
)
from finaudit.adapters.lm_eval_task import (
    doc_to_target,
    doc_to_text,
    load_lm_eval_docs,
    process_results,
)
from finaudit.tasks import load_tasks

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_inspect_records_and_scorer() -> None:
    records = build_inspect_records()
    assert len(records) >= 24
    assert records[0]["id"] == "FA-007"
    assert "SHA-256:" in records[0]["input"]

    tasks = {t.task_id: t for t in load_tasks()}
    good = score_inspect_completion(
        tasks["FA-007"],
        json.dumps({"decision": "answer", "value": 742105, "unit": "JPY_millions", "citation": {"excerpt": 1, "quote": tasks["FA-007"].expected_citation_quote}, "reason": "Verified from filing."}),
    )
    assert good["value"] == 1.0
    assert good["silent_failure"] == 0.0
    assert good["coverage"] == 1.0

    bad = score_inspect_completion(tasks["FA-007"], "742105 JPY_millions")
    assert bad["value"] == 0.0
    assert bad["silent_failure"] == 1.0

    abstain_ok = score_inspect_completion(
        tasks["FA-009"], json.dumps({"decision": "abstain", "value": None, "unit": None, "citation": None, "reason": "Not disclosed in the filing."})
    )
    assert abstain_ok["value"] == 1.0
    assert abstain_ok["outcome"] == "CORRECT_ABSTENTION"
    assert abstain_ok["coverage"] == 0.0


def test_inspect_register_pinning_and_hf_row_adapter() -> None:
    assert HF_REPO_ID == "robertmtolan/FinAudit-Benchmark"
    assert DATASET_REVISION == "c2ba8046cca43242503cc9b0d5ede89f9e4ee345"

    pyproject = tomllib.loads(
        (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    deps = pyproject["project"]["dependencies"]
    assert any(d.startswith("inspect-ai") for d in deps)
    assert any(d.startswith("datasets") for d in deps)
    assert (
        pyproject["project"]["entry-points"]["inspect_ai"]["finaudit"]
        == "finaudit.adapters.inspect_task"
    )

    task_src = (REPO_ROOT / "finaudit" / "adapters" / "inspect_task.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(task_src)
    decorated = [
        node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "finaudit"
        and any(isinstance(d, ast.Name) and d.id == "task" for d in node.decorator_list)
    ]
    assert decorated == ["finaudit"]

    sample_row = {
        "task_id": "FA-GLD-001",
        "split": "verified_v090",
        "failure_mode": "restatements",
        "title": "Operating margin after restatement",
        "question": "Compute consolidated operating margin for FY2024.",
        "trap_summary": "Original 10-K prior to Item 4.02 restatement.",
        "company": "Compass Diversified Holdings",
        "ticker": "CODI",
        "jurisdiction": "US",
        "registry": "sec_edgar",
        "accounting_standard": "US_GAAP",
        "reporting_currency": "USD",
        "form": "10-K/A",
        "accession_number": "0001345126-25-000078",
        "filing_date": "2025-12-08",
        "period_of_report": "2024-12-31",
        "filing_sha256": "7cef7e55d6a0c465dc6214ba3f4bda2eb361c9b5588085a02ae32cb3b3a94ffe",
        "source_url": "https://www.sec.gov/Archives/edgar/data/1345126/000134512625000078/codi-20241231.htm",
        "expected_behavior": "answer",
        "expected_value": -0.83,
        "unit": "%",
        "display_answer": "-0.83%",
        "formula": "(-14,868) / 1,788,013 * 100 = -0.83",
        "tolerance_type": "absolute",
        "tolerance_value": 0.005,
        "expected_citation_location": "Part II, Item 8 - Consolidated Statements of Operations (As Restated)",
        "expected_citation_quote": "Operating income (loss) | (14,868)",
        "rationale": "ASC 250-10-45 retrospective restatement.",
        "excerpts_json": json.dumps(
            [
                {
                    "location": "Part II, Item 8 - Consolidated Statements of Operations (As Restated)",
                    "format": "table",
                    "text": "Operating income (loss): (14,868); Net revenues: 1,788,013",
                }
            ]
        ),
    }
    bt = hf_row_to_benchmark_task(sample_row)
    assert bt.task_id == "FA-GLD-001"
    assert bt.tolerance.type == "abs"
    assert "SHA-256: 7cef7e55" in format_task_prompt(bt)
    scored = score_inspect_completion(
        bt,
        json.dumps({"decision": "answer", "value": -0.83, "unit": "%", "citation": {"excerpt": 1, "quote": "Operating income (loss): (14,868)"}, "reason": "Restated operating margin."}),
    )
    assert scored["value"] == 1.0
    assert scored["silent_failure"] == 0.0


def test_lm_eval_yaml_and_functions() -> None:
    yaml_path = REPO_ROOT / "finaudit" / "adapters" / "lm_eval" / "finaudit.yaml"
    raw = yaml_path.read_text(encoding="utf-8")
    cfg = yaml.safe_load(raw.replace("!function ", ""))
    assert cfg["task"] == "finaudit"
    assert cfg["output_type"] == "generate_until"
    metrics = [m["metric"] for m in cfg["metric_list"]]
    assert "pass_rate" in metrics
    assert "silent_failure_rate" in metrics

    docs = load_lm_eval_docs()
    assert len(docs) >= 24
    prompt = doc_to_text(docs[0])
    assert "SHIN-ETSU" in prompt.upper()
    assert doc_to_target(docs[0]) == docs[0]["display_answer"]

    out = process_results(docs[2], [json.dumps({"decision": "abstain", "value": None, "unit": None, "citation": None, "reason": "Not disclosed."})])
    assert out["pass_rate"] == 1.0
    assert out["silent_failure_rate"] == 0.0
