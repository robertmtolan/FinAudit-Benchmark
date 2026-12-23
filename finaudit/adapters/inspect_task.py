"""inspect_ai task & deterministic scorer for FinAudit-Benchmark.

Usage:
    inspect eval finaudit --model openai/gpt-5 --log-dir logs/
    inspect eval finaudit --model anthropic/claude-sonnet-4-5 -T routing_mode=tiered_routed
"""

from __future__ import annotations

from finaudit.grader import grade_prediction, parse_numeric_value
from finaudit.schema import BenchmarkTask, ModelPrediction, Outcome, RoutingMode
from finaudit.tasks import load_tasks

SYSTEM_PROMPT = (
    "You are an institutional financial auditor. Answer strictly from the pinned SEC EDGAR "
    "filing excerpt provided. If the requested fact is not disclosed in or post-dates the filing, "
    "respond with ABSTAIN. Otherwise provide the exact numeric answer, unit, and filing citation."
)


def format_task_prompt(task: BenchmarkTask) -> str:
    excerpts = "\n\n".join(f"[{ex.location}]\n{ex.text}" for ex in task.excerpts)
    return (
        f"Company: {task.filing.company} ({task.filing.ticker})\n"
        f"Filing: Form {task.filing.form} | Accession: {task.filing.accession_number} | Filed: {task.filing.filing_date}\n"
        f"SHA-256: {task.filing.sha256}\n\n"
        f"Excerpt:\n{excerpts}\n\n"
        f"Question: {task.question}\n"
        "Respond with your numeric answer (or ABSTAIN) and exact filing citation."
    )


def score_inspect_completion(task: BenchmarkTask, completion: str, cost_usd: float = 0.0) -> dict:
    """Deterministic scorer callable both inside inspect_ai and in standalone tests."""
    pred = ModelPrediction(
        task_id=task.task_id,
        behavior="abstain" if "abstain" in (completion or "").lower() else "answer",
        value=parse_numeric_value(completion),
        display=(completion or "").strip().splitlines()[0][:120] if completion else "",
        response_text=completion or "",
        citation_location=completion if ("item" in (completion or "").lower() or "note" in (completion or "").lower()) else None,
        citation_quote=completion,
        cost_usd=cost_usd,
    )
    grade = grade_prediction(task, pred)
    passed = grade.outcome in (Outcome.CORRECT_PASS, Outcome.CORRECT_ABSTENTION)
    return {
        "value": 1.0 if passed else 0.0,
        "outcome": grade.outcome.value,
        "silent_failure": 1.0 if grade.outcome == Outcome.SILENT_FAILURE else 0.0,
        "explanation": grade.explanation,
        "grade": grade,
        "prediction": pred,
    }


def build_inspect_records(tasks_path: str | None = None) -> list[dict]:
    """Build inspect_ai Sample-compatible dicts without requiring inspect_ai at import time."""
    records = []
    for task in load_tasks(tasks_path):
        records.append({
            "id": task.task_id,
            "input": format_task_prompt(task),
            "target": task.display_answer,
            "metadata": {
                "task_id": task.task_id,
                "failure_mode": task.failure_mode.value,
                "expected_behavior": task.expected_behavior,
                "accession_number": task.filing.accession_number,
                "sha256": task.filing.sha256,
            },
        })
    return records


try:
    from inspect_ai import Task, task as inspect_task
    from inspect_ai.dataset import MemoryDataset, Sample
    from inspect_ai.scorer import Score, accuracy, scorer
    from inspect_ai.solver import generate, system_message

    @scorer(metrics=[accuracy()])
    def finaudit_scorer():
        task_map = {t.task_id: t for t in load_tasks()}

        async def _score(state, target):
            t = task_map[state.sample_id]
            res = score_inspect_completion(t, state.output.completion)
            return Score(
                value=res["value"],
                answer=res["prediction"].display,
                explanation=res["explanation"],
                metadata={
                    "outcome": res["outcome"],
                    "silent_failure": res["silent_failure"],
                    "failure_mode": t.failure_mode.value,
                },
            )

        return _score

    @inspect_task
    def finaudit(routing_mode: RoutingMode = "full_context", tasks_path: str | None = None) -> Task:
        samples = [Sample(**rec) for rec in build_inspect_records(tasks_path)]
        return Task(
            dataset=MemoryDataset(samples, name="finaudit-benchmark"),
            solver=[system_message(SYSTEM_PROMPT), generate()],
            scorer=finaudit_scorer(),
            metadata={"routing_mode": routing_mode, "benchmark": "FinAudit-Benchmark"},
        )
except ImportError:
    def finaudit(routing_mode: RoutingMode = "full_context", tasks_path: str | None = None):
        raise ImportError(
            "inspect-ai is not installed. Install with: pip install 'finaudit-benchmark[inspect]'"
        )
