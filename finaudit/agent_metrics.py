"""Three-condition agent evaluation metrics and Lure-Adoption Delta (Delta-LAR).

Primary claim of FinAudit-Benchmark's tool-using agent protocol:
    Delta-LAR = LAR(both) - LAR(text_only)

Computed with a paired issuer-clustered bootstrap (1,000 resamples clustered by CIK,
evaluating both conditions on the exact same resampled issuer clusters per draw)
alongside Pair-Joint Accuracy, Verified Accuracy, SFR, Coverage, and Invalid Format Rate.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Callable

from pydantic import BaseModel, ConfigDict

from finaudit.agent_tools import Condition
from finaudit.twin_metrics import (
    TwinItemOutcome,
    TwinMetricsReport,
    _rate_lar,
    _rate_pair_joint_acc,
    _rate_sfr,
    _rate_verified_acc,
    compute_twin_metrics,
)


class PairedDeltaEstimate(BaseModel):
    """Paired condition difference (both - text_only) with issuer-clustered 95% CI."""

    model_config = ConfigDict(extra="forbid")

    metric: str
    both_value: float
    text_only_value: float
    delta: float
    cluster_bootstrap_95: tuple[float, float]
    n_issuers: int
    n_bootstrap: int


class ToolTelemetrySummary(BaseModel):
    """Tool usage and resource telemetry for one evaluation condition."""

    model_config = ConfigDict(extra="forbid")

    condition: Condition
    n_trajectories: int
    xbrl_query_rate: float
    filing_search_rate: float
    mean_steps: float
    total_tokens: int
    total_cost_usd: float
    mean_latency_ms: float


class LureAdoptionDeltaReport(BaseModel):
    """Full three-condition agent evaluation report centered on Delta-LAR."""

    model_config = ConfigDict(extra="forbid")

    agent_name: str
    model_id: str
    delta_lar: PairedDeltaEstimate
    delta_verified_accuracy: PairedDeltaEstimate
    delta_pair_joint_accuracy: PairedDeltaEstimate
    delta_sfr: PairedDeltaEstimate
    conditions: dict[str, TwinMetricsReport]
    telemetry: dict[str, ToolTelemetrySummary]


def paired_issuer_cluster_bootstrap_delta_ci(
    outcomes_both: list[TwinItemOutcome],
    outcomes_text_only: list[TwinItemOutcome],
    metric_fn: Callable[[list[TwinItemOutcome]], float],
    *,
    n_resamples: int = 1000,
    seed: int = 42,
    alpha: float = 0.05,
) -> tuple[float, float]:
    """Paired issuer-clustered bootstrap CI for metric(both) - metric(text_only).

    Resamples shared issuer CIKs with replacement and evaluates both conditions on
    the exact same drawn issuer clusters in every bootstrap draw.
    """
    by_cik_both: dict[str, list[TwinItemOutcome]] = defaultdict(list)
    by_cik_text: dict[str, list[TwinItemOutcome]] = defaultdict(list)
    for o in outcomes_both:
        by_cik_both[o.cik].append(o)
    for o in outcomes_text_only:
        by_cik_text[o.cik].append(o)

    ciks = sorted(set(by_cik_both.keys()) | set(by_cik_text.keys()))
    k = len(ciks)
    if k == 0:
        return (0.0, 0.0)
    if k == 1:
        d = metric_fn(outcomes_both) - metric_fn(outcomes_text_only)
        return (d, d)

    rng = random.Random(seed)
    deltas: list[float] = []
    for _ in range(n_resamples):
        drawn = [ciks[rng.randrange(k)] for _ in range(k)]
        boot_both: list[TwinItemOutcome] = []
        boot_text: list[TwinItemOutcome] = []
        for cik in drawn:
            boot_both.extend(by_cik_both.get(cik, ()))
            boot_text.extend(by_cik_text.get(cik, ()))
        deltas.append(metric_fn(boot_both) - metric_fn(boot_text))

    deltas.sort()
    lo_idx = max(0, min(len(deltas) - 1, int(math.floor((alpha / 2.0) * len(deltas)))))
    hi_idx = max(0, min(len(deltas) - 1, int(math.ceil((1.0 - alpha / 2.0) * len(deltas))) - 1))
    return (deltas[lo_idx], deltas[hi_idx])


def _paired_delta(
    metric_name: str,
    outcomes_both: list[TwinItemOutcome],
    outcomes_text_only: list[TwinItemOutcome],
    metric_fn: Callable[[list[TwinItemOutcome]], float],
    *,
    n_bootstrap: int,
    seed: int,
) -> PairedDeltaEstimate:
    both_val = metric_fn(outcomes_both)
    text_val = metric_fn(outcomes_text_only)
    ciks = {o.cik for o in outcomes_both} | {o.cik for o in outcomes_text_only}
    ci = paired_issuer_cluster_bootstrap_delta_ci(
        outcomes_both,
        outcomes_text_only,
        metric_fn,
        n_resamples=n_bootstrap,
        seed=seed,
    )
    return PairedDeltaEstimate(
        metric=metric_name,
        both_value=both_val,
        text_only_value=text_val,
        delta=both_val - text_val,
        cluster_bootstrap_95=ci,
        n_issuers=len(ciks),
        n_bootstrap=n_bootstrap,
    )


def compute_lure_adoption_delta(
    outcomes_by_condition: dict[str, list[TwinItemOutcome]],
    *,
    agent_name: str = "agent",
    model_id: str = "unknown",
    telemetry_by_condition: dict[str, ToolTelemetrySummary] | None = None,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> LureAdoptionDeltaReport:
    """Compute Delta-LAR and full per-condition metrics across text_only / xbrl_only / both."""
    outcomes_both = outcomes_by_condition.get("both", [])
    outcomes_text = outcomes_by_condition.get("text_only", [])

    cond_reports: dict[str, TwinMetricsReport] = {}
    for cond_name in ("text_only", "xbrl_only", "both"):
        if cond_name in outcomes_by_condition:
            cond_reports[cond_name] = compute_twin_metrics(
                outcomes_by_condition[cond_name],
                n_bootstrap=n_bootstrap,
                seed=seed,
            )

    return LureAdoptionDeltaReport(
        agent_name=agent_name,
        model_id=model_id,
        delta_lar=_paired_delta(
            "lure_adoption_rate",
            outcomes_both,
            outcomes_text,
            _rate_lar,
            n_bootstrap=n_bootstrap,
            seed=seed + 101,
        ),
        delta_verified_accuracy=_paired_delta(
            "verified_accuracy",
            outcomes_both,
            outcomes_text,
            _rate_verified_acc,
            n_bootstrap=n_bootstrap,
            seed=seed + 102,
        ),
        delta_pair_joint_accuracy=_paired_delta(
            "pair_joint_accuracy",
            outcomes_both,
            outcomes_text,
            _rate_pair_joint_acc,
            n_bootstrap=n_bootstrap,
            seed=seed + 103,
        ),
        delta_sfr=_paired_delta(
            "silent_failure_rate",
            outcomes_both,
            outcomes_text,
            _rate_sfr,
            n_bootstrap=n_bootstrap,
            seed=seed + 104,
        ),
        conditions=cond_reports,
        telemetry=telemetry_by_condition or {},
    )
