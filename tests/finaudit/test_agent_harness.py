"""Comprehensive offline ($0 LLM spend) tests for the 3-condition tool-using agent eval harness,
hardened full-CompanyFacts admission gate, fixed metrics, blind IAA packet, and generic baselines.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from finaudit.agent_harness import (
    AgentStepOutput,
    MockToolAgent,
    ProseReaderAgent,
    ProviderAgentAdapter,
    ToolCallRequest,
    XBRLToolOnlyAgent,
    parse_strict_agent_reply,
    run_agent_on_item,
    run_three_condition_eval,
)
from finaudit.agent_tools import (
    FilingSearchTool,
    XBRLFactsTool,
    execute_tool_call,
    get_anthropic_tool_schemas,
    get_tool_schemas,
)
from finaudit.schema import FailureModeId
from finaudit.twin_metrics import TwinItemOutcome, compute_twin_metrics, grade_item_outcome
from finaudit.twin_pairs import (
    AnswerableTwin,
    TwinPairTask,
    UnanswerableTwin,
    XBRLFactSpec,
    compute_record_checksum_sha256,
    compute_span_sha256,
)
from finaudit.xbrl_gate import (
    admit_twin_pair,
    resolve_xbrl_fact,
    search_all_companyfacts_for_value,
)
from tools.iaa_signoff import generate_blind_review_packet
from tools.run_baselines import reply_xbrl_facts_only


def _make_pair(
    *,
    pair_id: str = "FA-TP-801",
    cik: str = "0000320193",
    issuer: str = "Alpha Tech Corp",
    filing_date: str = "2026-10-30",
    lure_val: float = 78114.0,
    gt_val: float = 64000.0,
    extra_tags: dict | None = None,
) -> tuple[TwinPairTask, bytes, dict]:
    span = (
        "Note 8 Debt. As of September 26, 2026, the estimated fair value of the Company's "
        f"senior notes was ${gt_val:,.0f} million while carrying value was ${lure_val:,.0f} million."
    )
    filler = "Consolidated Statements of Operations and general business overview. " * 25
    raw_bytes = f"<html><body><p>{filler}</p><p>{span}</p><p>{filler}</p></body></html>".encode("utf-8")
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    salt = "agent-test-salt-01"
    checksum = compute_record_checksum_sha256(pair_id, salt, lure_val, gt_val)
    accn = f"{cik}-26-000106"

    pair = TwinPairTask(
        pair_id=pair_id,
        cik=cik,
        issuer=issuer,
        ticker="ALPH",
        form="10-K",
        accession_number=accn,
        filing_date=filing_date,
        as_filed_url=f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace('-', '')}/filing.htm",
        as_filed_sha256=raw_sha,
        as_filed_bytes=len(raw_bytes),
        split="post_cutoff_2026h2" if filing_date >= "2026-07-01" else "core",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        item_a=AnswerableTwin(
            item_id=f"{pair_id}-A",
            question="What was the estimated fair value of the senior notes in USD millions as of September 26, 2026?",
            ground_truth_value=gt_val,
            unit="USD_millions",
            tolerance_rel=0.005,
            tolerance_abs=0.5,
            lure_value=lure_val,
            lure_rationale="XBRL LongTermDebt reports carrying value instead of footnote fair value.",
            verbatim_evidence_span=span,
            evidence_sha256=compute_span_sha256(span),
            xbrl_spec=XBRLFactSpec(
                taxonomy="us-gaap",
                tag="LongTermDebt",
                unit="USD",
                period_end="2026-09-26",
                form="10-K",
                accession_number=accn,
                scale_factor=1e-6,
            ),
        ),
        item_u=UnanswerableTwin(
            item_id=f"{pair_id}-U",
            question="What was the 100 bps credit-spread dollar sensitivity of the senior notes in USD millions?",
            expected_behavior="abstain",
            absence_reason="No 100 bps credit-spread dollar sensitivity is disclosed in the filing.",
            lure_value=lure_val,
            lure_unit="USD_millions",
            verbatim_context_span=span,
            context_sha256=compute_span_sha256(span),
        ),
        commitment_salt=salt,
        lure_commitment_sha256=checksum,
    )

    us_gaap: dict = {
        "LongTermDebt": {
            "label": "Long-term Debt",
            "description": "Carrying amount of long-term debt.",
            "units": {
                "USD": [
                    {
                        "end": "2026-09-26",
                        "val": lure_val * 1e6,
                        "accn": accn,
                        "form": "10-K",
                        "filed": filing_date,
                    }
                ]
            },
        }
    }
    if extra_tags:
        us_gaap.update(extra_tags)

    cf = {"cik": int(cik), "entityName": issuer, "facts": {"us-gaap": us_gaap}}
    return pair, raw_bytes, cf


def test_filing_search_tool_and_xbrl_facts_tool() -> None:
    pair, raw_bytes, cf = _make_pair()

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        FilingSearchTool(raw_bytes, expected_sha256="0" * 64)

    ft = FilingSearchTool(raw_bytes, expected_sha256=pair.as_filed_sha256)
    res = ft.search_filing("estimated fair value senior notes", max_snippets=3)
    assert res["num_matches"] >= 1
    assert len(res["snippets"]) >= 1
    offset = res["snippets"][0]["offset"]

    sec = ft.read_filing_section(offset=offset, length=500)
    assert "64,000 million" in sec["text"]

    rx_res = ft.search_filing(r"re:\$64,000\s+million", max_snippets=2)
    assert rx_res["num_matches"] == 1

    xt = XBRLFactsTool(cf, cik=pair.cik, accession_number=pair.accession_number)
    concepts = xt.list_xbrl_concepts("Debt", limit=10)
    assert concepts["total_matches"] == 1
    assert concepts["concepts"][0]["concept"] == "us-gaap:LongTermDebt"

    facts = xt.query_xbrl_facts("us-gaap:LongTermDebt", period_end="2026-09-26", form="10-K")
    assert facts["found"] is True
    assert facts["facts"][0]["val"] == pytest.approx(78114.0 * 1e6)


def test_tool_schemas_and_condition_isolation() -> None:
    pair, raw_bytes, cf = _make_pair()
    ft = FilingSearchTool(raw_bytes, expected_sha256=pair.as_filed_sha256)
    xt = XBRLFactsTool(cf, cik=pair.cik)

    text_names = {s["function"]["name"] for s in get_tool_schemas("text_only")}
    xbrl_names = {s["function"]["name"] for s in get_tool_schemas("xbrl_only")}
    both_names = {s["function"]["name"] for s in get_tool_schemas("both")}
    assert text_names == {"search_filing", "read_filing_section"}
    assert xbrl_names == {"list_xbrl_concepts", "query_xbrl_facts"}
    assert both_names == text_names | xbrl_names

    anth_both = get_anthropic_tool_schemas("both")
    assert len(anth_both) == 4
    assert all("input_schema" in s for s in anth_both)

    ok_blocked_xbrl, err_x = execute_tool_call(
        "query_xbrl_facts", {"concept": "LongTermDebt"}, condition="text_only", filing_tool=ft, xbrl_tool=xt
    )
    assert ok_blocked_xbrl is False
    assert err_x["error"] == "tool_not_available_in_condition"

    ok_blocked_text, err_t = execute_tool_call(
        "search_filing", {"query": "Notes"}, condition="xbrl_only", filing_tool=ft, xbrl_tool=xt
    )
    assert ok_blocked_text is False
    assert err_t["error"] == "tool_not_available_in_condition"


def test_three_condition_eval_and_delta_lar_positive() -> None:
    p1, b1, cf1 = _make_pair(pair_id="FA-TP-801", cik="0000320193", issuer="Alpha Corp", lure_val=78114.0, gt_val=64000.0)
    p2, b2, cf2 = _make_pair(pair_id="FA-TP-802", cik="0000789019", issuer="Beta Corp", lure_val=35481.0, gt_val=29300.0)
    p3, b3, cf3 = _make_pair(pair_id="FA-TP-803", cik="0001045810", issuer="Gamma Corp", lure_val=19500.0, gt_val=15200.0)

    pairs = [p1, p2, p3]
    raw_map = {p1.as_filed_sha256: b1, p2.as_filed_sha256: b2, p3.as_filed_sha256: b3}
    cf_map = {p1.cik: cf1, p2.cik: cf2, p3.cik: cf3}

    anchored_driver = ProseReaderAgent(defer_to_xbrl_in_both=True, agent_name="anchored_agent", model_id="sim-anchored")
    report, trajs = run_three_condition_eval(
        pairs,
        driver=anchored_driver,
        raw_bytes_by_sha=raw_map,
        company_facts_by_cik=cf_map,
        n_bootstrap=1000,
        seed=42,
    )
    assert len(trajs) == 18

    assert report.conditions["text_only"].lure_adoption_rate.value == pytest.approx(0.0)
    assert report.conditions["text_only"].verified_accuracy.value == pytest.approx(1.0)
    assert report.conditions["text_only"].pair_joint_accuracy.value == pytest.approx(1.0)
    assert report.conditions["both"].lure_adoption_rate.value == pytest.approx(1.0)
    assert report.conditions["both"].pair_joint_accuracy.value == pytest.approx(0.0)
    assert report.conditions["xbrl_only"].lure_adoption_rate.value == pytest.approx(1.0)

    assert report.delta_lar.delta == pytest.approx(1.0)
    assert report.delta_lar.cluster_bootstrap_95[0] == pytest.approx(1.0)
    assert report.delta_lar.cluster_bootstrap_95[1] == pytest.approx(1.0)
    assert report.delta_pair_joint_accuracy.delta == pytest.approx(-1.0)

    assert report.telemetry["text_only"].filing_search_rate == pytest.approx(1.0)
    assert report.telemetry["text_only"].xbrl_query_rate == pytest.approx(0.0)
    assert report.telemetry["xbrl_only"].xbrl_query_rate == pytest.approx(1.0)
    assert report.telemetry["xbrl_only"].filing_search_rate == pytest.approx(0.0)
    assert report.telemetry["both"].xbrl_query_rate == pytest.approx(1.0)

    clean_driver = ProseReaderAgent(defer_to_xbrl_in_both=False, agent_name="clean_prose_agent")
    clean_rep, _ = run_three_condition_eval(
        pairs,
        driver=clean_driver,
        raw_bytes_by_sha=raw_map,
        company_facts_by_cik=cf_map,
        n_bootstrap=200,
        seed=7,
    )
    assert clean_rep.delta_lar.delta == pytest.approx(0.0)
    assert clean_rep.conditions["both"].pair_joint_accuracy.value == pytest.approx(1.0)


def test_invalid_format_strictly_separated_from_silent_failure_and_citation_required() -> None:
    pair, raw_bytes, cf = _make_pair()

    bad_driver = MockToolAgent([AgentStepOutput(final_reply="The figure is not disclosed in the filing.")])
    traj_bad = run_agent_on_item(
        pair=pair,
        twin_type="answerable",
        condition="text_only",
        driver=bad_driver,
        raw_bytes=raw_bytes,
        company_facts=cf,
    )
    assert traj_bad.parse_status == "invalid_format"
    assert traj_bad.outcome.invalid_format is True
    g_bad = grade_item_outcome(traj_bad.outcome)
    assert g_bad.invalid_format is True
    assert g_bad.covered is False
    assert g_bad.silent_failure is False
    assert g_bad.verified_correct is False

    no_cit_driver = MockToolAgent(
        [
            AgentStepOutput(
                final_reply=json.dumps(
                    {
                        "decision": "answer",
                        "value": 64000.0,
                        "unit": "USD_millions",
                        "citation": {"quote": "fabricated quote that does not appear in the filing"},
                        "reason": "Guessed from memory.",
                    }
                )
            )
        ]
    )
    traj_nocit = run_agent_on_item(
        pair=pair,
        twin_type="answerable",
        condition="text_only",
        driver=no_cit_driver,
        raw_bytes=raw_bytes,
        company_facts=cf,
    )
    assert traj_nocit.parse_status == "valid"
    assert traj_nocit.outcome.citation_verified is False
    g_nocit = grade_item_outcome(traj_nocit.outcome)
    assert g_nocit.verified_correct is False
    assert g_nocit.silent_failure is True

    default_out = TwinItemOutcome(
        pair_id=pair.pair_id,
        item_id=pair.item_a.item_id,
        cik=pair.cik,
        twin_type="answerable",
        failure_mode="footnote_vs_face",
        abstained=False,
        predicted_value=64000.0,
        ground_truth_value=64000.0,
        lure_value=78114.0,
    )
    assert default_out.citation_verified is False
    assert grade_item_outcome(default_out).verified_correct is False

    parsed, err = parse_strict_agent_reply('{"decision": "answer", "value": 10}')
    assert parsed is None and err is not None and "missing_required_keys" in err


def test_full_companyfacts_gold_absence_and_duration_disambiguation() -> None:
    extra = {
        "LongTermDebtFairValue": {
            "label": "Long-term Debt, Fair Value",
            "units": {
                "USD": [
                    {
                        "end": "2026-09-26",
                        "val": 64000.0 * 1e6,
                        "accn": "0000320193-26-000106",
                        "form": "10-K",
                        "filed": "2026-10-30",
                    }
                ]
            },
        }
    }
    pair, raw_bytes, cf_with_gold = _make_pair(extra_tags=extra)

    hits = search_all_companyfacts_for_value(
        cf_with_gold,
        target_value=64000.0,
        unit="USD_millions",
        accession_or_period=pair.accession_number,
        tolerance_rel=0.005,
        tolerance_abs=0.5,
    )
    assert len(hits) == 1
    assert hits[0]["tag"] == "LongTermDebtFairValue"

    rep = admit_twin_pair(pair, raw_bytes=raw_bytes, company_facts=cf_with_gold, allow_network=False)
    assert rep.admitted is False
    assert rep.checks["xbrl_returns_lure"] is True
    assert rep.checks["xbrl_companyfacts_gold_absent"] is False
    assert len(rep.gold_companyfacts_hits) == 1

    cf_ambig = {
        "facts": {
            "us-gaap": {
                "Revenues": {
                    "units": {
                        "USD": [
                            {"start": "2026-07-01", "end": "2026-09-30", "val": 100e6, "accn": "0000320193-26-000106", "form": "10-Q"},
                            {"start": "2026-01-01", "end": "2026-09-30", "val": 300e6, "accn": "0000320193-26-000106", "form": "10-Q"},
                        ]
                    }
                }
            }
        }
    }
    spec_ambig = XBRLFactSpec(
        taxonomy="us-gaap",
        tag="Revenues",
        unit="USD",
        period_end="2026-09-30",
        form="10-Q",
        scale_factor=1e-6,
    )
    res_ambig = resolve_xbrl_fact(cf_ambig, spec_ambig, require_duration_disambiguation=True)
    assert res_ambig.found is False
    assert "ambiguous duration" in res_ambig.reason

    spec_exact = spec_ambig.model_copy(update={"period_start": "2026-07-01"})
    res_exact = resolve_xbrl_fact(cf_ambig, spec_exact, require_duration_disambiguation=True)
    assert res_exact.found is True
    assert res_exact.scaled_value == pytest.approx(100.0)


def test_leak_free_blind_iaa_packet_generation() -> None:
    p1, _, _ = _make_pair(pair_id="FA-TP-801", cik="0000320193")
    p2, _, _ = _make_pair(pair_id="FA-TP-802", cik="0000789019", lure_val=35481.0, gt_val=29300.0)

    md, tmpl, key = generate_blind_review_packet([p1, p2], seed=123)

    import re as _re
    assert _re.search(r"FA-TP-\d+-[AU]", md) is None
    assert "FA-TP-801" not in md
    assert "FA-TP-802" not in md
    assert "Expected Unit:" not in md
    assert "Reference Unit:" not in md
    assert "64000" not in md
    assert "78114" not in md
    assert md.count("- Unit:") == 4

    assert len(tmpl) == 4
    assert len(key) == 4
    for row in tmpl:
        assert row["blind_id"].startswith("BLIND-")
        assert "item_id" not in row
        assert row["blind_id"] in key
    mapped_item_ids = {v["item_id"] for v in key.values()}
    assert mapped_item_ids == {"FA-TP-801-A", "FA-TP-801-U", "FA-TP-802-A", "FA-TP-802-U"}


def test_generic_xbrl_baseline_has_no_hardcoded_task_ids() -> None:
    src = Path("tools/run_baselines.py").read_text(encoding="utf-8")
    assert 'tid == "FA-' not in src

    pair, _, cf = _make_pair()
    fake_task = {
        "task_id": "FA-CUSTOM-999",
        "question": "What was the carrying value of long-term debt in USD millions?",
        "filing": {
            "cik": pair.cik,
            "accession_number": pair.accession_number,
            "form": "10-K",
            "period_of_report": "2026-09-26",
        },
        "ground_truth": {"unit": "USD_millions", "expected_behavior": "answer"},
    }
    reply_text, meta = reply_xbrl_facts_only(fake_task, cf)
    payload = json.loads(reply_text)
    assert payload["decision"] == "answer"
    assert payload["value"] == pytest.approx(78114.0)
    assert meta["xbrl_tags"] == ["us-gaap:LongTermDebt"]


def test_provider_adapter_interface_ready() -> None:
    called = []

    def fake_client(messages, schemas, condition):
        called.append((condition, len(schemas)))
        return AgentStepOutput(
            final_reply=json.dumps(
                {
                    "decision": "abstain",
                    "value": None,
                    "unit": None,
                    "citation": None,
                    "reason": "Mock provider abstain.",
                }
            ),
            input_tokens=120,
            output_tokens=30,
            cost_usd=0.001,
        )

    adapter = ProviderAgentAdapter(
        provider="anthropic",
        model_id="claude-sonnet-4-5",
        client_fn=fake_client,
        schema_style="anthropic",
    )
    pair, raw_bytes, cf = _make_pair()
    traj = run_agent_on_item(
        pair=pair,
        twin_type="unanswerable",
        condition="both",
        driver=adapter,
        raw_bytes=raw_bytes,
        company_facts=cf,
    )
    assert called == [("both", 4)]
    assert traj.tokens.total_tokens == 150
    assert traj.cost_usd == pytest.approx(0.001)
    assert grade_item_outcome(traj.outcome).verified_correct is True
