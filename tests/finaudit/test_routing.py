"""Offline checks of routing, API billing conventions and the public export boundary."""

import json
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest
from click.testing import CliRunner

from finaudit.adapters.inspect_task import SYSTEM_PROMPT, format_task_prompt
from finaudit.cli import main
from finaudit.routing import EXTRACT_PROMPT, Route, StageUsage, calculate_cost
from finaudit.tasks import load_tasks

SITE = Path(__file__).resolve().parents[2] / "site"
USAGE = {"prompt_tokens": 1000, "completion_tokens": 100}


def test_standard_prices_and_normalization():
    audit = StageUsage("audit", "gpt-5", 1000, 100)
    extraction = StageUsage("extraction", "gpt-4.1-mini", 3000, 50)
    assert audit.cost_usd == pytest.approx(0.00225)
    assert extraction.cost_usd == pytest.approx(0.00128)
    full = calculate_cost("full_context", [[audit], [StageUsage("audit", "gpt-5", 2000, 100)]])
    assert full["cost_per_1k_tasks_usd"] == 2.875
    assert full["stages"][0]["input_tokens"] == 3000
    routed = calculate_cost("tiered_routed", [[extraction, audit]] * 3)
    assert routed["cost_per_1k_tasks_usd"] == 3.53
    assert routed["total_cost_usd"] == pytest.approx(0.01059)
    assert [s["output_tokens"] for s in routed["stages"]] == [150, 300]
    assert calculate_cost("full_context", [[StageUsage("audit", "gpt-5", 1, 1)]])["cost_per_1k_tasks_usd"] == 0.01125


def test_provider_usage_includes_cached_input_and_reasoning_once():
    openai = StageUsage.from_api("audit", "gpt-5", {
        **USAGE, "prompt_tokens_details": {"cached_tokens": 200},
        "completion_tokens_details": {"reasoning_tokens": 50},
    })
    assert openai.cost_usd == pytest.approx(0.002025)
    anthropic = StageUsage.from_api("audit", "claude-sonnet-4-5", {
        "input_tokens": 800, "cache_read_input_tokens": 200, "output_tokens": 100,
    })
    assert anthropic.input_tokens == 1000
    assert anthropic.cost_usd == pytest.approx(0.00396)
    xai = StageUsage.from_api("audit", "grok-4", {
        **USAGE, "completion_tokens_details": {"reasoning_tokens": 50},
    })
    assert xai.output_tokens == 150
    assert xai.cost_usd == pytest.approx(0.00525)
    assert StageUsage.from_api("audit", "grok-4", {**USAGE, "cost_in_usd_ticks": 12345}).cost_usd == 0.0000012345


@pytest.mark.parametrize("usage", [{}, {"prompt_tokens": 1}, {**USAGE, "completion_tokens": -1},
                                   {**USAGE, "prompt_tokens_details": {"cached_tokens": 1001}},
                                   {**USAGE, "prompt_tokens": 0.5}, {"prompt_tokens": 0, "completion_tokens": 0}])
def test_usage_must_not_be_guessed(usage):
    with pytest.raises(ValueError):
        StageUsage.from_api("audit", "gpt-5", usage)


def test_rejects_incomplete_or_mislabeled_runs():
    audit = StageUsage("audit", "gpt-5", 1, 1)
    with pytest.raises(ValueError):
        calculate_cost("full_context", [])
    with pytest.raises(ValueError):
        calculate_cost("tiered_routed", [[audit]])
    with pytest.raises(ValueError):
        calculate_cost("full_context", [[audit], [StageUsage("audit", "gpt-4.1", 1, 1)]])
    with pytest.raises(ValueError):
        Route("openai", "unknown", "full_context")
    with pytest.raises(ValueError):
        Route("xai", "gpt-5", "full_context")
    with pytest.raises(ValueError):
        Route("openai", "gpt-5", "full_context", "gpt-4.1-mini")
    for extractor in ("gpt-5", "grok-4"):
        with pytest.raises(ValueError):
            Route("openai", "gpt-5", "tiered_routed", extractor)
    # Cross-provider lower-cost extractor is allowed (supports Arm B1 routing)
    cross = Route("openai", "gpt-5", "tiered_routed", "deepseek-v41-flash-1017-high")
    assert cross.extractor == "deepseek-v41-flash-1017-high"


