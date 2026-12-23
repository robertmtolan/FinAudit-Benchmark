"""Unified CLI (finaudit) for FinAudit-Benchmark."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import click
import httpx

from finaudit import __version__
from finaudit.adapters.inspect_task import SYSTEM_PROMPT, format_task_prompt, score_inspect_completion
from finaudit.exporter import build_model_result, build_trace, export_site_bundle
from finaudit.grader import aggregate_grades, grade_prediction
from finaudit.schema import ModelPrediction
from finaudit.tasks import load_tasks


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, prog_name="finaudit")
def main() -> None:
    """FinAudit-Benchmark CLI: verify tasks, run live model evals, score predictions, and export site JSON."""


@main.command("list-tasks")
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
def list_tasks_cmd(tasks_path: Path | None) -> None:
    """List pinned SEC EDGAR benchmark tasks."""
    tasks = load_tasks(tasks_path)
    for t in tasks:
        click.echo(f"{t.task_id} | {t.failure_mode.value:<20} | {t.filing.ticker:<5} | {t.filing.form:<5} | {t.filing.accession_number} | {t.title}")


@main.command("verify")
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
def verify_cmd(tasks_path: Path | None) -> None:
    """Validate task schemas, canonical 6 failure modes, task IDs, and SHA-256 digests."""
    tasks = load_tasks(tasks_path)
    fms = sorted({t.failure_mode.value for t in tasks})
    fixtures = [t.task_id for t in tasks if t.filing.is_fixture]
    if fixtures:
        click.echo(f"ERROR: Fixture tasks found in live set: {fixtures}", err=True)
        sys.exit(1)
    click.echo(f"OK: {len(tasks)} live pinned SEC EDGAR tasks verified across {len(fms)} failure modes: {', '.join(fms)}")


@main.command("score")
@click.argument("predictions_file", type=click.Path(exists=True, path_type=Path))
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
def score_cmd(predictions_file: Path, tasks_path: Path | None) -> None:
    """Deterministically score a JSON/JSONL predictions file and print Silent Failure Rate & metrics."""
    task_map = {t.task_id: t for t in load_tasks(tasks_path)}
    raw = predictions_file.read_text(encoding="utf-8").strip()
    if raw.startswith("["):
        items = json.loads(raw)
    else:
        items = [json.loads(line) for line in raw.splitlines() if line.strip()]
    grades = []
    for item in items:
        pred = ModelPrediction.model_validate(item)
        if pred.task_id not in task_map:
            raise click.ClickException(f"Unknown task_id: {pred.task_id}")
        grades.append(grade_prediction(task_map[pred.task_id], pred))
    summary = aggregate_grades(grades)
    click.echo(json.dumps(summary, indent=2))


@main.command("run")
@click.option("--provider", type=click.Choice(["openai", "anthropic", "xai"]), required=True)
@click.option("--model", required=True, help="Model identifier (e.g. gpt-5, claude-sonnet-4-5, grok-4).")
@click.option("--routing-mode", type=click.Choice(["full_context", "tiered_routed"]), default="full_context", show_default=True)
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
@click.option("--out-dir", type=click.Path(path_type=Path), default=Path("logs/live_export"), show_default=True)
def run_cmd(provider: str, model: str, routing_mode: str, tasks_path: Path | None, out_dir: Path) -> None:
    """Run live model evaluation against pinned SEC EDGAR tasks using API key from environment."""
    env_map = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "xai": "XAI_API_KEY"}
    api_key = os.environ.get(env_map[provider])
    if not api_key:
        raise click.ClickException(f"Missing required environment variable: {env_map[provider]}")

    tasks = load_tasks(tasks_path)
    grades = []
    traces = []
    run_id = f"{provider}-{model.replace('/', '-')}-{routing_mode}"

    with httpx.Client(timeout=120.0) as client:
        for task in tasks:
            prompt = format_task_prompt(task)
            if provider in ("openai", "xai"):
                base = "https://api.openai.com/v1" if provider == "openai" else "https://api.x.ai/v1"
                resp = client.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "temperature": 0,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                completion = resp.json()["choices"][0]["message"]["content"]
            else:
                resp = client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                    },
                    json={
                        "model": model,
                        "max_tokens": 1024,
                        "temperature": 0,
                        "system": SYSTEM_PROMPT,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                resp.raise_for_status()
                completion = resp.json()["content"][0]["text"]

            scored = score_inspect_completion(task, completion)
            grades.append(scored["grade"])
            traces.append(
                build_trace(
                    task=task,
                    pred=scored["prediction"],
                    grade=scored["grade"],
                    model_id=model,
                    run_id=run_id,
                    is_fixture=False,
                )
            )

    mr = build_model_result(
        model_id=model,
        display_name=model,
        organization=provider,
        access="frontier",
        routing_mode=routing_mode,
        run_id=run_id,
        harness="finaudit-cli",
        harness_version=__version__,
        submitted_by="maintainer",
        grades=grades,
        is_fixture=False,
    )
    res_p, tr_p = export_site_bundle(
        tasks=tasks,
        model_results=[mr],
        traces=traces,
        output_dir=out_dir,
        dataset_status="live",
    )
    click.echo(f"Exported live run to {res_p} and {tr_p}")


@main.command("export")
@click.argument("predictions_file", type=click.Path(exists=True, path_type=Path))
@click.option("--model-id", required=True)
@click.option("--display-name", required=True)
@click.option("--organization", required=True)
@click.option("--access", type=click.Choice(["frontier", "open_weights"]), default="frontier")
@click.option("--routing-mode", type=click.Choice(["full_context", "tiered_routed"]), default="full_context")
@click.option("--harness", type=click.Choice(["inspect_ai", "lm-evaluation-harness", "finaudit-cli"]), default="finaudit-cli")
@click.option("--out-dir", type=click.Path(path_type=Path), required=True)
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
def export_cmd(
    predictions_file: Path,
    model_id: str,
    display_name: str,
    organization: str,
    access: str,
    routing_mode: str,
    harness: str,
    out_dir: Path,
    tasks_path: Path | None,
) -> None:
    """Export scored predictions into schema.json-valid results.json and traces.json."""
    tasks = load_tasks(tasks_path)
    task_map = {t.task_id: t for t in tasks}
    items = json.loads(predictions_file.read_text(encoding="utf-8"))
    grades = []
    traces = []
    run_id = f"{model_id}-export"
    for item in items:
        pred = ModelPrediction.model_validate(item)
        task = task_map[pred.task_id]
        grade = grade_prediction(task, pred)
        grades.append(grade)
        traces.append(build_trace(task=task, pred=pred, grade=grade, model_id=model_id, run_id=run_id, is_fixture=False))

    mr = build_model_result(
        model_id=model_id,
        display_name=display_name,
        organization=organization,
        access=access,
        routing_mode=routing_mode,
        run_id=run_id,
        harness=harness,
        harness_version=__version__,
        submitted_by="maintainer",
        grades=grades,
        is_fixture=False,
    )
    res_p, tr_p = export_site_bundle(tasks=tasks, model_results=[mr], traces=traces, output_dir=out_dir, dataset_status="live")
    click.echo(f"Exported {res_p} and {tr_p}")
