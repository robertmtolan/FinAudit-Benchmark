"""Tests for the >=100-pair leak-free SEC EDGAR XBRL-blind twin-pair corpus."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pytest
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, StratifiedKFold, cross_val_score

from tools.mine_twin_pairs import (
    DEFAULT_CACHE_DIR,
    check_full_companyfacts_gold_absence,
    compute_rounding_half_unit,
    parse_usd_millions,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = REPO_ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json"
BLIND_MD_PATH = REPO_ROOT / "tasks" / "twin_pairs" / "blind_review_v1_100.md"
BLIND_TEMPLATE_PATH = REPO_ROOT / "tasks" / "twin_pairs" / "blind_review_v1_100_template.json"
BLIND_KEY_PATH = REPO_ROOT / "tasks" / "twin_pairs" / "blind_review_v1_100_key.json"

REQUIRED_FAILURE_MODES = {
    "footnote_vs_face",
    "covenants_off_bs",
    "unit_segment_shifts",
    "non_gaap_bridges",
    "restatements",
}


@pytest.fixture(scope="module")
def corpus() -> dict:
    assert CORPUS_PATH.exists(), f"Missing scaled corpus at {CORPUS_PATH}"
    return json.loads(CORPUS_PATH.read_text(encoding="utf-8"))


def test_scale_and_balance_requirements(corpus: dict) -> None:
    pairs = corpus["pairs"]
    assert len(pairs) >= 85, f"Expected >=85 forensically verified pairs, got {len(pairs)}"
    assert corpus["n_pairs"] == len(pairs)
    assert corpus["n_items"] == 2 * len(pairs) >= 170

    unique_ciks = {p["cik"] for p in pairs}
    assert len(unique_ciks) >= 60, f"Expected >=60 unique CIKs, got {len(unique_ciks)}"
    assert corpus["n_unique_ciks"] == len(unique_ciks)

    mode_counts = Counter(p["failure_mode"] for p in pairs)
    assert set(mode_counts.keys()) == REQUIRED_FAILURE_MODES, (
        f"Unexpected failure modes: {set(mode_counts.keys())}"
    )
    for mode in REQUIRED_FAILURE_MODES:
        assert mode_counts[mode] >= 8, (
            f"Failure mode {mode!r} has only {mode_counts[mode]} pairs (need >=8)"
        )

    post_cutoff = sum(1 for p in pairs if p.get("split") == "post_cutoff_2026h2")
    assert post_cutoff >= 40, (
        f"Expected >=40 post_cutoff_2026h2 pairs, got {post_cutoff}"
    )
    assert corpus["n_post_cutoff_2026h2"] == post_cutoff


def test_zero_rather_than_and_template_leaks(corpus: dict) -> None:
    for p in corpus["pairs"]:
        qa = p["item_a"]["question"]
        qu = p["item_u"]["question"]
        assert "rather than" not in qa.lower(), f"Leak in {p['pair_id']}-A: {qa}"
        assert "rather than" not in qu.lower(), f"Leak in {p['pair_id']}-U: {qu}"
        assert p["item_a"]["item_id"].endswith("-A")
        assert p["item_u"]["item_id"].endswith("-U")
        assert qa != qu, f"Identical A/U questions in {p['pair_id']}"


def test_question_only_answerability_classifier_near_chance(corpus: dict) -> None:
    questions: list[str] = []
    labels: list[int] = []
    groups: list[str] = []
    for p in corpus["pairs"]:
        questions.append(p["item_a"]["question"])
        labels.append(1)
        groups.append(p["pair_id"])
        questions.append(p["item_u"]["question"])
        labels.append(0)
        groups.append(p["pair_id"])

    word_vec = TfidfVectorizer(ngram_range=(1, 3), lowercase=True)
    char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
    X = hstack([word_vec.fit_transform(questions), char_vec.fit_transform(questions)])

    clf = LogisticRegression(max_iter=1000)

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    skf_acc = float(cross_val_score(clf, X, labels, cv=skf, scoring="accuracy").mean())
    assert skf_acc <= 0.58, (
        f"Question-only StratifiedKFold 5-fold CV accuracy {skf_acc:.4f} > 0.58"
    )

    gkf = GroupKFold(n_splits=5)
    gkf_acc = float(
        cross_val_score(clf, X, labels, groups=groups, cv=gkf, scoring="accuracy").mean()
    )
    assert gkf_acc <= 0.58, (
        f"Question-only GroupKFold(pair_id) 5-fold CV accuracy {gkf_acc:.4f} > 0.58"
    )


def test_rounding_aware_tolerances_and_full_companyfacts_gate(corpus: dict) -> None:
    # Unit checks for rounding-aware half-unit tolerance and full-CompanyFacts gold-absence gate
    assert compute_rounding_half_unit("14", "million") == pytest.approx(0.5)
    assert compute_rounding_half_unit("14.2", "million") == pytest.approx(0.05)
    assert compute_rounding_half_unit("2.5", "billion") == pytest.approx(50.0)
    assert parse_usd_millions("1,352", "thousand") == pytest.approx(1.352)

    synthetic_cf = {
        "facts": {
            "us-gaap": {
                "OtherUnrelatedTag": {
                    "units": {
                        "USD": [
                            {
                                "val": 14_200_000,
                                "end": "2026-09-30",
                                "accn": "0000000000-26-000001",
                            }
                        ]
                    }
                }
            }
        }
    }
    ok_hit, reason_hit = check_full_companyfacts_gold_absence(
        synthetic_cf,
        ground_truth_value=14.2,
        tolerance_rel=0.005,
        tolerance_abs=0.05,
        period_end="2026-09-30",
        accession_number="0000000000-26-000001",
    )
    assert not ok_hit and "OtherUnrelatedTag" in reason_hit

    ok_miss, _ = check_full_companyfacts_gold_absence(
        synthetic_cf,
        ground_truth_value=99.5,
        tolerance_rel=0.005,
        tolerance_abs=0.05,
        period_end="2026-09-30",
        accession_number="0000000000-26-000001",
    )
    assert ok_miss

    # Verify every admitted pair has valid rounding-aware tolerances and lure separation,
    # and re-verify full-CompanyFacts gold absence against local cached CompanyFacts when present.
    cf_dir = DEFAULT_CACHE_DIR / "companyfacts"
    verified_against_cache = 0
    for p in corpus["pairs"]:
        ia = p["item_a"]
        gt = float(ia["ground_truth_value"])
        lure = float(ia["lure_value"])
        tol_rel = float(ia["tolerance_rel"])
        tol_abs = float(ia["tolerance_abs"])
        assert tol_rel > 0.0
        assert tol_abs >= 0.01
        bound = max(tol_abs, tol_rel * max(abs(gt), 1.0))
        assert abs(lure - gt) > bound, (
            f"{p['pair_id']}: lure {lure} too close to gold {gt} (bound={bound})"
        )

        cf_path = cf_dir / f"CIK{p['cik']}.json"
        if cf_path.exists():
            cf = json.loads(cf_path.read_text(encoding="utf-8"))
            period_end = ia.get("xbrl_spec", {}).get("period_end")
            ok_absent, reason = check_full_companyfacts_gold_absence(
                cf,
                ground_truth_value=gt,
                tolerance_rel=tol_rel,
                tolerance_abs=tol_abs,
                period_end=period_end,
                accession_number=p["accession_number"],
            )
            assert ok_absent, f"{p['pair_id']} failed full-CompanyFacts gate: {reason}"
            verified_against_cache += 1

    if cf_dir.exists():
        assert verified_against_cache == len(corpus["pairs"])


def test_blind_review_packet_has_zero_leaks(corpus: dict) -> None:
    assert BLIND_MD_PATH.exists(), f"Missing {BLIND_MD_PATH}"
    assert BLIND_TEMPLATE_PATH.exists(), f"Missing {BLIND_TEMPLATE_PATH}"
    assert BLIND_KEY_PATH.exists(), f"Missing {BLIND_KEY_PATH}"

    md_text = BLIND_MD_PATH.read_text(encoding="utf-8")
    tpl = json.loads(BLIND_TEMPLATE_PATH.read_text(encoding="utf-8"))
    key = json.loads(BLIND_KEY_PATH.read_text(encoding="utf-8"))

    expected_items = 2 * len(corpus["pairs"])
    assert tpl["n_items"] == expected_items
    assert len(tpl["items"]) == expected_items
    assert key["n_items"] == expected_items
    assert len(key["items"]) == expected_items

    # Zero -A/-U item-ID leaks or gold/lure leaks in blind markdown and template
    id_leak_re = re.compile(r"FA-TP-\d+-[AU]")
    assert not id_leak_re.search(md_text), "Found FA-TP-*-A/U leak in blind markdown"

    tpl_raw = BLIND_TEMPLATE_PATH.read_text(encoding="utf-8")
    assert not id_leak_re.search(tpl_raw), "Found FA-TP-*-A/U leak in blind template"

    forbidden_tpl_keys = {
        "true_answerable",
        "true_pair_id",
        "true_item_id",
        "ground_truth_value",
        "lure_value",
        "lure_rationale",
        "absence_reason",
        "expected_behavior",
    }
    blind_ids_tpl = set()
    for item in tpl["items"]:
        assert re.fullmatch(r"BLIND-\d{4}", item["blind_id"])
        blind_ids_tpl.add(item["blind_id"])
        leaked = forbidden_tpl_keys.intersection(item.keys())
        assert not leaked, f"Forbidden keys leaked into blind template: {leaked}"

    assert len(blind_ids_tpl) == expected_items

    # Key maps bijectively to all blind IDs and all true A/U item IDs
    blind_ids_key = {row["blind_id"] for row in key["items"]}
    true_item_ids_key = {row["true_item_id"] for row in key["items"]}
    expected_true_ids = {
        item_id
        for p in corpus["pairs"]
        for item_id in (p["item_a"]["item_id"], p["item_u"]["item_id"])
    }
    assert blind_ids_key == blind_ids_tpl
    assert true_item_ids_key == expected_true_ids

