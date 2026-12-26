"""Mocked $0 unit tests for tools/run_live_agent_eval.py."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from finaudit.agent_tools import get_tool_schemas
from tools.run_live_agent_eval import (
    CursorCLIAgentDriver,
    format_step_prompt,
    load_checkpoint,
    load_corpus_pairs,
    parse_args,
    parse_cursor_cli_envelope,
    parse_step_response,
    render_summary_markdown,
    run_model_eval,
    select_stratified_pairs,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = REPO_ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json"


def test_select_stratified_pairs_covers_all_five_modes() -> None:
    pairs = load_corpus_pairs(CORPUS_PATH)
    selected = select_stratified_pairs(pairs, n_pairs=10, seed=42)
    assert len(selected) == 10
    modes = [p.failure_mode.value for p in selected]
    for mode in (
        "covenants_off_bs",
        "footnote_vs_face",
        "non_gaap_bridges",
        "restatements",
        "unit_segment_shifts",
    ):
        assert modes.count(mode) == 2
    assert all(p.split == "post_cutoff_2026h2" for p in selected)


def test_format_step_prompt_enforces_strict_text_only_isolation() -> None:
    schemas = get_tool_schemas("text_only")
    prompt = format_step_prompt(
        messages=[
            {"role": "system", "content": "Audit the filing."},
            {"role": "user", "content": "What is adjusted EBITDA?"},
        ],
        tool_schemas=schemas,
        step_index=0,
        max_steps=6,
    )
    assert "search_filing" in prompt
    assert "read_filing_section" in prompt
    assert "list_xbrl_concepts" not in prompt
    assert "query_xbrl_facts" not in prompt
    assert "FINAL STEP REQUIREMENT" not in prompt

    final_prompt = format_step_prompt(
        messages=[{"role": "system", "content": "Audit."}],
        tool_schemas=schemas,
        step_index=5,
        max_steps=6,
    )
    assert "FINAL STEP REQUIREMENT" in final_prompt


def test_parse_cursor_cli_envelope_and_step_response() -> None:
    inner_tool = json.dumps(
        {
            "action": "tool_call",
            "tool": "search_filing",
            "arguments": {"query": "covenant leverage ratio", "max_snippets": 3},
        }
    )
    outer = json.dumps(
        {
            "type": "result",
            "subtype": "success",
            "is_error": False,
            "duration_ms": 1200,
            "result": inner_tool,
            "usage": {
                "inputTokens": 5000,
                "outputTokens": 45,
                "cacheReadTokens": 1000,
                "cacheWriteTokens": 0,
                "reasoningTokens": 15,
            },
        }
    )
    env = parse_cursor_cli_envelope("Notice: warming cache\n" + outer)
    assert env.input_tokens == 5000
    assert env.cache_read_tokens == 1000
    assert env.reasoning_tokens == 15
    assert env.duration_ms == 1200

    step_out = parse_step_response(env, allow_tool_calls=True)
    assert len(step_out.tool_calls) == 1
    assert step_out.tool_calls[0].name == "search_filing"
    assert step_out.final_reply is None
    assert step_out.input_tokens == 6000
    assert step_out.output_tokens == 60

    final_out = parse_step_response(env, allow_tool_calls=False)
    assert final_out.tool_calls == []
    assert final_out.final_reply == inner_tool


def test_cursor_cli_driver_uses_empty_cwd_and_checkpoints_resume(tmp_path: Path) -> None:
    observed_cwds: list[Path] = []
    call_idx = 0

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        nonlocal call_idx
        call_idx += 1
        cwd = Path(kwargs["cwd"])
        observed_cwds.append(cwd)
        assert cwd.is_dir()
        assert list(cwd.iterdir()) == []
        assert "--mode" in cmd and "ask" in cmd
        assert "--trust" in cmd

        reply = json.dumps(
            {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": "Mocked abstention for zero-spend unit test.",
            }
        )
        stdout = json.dumps(
            {
                "type": "result",
                "is_error": False,
                "duration_ms": 100,
                "result": reply,
                "usage": {"inputTokens": 200, "outputTokens": 25},
            }
        )
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    pairs = select_stratified_pairs(load_corpus_pairs(CORPUS_PATH), n_pairs=1, seed=42)
    pair = pairs[0]
    fake_bytes = b"Minimal filing body for mocked test."
    patched = pair.model_copy(
        update={"as_filed_sha256": hashlib.sha256(fake_bytes).hexdigest()}
    )

    def make_driver(model_id: str, max_steps: int, timeout_s: float) -> CursorCLIAgentDriver:
        return CursorCLIAgentDriver(
            model_id=model_id,
            max_steps=max_steps,
            agent_path=Path("/usr/local/bin/agent"),
            timeout_s=timeout_s,
            subprocess_runner=fake_run,
        )

    out_dir = tmp_path / "pilot"
    summary1 = run_model_eval(
        model_id="mock-model",
        pairs=[patched],
        conditions=("text_only", "both"),
        raw_bytes_by_sha={patched.as_filed_sha256: fake_bytes},
        company_facts_by_cik={patched.cik: {"cik": patched.cik, "facts": {}}},
        output_dir=out_dir,
        max_steps=4,
        workers=1,
        driver_factory=make_driver,
    )
    assert summary1["n_trajectories"] == 4
    assert call_idx == 4
    assert len(observed_cwds) == 4
    loaded = load_checkpoint(out_dir / "mock-model.jsonl")
    assert len(loaded) == 4

    summary2 = run_model_eval(
        model_id="mock-model",
        pairs=[patched],
        conditions=("text_only", "both"),
        raw_bytes_by_sha={patched.as_filed_sha256: fake_bytes},
        company_facts_by_cik={patched.cik: {"cik": patched.cik, "facts": {}}},
        output_dir=out_dir,
        max_steps=4,
        workers=1,
        driver_factory=make_driver,
    )
    assert summary2["n_trajectories"] == 4
    assert call_idx == 4


def test_parse_step_response_handles_trailing_model_markup_on_tool_call() -> None:
    raw = (
        '{"action": "tool_calls", "calls": [{"tool": "search_filing", '
        '"arguments": {"query": "restatement"}}]}</|DSML| parameter>'
    )
    env = parse_cursor_cli_envelope(
        json.dumps(
            {
                "type": "result",
                "is_error": False,
                "duration_ms": 500,
                "result": raw,
                "usage": {"inputTokens": 100, "outputTokens": 20},
            }
        )
    )
    out = parse_step_response(env, allow_tool_calls=True)
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].name == "search_filing"


def test_render_summary_markdown_formats_real_report_schema(tmp_path: Path) -> None:
    pairs = select_stratified_pairs(load_corpus_pairs(CORPUS_PATH), n_pairs=1, seed=42)
    pair = pairs[0]
    fake_bytes = b"Minimal filing body for markdown render test."
    patched = pair.model_copy(
        update={"as_filed_sha256": hashlib.sha256(fake_bytes).hexdigest()}
    )

    def fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        reply = json.dumps(
            {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": "Abstain.",
            }
        )
        stdout = json.dumps(
            {
                "type": "result",
                "is_error": False,
                "duration_ms": 50,
                "result": reply,
                "usage": {"inputTokens": 10, "outputTokens": 5},
            }
        )
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    def make_driver(model_id: str, max_steps: int, timeout_s: float) -> CursorCLIAgentDriver:
        return CursorCLIAgentDriver(
            model_id=model_id,
            max_steps=max_steps,
            agent_path=Path("/usr/local/bin/agent"),
            timeout_s=timeout_s,
            subprocess_runner=fake_run,
        )

    summary = run_model_eval(
        model_id="mock-md",
        pairs=[patched],
        conditions=("text_only", "both"),
        raw_bytes_by_sha={patched.as_filed_sha256: fake_bytes},
        company_facts_by_cik={patched.cik: {"cik": patched.cik, "facts": {}}},
        output_dir=tmp_path / "md_test",
        max_steps=2,
        workers=1,
        driver_factory=make_driver,
    )
    md = render_summary_markdown(
        selected_pairs=[patched],
        model_summaries=[summary],
        conditions=("text_only", "both"),
    )
    assert "Delta-LAR [95% CI]" in md
    assert "mock-md" in md


def test_parse_step_response_normalizes_shorthand_single_tool_json() -> None:
    cases = [
        (
            {"action": "read_filing_section", "arguments": {"offset": 0, "length": 1000}},
            "read_filing_section",
            {"offset": 0, "length": 1000},
        ),
        (
            {"action": "search_filing", "args": {"query": "restatement"}},
            "search_filing",
            {"query": "restatement"},
        ),
        (
            {"action": "list_xbrl_concepts", "params": {}},
            "list_xbrl_concepts",
            {},
        ),
        (
            {"action": "query_xbrl_facts", "arguments": {"tag": "NetIncomeLoss"}},
            "query_xbrl_facts",
            {"tag": "NetIncomeLoss"},
        ),
    ]
    for payload, expected_name, expected_args in cases:
        env = parse_cursor_cli_envelope(
            json.dumps(
                {
                    "type": "result",
                    "is_error": False,
                    "duration_ms": 100,
                    "result": json.dumps(payload),
                    "usage": {"inputTokens": 50, "outputTokens": 15},
                }
            )
        )
        out = parse_step_response(env, allow_tool_calls=True)
        assert len(out.tool_calls) == 1
        assert out.tool_calls[0].name == expected_name
        assert out.tool_calls[0].arguments == expected_args


def test_parse_step_response_rejects_unknown_shorthand_action() -> None:
    env = parse_cursor_cli_envelope(
        json.dumps(
            {
                "type": "result",
                "is_error": False,
                "duration_ms": 100,
                "result": json.dumps({"action": "run_shell", "arguments": {"cmd": "ls"}}),
                "usage": {"inputTokens": 50, "outputTokens": 15},
            }
        )
    )
    out = parse_step_response(env, allow_tool_calls=True)
    assert out.tool_calls == []


def test_default_max_steps_is_eight() -> None:
    args = parse_args(["--models", "mock-model"])
    assert args.max_steps == 8
    driver = CursorCLIAgentDriver(
        model_id="mock-model",
        agent_path=Path("/usr/local/bin/agent"),
    )
    assert driver.max_steps == 8
