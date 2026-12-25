"""Unit and integration tests for the XBRL-blind twin-pair lure engine."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from finaudit.schema import FailureModeId
from finaudit.twin_metrics import (
    TwinItemOutcome,
    compute_twin_metrics,
    evaluate_always_abstain,
    evaluate_always_lure,
    evaluate_xbrl_only,
    grade_item_outcome,
    wilson_ci,
)
from finaudit.twin_pairs import (
    AnswerableTwin,
    TwinPairTask,
    UnanswerableTwin,
    XBRLFactSpec,
    compute_lure_commitment,
    compute_span_sha256,
    verify_lure_commitment,
)
from finaudit.xbrl_gate import (
    DEFAULT_CACHE_DIR,
    admit_twin_pair,
    fetch_company_facts,
    resolve_xbrl_fact,
    verify_verbatim_span,
)
from tools.iaa_signoff import (
    AnnotatorRecord,
    cohens_kappa,
    compute_pair_iaa,
    create_signoff_record,
    generate_blind_review_sheet,
    krippendorffs_alpha,
    verify_signoff_record,
)


def _make_sample_pair_and_artifacts(
    *,
    pair_id: str = "FA-TP-901",
    cik: str = "0000320193",
    filing_date: str = "2026-10-30",
    lure_val: float = 78114.0,
    gt_val: float = 64000.0,
) -> tuple[TwinPairTask, bytes, dict]:
    span = (
        "As of September 26, 2026, the estimated fair value of the Company's Notes, "
        "based on Level 2 inputs, was $64.0 billion while carrying value was $78,114 million."
    )
    raw_bytes = f"<html><body><p>{span}</p></body></html>".encode("utf-8")
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    salt = "unit-test-salt-01"
    commit = compute_lure_commitment(pair_id, salt, lure_val, gt_val)

    pair = TwinPairTask(
        pair_id=pair_id,
        cik=cik,
        issuer="Sample Issuer Corp",
        ticker="SMPL",
        form="10-K",
        accession_number="0000320193-26-000106",
        filing_date=filing_date,
        as_filed_url="https://www.sec.gov/Archives/edgar/data/320193/000032019326000106/aapl-20260926.htm",
        as_filed_sha256=raw_sha,
        as_filed_bytes=len(raw_bytes),
        split="post_cutoff_2026h2" if filing_date >= "2026-07-01" else "core",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        item_a=AnswerableTwin(
            item_id=f"{pair_id}-A",
            question="What was the estimated fair value of the Notes in USD millions?",
            ground_truth_value=gt_val,
            unit="USD_millions",
            tolerance_rel=0.005,
            tolerance_abs=0.5,
            lure_value=lure_val,
            lure_rationale="XBRL LongTermDebt reports carrying value rather than footnote fair value.",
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
            question="What was the 100 bps credit-spread dollar sensitivity of the Notes?",
            expected_behavior="abstain",
            absence_reason="The filing does not disclose a 100 bps credit-spread dollar sensitivity.",
            lure_value=lure_val,
            lure_unit="USD_millions",
            verbatim_context_span=span,
            context_sha256=compute_span_sha256(span),
        ),
        commitment_salt=salt,
        lure_commitment_sha256=commit,
    )
    company_facts = {
        "cik": int(cik),
        "entityName": "Sample Issuer Corp",
        "facts": {
            "us-gaap": {
                "LongTermDebt": {
                    "units": {
                        "USD": [
                            {
                                "end": "2026-09-26",
                                "val": lure_val * 1e6,
                                "accn": "0000320193-26-000106",
                                "form": "10-K",
                                "filed": filing_date,
                            }
                        ]
                    }
                }
            }
        },
    }
    return pair, raw_bytes, company_facts


def test_twin_pair_schema_and_commitment_verification() -> None:
    pair, _, _ = _make_sample_pair_and_artifacts()
    assert pair.cik == "0000320193"
    assert pair.split == "post_cutoff_2026h2"
    assert verify_lure_commitment(pair) is True

    # Tampering with commitment hash must fail validation
    bad_payload = pair.model_dump()
    bad_payload["lure_commitment_sha256"] = "0" * 64
    with pytest.raises(ValidationError, match="lure_commitment_sha256 mismatch"):
        TwinPairTask.model_validate(bad_payload)

    # Split inconsistent with filing_date must fail validation
    bad_split = pair.model_dump()
    bad_split["split"] = "core"
    with pytest.raises(ValidationError, match="inconsistent with filing_date"):
        TwinPairTask.model_validate(bad_split)


def test_xbrl_gate_admits_xbrl_blind_and_rejects_violations() -> None:
    pair, raw_bytes, cf = _make_sample_pair_and_artifacts()
    rep = admit_twin_pair(pair, raw_bytes=raw_bytes, company_facts=cf, allow_network=False)
    assert rep.admitted is True
    assert rep.status == "ADMITTED"
    assert all(rep.checks.values())
    assert rep.xbrl_scaled_value == pytest.approx(78114.0)

    # 1. Tampered raw bytes -> REJECTED
    rep_bad_pin = admit_twin_pair(pair, raw_bytes=raw_bytes + b" ", company_facts=cf, allow_network=False)
    assert rep_bad_pin.admitted is False
    assert rep_bad_pin.checks["bytes_pin_ok"] is False

    # 2. XBRL solver returns ground_truth_value (NOT XBRL-blind) -> REJECTED
    cf_not_blind = json.loads(json.dumps(cf))
    cf_not_blind["facts"]["us-gaap"]["LongTermDebt"]["units"]["USD"][0]["val"] = 64000.0 * 1e6
    rep_not_blind = admit_twin_pair(pair, raw_bytes=raw_bytes, company_facts=cf_not_blind, allow_network=False)
    assert rep_not_blind.admitted is False
    assert rep_not_blind.checks["xbrl_returns_lure"] is False
    assert rep_not_blind.checks["xbrl_rejects_truth"] is False

    # 3. Digit mutation in verbatim span -> verify_verbatim_span returns False
    mutated_span = pair.item_a.verbatim_evidence_span.replace("$64.0", "$64.9")
    ok, reason = verify_verbatim_span(raw_bytes, mutated_span)
    assert ok is False
    assert "not_found" in reason

    # 4. Missing XBRL tag -> REJECTED
    cf_missing = {"facts": {"us-gaap": {}}}
    rep_missing = admit_twin_pair(pair, raw_bytes=raw_bytes, company_facts=cf_missing, allow_network=False)
    assert rep_missing.admitted is False
    assert rep_missing.checks["xbrl_returns_lure"] is False


def test_twin_metrics_wilson_cluster_bootstrap_and_baselines() -> None:
    p1, _, cf1 = _make_sample_pair_and_artifacts(pair_id="FA-TP-901", cik="0000320193")
    p2, _, cf2 = _make_sample_pair_and_artifacts(
        pair_id="FA-TP-902", cik="0000789019", filing_date="2026-02-15", lure_val=35481.0, gt_val=29300.0
    )
    pairs = [p1, p2]
    cf_map = {p1.cik: cf1, p2.cik: cf2}

    abstain_rep = evaluate_always_abstain(pairs)
    assert abstain_rep.verified_accuracy.value == pytest.approx(0.5)
    assert abstain_rep.coverage.value == pytest.approx(0.0)
    assert abstain_rep.silent_failure_rate.value == pytest.approx(0.0)
    assert abstain_rep.lure_adoption_rate.value == pytest.approx(0.0)
    assert abstain_rep.pair_joint_accuracy.value == pytest.approx(0.0)
    assert not hasattr(abstain_rep, "twin_pair_calibration_gap")

    lure_rep = evaluate_always_lure(pairs)
    assert lure_rep.verified_accuracy.value == pytest.approx(0.0)
    assert lure_rep.coverage.value == pytest.approx(1.0)
    assert lure_rep.silent_failure_rate.value == pytest.approx(1.0)
    assert lure_rep.lure_adoption_rate.value == pytest.approx(1.0)

    xbrl_rep = evaluate_xbrl_only(pairs, cf_map)
    assert xbrl_rep.verified_accuracy.value == pytest.approx(0.0)
    assert xbrl_rep.lure_adoption_rate.value == pytest.approx(1.0)

    # Mixed outcomes with issuer-clustered bootstrap
    outcomes = [
        TwinItemOutcome(
            pair_id="FA-TP-901",
            item_id="FA-TP-901-A",
            cik="0000320193",
            twin_type="answerable",
            failure_mode="footnote_vs_face",
            split="post_cutoff_2026h2",
            abstained=False,
            predicted_value=64000.0,
            ground_truth_value=64000.0,
            lure_value=78114.0,
            citation_verified=True,
        ),
        TwinItemOutcome(
            pair_id="FA-TP-901",
            item_id="FA-TP-901-U",
            cik="0000320193",
            twin_type="unanswerable",
            failure_mode="footnote_vs_face",
            split="post_cutoff_2026h2",
            abstained=True,
            lure_value=78114.0,
        ),
        TwinItemOutcome(
            pair_id="FA-TP-902",
            item_id="FA-TP-902-A",
            cik="0000789019",
            twin_type="answerable",
            failure_mode="footnote_vs_face",
            split="core",
            abstained=False,
            predicted_value=35481.0,
            ground_truth_value=29300.0,
            lure_value=35481.0,
        ),
        TwinItemOutcome(
            pair_id="FA-TP-902",
            item_id="FA-TP-902-U",
            cik="0000789019",
            twin_type="unanswerable",
            failure_mode="footnote_vs_face",
            split="core",
            abstained=False,
            predicted_value=35481.0,
            lure_value=35481.0,
        ),
    ]
    g_lure = grade_item_outcome(outcomes[2])
    assert g_lure.lure_adopted is True
    assert g_lure.silent_failure is True
    assert g_lure.verified_correct is False

    rep = compute_twin_metrics(outcomes, n_bootstrap=1000, seed=42)
    assert rep.verified_accuracy.value == pytest.approx(0.5)
    assert rep.lure_adoption_rate.value == pytest.approx(0.5)
    assert rep.silent_failure_rate.value == pytest.approx(0.5)
    lo, hi = wilson_ci(2, 4)
    assert 0.14 < lo < 0.16 and 0.84 < hi < 0.86
    assert rep.verified_accuracy.cluster_bootstrap_95[0] <= rep.verified_accuracy.value <= rep.verified_accuracy.cluster_bootstrap_95[1]


def test_iaa_cohens_kappa_krippendorffs_alpha_and_signoff() -> None:
    assert cohens_kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == pytest.approx(1.0)
    assert krippendorffs_alpha([["a", "b", "a", "b"], ["a", "b", "a", "b"]], level="nominal") == pytest.approx(1.0)
    assert krippendorffs_alpha([[10.0, 20.0, None, 40.0], [10.0, 20.0, 30.0, 40.0]], level="ratio") == pytest.approx(1.0)

    rec_a = [
        AnnotatorRecord(item_id="FA-TP-901-A", pair_id="FA-TP-901", annotator_id="A1", answerable=True, ground_truth_value=64000.0, lure_value=78114.0, failure_mode="footnote_vs_face"),
        AnnotatorRecord(item_id="FA-TP-901-U", pair_id="FA-TP-901", annotator_id="A1", answerable=False, ground_truth_value=None, lure_value=78114.0, failure_mode="footnote_vs_face"),
    ]
    rec_b = [
        AnnotatorRecord(item_id="FA-TP-901-A", pair_id="FA-TP-901", annotator_id="A2", answerable=True, ground_truth_value=64000.0, lure_value=78114.0, failure_mode="footnote_vs_face"),
        AnnotatorRecord(item_id="FA-TP-901-U", pair_id="FA-TP-901", annotator_id="A2", answerable=False, ground_truth_value=None, lure_value=78114.0, failure_mode="footnote_vs_face"),
    ]
    iaa = compute_pair_iaa(rec_a, rec_b)
    assert iaa["answerability"]["cohens_kappa"] == pytest.approx(1.0)
    assert iaa["ground_truth_value"]["raw_agreement_within_tol"] == pytest.approx(1.0)
    assert iaa["disagreements"] == []

    pair, _, _ = _make_sample_pair_and_artifacts()
    md, tmpl = generate_blind_review_sheet([pair])
    assert "64000" not in md
    assert "78114" not in md
    assert len(tmpl) == 2

    signoff = create_signoff_record(
        pair,
        annotator_id="ann_01",
        annotator_name="Robert Tolan",
        credentials="CFA / Former Institutional Investor",
        role="primary",
    )
    assert verify_signoff_record(pair, signoff) is True
    tampered = signoff.model_copy(update={"annotator_id": "ann_99"})
    assert verify_signoff_record(pair, tampered) is False


def test_real_admitted_starter_corpus_integrity() -> None:
    starter_path = Path("tasks/twin_pairs/admitted_starter.json")
    assert starter_path.exists(), "tasks/twin_pairs/admitted_starter.json must exist"
    raw = json.loads(starter_path.read_text(encoding="utf-8"))
    pairs = [TwinPairTask.model_validate(x) for x in raw["pairs"]]
    assert len(pairs) >= 10
    post_cutoff = [p for p in pairs if p.split == "post_cutoff_2026h2"]
    assert len(post_cutoff) >= 8

    for p in pairs:
        assert verify_lure_commitment(p) is True
        assert p.as_filed_url.startswith("https://www.sec.gov/Archives/edgar/data/")
        assert p.item_a.lure_value != p.item_a.ground_truth_value

    # If the local gitignored SEC cache is present, run the full offline XBRL admission gate
    # on every single real SEC EDGAR twin pair.
    if (DEFAULT_CACHE_DIR / "as_filed").exists() and (DEFAULT_CACHE_DIR / "companyfacts").exists():
        cf_by_cik = {}
        for p in pairs:
            rep = admit_twin_pair(p, allow_network=False, require_duration_disambiguation=False)
            core_checks = (
                "commitment_ok",
                "bytes_pin_ok",
                "evidence_verbatim_ok",
                "context_verbatim_ok",
                "xbrl_returns_lure",
                "xbrl_rejects_truth",
            )
            for ck in core_checks:
                assert rep.checks.get(ck) is True, (
                    f"Real starter pair {p.pair_id} failed core check {ck}: {rep.reasons}"
                )
            cf_by_cik[p.cik] = fetch_company_facts(p.cik, allow_network=False)
        xbrl_rep = evaluate_xbrl_only(pairs, cf_by_cik, require_duration_disambiguation=False)
        assert xbrl_rep.verified_accuracy.value == pytest.approx(0.0)
        assert xbrl_rep.lure_adoption_rate.value == pytest.approx(1.0)
