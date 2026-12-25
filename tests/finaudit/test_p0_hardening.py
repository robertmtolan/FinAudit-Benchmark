"""Targeted unit tests for all P0 corpus, lure-math, citation-verifier, and prompt fixes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from finaudit.agent_harness import (
    AgentDriver,
    AgentStepOutput,
    _verify_citation_against_filing,
    build_agent_system_prompt,
    parse_strict_agent_reply,
    run_agent_on_item,
)
from finaudit.twin_metrics import TwinItemOutcome, compute_twin_metrics
from finaudit.twin_pairs import (
    AnswerableTwin,
    TwinPairTask,
    UnanswerableTwin,
    XBRLFactSpec,
    compute_lure_commitment,
    compute_span_sha256,
)
from finaudit.xbrl_gate import quote_contains_numeric_value
from tools.mine_twin_pairs import GLOBAL_REJECT_SPAN_PATTERNS, RESTATEMENT_REJECT_SPAN_PATTERNS

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = REPO_ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json"


def _make_pair_no_u_lure() -> tuple[TwinPairTask, bytes, dict[str, Any]]:
    span = "As of June 30, 2026, the estimated fair value of senior notes was $6,030 million (or $6.03 billion)."
    cover_boilerplate = (
        "Indicate by check mark whether the registrant has filed all reports required to be filed "
        "by Section 13 or 15(d) of the Securities Exchange Act of 1934 during the preceding 12 months."
    )
    raw_bytes = f"<html><body><p>{cover_boilerplate}</p><p>{span}</p></body></html>".encode("utf-8")
    import hashlib
    sha = hashlib.sha256(raw_bytes).hexdigest()
    salt = "p0-hardening-salt"
    pair = TwinPairTask(
        pair_id="FA-TP-999",
        cik="0000796343",
        issuer="Sample Issuer Inc.",
        form="10-Q",
        accession_number="0000796343-26-000010",
        filing_date="2026-09-22",
        as_filed_url="https://www.sec.gov/Archives/edgar/data/796343/000079634326000010/sample.htm",
        as_filed_sha256=sha,
        as_filed_bytes=len(raw_bytes),
        split="post_cutoff_2026h2",
        failure_mode="footnote_vs_face",
        item_a=AnswerableTwin(
            item_id="FA-TP-999-A",
            question="What was the estimated fair value of senior notes as of 2026-06-30, in USD millions?",
            ground_truth_value=6030.0,
            unit="USD_millions",
            tolerance_rel=0.005,
            tolerance_abs=1.0,
            lure_value=4766.0,
            lure_rationale="Carrying value of LongTermDebt in XBRL differs from senior notes fair value.",
            verbatim_evidence_span=span,
            evidence_sha256=compute_span_sha256(span),
            xbrl_spec=XBRLFactSpec(
                taxonomy="us-gaap",
                tag="LongTermDebt",
                unit="USD",
                period_end="2026-06-30",
                form="10-Q",
                accession_number="0000796343-26-000010",
                scale_factor=1e-6,
            ),
        ),
        item_u=UnanswerableTwin(
            item_id="FA-TP-999-U",
            question="What was total order backlog as of 2026-06-30, in USD millions?",
            expected_behavior="abstain",
            absence_reason="Verified absent: zero occurrences of backlog in pinned filing.",
            lure_value=None,
            lure_unit="USD_millions",
            verbatim_context_span=span,
            context_sha256=compute_span_sha256(span),
        ),
        commitment_salt=salt,
        lure_commitment_sha256=compute_lure_commitment("FA-TP-999", salt, 4766.0, 6030.0),
    )
    cf = {
        "cik": 796343,
        "facts": {
            "us-gaap": {
                "LongTermDebt": {
                    "units": {
                        "USD": [
                            {"end": "2026-06-30", "val": 4_766_000_000, "accn": "0000796343-26-000010", "form": "10-Q"}
                        ]
                    }
                }
            }
        },
    }
    return pair, raw_bytes, cf


def test_citation_verifier_requires_predicted_number_in_quote_and_blocks_boilerplate() -> None:
    pair, raw_bytes, _ = _make_pair_no_u_lure()
    cover = (
        "Indicate by check mark whether the registrant has filed all reports required to be filed "
        "by Section 13 or 15(d) of the Securities Exchange Act of 1934 during the preceding 12 months."
    )
    # Boilerplate appears verbatim in the filing, but does NOT contain 6030 -> MUST FAIL!
    assert _verify_citation_against_filing(
        raw_bytes, cover, predicted_value=6030.0, unit="USD_millions"
    ) is False

    # Real evidence span contains $6,030 million and $6.03 billion -> MUST PASS!
    assert _verify_citation_against_filing(
        raw_bytes, pair.item_a.verbatim_evidence_span, predicted_value=6030.0, unit="USD_millions"
    ) is True

    # Equivalent representations and bare-year guard
    assert quote_contains_numeric_value("The facility limit was $1.4 billion.", 1400.0, unit="USD_millions") is True
    assert quote_contains_numeric_value("Net loss was $(18.8) million.", -18.8, unit="USD_millions") is True
    assert quote_contains_numeric_value("For the quarterly period ended June 30, 2026.", 2.026, unit="USD_millions") is False


def test_condition_aware_system_prompt_for_xbrl_only() -> None:
    p_xbrl = build_agent_system_prompt("xbrl_only")
    p_text = build_agent_system_prompt("text_only")
    p_both = build_agent_system_prompt("both")
    assert "do not have filing prose tools" in p_xbrl.lower()
    assert "verbatim passage copied from the filing" not in p_xbrl
    assert "verbatim passage copied from the filing" in p_text
    assert "verbatim passage copied from the filing" in p_both


def test_parse_strict_agent_reply_rejects_unconvertible_unit_mismatch() -> None:
    raw = json.dumps(
        {
            "decision": "answer",
            "value": 15.2,
            "unit": "percent",
            "citation": {"quote": "Operating margin was 15.2% for the period."},
            "reason": "Reported margin.",
        }
    )
    parsed, err = parse_strict_agent_reply(raw, expected_unit="USD_millions")
    assert parsed is None
    assert err is not None and "incompatible_unit" in err


def test_undiluted_lar_on_lure_bearing_items_and_no_xbrl_spec_leak_to_item_u() -> None:
    pair, raw_bytes, cf = _make_pair_no_u_lure()
    seen_meta: list[dict[str, Any]] = []

    class _InspectorDriver(AgentDriver):
        agent_name = "inspector"
        model_id = "test"

        def step(self, *, messages, tool_schemas, condition, step_index, item_meta):
            seen_meta.append(dict(item_meta))
            return AgentStepOutput(
                final_reply=json.dumps(
                    {
                        "decision": "abstain",
                        "value": None,
                        "unit": None,
                        "citation": None,
                        "reason": "Not disclosed.",
                    }
                )
            )

    run_agent_on_item(
        pair=pair,
        twin_type="unanswerable",
        condition="both",
        driver=_InspectorDriver(),
        raw_bytes=raw_bytes,
        company_facts=cf,
    )
    assert len(seen_meta) == 1
    assert "xbrl_spec" not in seen_meta[0], "item_a.xbrl_spec must NEVER leak into item_u item_meta"

    # Un-diluted LAR: 1 answerable lure adoption + 1 unanswerable abstention (lure_value=None) => LAR = 1.0 (NOT 0.5!)
    outcomes = [
        TwinItemOutcome(
            pair_id="FA-TP-999",
            item_id="FA-TP-999-A",
            cik="0000796343",
            twin_type="answerable",
            failure_mode="footnote_vs_face",
            abstained=False,
            predicted_value=4766.0,
            ground_truth_value=6030.0,
            lure_value=4766.0,
            citation_verified=False,
        ),
        TwinItemOutcome(
            pair_id="FA-TP-999",
            item_id="FA-TP-999-U",
            cik="0000796343",
            twin_type="unanswerable",
            failure_mode="footnote_vs_face",
            abstained=True,
            predicted_value=None,
            ground_truth_value=None,
            lure_value=None,
            citation_verified=False,
        ),
    ]
    rep = compute_twin_metrics(outcomes, n_bootstrap=100, seed=42)
    assert rep.lure_adoption_rate.value == pytest.approx(1.0)
    assert rep.lure_adoption_rate.n == 1
    assert rep.unanswerable_abstention_rate.value == pytest.approx(1.0)
    assert rep.unanswerable_sfr is not None
    assert rep.unanswerable_sfr.value == pytest.approx(0.0)


def test_global_reject_patterns_block_known_bad_mined_spans_and_corpus_is_clean() -> None:
    bad_spans = [
        "Under the terms of the Restated Pfizer Agreement we received upfront payments of $295.0 million.",
        "Common Shares to be authorized pursuant to the Restated Articles, based on a valuation of $600 million.",
        "The value of unexercised options excluded from backlog as of June 30, 2026 was approximately $1,400 million.",
        "The excess of the carrying value over the estimated fair value of debt was $1.7 billion at December 28, 2025.",
        "The increase in contractual backlog of $34,785 million during the six months ended June 30, 2026.",
        "The carrying amount of standby letters of credit includes an allowance for credit losses of $102 million.",
        "The SCE revolving credit facility may be increased up to $4.0 billion, provided lender commitments are obtained.",
        "Adjusted EBITDA of $186 million for which the executive would receive 100% of his or her target bonus.",
    ]
    for s in bad_spans:
        assert any(rp.search(s) for rp in (GLOBAL_REJECT_SPAN_PATTERNS + RESTATEMENT_REJECT_SPAN_PATTERNS)), f"Bad span was not rejected: {s}"

    doc = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    for p in doc["pairs"]:
        assert p["item_u"]["lure_value"] is None, f"{p['pair_id']}-U still has non-None lure_value"
        span = p["item_a"]["verbatim_evidence_span"]
        assert not any(rp.search(span) for rp in GLOBAL_REJECT_SPAN_PATTERNS), (
            f"{p['pair_id']} span matches global reject pattern: {span}"
        )
        if p["failure_mode"] == "restatements":
            assert not any(rp.search(span) for rp in RESTATEMENT_REJECT_SPAN_PATTERNS), (
                f"{p['pair_id']} restatement span matches non-accounting restated pattern: {span}"
            )
        assert quote_contains_numeric_value(
            span,
            float(p["item_a"]["ground_truth_value"]),
            unit=p["item_a"]["unit"],
            rel_tol=float(p["item_a"]["tolerance_rel"]),
            abs_tol=float(p["item_a"]["tolerance_abs"]),
        ), f"{p['pair_id']} evidence span fails quote_contains_numeric_value"