@pytest.mark.parametrize("selection", ["[1,1]", "[]", "[0,999]", "untrusted text", "[false]"])
def test_selection_only_forwards_original_evidence(selection):
    task = load_tasks()[0]
    calls = []

    def complete(model, system, prompt):
        calls.append((model, system, prompt))
        return (selection if system == EXTRACT_PROMPT else "ABSTAIN"), USAGE

    answer, stages = Route("openai", "gpt-5", "tiered_routed").run(task, complete)
    assert answer == "ABSTAIN"
    assert [s.stage for s in stages] == ["extraction", "audit"]
    assert calls[0][:2] == ("gpt-4.1-mini", EXTRACT_PROMPT)
    assert calls[1][:2] == ("gpt-5", SYSTEM_PROMPT)
    assert task.question in calls[1][2] and task.filing.sha256 in calls[1][2]
    if selection == "[1,1]":
        assert calls[1][2] != format_task_prompt(task)
        assert len(calls[1][2]) < len(format_task_prompt(task))
    else:
        assert calls[1][2] == format_task_prompt(task)


@pytest.mark.parametrize("mode", ["full_context", "tiered_routed"])
def test_native_run_export_and_schema(mode, tmp_path, monkeypatch):
    calls = []

    def post(self, url, *, json, headers):
        calls.append(json["model"])
        assert url == "https://api.openai.com/v1/chat/completions"
        assert "temperature" not in json
        text = "[]" if json["model"] == "gpt-5-mini" else '{"decision": "answer", "value": 1, "unit": "USD_millions", "citation": null, "reason": "mock"}'
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "choices": [{"message": {"content": text}}], "usage": USAGE,
        })

    monkeypatch.setattr(httpx.Client, "post", post)
    subset_ids = "FA-007,FA-008,FA-009,FA-011,FA-013,FA-014"
    args = ["run", "--provider", "openai", "--model", "gpt-5", "--routing-mode", mode, "--task-ids", subset_ids, "--out-dir", str(tmp_path)]
    if mode == "tiered_routed":
        args.extend(["--extractor-model", "gpt-5-mini"])
    result = CliRunner().invoke(main, args, env={"OPENAI_API_KEY": "test"})
    assert result.exit_code == 0, result.output
    row = json.loads((tmp_path / "results.json").read_text())["models"][0]
    report = json.loads((tmp_path / "routing.json").read_text())
    assert row["run"]["run_id"] == report["run_id"]
    assert row["routing_mode"] == report["routing_mode"] == mode
    expected = ["gpt-5"] if mode == "full_context" else ["gpt-5-mini", "gpt-5"]
    assert calls == expected * 6
    assert [stage["model"] for stage in report["stages"]] == expected
    assert row["cost_per_1k_tasks_usd"] == (2.25 if mode == "full_context" else 2.70)
    shutil.copy(SITE / "public/data/schema.json", tmp_path)
    subprocess.run(["node", str(SITE / "scripts/validate-data.mjs"), str(tmp_path)], check=True)


def test_offline_export_does_not_invent_missing_costs(tmp_path):
    items = [{"task_id": t.task_id, "behavior": "abstain", "display": "ABSTAIN", "response_text": "ABSTAIN"}
             for t in load_tasks()]
    path = tmp_path / "predictions.json"

    def export():
        path.write_text(json.dumps(items))
        result = CliRunner().invoke(main, [
            "export", str(path), "--model-id", "gpt-5", "--display-name", "GPT-5", "--organization", "OpenAI",
            "--out-dir", str(tmp_path), "--routing-mode", "tiered_routed", "--extractor-model", "gpt-4.1-mini",
        ])
        assert result.exit_code == 0, result.output
        return json.loads((tmp_path / "results.json").read_text())["models"][0]

    assert "cost_per_1k_tasks_usd" not in export()
    for item in items:
        item["cost_usd"] = 0.003
    assert export()["cost_per_1k_tasks_usd"] == 3
    for item in items:
        del item["cost_usd"]
        item["usage"] = {stage: {"input_tokens": 1000, "output_tokens": 100} for stage in ("extraction", "audit")}
    assert export()["cost_per_1k_tasks_usd"] == 2.81
