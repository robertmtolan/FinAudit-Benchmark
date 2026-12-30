"""Caps on regex match length, tool-response size, and tool calls per step."""

from __future__ import annotations

import json

from finaudit.agent_harness import AgentStepOutput, MockToolAgent, ToolCallRequest, run_agent_on_item
from finaudit.agent_tools import (
    DEFAULT_MAX_REGEX_MATCH_CHARS,
    DEFAULT_MAX_TOOL_CALLS_PER_STEP,
    DEFAULT_MAX_TOOL_RESPONSE_CHARS,
    FilingSearchTool,
    cap_tool_response,
    execute_tool_call,
)
from tests.finaudit.test_agent_harness import _make_pair


def test_regex_match_length_is_capped() -> None:
    body = "A" * 20_000
    raw = f"<html><body><p>{body}</p></body></html>".encode()
    tool = FilingSearchTool(raw, max_regex_match_chars=500)
    result = tool.search_filing("re:A+", max_snippets=1)
    snippet = result["snippets"][0]
    assert snippet["match_truncated"] is True
    assert snippet["match_chars"] >= 20_000
    assert len(snippet["matched_terms"][0]) == 500
    assert len(snippet["snippet"]) <= 500 + 360

    uncapped = FilingSearchTool(raw, max_regex_match_chars=0)
    wide = uncapped.search_filing("re:A+", max_snippets=1)["snippets"][0]
    assert "match_truncated" not in wide
    assert len(wide["matched_terms"][0]) >= 20_000


def test_default_regex_cap_leaves_short_matches_unchanged() -> None:
    pair, raw, _cf = _make_pair()
    tool = FilingSearchTool(raw, expected_sha256=pair.as_filed_sha256)
    assert tool.max_regex_match_chars == DEFAULT_MAX_REGEX_MATCH_CHARS
    result = tool.search_filing(r"re:\$64,000\s+million", max_snippets=2)
    assert result["num_matches"] == 1
    assert "match_truncated" not in result["snippets"][0]


def test_tool_response_size_cap() -> None:
    pair, raw, cf = _make_pair()
    filing = FilingSearchTool(raw, expected_sha256=pair.as_filed_sha256)
    ok, result = execute_tool_call(
        "read_filing_section",
        {"offset": 0, "length": 4000},
        condition="text_only",
        filing_tool=filing,
        max_response_chars=200,
    )
    encoded = json.dumps(result, ensure_ascii=False)
    assert len(encoded) <= 200
    assert result["response_truncated"] is True
    assert ok is True or result.get("error") == "tool_response_cap"

    huge = {"text": "x" * 10_000}
    capped = cap_tool_response(huge, DEFAULT_MAX_TOOL_RESPONSE_CHARS)
    assert capped == huge


def test_tool_calls_per_step_cap() -> None:
    pair, raw, cf = _make_pair()
    calls = [
        ToolCallRequest(name="search_filing", arguments={"query": f"q{i}", "max_snippets": 1})
        for i in range(12)
    ]
    final = json.dumps(
        {
            "decision": "abstain",
            "value": None,
            "unit": None,
            "citation": None,
            "reason": "Stopped after the capped tool step.",
        }
    )
    driver = MockToolAgent(
        [
            AgentStepOutput(tool_calls=calls),
            AgentStepOutput(final_reply=final),
        ]
    )
    traj = run_agent_on_item(
        pair=pair,
        twin_type="unanswerable",
        condition="text_only",
        driver=driver,
        raw_bytes=raw,
        company_facts=cf,
        max_tool_calls_per_step=8,
        max_steps=4,
    )
    assert DEFAULT_MAX_TOOL_CALLS_PER_STEP == 8
    assert len(traj.tool_calls) == 12
    executed = [rec for rec in traj.tool_calls if rec.ok]
    refused = [rec for rec in traj.tool_calls if rec.result.get("error") == "tool_calls_per_step_cap"]
    assert len(executed) == 8
    assert len(refused) == 4
    assert {rec.result["max_tool_calls_per_step"] for rec in refused} == {8}
    assert DEFAULT_MAX_TOOL_RESPONSE_CHARS == 48_000
