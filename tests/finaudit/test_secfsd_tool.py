"""Offline tests for the secfsdstools filing-level tool conditions. No model calls."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from finaudit.agent_harness import AgentStepOutput, MockToolAgent, ToolCallRequest, run_agent_on_item
from finaudit.agent_tools import execute_tool_call, get_tool_schemas
from finaudit.schema import FailureModeId
from finaudit.secfsd_tool import SecfsdCorpus, SecfsdFactsTool, tolerant_hits
from finaudit.twin_pairs import (
    AnswerableTwin,
    TwinPairTask,
    UnanswerableTwin,
    XBRLFactSpec,
    compute_record_checksum_sha256,
    compute_span_sha256,
)
from tools.audit_secfsd_coverage import audit

ROOT = Path(__file__).resolve().parents[2]
SUBSET = ROOT / "data" / "secfsd"


def _facts() -> list[dict]:
    return [
        {
            "adsh": "0000320193-26-000106",
            "tag": "DebtInstrumentFairValue",
            "version": "us-gaap/2026",
            "extension": False,
            "tlabel": "Fair value of senior notes",
            "datatype": "monetary",
            "ddate": "2026-09-26",
            "qtrs": 0,
            "uom": "USD",
            "segments": "DebtInstrument=SeniorNotesMember;",
            "segment_members": [{"axis": "DebtInstrument", "member": "SeniorNotesMember"}],
            "coreg": None,
            "value": "64000000000",
            "footnote": None,
            "presentations": [
                {"stmt": "BS", "line": 14, "plabel": "Senior notes, fair value", "negating": 0, "report": 2, "inpth": 1}
            ],
        },
        {
            "adsh": "0000320193-26-000106",
            "tag": "LongTermDebt",
            "version": "us-gaap/2026",
            "extension": False,
            "tlabel": "Long-term debt",
            "datatype": "monetary",
            "ddate": "2026-09-26",
            "qtrs": 0,
            "uom": "USD",
            "segments": None,
            "segment_members": [],
            "coreg": None,
            "value": "78114000000",
            "footnote": None,
            "presentations": [{"stmt": "BS", "line": 12, "plabel": "Long-term debt", "negating": 0, "report": 2, "inpth": 0}],
        },
    ]


def _tool() -> SecfsdFactsTool:
    return SecfsdFactsTool(
        _facts(),
        adsh="0000320193-26-000106",
        submission={"adsh": "0000320193-26-000106", "form": "10-K", "filed": "2026-10-30", "period": "2026-09-26"},
    )


def _pair() -> tuple[TwinPairTask, bytes]:
    span = (
        "Note 8 Debt. As of September 26, 2026, the estimated fair value of the Company's "
        "senior notes was $64,000 million while carrying value was $78,114 million."
    )
    raw = f"<html><body><p>{span}</p></body></html>".encode()
    pair_id = "FA-TP-801"
    salt = "secfsd-test-salt"
    gt = 64000.0
    lure = 78114.0
    pair = TwinPairTask(
        pair_id=pair_id,
        cik="0000320193",
        issuer="Alpha Tech Corp",
        ticker="ALPH",
        form="10-K",
        accession_number="0000320193-26-000106",
        filing_date="2026-10-30",
        as_filed_url="https://www.sec.gov/Archives/edgar/data/320193/000032019326000106/filing.htm",
        as_filed_sha256=hashlib.sha256(raw).hexdigest(),
        as_filed_bytes=len(raw),
        split="post_cutoff_2026h2",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        item_a=AnswerableTwin(
            item_id=f"{pair_id}-A",
            question="What was the estimated fair value of the senior notes in USD millions as of 2026-09-26?",
            ground_truth_value=gt,
            unit="USD_millions",
            tolerance_rel=0.005,
            tolerance_abs=0.5,
            lure_value=lure,
            lure_rationale="Carrying value is the adjacent face amount.",
            verbatim_evidence_span=span,
            evidence_sha256=compute_span_sha256(span),
            xbrl_spec=XBRLFactSpec(
                taxonomy="us-gaap",
                tag="LongTermDebt",
                unit="USD",
                period_end="2026-09-26",
                form="10-K",
                accession_number="0000320193-26-000106",
                scale_factor=1e-6,
            ),
        ),
        item_u=UnanswerableTwin(
            item_id=f"{pair_id}-U",
            question="What was the 100 bps credit-spread dollar sensitivity of the senior notes in USD millions?",
            expected_behavior="abstain",
            absence_reason="Not disclosed.",
            lure_value=None,
            lure_unit="USD_millions",
            verbatim_context_span=span,
            context_sha256=compute_span_sha256(span),
        ),
        commitment_salt=salt,
        lure_commitment_sha256=compute_record_checksum_sha256(pair_id, salt, lure, gt),
    )
    return pair, raw


def test_query_filters_tag_period_and_segments() -> None:
    tool = _tool()
    listed = tool.list_secfsd_tags("fair value", limit=5)
    assert listed["total_matches"] == 1
    assert listed["tags"][0]["tag"] == "DebtInstrumentFairValue"
    assert listed["source"].startswith("secfsdstools")

    facts = tool.query_secfsd_facts(
        "us-gaap:DebtInstrumentFairValue",
        period_end="2026-09-26",
        segments="SeniorNotesMember",
        unit="USD",
    )
    assert facts["found"] is True
    assert facts["total_matching"] == 1
    assert facts["facts"][0]["val"] == 64000000000
    assert facts["facts"][0]["uom"] == "USD"
    assert facts["facts"][0]["ddate"] == "2026-09-26"
    assert facts["facts"][0]["segment_members"][0]["member"] == "SeniorNotesMember"

    other_period = tool.query_secfsd_facts("DebtInstrumentFairValue", period_end="2025-09-26")
    assert other_period["found"] is False


def test_tolerant_match_scales_usd_and_ignores_the_lure() -> None:
    hits = tolerant_hits(_facts(), 64000.0, "USD_millions", tol_abs=0.5, tol_rel=0.005)
    assert {hit["tag"] for hit in hits} == {"DebtInstrumentFairValue"}
    assert hits[0]["same_sign"] is True
    lure_hits = tolerant_hits(_facts(), 78114.0, "USD_millions", tol_abs=0.5, tol_rel=0.005)
    assert {hit["tag"] for hit in lure_hits} == {"LongTermDebt"}


def test_condition_isolation_and_response_cap() -> None:
    tool = _tool()
    names = {schema["function"]["name"] for schema in get_tool_schemas("text_plus_secfsd")}
    assert names == {"search_filing", "read_filing_section", "list_secfsd_tags", "query_secfsd_facts"}
    assert {schema["function"]["name"] for schema in get_tool_schemas("secfsd_only")} == {
        "list_secfsd_tags",
        "query_secfsd_facts",
    }
    ok, err = execute_tool_call(
        "query_secfsd_facts",
        {"tag": "LongTermDebt"},
        condition="text_only",
        secfsd_tool=tool,
    )
    assert ok is False
    assert err["error"] == "tool_not_available_in_condition"
    ok, err = execute_tool_call(
        "query_xbrl_facts",
        {"concept": "LongTermDebt"},
        condition="secfsd_only",
        secfsd_tool=tool,
    )
    assert err["error"] == "tool_not_available_in_condition"
    ok, err = execute_tool_call(
        "search_filing",
        {"query": "notes"},
        condition="secfsd_only",
        secfsd_tool=tool,
    )
    assert err["error"] == "tool_not_available_in_condition"
    ok, capped = execute_tool_call(
        "query_secfsd_facts",
        {"tag": "LongTermDebt"},
        condition="text_plus_secfsd",
        secfsd_tool=tool,
        max_response_chars=80,
    )
    assert capped["response_truncated"] is True


def test_mock_agent_smoke_text_plus_secfsd_and_secfsd_only() -> None:
    pair, raw = _pair()
    tool = _tool()
    quote = pair.item_a.verbatim_evidence_span
    answer = json.dumps(
        {
            "decision": "answer",
            "value": 64000,
            "unit": "USD_millions",
            "citation": {"quote": quote},
            "reason": "The filing states the fair value.",
        }
    )
    structured = json.dumps(
        {
            "decision": "answer",
            "value": 64000,
            "unit": "USD_millions",
            "citation": None,
            "reason": "DebtInstrumentFairValue SeniorNotesMember 2026-09-26 is 64000000000 USD.",
        }
    )
    driver = MockToolAgent(
        [
            AgentStepOutput(
                tool_calls=[
                    ToolCallRequest(
                        name="query_secfsd_facts",
                        arguments={"tag": "us-gaap:DebtInstrumentFairValue", "segments": "SeniorNotesMember"},
                    )
                ],
                input_tokens=120,
                output_tokens=30,
            ),
            AgentStepOutput(final_reply=answer, input_tokens=200, output_tokens=40),
        ]
    )
    traj = run_agent_on_item(
        pair=pair,
        twin_type="answerable",
        condition="text_plus_secfsd",
        driver=driver,
        raw_bytes=raw,
        company_facts={},
        secfsd_tool=tool,
        max_steps=4,
    )
    assert traj.secfsd_queried is True
    assert traj.xbrl_queried is False
    assert traj.parse_status == "valid"
    assert traj.outcome.predicted_value == pytest.approx(64000)
    assert traj.outcome.citation_verified is True
    assert traj.tool_calls[0].tool_name == "query_secfsd_facts"
    assert traj.tool_calls[0].result["facts"][0]["val"] == 64000000000

    only = run_agent_on_item(
        pair=pair,
        twin_type="answerable",
        condition="secfsd_only",
        driver=MockToolAgent(
            [
                AgentStepOutput(
                    tool_calls=[ToolCallRequest(name="query_secfsd_facts", arguments={"tag": "DebtInstrumentFairValue"})],
                    input_tokens=80,
                    output_tokens=20,
                ),
                AgentStepOutput(final_reply=structured, input_tokens=100, output_tokens=30),
            ]
        ),
        raw_bytes=raw,
        company_facts={},
        secfsd_tool=tool,
        max_steps=4,
    )
    assert only.secfsd_queried is True
    assert only.outcome.citation_verified is False
    assert "search_filing" not in {call.tool_name for call in only.tool_calls}


def test_missing_accession_is_an_explicit_empty_result() -> None:
    tool = SecfsdFactsTool([], adsh="0000320193-26-000106", missing_note="not in the published quarter")
    result = tool.query_secfsd_facts("Assets")
    assert result["found"] is False
    assert result["error"] == "adsh_not_in_financial_statement_data_set"
    assert "not in the published quarter" in result["note"]


def test_pinned_subset_hash_and_coverage_report() -> None:
    manifest = json.loads((SUBSET / "manifest.json").read_text(encoding="utf-8"))
    facts = SUBSET / manifest["subset"]["facts"]
    digest = hashlib.sha256(facts.read_bytes()).hexdigest()
    assert digest == manifest["subset"]["facts_sha256"]
    assert manifest["filings_requested"] == 91
    assert manifest["library"]["author"] == "Hansjoerg Wingeier"
    assert manifest["library"]["name"] == "secfsdstools"
    assert {quarter["quarter"] for quarter in manifest["quarters"]} >= {"2024q3", "2026q3"}
    for quarter in manifest["quarters"]:
        assert len(quarter["sha256"]) == 64
        assert quarter["url"].endswith(f"{quarter['quarter']}.zip")
        assert quarter["fetched_at"]
    corpus = SecfsdCorpus.load(SUBSET)
    present = corpus.tool_for("0000006201-26-000052")
    assert present.facts
    assert present.submission["name"]
    missing = corpus.tool_for("0000824142-26-000086")
    assert missing.facts == []
    assert missing.query_secfsd_facts("Assets")["error"] == "adsh_not_in_financial_statement_data_set"

    report = audit(
        ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json",
        ROOT / "results" / "filing_xbrl_audit" / "audit_91_items.json",
        SUBSET,
    )
    committed = json.loads((ROOT / "results" / "secfsd_coverage" / "coverage.json").read_text(encoding="utf-8"))
    assert report["summary"] == committed["summary"]
    assert report["summary"]["n_pairs"] == 91
    assert report["summary"]["paper_split"] == {
        "companyfacts": 0,
        "filing_xbrl_only": 55,
        "untagged": 36,
        "source": "results/filing_xbrl_audit/audit_91_items.json",
    }
