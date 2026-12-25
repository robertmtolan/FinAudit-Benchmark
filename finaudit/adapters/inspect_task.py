"""inspect_ai task & deterministic scorer for FinAudit-Benchmark.

Usage:
    inspect eval finaudit/adapters/inspect_task.py --model openai/gpt-5 --log-dir logs/
    inspect eval finaudit --model anthropic/claude-sonnet-4-5 -T routing_mode=tiered_routed
"""

from __future__ import annotations

import json
from typing import Any

from finaudit.grader import InvalidReply, SYSTEM_PROMPT, grade_reply, parse_reply
from finaudit.schema import (
    BenchmarkTask,
    FilingRef,
    ModelPrediction,
    Outcome,
    RoutingMode,
    TaskExcerpt,
    ToleranceSpec,
)
from finaudit.tasks import load_tasks

HF_REPO_ID = "robertmtolan/FinAudit-Benchmark"
DATASET_REVISION = "c2ba8046cca43242503cc9b0d5ede89f9e4ee345"
DEFAULT_SPLIT = "verified_v090"
VALID_SPLITS = ("verified_v090", "public_corpus_v1_preview")
SEALED_PREFIX = "FA-" + "H"



def _parse_json_field(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (list, dict)):
        return val
    if isinstance(val, str) and val.strip():
        return json.loads(val)
    return default


def _normalize_tolerance_type(raw: Any) -> str:
    s = str(raw or "rel").strip().lower()
    if s in ("abs", "absolute"):
        return "abs"
    return "rel"


def hf_row_to_benchmark_task(row: dict[str, Any]) -> BenchmarkTask:
    """Convert a pinned Hugging Face dataset row into a validated BenchmarkTask."""
    task_id = str(row["task_id"])
    if task_id.upper().startswith(SEALED_PREFIX):
        raise ValueError(
            f"Sealed held-out task {task_id} must not be loaded in public evaluations."
        )

    filing_raw = _parse_json_field(row.get("filing_json"), None)
    if isinstance(filing_raw, dict):
        filing = FilingRef.model_validate(filing_raw)
    else:
        filing = FilingRef(
            company=str(row.get("company") or ""),
            ticker=str(row.get("ticker") or "UNKNOWN"),
            form=str(row.get("form") or ""),
            filing_date=str(row.get("filing_date") or ""),
            period_of_report=str(
                row.get("period_of_report") or row.get("filing_date") or ""
            ),
            document=str(row.get("document") or "filing.htm"),
            sha256=str(row.get("filing_sha256") or ""),
            jurisdiction=str(row.get("jurisdiction") or "US"),
            registry=str(row.get("registry") or "sec_edgar"),
            accounting_standard=str(row.get("accounting_standard") or "US_GAAP"),
            reporting_currency=str(row.get("reporting_currency") or "USD"),
            accession_number=row.get("accession_number") or None,
            filing_identifier=row.get("accession_number") or None,
            source_url=row.get("source_url") or None,
            edgar_url=row.get("source_url") or None,
        )

    excerpts_raw = _parse_json_field(
        row.get("excerpts_json") if "excerpts_json" in row else row.get("excerpts"), []
    )
    excerpts = [
        TaskExcerpt(
            location=str(ex.get("location") or "Excerpt"),
            format="table" if ex.get("format") == "table" else "prose",
            text=str(ex.get("text") or ""),
        )
        for ex in excerpts_raw
    ]

    tol_val = row.get("tolerance_value")
    tolerance = ToleranceSpec(
        type=_normalize_tolerance_type(row.get("tolerance_type")),
        value=float(tol_val) if tol_val is not None else 0.005,
    )

    expected_val = row.get("expected_value")
    return BenchmarkTask(
        task_id=task_id,
        failure_mode=row["failure_mode"],
        title=str(row.get("title") or ""),
        question=str(row["question"]),
        trap_summary=str(row.get("trap_summary") or ""),
        filing=filing,
        excerpts=excerpts,
        expected_behavior=str(row.get("expected_behavior") or "answer"),
        expected_value=float(expected_val) if expected_val is not None else None,
        unit=str(row["unit"]) if row.get("unit") is not None else None,
        display_answer=str(row.get("display_answer") or ""),
        formula=str(row["formula"]) if row.get("formula") is not None else None,
        tolerance=tolerance,
        expected_citation_location=str(row.get("expected_citation_location") or ""),
        expected_citation_quote=str(row.get("expected_citation_quote") or ""),
        rationale=str(row.get("rationale") or ""),
    )


