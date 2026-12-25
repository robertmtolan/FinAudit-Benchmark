"""Export scored FinAudit-Benchmark runs into site/public/data/schema.json-valid results.json and traces.json."""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from finaudit import __version__
from finaudit.grader import aggregate_grades
from finaudit.routing import StageUsage, calculate_cost
from finaudit.schema import (
    FAILURE_MODE_META,
    BenchmarkTask,
    FailureModeId,
    GradeResult,
    ModelPrediction,
    RoutingMode,
)

SCHEMA_URL = "https://finaudit.roberttolan.com/data/schema.json"


def build_model_result(
    *,
    model_id: str,
    display_name: str,
    organization: str,
    access: Literal["frontier", "open_weights"],
    routing_mode: RoutingMode,
    run_id: str,
    harness: Literal["inspect_ai", "lm-evaluation-harness", "finaudit-cli"],
    harness_version: str,
    submitted_by: str,
    grades: Sequence[GradeResult],
    is_fixture: bool = False,
    date_str: str | None = None,
    submission_url: str | None = None,
    cost_per_1k_override: float | None = None,
    costs_known: bool = True,
) -> dict:
    agg = aggregate_grades(grades)
    cost = cost_per_1k_override
    if cost is None and costs_known and grades:
        cost = round(math.fsum(g.cost_usd for g in grades) * 1000 / len(grades), 8)
    if cost is not None and (not math.isfinite(cost) or cost < 0):
        raise ValueError("Run cost must be finite and nonnegative")
    return {
        "model_id": model_id,
        "display_name": display_name,
        "organization": organization,
        "access": access,
        "routing_mode": routing_mode,
        **({"cost_per_1k_tasks_usd": cost} if cost is not None else {}),
        "is_fixture": is_fixture,
        "run": {
            "run_id": run_id,
            "date": date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "harness": harness,
            "harness_version": harness_version,
            "finaudit_version": __version__,
            "submitted_by": submitted_by,
            "submission_url": submission_url,
        },
        "metrics": agg["metrics"],
        "counts": agg["counts"],
        "citations": agg["citations"],
        "by_failure_mode": agg["by_failure_mode"],
    }


def build_trace(
    *,
    task: BenchmarkTask,
    pred: ModelPrediction,
    grade: GradeResult,
    model_id: str,
    run_id: str,
    is_fixture: bool = False,
) -> dict:
    # The site schema uses signed deltas, while the grader compares magnitudes.
    delta = None
    if grade.expected_value is not None and grade.actual_value is not None:
        delta = grade.actual_value - grade.expected_value
    return {
        "trace_id": f"{task.task_id}::{model_id}",
        "task_id": task.task_id,
        "failure_mode": task.failure_mode.value,
        "model_id": model_id,
        "run_id": run_id,
        "is_fixture": is_fixture,
        "title": task.title,
        "question": task.question,
        "trap_summary": task.trap_summary,
        "filing": task.filing.model_dump(mode="json", exclude_none=True),
        "excerpts": [
            {
                "location": ex.location,
                "format": ex.format,
                "text": ex.text,
                "spans": [],
            }
            for ex in task.excerpts
        ],
        "ground_truth": {
            "expected_behavior": task.expected_behavior,
            "value": task.expected_value,
            "unit": task.unit,
            "display": task.display_answer,
            "formula": task.formula,
            "inputs": [],
            "tolerance": None if task.expected_behavior == "abstain" else {"type": "relative" if task.tolerance.type == "rel" else "absolute", "value": task.tolerance.value},
            "citation": {
                "location": task.expected_citation_location,
                "quote": task.expected_citation_quote,
            },
            "rationale": task.rationale,
        },
        "model_output": {
            "behavior": "abstain" if grade.observed_abstain else "answer",
            "value": grade.actual_value,
            "unit": pred.unit or task.unit,
            "display": pred.display,
            "response_text": pred.response_text,
            "spans": [],
            "citation": (
                {
                    "location": pred.citation_location or "Not cited",
                    "quote": pred.citation_quote or "",
                }
                if (pred.citation_location or pred.citation_quote)
                else None
            ),
        },
        "verdict": {
            "outcome": grade.outcome.value,
            "numeric": (
                {
                    "expected": grade.expected_value,
                    "actual": grade.actual_value,
                    "abs_delta": delta,
                    "rel_delta": delta / abs(grade.expected_value) if grade.expected_value else grade.rel_delta,
                    "within_tolerance": bool(grade.within_tolerance),
                }
                if (grade.expected_value is not None and grade.actual_value is not None)
                else None
            ),
            "citation_match": ("not_applicable" if not (pred.citation_location or pred.citation_quote) else ("match" if grade.citation_match else "mismatch")),
            "abstention": {
                "expected": grade.expected_abstain,
                "observed": grade.observed_abstain,
            },
            "grader": f"finaudit-deterministic-{__version__}",
            "explanation": grade.explanation,
        },
    }


def export_site_bundle(
    *,
    tasks: Sequence[BenchmarkTask],
    model_results: Sequence[dict],
    traces: Sequence[dict],
    output_dir: Path | str,
    dataset_status: Literal["live", "illustrative_fixture"] = "live",
    stage_usage: Sequence[Sequence[StageUsage]] | None = None,
) -> tuple[Path, Path]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    failure_modes = []
    for fm in FailureModeId:
        label, desc = FAILURE_MODE_META[fm]
        fm_tasks = [t for t in tasks if t.failure_mode == fm]
        failure_modes.append({
            "id": fm.value,
            "label": label,
            "description": desc,
            "n_tasks": len(fm_tasks),
            "n_expected_abstain": sum(1 for t in fm_tasks if t.expected_behavior == "abstain"),
        })

    models = list(model_results)
    if stage_usage is not None:
        if len(models) != 1 or len(stage_usage) != models[0]["counts"]["n_tasks"]:
            raise ValueError("Stage usage must cover exactly one complete run")
        model = models[0]
        report = calculate_cost(model["routing_mode"], stage_usage)
        if report["stages"][-1]["model"] != model["model_id"]:
            raise ValueError("Audit model does not match run")
        models[0] = {**model, "cost_per_1k_tasks_usd": report["cost_per_1k_tasks_usd"]}
        report["run_id"] = model["run"]["run_id"]
        (out / "routing.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    results_doc = {
        "$schema": SCHEMA_URL,
        "kind": "finaudit.results",
        "schema_version": "1.0.0",
        "dataset_status": dataset_status,
        "generated_at": now,
        "benchmark": {
            "name": "FinAudit-Benchmark",
            "version": __version__,
            "author": "Robert Tolan",
            "license": "MIT",
            "repository": "https://github.com/robertmtolan/FinAudit-Benchmark",
        },
        "failure_modes": failure_modes,
        "models": models,
    }

    traces_doc = {
        "$schema": SCHEMA_URL,
        "kind": "finaudit.traces",
        "schema_version": "1.0.0",
        "dataset_status": dataset_status,
        "generated_at": now,
        "benchmark_version": __version__,
        "traces": list(traces),
    }

    results_path = out / "results.json"
    traces_path = out / "traces.json"
    results_path.write_text(json.dumps(results_doc, indent=2) + "\n", encoding="utf-8")
    traces_path.write_text(json.dumps(traces_doc, indent=2) + "\n", encoding="utf-8")
    return results_path, traces_path
