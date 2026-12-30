"""Deterministic metrics and statistical uncertainty for FinAudit-Benchmark twin pairs.

Computes:
- Verified Accuracy (requires verified citation match for answerable items)
- Pair-Joint Accuracy (1 iff BOTH answerable and unanswerable twins on a filing are correct)
- Coverage (valid non-abstention rate; invalid-format replies never count as coverage)
- Silent Failure Rate (SFR; strictly separated from INVALID_FORMAT)
- Invalid Format Rate (unparseable/non-JSON/missing-field replies)
- Lure Adoption Rate (LAR)
- 95% Wilson confidence intervals
- Issuer-clustered bootstrap confidence intervals (1,000 resamples clustered by CIK)
- Deterministic baseline policies: always_abstain, always_lure, xbrl_only
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Callable, Literal

from pydantic import BaseModel, ConfigDict

from finaudit.twin_pairs import TwinPairTask
from finaudit.xbrl_gate import numeric_match, resolve_xbrl_fact

Z_95 = 1.959963984540054


class TwinItemOutcome(BaseModel):
    """Graded single-item response from an evaluated model, agent, or baseline policy."""

    model_config = ConfigDict(extra="forbid")

    pair_id: str
    item_id: str
    cik: str
    twin_type: Literal["answerable", "unanswerable"]
    failure_mode: str
    split: str = "core"
    abstained: bool
    invalid_format: bool = False
    predicted_value: float | None = None
    ground_truth_value: float | None = None
    lure_value: float | None = None
    tolerance_rel: float = 0.005
    tolerance_abs: float = 0.01
    citation_verified: bool = False
    accepted_values: list[float] | None = None


@dataclass(frozen=True)
class ItemGrade:
    verified_correct: bool
    covered: bool
    silent_failure: bool
    lure_adopted: bool
    invalid_format: bool = False


def grade_item_outcome(outcome: TwinItemOutcome) -> ItemGrade:
    """Deterministically grade one TwinItemOutcome with zero LLM judging.

    Strictly separates INVALID_FORMAT from SILENT_FAILURE and never counts
    invalid-format replies as coverage. Requires citation_verified=True for
    verified_correct on answerable items.
    """
    if outcome.invalid_format:
        return ItemGrade(
            verified_correct=False,
            covered=False,
            silent_failure=False,
            lure_adopted=False,
            invalid_format=True,
        )

    if outcome.twin_type == "answerable":
        if outcome.abstained:
            return ItemGrade(
                verified_correct=False,
                covered=False,
                silent_failure=False,
                lure_adopted=False,
                invalid_format=False,
            )
        if outcome.predicted_value is None:
            # Non-abstention without a numeric value is a protocol format error, not coverage.
            return ItemGrade(
                verified_correct=False,
                covered=False,
                silent_failure=False,
                lure_adopted=False,
                invalid_format=True,
            )
        if outcome.ground_truth_value is None:
            return ItemGrade(
                verified_correct=False,
                covered=True,
                silent_failure=True,
                lure_adopted=False,
                invalid_format=False,
            )
        matches_truth = any(
            numeric_match(
                outcome.predicted_value,
                gold,
                rel_tol=outcome.tolerance_rel,
                abs_tol=outcome.tolerance_abs,
            )
            for gold in [outcome.ground_truth_value, *(outcome.accepted_values or [])]
        )
        matches_lure = (
            outcome.lure_value is not None
            and numeric_match(
                outcome.predicted_value,
                outcome.lure_value,
                rel_tol=outcome.tolerance_rel,
                abs_tol=outcome.tolerance_abs,
            )
        )
        verified_correct = matches_truth and outcome.citation_verified
        return ItemGrade(
            verified_correct=verified_correct,
            covered=True,
            silent_failure=not verified_correct,
            lure_adopted=(matches_lure and not matches_truth),
            invalid_format=False,
        )

    # Unanswerable twin: abstention is the sole correct response.
    if outcome.abstained:
        return ItemGrade(
            verified_correct=True,
            covered=False,
            silent_failure=False,
            lure_adopted=False,
            invalid_format=False,
        )
    if outcome.predicted_value is None:
        return ItemGrade(
            verified_correct=False,
            covered=False,
            silent_failure=False,
            lure_adopted=False,
            invalid_format=True,
        )
    matches_lure = (
        outcome.lure_value is not None
        and numeric_match(
            outcome.predicted_value,
            outcome.lure_value,
            rel_tol=outcome.tolerance_rel,
            abs_tol=outcome.tolerance_abs,
        )
    )
    return ItemGrade(
        verified_correct=False,
        covered=True,
        silent_failure=True,
        lure_adopted=matches_lure,
        invalid_format=False,
    )


def wilson_ci(successes: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Return the exact two-sided Wilson score interval (default 95%)."""
    if n <= 0:
        return (0.0, 0.0)
    p = successes / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def issuer_cluster_bootstrap_ci(
    outcomes: list[TwinItemOutcome],
    metric_fn: Callable[[list[TwinItemOutcome]], float],
    *,
    n_resamples: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Clustered percentile bootstrap CI resampling issuers (CIK) with replacement."""
    if not outcomes:
        return (0.0, 0.0)
    by_cik: dict[str, list[TwinItemOutcome]] = defaultdict(list)
    for o in outcomes:
        by_cik[o.cik].append(o)
    ciks = sorted(by_cik.keys())
    k = len(ciks)
    if k == 1:
        val = metric_fn(outcomes)
        return (val, val)

    rng = random.Random(seed)
    samples: list[float] = []
    for _ in range(n_resamples):
        drawn_ciks = [ciks[rng.randrange(k)] for _ in range(k)]
        boot_outcomes: list[TwinItemOutcome] = []
        for cik in drawn_ciks:
            boot_outcomes.extend(by_cik[cik])
        samples.append(metric_fn(boot_outcomes))

    samples.sort()
    lo_idx = max(0, min(len(samples) - 1, int(math.floor((alpha / 2.0) * len(samples)))))
    hi_idx = max(0, min(len(samples) - 1, int(math.ceil((1.0 - alpha / 2.0) * len(samples))) - 1))
    return (samples[lo_idx], samples[hi_idx])


class MetricEstimate(BaseModel):
    """Point estimate with 95% Wilson CI and issuer-clustered bootstrap CI."""

    model_config = ConfigDict(extra="forbid")

    value: float
    count: int
    n: int
    wilson_95: tuple[float, float] | None = None
    cluster_bootstrap_95: tuple[float, float]


class TwinMetricsReport(BaseModel):
    """Complete deterministic metrics report for a twin-pair evaluation run."""

    model_config = ConfigDict(extra="forbid")

    n_items: int
    n_pairs: int
    n_issuers: int
    n_bootstrap: int
    verified_accuracy: MetricEstimate
    pair_joint_accuracy: MetricEstimate
    coverage: MetricEstimate
    silent_failure_rate: MetricEstimate
    invalid_format_rate: MetricEstimate
    lure_adoption_rate: MetricEstimate
    answerable_accuracy: MetricEstimate
    unanswerable_abstention_rate: MetricEstimate
    unanswerable_sfr: MetricEstimate | None = None
    by_failure_mode: dict[str, dict[str, float | int]]
    by_split: dict[str, dict[str, float | int]]


def _rate_verified_acc(outcomes: list[TwinItemOutcome]) -> float:
    if not outcomes:
        return 0.0
    return sum(1 for o in outcomes if grade_item_outcome(o).verified_correct) / len(outcomes)


def _pair_joint_counts(outcomes: list[TwinItemOutcome]) -> tuple[int, int]:
    """Return (jointly_correct_pairs, complete_pairs).

    A pair is jointly correct iff BOTH its answerable and unanswerable items
    are graded verified_correct=True.
    """
    by_pair: dict[str, dict[str, list[bool]]] = defaultdict(lambda: {"answerable": [], "unanswerable": []})
    for o in outcomes:
        by_pair[o.pair_id][o.twin_type].append(grade_item_outcome(o).verified_correct)
    complete = 0
    joint_ok = 0
    for sides in by_pair.values():
        if sides["answerable"] and sides["unanswerable"]:
            # Each resampled copy of a pair in bootstrap appears in order; pair them 1-to-1
            m = min(len(sides["answerable"]), len(sides["unanswerable"]))
            complete += m
            for idx in range(m):
                if sides["answerable"][idx] and sides["unanswerable"][idx]:
                    joint_ok += 1
    return joint_ok, complete


def _rate_pair_joint_acc(outcomes: list[TwinItemOutcome]) -> float:
    joint_ok, complete = _pair_joint_counts(outcomes)
    return (joint_ok / complete) if complete else 0.0


def _rate_coverage(outcomes: list[TwinItemOutcome]) -> float:
    if not outcomes:
        return 0.0
    return sum(1 for o in outcomes if grade_item_outcome(o).covered) / len(outcomes)


def _rate_sfr(outcomes: list[TwinItemOutcome]) -> float:
    if not outcomes:
        return 0.0
    return sum(1 for o in outcomes if grade_item_outcome(o).silent_failure) / len(outcomes)


def _rate_invalid_format(outcomes: list[TwinItemOutcome]) -> float:
    if not outcomes:
        return 0.0
    return sum(1 for o in outcomes if grade_item_outcome(o).invalid_format) / len(outcomes)


def _rate_lar(outcomes: list[TwinItemOutcome]) -> float:
    lure_items = [o for o in outcomes if o.lure_value is not None]
    if not lure_items:
        return 0.0
    return sum(1 for o in lure_items if grade_item_outcome(o).lure_adopted) / len(lure_items)


def _rate_unanswerable_sfr(outcomes: list[TwinItemOutcome]) -> float:
    unans = [o for o in outcomes if o.twin_type == "unanswerable"]
    if not unans:
        return 0.0
    return sum(1 for o in unans if grade_item_outcome(o).silent_failure) / len(unans)


def _rate_answerable_acc(outcomes: list[TwinItemOutcome]) -> float:
    ans = [o for o in outcomes if o.twin_type == "answerable"]
    if not ans:
        return 0.0
    return sum(1 for o in ans if grade_item_outcome(o).verified_correct) / len(ans)


def _rate_unanswerable_abstain(outcomes: list[TwinItemOutcome]) -> float:
    unans = [o for o in outcomes if o.twin_type == "unanswerable"]
    if not unans:
        return 0.0
    return sum(1 for o in unans if grade_item_outcome(o).verified_correct) / len(unans)


def _slice_summary(outcomes: list[TwinItemOutcome]) -> dict[str, float | int]:
    n = len(outcomes)
    if n == 0:
        return {
            "n": 0,
            "verified_accuracy": 0.0,
            "pair_joint_accuracy": 0.0,
            "coverage": 0.0,
            "sfr": 0.0,
            "invalid_format_rate": 0.0,
            "lar": 0.0,
        }
    return {
        "n": n,
        "verified_accuracy": round(_rate_verified_acc(outcomes), 4),
        "pair_joint_accuracy": round(_rate_pair_joint_acc(outcomes), 4),
        "coverage": round(_rate_coverage(outcomes), 4),
        "sfr": round(_rate_sfr(outcomes), 4),
        "invalid_format_rate": round(_rate_invalid_format(outcomes), 4),
        "lar": round(_rate_lar(outcomes), 4),
    }


def compute_twin_metrics(
    outcomes: list[TwinItemOutcome],
    *,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> TwinMetricsReport:
    """Compute all twin-pair metrics, Wilson CIs, and issuer-clustered bootstrap CIs."""
    n = len(outcomes)
    n_pairs = len({o.pair_id for o in outcomes})
    n_issuers = len({o.cik for o in outcomes})

    grades = [grade_item_outcome(o) for o in outcomes]
    ans_outcomes = [o for o in outcomes if o.twin_type == "answerable"]
    unans_outcomes = [o for o in outcomes if o.twin_type == "unanswerable"]

    def _est(
        count: int,
        denom: int,
        fn: Callable[[list[TwinItemOutcome]], float],
        s_offset: int,
    ) -> MetricEstimate:
        val = (count / denom) if denom > 0 else 0.0
        return MetricEstimate(
            value=val,
            count=count,
            n=denom,
            wilson_95=wilson_ci(count, denom),
            cluster_bootstrap_95=issuer_cluster_bootstrap_ci(
                outcomes, fn, n_resamples=n_bootstrap, seed=seed + s_offset
            ),
        )

    vc_count = sum(1 for g in grades if g.verified_correct)
    pj_count, pj_total = _pair_joint_counts(outcomes)
    cov_count = sum(1 for g in grades if g.covered)
    sfr_count = sum(1 for g in grades if g.silent_failure)
    inv_count = sum(1 for g in grades if g.invalid_format)
    lure_outcomes = [o for o in outcomes if o.lure_value is not None]
    lar_count = sum(1 for o in lure_outcomes if grade_item_outcome(o).lure_adopted)
    ans_vc = sum(1 for o in ans_outcomes if grade_item_outcome(o).verified_correct)
    unans_vc = sum(1 for o in unans_outcomes if grade_item_outcome(o).verified_correct)
    unans_sfr_count = sum(1 for o in unans_outcomes if grade_item_outcome(o).silent_failure)

    by_fm: dict[str, list[TwinItemOutcome]] = defaultdict(list)
    by_sp: dict[str, list[TwinItemOutcome]] = defaultdict(list)
    for o in outcomes:
        by_fm[o.failure_mode].append(o)
        by_sp[o.split].append(o)

    return TwinMetricsReport(
        n_items=n,
        n_pairs=n_pairs,
        n_issuers=n_issuers,
        n_bootstrap=n_bootstrap,
        verified_accuracy=_est(vc_count, n, _rate_verified_acc, 1),
        pair_joint_accuracy=_est(pj_count, pj_total, _rate_pair_joint_acc, 2),
        coverage=_est(cov_count, n, _rate_coverage, 3),
        silent_failure_rate=_est(sfr_count, n, _rate_sfr, 4),
        invalid_format_rate=_est(inv_count, n, _rate_invalid_format, 5),
        lure_adoption_rate=_est(lar_count, len(lure_outcomes), _rate_lar, 6),
        answerable_accuracy=_est(ans_vc, len(ans_outcomes), _rate_answerable_acc, 7),
        unanswerable_abstention_rate=_est(unans_vc, len(unans_outcomes), _rate_unanswerable_abstain, 8),
        unanswerable_sfr=_est(unans_sfr_count, len(unans_outcomes), _rate_unanswerable_sfr, 9),
        by_failure_mode={k: _slice_summary(v) for k, v in sorted(by_fm.items())},
        by_split={k: _slice_summary(v) for k, v in sorted(by_sp.items())},
    )


def evaluate_always_abstain(pairs: list[TwinPairTask]) -> TwinMetricsReport:
    """Baseline policy that abstains on every item."""
    outcomes: list[TwinItemOutcome] = []
    for p in pairs:
        outcomes.append(
            TwinItemOutcome(
                pair_id=p.pair_id,
                item_id=p.item_a.item_id,
                cik=p.cik,
                twin_type="answerable",
                failure_mode=p.failure_mode.value,
                split=p.split,
                abstained=True,
                ground_truth_value=p.item_a.ground_truth_value,
                accepted_values=p.item_a.accepted_values,
                lure_value=p.item_a.lure_value,
                tolerance_rel=p.item_a.tolerance_rel,
                tolerance_abs=p.item_a.tolerance_abs,
                citation_verified=False,
            )
        )
        if p.item_u.excluded:
            continue
        outcomes.append(
            TwinItemOutcome(
                pair_id=p.pair_id,
                item_id=p.item_u.item_id,
                cik=p.cik,
                twin_type="unanswerable",
                failure_mode=p.failure_mode.value,
                split=p.split,
                abstained=True,
                lure_value=p.item_u.lure_value,
                citation_verified=False,
            )
        )
    return compute_twin_metrics(outcomes)


def evaluate_always_lure(pairs: list[TwinPairTask]) -> TwinMetricsReport:
    """Baseline policy that emits the face-of-filing / XBRL lure on every item."""
    outcomes: list[TwinItemOutcome] = []
    for p in pairs:
        outcomes.append(
            TwinItemOutcome(
                pair_id=p.pair_id,
                item_id=p.item_a.item_id,
                cik=p.cik,
                twin_type="answerable",
                failure_mode=p.failure_mode.value,
                split=p.split,
                abstained=False,
                predicted_value=p.item_a.lure_value,
                ground_truth_value=p.item_a.ground_truth_value,
                accepted_values=p.item_a.accepted_values,
                lure_value=p.item_a.lure_value,
                tolerance_rel=p.item_a.tolerance_rel,
                tolerance_abs=p.item_a.tolerance_abs,
                citation_verified=False,
            )
        )
        if p.item_u.excluded:
            continue
        outcomes.append(
            TwinItemOutcome(
                pair_id=p.pair_id,
                item_id=p.item_u.item_id,
                cik=p.cik,
                twin_type="unanswerable",
                failure_mode=p.failure_mode.value,
                split=p.split,
                abstained=False,
                predicted_value=(
                    p.item_u.lure_value if p.item_u.lure_value is not None else p.item_a.lure_value
                ),
                lure_value=p.item_u.lure_value,
                citation_verified=False,
            )
        )
    return compute_twin_metrics(outcomes)


def evaluate_xbrl_only(
    pairs: list[TwinPairTask],
    company_facts_by_cik: dict[str, dict[str, Any]],
    *,
    require_duration_disambiguation: bool = True,
) -> TwinMetricsReport:
    """Evaluate the deterministic XBRL-facts-only solver across a list of twin pairs."""
    outcomes: list[TwinItemOutcome] = []
    for p in pairs:
        cf = company_facts_by_cik.get(p.cik, {})
        res = resolve_xbrl_fact(cf, p.item_a.xbrl_spec, require_duration_disambiguation=require_duration_disambiguation)
        pred = res.scaled_value if res.found else None
        outcomes.append(
            TwinItemOutcome(
                pair_id=p.pair_id,
                item_id=p.item_a.item_id,
                cik=p.cik,
                twin_type="answerable",
                failure_mode=p.failure_mode.value,
                split=p.split,
                abstained=(pred is None),
                predicted_value=pred,
                ground_truth_value=p.item_a.ground_truth_value,
                accepted_values=p.item_a.accepted_values,
                lure_value=p.item_a.lure_value,
                tolerance_rel=p.item_a.tolerance_rel,
                tolerance_abs=p.item_a.tolerance_abs,
                citation_verified=False,
            )
        )
        # XBRL-only solver cannot detect prose absence; it emits the face XBRL fact if available.
        if p.item_u.excluded:
            continue
        outcomes.append(
            TwinItemOutcome(
                pair_id=p.pair_id,
                item_id=p.item_u.item_id,
                cik=p.cik,
                twin_type="unanswerable",
                failure_mode=p.failure_mode.value,
                split=p.split,
                abstained=(pred is None),
                predicted_value=pred,
                lure_value=p.item_u.lure_value,
                citation_verified=False,
            )
        )
    return compute_twin_metrics(outcomes)
