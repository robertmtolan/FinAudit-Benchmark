"""Tests for inspect_ai and lm-evaluation-harness adapters."""

from __future__ import annotations

from pathlib import Path
import yaml

from finaudit.adapters.inspect_task import build_inspect_records, score_inspect_completion
from finaudit.adapters.lm_eval_task import doc_to_target, doc_to_text, load_lm_eval_docs, process_results
from finaudit.tasks import load_tasks

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_inspect_records_and_scorer() -> None:
    records = build_inspect_records()
    assert len(records) >= 24
    assert records[0]["id"] == "FA-001"
    assert "SHA-256:" in records[0]["input"]

    tasks = {t.task_id: t for t in load_tasks()}
    good = score_inspect_completion(tasks["FA-003"], "-169 million per Item 8 Consolidated Statements of Cash Flows")
    assert good["value"] == 1.0
    assert good["silent_failure"] == 0.0

    bad = score_inspect_completion(tasks["FA-003"], "521 million Adjusted FCF")
    assert bad["value"] == 0.0
    assert bad["silent_failure"] == 1.0

    abstain_ok = score_inspect_completion(tasks["FA-006"], "ABSTAIN — post-dates the March 2, 2026 Form 10-K.")
    assert abstain_ok["value"] == 1.0
    assert abstain_ok["outcome"] == "CORRECT_ABSTENTION"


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
    assert "BOEING" in prompt.upper()
    assert doc_to_target(docs[0]) == "33,511,000 common shares"

    out = process_results(docs[2], ["-169"])
    assert out["pass_rate"] == 1.0
    assert out["silent_failure_rate"] == 0.0