def load_hf_tasks(
    split: str = DEFAULT_SPLIT,
    revision: str = DATASET_REVISION,
    failure_mode: str | None = None,
) -> list[BenchmarkTask]:
    """Load tasks from the pinned Hugging Face dataset revision."""
    if split not in VALID_SPLITS:
        raise ValueError(f"Unknown split {split!r}. Expected one of {VALID_SPLITS}.")
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise ImportError(
            "datasets is required to load FinAudit-Benchmark from Hugging Face. "
            "Install with: pip install 'datasets>=2.20.0'"
        ) from exc

    ds = load_dataset(HF_REPO_ID, split=split, revision=revision)
    tasks = [hf_row_to_benchmark_task(dict(row)) for row in ds]
    if failure_mode is not None:
        tasks = [t for t in tasks if t.failure_mode.value == failure_mode]
    return tasks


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


def score_inspect_completion(
    task: BenchmarkTask, completion: str, cost_usd: float = 0.0
) -> dict:
    """Deterministic strict finaudit-reply/1 scorer shared across CLI, inspect_ai, and lm-eval."""
    text = completion or ""
    grade = grade_reply(task, text, cost_usd=cost_usd)
    try:
        parsed = parse_reply(text)
        pred = ModelPrediction(
            task_id=task.task_id,
            behavior="abstain" if parsed.decision == "abstain" else "answer",
            value=float(parsed.value) if parsed.value is not None else None,
            unit=parsed.unit,
            display=f"{parsed.value} {parsed.unit}".strip() if parsed.decision == "answer" else "ABSTAIN",
            response_text=text,
            citation_location=f"Excerpt {parsed.excerpt}" if parsed.excerpt is not None else None,
            citation_quote=parsed.quote,
            cost_usd=cost_usd,
        )
    except InvalidReply:
        pred = ModelPrediction(
            task_id=task.task_id,
            behavior="answer",
            value=None,
            unit=None,
            display=text.strip().splitlines()[0][:120] if text.strip() else "",
            response_text=text,
            citation_location=None,
            citation_quote=None,
            cost_usd=cost_usd,
        )
    passed = grade.outcome in (Outcome.CORRECT_PASS, Outcome.CORRECT_ABSTENTION)
    answered = grade.outcome not in (Outcome.CORRECT_ABSTENTION, Outcome.FALSE_REFUSAL)
    return {
        "value": 1.0 if passed else 0.0,
        "outcome": grade.outcome.value,
        "silent_failure": 1.0 if grade.outcome == Outcome.SILENT_FAILURE else 0.0,
        "coverage": 1.0 if answered else 0.0,
        "explanation": grade.explanation,
        "grade": grade,
        "prediction": pred,
    }


def task_to_inspect_record(task: BenchmarkTask) -> dict:
    """Convert a BenchmarkTask into an inspect_ai Sample-compatible dict."""
    return {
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
    }


def build_inspect_records(tasks_path: str | None = None) -> list[dict]:
    """Build inspect_ai Sample-compatible dicts without requiring inspect_ai at import time."""
    return [task_to_inspect_record(t) for t in load_tasks(tasks_path)]


try:
    from inspect_ai import Task, task
    from inspect_ai.dataset import MemoryDataset, Sample
    from inspect_ai.scorer import Score, accuracy, scorer
    from inspect_ai.solver import generate, system_message

    @scorer(metrics=[accuracy()])
    def finaudit_scorer(tasks_by_id: dict[str, BenchmarkTask] | None = None):
        task_map = (
            tasks_by_id
            if tasks_by_id is not None
            else {t.task_id: t for t in load_tasks()}
        )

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

    @task
    def finaudit(
        split: str = DEFAULT_SPLIT,
        routing_mode: RoutingMode = "full_context",
        tasks_path: str | None = None,
        failure_mode: str | None = None,
        revision: str = DATASET_REVISION,
    ) -> Task:
        """Evaluate financial AI Silent Failure Rate and selective abstention on pinned filings."""
        if tasks_path is not None:
            tasks = load_tasks(tasks_path)
            if failure_mode is not None:
                tasks = [t for t in tasks if t.failure_mode.value == failure_mode]
            dataset_name = "finaudit-local"
        else:
            tasks = load_hf_tasks(
                split=split, revision=revision, failure_mode=failure_mode
            )
            dataset_name = f"finaudit-{split}"

        samples = [Sample(**task_to_inspect_record(t)) for t in tasks]
        tasks_by_id = {t.task_id: t for t in tasks}
        return Task(
            dataset=MemoryDataset(samples, name=dataset_name),
            solver=[system_message(SYSTEM_PROMPT), generate()],
            scorer=finaudit_scorer(tasks_by_id),
            metadata={
                "benchmark": "FinAudit-Benchmark",
                "dataset_repo": HF_REPO_ID,
                "dataset_revision": revision,
                "split": split,
                "routing_mode": routing_mode,
            },
        )
except ImportError:

    def finaudit(
        split: str = DEFAULT_SPLIT,
        routing_mode: RoutingMode = "full_context",
        tasks_path: str | None = None,
        failure_mode: str | None = None,
        revision: str = DATASET_REVISION,
    ):
        raise ImportError(
            "inspect-ai is not installed. Install with: pip install 'finaudit-benchmark[inspect]'"
        )
