"""lm-evaluation-harness adapter functions for FinAudit-Benchmark.

Usage:
    lm_eval --include_path finaudit/adapters/lm_eval --tasks finaudit --model hf --model_args pretrained=...
"""

from __future__ import annotations

from finaudit.adapters.inspect_task import format_task_prompt, score_inspect_completion
from finaudit.schema import BenchmarkTask
from finaudit.tasks import load_tasks


def doc_to_text(doc: dict) -> str:
    task = BenchmarkTask.model_validate(doc)
    return format_task_prompt(task)


def doc_to_target(doc: dict) -> str:
    return doc["display_answer"]


def process_results(doc: dict, results: list[str]) -> dict[str, float]:
    task = BenchmarkTask.model_validate(doc)
    completion = results[0] if results else ""
    scored = score_inspect_completion(task, completion)
    return {
        "pass_rate": float(scored["value"]),
        "silent_failure_rate": float(scored["silent_failure"]),
        "coverage": float(scored["coverage"]),
    }


def load_lm_eval_docs(tasks_path: str | None = None) -> list[dict]:
    return [t.model_dump(mode="json") for t in load_tasks(tasks_path)]
