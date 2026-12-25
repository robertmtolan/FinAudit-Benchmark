"""Mocked unit tests for the bounded cursor-agent (Grok Build CLI) adapter.

Zero live model calls are made in this test suite.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from finaudit.cli import main as cli_main
from finaudit.cursor_agent import (
    COST_ESTIMATION_BASIS,
    HARD_MAX_TASKS_LIMIT,
    CursorAgentRunner,
    CursorAgentUsage,
    build_agent_command,
    parse_cursor_agent_json,
    rate_card_for,
    select_bounded_tasks,
    summarize_cursor_agent_usage,
)
from finaudit.tasks import load_tasks

REPO_ROOT = Path(__file__).resolve().parents[2]
SITE_SCRIPTS = REPO_ROOT / "site" / "scripts"


def test_parse_cursor_agent_json_extracts_exact_tokens_and_duration() -> None:
    payload = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "duration_ms": 1425,
        "result": "33,511,000 common shares [Note 19]",
        "usage": {
            "inputTokens": 2000,
            "outputTokens": 120,
            "cacheReadTokens": 500,
            "cacheWriteTokens": 100,
            "reasoningTokens": 80,
        },
    }
    resp = parse_cursor_agent_json(json.dumps(payload), "gpt-5.4-mini-medium")
    assert resp.text == "33,511,000 common shares [Note 19]"
    assert resp.usage.input_tokens == 2000
    assert resp.usage.output_tokens == 120
    assert resp.usage.cache_read_tokens == 500
    assert resp.usage.cache_write_tokens == 100
    assert resp.usage.reasoning_tokens == 80
    assert resp.usage.duration_ms == 1425

    # Verify transparent list-rate estimation:
    # (2000 * 0.25 + 500 * 0.025 + 100 * 0.25 + (120 + 80) * 2.00) / 1_000_000
    expected_cost = (500.0 + 12.5 + 25.0 + 400.0) / 1_000_000
    assert resp.usage.estimated_cost_usd == pytest.approx(expected_cost)


def test_parse_cursor_agent_json_handles_leading_notice_and_snake_case() -> None:
    stdout = (
        "Notice: starting headless session\n"
        + json.dumps(
            {
                "result": "ABSTAIN",
                "durationMs": 640,
                "usage": {
                    "input_tokens": 1000,
                    "output_tokens": 20,
                    "cache_read_tokens": 0,
                    "cache_write_tokens": 0,
                    "reasoning_tokens": 10,
                },
            }
        )
    )
    resp = parse_cursor_agent_json(stdout, "grok-4.7-high")
    assert resp.text == "ABSTAIN"
    assert resp.usage.duration_ms == 640
    assert resp.usage.reasoning_tokens == 10


def test_parse_cursor_agent_json_rejects_errors_and_missing_usage() -> None:
    with pytest.raises(RuntimeError, match="reported error"):
        parse_cursor_agent_json(
            json.dumps({"is_error": True, "result": "rate limited"}),
            "gpt-5.4-mini-medium",
        )
    with pytest.raises(ValueError, match="Missing usage"):
        parse_cursor_agent_json(json.dumps({"result": "42"}), "gpt-5.4-mini-medium")
    with pytest.raises(ValueError, match="Empty completion text"):
        parse_cursor_agent_json(
            json.dumps({"result": "   ", "usage": {"inputTokens": 10, "outputTokens": 1}}),
            "gpt-5.4-mini-medium",
        )


def test_build_agent_command_ps1_and_posix() -> None:
    ps1_cmd = build_agent_command("gpt-5.4-mini-medium", Path("C:/Users/example/agent.ps1"))
    assert ps1_cmd[:5] == ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    assert ps1_cmd[-8:] == [
        "--print",
        "--trust",
        "--output-format",
        "json",
        "--mode",
        "ask",
        "--model",
        "gpt-5.4-mini-medium",
    ]

    bin_cmd = build_agent_command("grok-4.7-high", Path("/usr/local/bin/agent"))
    assert bin_cmd[0].endswith("agent")
    assert "--mode" in bin_cmd and "ask" in bin_cmd
    assert "--output-format" in bin_cmd and "json" in bin_cmd


def test_max_tasks_safety_cap_and_task_id_filtering() -> None:
    tasks = load_tasks()
    assert len(tasks) >= 6

    with pytest.raises(ValueError, match="exceeds --max-tasks safety cap"):
        select_bounded_tasks(tasks, max_tasks=3)

    with pytest.raises(ValueError, match="positive integer"):
        select_bounded_tasks(tasks, max_tasks=0)

    with pytest.raises(ValueError, match="hard safety limit"):
        select_bounded_tasks(tasks, max_tasks=HARD_MAX_TASKS_LIMIT + 1)

    subset = select_bounded_tasks(tasks, max_tasks=3, task_ids=["FA-007", "FA-009"])
    assert [t.task_id for t in subset] == ["FA-007", "FA-009"]

    with pytest.raises(ValueError, match="Unknown task_id"):
        select_bounded_tasks(tasks, max_tasks=3, task_ids=["FA-999"])


def test_runner_single_attempt_no_retry_on_failure(tmp_path: Path) -> None:
    fake_bin = tmp_path / "agent.ps1"
    fake_bin.write_text("# mock", encoding="utf-8")
    calls: list[list[str]] = []

    def failing_runner(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, returncode=1, stdout="", stderr="boom")

    runner = CursorAgentRunner(
        model="gpt-5.4-mini-medium",
        agent_bin=fake_bin,
        runner=failing_runner,
    )
    with pytest.raises(RuntimeError, match="no retry"):
        runner.complete("sys", "prompt")
    assert len(calls) == 1


def test_summarize_cursor_agent_usage_marks_estimated_basis() -> None:
    u1 = CursorAgentUsage("claude-4.6-sonnet-high-thinking", 1000, 100, 200, 0, 50, 1200)
    u2 = CursorAgentUsage("claude-4.6-sonnet-high-thinking", 2000, 200, 0, 100, 100, 1800)
    report = summarize_cursor_agent_usage(
        model="claude-4.6-sonnet-high-thinking",
        run_id="cursor-agent-claude-4.6-sonnet-high-thinking-full_context",
        usages=[("FA-001", u1), ("FA-002", u2)],
    )
    assert report["cost_is_estimated"] is True
    assert report["cost_estimation_basis"] == COST_ESTIMATION_BASIS
    assert report["totals"]["input_tokens"] == 3000
    assert report["totals"]["reasoning_tokens"] == 150
    assert report["totals"]["total_duration_ms"] == 3000
    assert report["estimated_cost_per_1k_tasks_usd"] == pytest.approx(
        round((u1.estimated_cost_usd + u2.estimated_cost_usd) * 1000 / 2, 8)
    )


def test_cli_cursor_agent_mocked_end_to_end_validates_site_schema(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fake_bin = tmp_path / "agent.ps1"
    fake_bin.write_text("# mock", encoding="utf-8")
    tasks = load_tasks()
    tasks_by_prompt_fragment = {(t.filing.filing_identifier or t.filing.accession_number): t for t in tasks}
    invocations: list[list[str]] = []

    def fake_subprocess_run(cmd, *, input=None, **kwargs):
        invocations.append(list(cmd))
        matched = None
        for acc, t in tasks_by_prompt_fragment.items():
            if acc in (input or ""):
                matched = t
                break
        assert matched is not None
        if matched.expected_behavior == "abstain":
            answer_obj = {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "display": "ABSTAIN",
                "citation_location": matched.expected_citation_location,
                "citation_quote": matched.expected_citation_quote,
                "explanation": "Post-dates pinned filing.",
            }
        else:
            answer_obj = {
                "decision": "answer",
                "value": matched.expected_value,
                "unit": matched.unit,
                "display": matched.display_answer,
                "citation_location": matched.expected_citation_location,
                "citation_quote": matched.expected_citation_quote,
                "explanation": "Extracted from pinned filing excerpt.",
            }
        stdout = json.dumps(
            {
                "type": "result",
                "is_error": False,
                "duration_ms": 950,
                "result": json.dumps(answer_obj),
                "usage": {
                    "inputTokens": 1800,
                    "outputTokens": 110,
                    "cacheReadTokens": 200,
                    "cacheWriteTokens": 0,
                    "reasoningTokens": 40,
                },
            }
        )
        return subprocess.CompletedProcess(cmd, returncode=0, stdout=stdout, stderr="")

    real_subprocess_run = subprocess.run
    monkeypatch.setattr("finaudit.cursor_agent.subprocess.run", fake_subprocess_run)

    # First verify --max-tasks blocks execution BEFORE any subprocess call.
    out_blocked = tmp_path / "blocked"
    blocked = CliRunner().invoke(
        cli_main,
        [
            "run",
            "--provider",
            "cursor_agent",
            "--model",
            "gpt-5.4-mini-medium",
            "--max-tasks",
            "2",
            "--agent-bin",
            str(fake_bin),
            "--out-dir",
            str(out_blocked),
        ],
    )
    assert blocked.exit_code != 0
    assert "exceeds --max-tasks safety cap" in blocked.output
    assert len(invocations) == 0

    # Now run all 6 tasks within --max-tasks 6 and validate against both site scripts.
    out_ok = tmp_path / "pilot_out"
    res = CliRunner().invoke(
        cli_main,
        [
            "run",
            "--provider",
            "cursor_agent",
            "--model",
            "gpt-5.4-mini-medium",
            "--task-ids",
            "FA-007,FA-008,FA-009,FA-011,FA-013,FA-014",
            "--max-tasks",
            "6",
            "--agent-bin",
            str(fake_bin),
            "--out-dir",
            str(out_ok),
        ],
    )
    assert res.exit_code == 0, res.output
    assert len(invocations) == 6
    assert (out_ok / "results.json").exists()
    assert (out_ok / "traces.json").exists()
    assert (out_ok / "cursor_agent_usage.json").exists()

    usage_doc = json.loads((out_ok / "cursor_agent_usage.json").read_text(encoding="utf-8"))
    assert usage_doc["cost_is_estimated"] is True
    assert usage_doc["cost_estimation_basis"] == COST_ESTIMATION_BASIS
    assert usage_doc["n_tasks"] == 6

    results_doc = json.loads((out_ok / "results.json").read_text(encoding="utf-8"))
    assert results_doc["models"][0]["model_id"] == "gpt-5.4-mini-medium"
    assert results_doc["models"][0]["organization"] == rate_card_for("gpt-5.4-mini-medium").organization
    assert results_doc["models"][0]["cost_per_1k_tasks_usd"] == usage_doc["estimated_cost_per_1k_tasks_usd"]

    import shutil
    shutil.copy2(REPO_ROOT / "site" / "public" / "data" / "schema.json", out_ok / "schema.json")

    # Validate against site/scripts/validate-data.mjs and site/scripts/check-no-fixtures.mjs
    for script in ("validate-data.mjs", "check-no-fixtures.mjs"):
        check = real_subprocess_run(
            ["node", str(SITE_SCRIPTS / script), str(out_ok)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert check.returncode == 0, f"{script} failed:\n{check.stdout}\n{check.stderr}"
