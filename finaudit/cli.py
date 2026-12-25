"""Unified CLI (finaudit) for FinAudit-Benchmark."""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import click
import httpx

from finaudit import __version__
from finaudit.adapters.inspect_task import SYSTEM_PROMPT, format_task_prompt, score_inspect_completion
from finaudit.cursor_agent import (
    DEFAULT_MAX_TASKS,
    CursorAgentRunner,
    rate_card_for,
    select_bounded_tasks,
    summarize_cursor_agent_usage,
)
from finaudit.exporter import build_model_result, build_trace, export_site_bundle
from finaudit.grader import aggregate_grades, grade_prediction, grade_reply
from finaudit.registries import list_registries
from finaudit.routing import Route, StageUsage, price_for
from finaudit.schema import ModelPrediction, RoutingMode
from finaudit.tasks import load_tasks


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, prog_name="finaudit")
def main() -> None:
    """FinAudit-Benchmark CLI: verify tasks, run live model evals, score predictions, and export site JSON."""


@main.command("list-tasks")
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
def list_tasks_cmd(tasks_path: Path | None) -> None:
    """List pinned global primary-filing benchmark tasks."""
    tasks = load_tasks(tasks_path)
    for t in tasks:
        fid = t.filing.filing_identifier or t.filing.accession_number or "-"
        click.echo(
            f"{t.task_id} | {t.filing.jurisdiction:<2} | {t.filing.accounting_standard.value:<7} | FY{t.filing.fiscal_year} | "
            f"{t.failure_mode.value:<20} | {t.filing.ticker:<6} | {t.filing.form:<8} | {fid} | {t.title}"
        )


@main.command("registries")
def registries_cmd() -> None:
    """List all supported global primary-filing registries."""
    for row in list_registries():
        auth = row["auth_env_var"] or "none (public)"
        click.echo(
            f"{row['registry']:<19} | {row['default_jurisdiction']:<2} | {row['default_standard']:<7} | "
            f"{row['default_currency']:<3} | {row['default_language']:<2} | auth: {auth:<24} | {row['display_name']}"
        )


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
    bad_sha = [t.task_id for t in tasks if not t.filing.sha256 or len(t.filing.sha256) != 64]
    if bad_sha:
        click.echo(f"ERROR: Invalid SHA-256 format on tasks: {bad_sha}", err=True)
        sys.exit(1)
    withdrawal_file = Path(__file__).resolve().parents[1] / "site" / "public" / "data" / "withdrawal.json"
    if withdrawal_file.exists():
        withdrawn = set(json.loads(withdrawal_file.read_text(encoding="utf-8")).get("tasks", []))
        leaked = [t.task_id for t in tasks if t.task_id in withdrawn]
        if leaked:
            click.echo(f"ERROR: Withdrawn tasks still present in live set: {leaked}", err=True)
            sys.exit(1)
    jurisdictions = sorted({t.filing.jurisdiction for t in tasks})
    standards = sorted({t.filing.accounting_standard.value for t in tasks})
    years = sorted({t.filing.fiscal_year for t in tasks if t.filing.fiscal_year is not None})
    year_span = f"FY{years[0]}" if len(years) == 1 else (f"FY{years[0]}-FY{years[-1]}" if years else "unbounded")
    click.echo(
        f"OK: {len(tasks)} live pinned task schemas checked ({year_span}; zero fixtures, zero withdrawn IDs; "
        f"jurisdictions: {', '.join(jurisdictions)}; standards: {', '.join(standards)}; "
        f"{len(fms)} failure modes: {', '.join(fms)}; run tools/verify_pins.py for byte-level SHA-256 verification)"
    )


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
        tid = item.get("task_id")
        if tid not in task_map:
            raise click.ClickException(f"Unknown task_id: {tid}")
        if "response_text" in item and "behavior" not in item and "value" not in item:
            grades.append(grade_reply(task_map[tid], str(item["response_text"]), cost_usd=float(item.get("cost_usd", 0.0))))
        else:
            pred = ModelPrediction.model_validate(item)
            grades.append(grade_prediction(task_map[pred.task_id], pred))
    summary = aggregate_grades(grades)
    click.echo(json.dumps(summary, indent=2))


def _complete(client: httpx.Client, api_key: str, model: str, system: str, prompt: str) -> tuple[str, dict]:
    provider = price_for(model).provider
    user = {"role": "user", "content": prompt}
    if provider == "anthropic":
        response = client.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            json={"model": model, "max_tokens": 1024, "temperature": 0, "system": system, "messages": [user]},
        )
    else:
        base = "https://api.openai.com/v1" if provider == "openai" else "https://api.x.ai/v1"
        body = {"model": model, "messages": [{"role": "system", "content": system}, user]}
        if not model.startswith("gpt-5"):
            body["temperature"] = 0
        response = client.post(
            f"{base}/chat/completions", headers={"Authorization": f"Bearer {api_key}"}, json=body,
        )
    response.raise_for_status()
    data = response.json()
    if provider == "anthropic":
        text = "\n".join(part["text"] for part in data["content"] if "text" in part)
    else:
        text = data["choices"][0]["message"]["content"]
    if not text or not text.strip():
        raise ValueError(f"Empty response from {model}")
    return text, data.get("usage") or {}


@main.command("run")
@click.option("--provider", type=click.Choice(["openai", "anthropic", "xai", "cursor_agent"]), required=True)
@click.option("--model", required=True, help="Model identifier (e.g. gpt-5, claude-sonnet-4-5, grok-4, gpt-5.4-mini-medium).")
@click.option("--routing-mode", type=click.Choice(["full_context", "tiered_routed"]), default="full_context", show_default=True)
@click.option("--extractor-model", help="Lower-cost evidence selector for tiered_routed (defaults by provider).")
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
@click.option("--task-ids", default=None, help="Optional comma-separated task IDs to run (e.g. FA-001,FA-002).")
@click.option("--max-tasks", type=int, default=DEFAULT_MAX_TASKS, show_default=True, help="Hard safety cap on tasks executed per run.")
@click.option("--agent-bin", type=click.Path(path_type=Path), default=None, help="Optional path to cursor-agent CLI / agent.ps1.")
@click.option("--out-dir", type=click.Path(path_type=Path), default=Path("logs/live_export"), show_default=True)
def run_cmd(
    provider: str,
    model: str,
    routing_mode: RoutingMode,
    extractor_model: str | None,
    tasks_path: Path | None,
    task_ids: str | None,
    max_tasks: int,
    agent_bin: Path | None,
    out_dir: Path,
) -> None:
    """Run live model evaluation against pinned global primary-filing tasks."""
    all_tasks = load_tasks(tasks_path)
    parsed_ids = [t.strip() for t in task_ids.split(",")] if task_ids is not None else None
    try:
        tasks = select_bounded_tasks(all_tasks, max_tasks=max_tasks, task_ids=parsed_ids)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    if provider == "cursor_agent":
        if routing_mode != "full_context" or extractor_model:
            raise click.ClickException(
                "cursor_agent provider executes bounded single-shot full_context runs only."
            )
        try:
            rc = rate_card_for(model)
            runner = CursorAgentRunner(model=model, agent_bin=agent_bin)
        except (ValueError, FileNotFoundError) as exc:
            raise click.ClickException(str(exc)) from exc

        run_id = f"cursor-agent-{model.replace('/', '-')}-{routing_mode}"
        grades = []
        traces = []
        usages = []
        for task in tasks:
            try:
                resp = runner.complete(SYSTEM_PROMPT, format_task_prompt(task))
            except (ValueError, RuntimeError) as exc:
                raise click.ClickException(f"{task.task_id}: {exc}") from exc
            usages.append((task.task_id, resp.usage))
            scored = score_inspect_completion(task, resp.text, cost_usd=resp.usage.estimated_cost_usd)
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

        usage_report = summarize_cursor_agent_usage(
            model=model,
            run_id=run_id,
            usages=usages,
            routing_mode=routing_mode,
        )
        mr = build_model_result(
            model_id=model,
            display_name=rc.display_name,
            organization=rc.organization,
            access=rc.access,
            routing_mode=routing_mode,
            run_id=run_id,
            harness="finaudit-cli",
            harness_version=__version__,
            submitted_by="maintainer",
            grades=grades,
            is_fixture=False,
            cost_per_1k_override=usage_report["estimated_cost_per_1k_tasks_usd"],
        )
        res_p, tr_p = export_site_bundle(
            tasks=tasks,
            model_results=[mr],
            traces=traces,
            output_dir=out_dir,
            dataset_status="live",
        )
        usage_path = Path(out_dir) / "cursor_agent_usage.json"
        usage_path.write_text(json.dumps(usage_report, indent=2) + "\n", encoding="utf-8")
        click.echo(f"Exported live cursor_agent run to {res_p}, {tr_p}, and {usage_path}")
        return

    try:
        route = Route(provider, model, routing_mode, extractor_model)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc
    env_map = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "xai": "XAI_API_KEY"}
    api_key = os.environ.get(env_map[provider])
    if not api_key:
        raise click.ClickException(f"Missing required environment variable: {env_map[provider]}")

    grades = []
    traces = []
    stage_usage = []
    run_id = f"{provider}-{model.replace('/', '-')}-{routing_mode}"
    if routing_mode == "tiered_routed":
        run_id += f"-{route.extractor}"

    with httpx.Client(timeout=120.0) as client:
        def complete(name: str, system: str, prompt: str) -> tuple[str, dict]:
            return _complete(client, api_key, name, system, prompt)

        for task in tasks:
            try:
                completion, stages = route.run(task, complete)
            except ValueError as exc:
                raise click.ClickException(f"{task.task_id}: {exc}") from exc
            stage_usage.append(stages)
            scored = score_inspect_completion(task, completion, cost_usd=math.fsum(s.cost_usd for s in stages))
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
        stage_usage=stage_usage,
    )
    click.echo(f"Exported live run to {res_p} and {tr_p}")


@main.command("export")
@click.argument("predictions_file", type=click.Path(exists=True, path_type=Path))
@click.option("--model-id", required=True)
@click.option("--display-name", required=True)
@click.option("--organization", required=True)
@click.option("--access", type=click.Choice(["frontier", "open_weights"]), default="frontier")
@click.option("--routing-mode", type=click.Choice(["full_context", "tiered_routed"]), default="full_context")
@click.option("--extractor-model", help="Extractor used for recorded tiered token usage.")
@click.option("--harness", type=click.Choice(["inspect_ai", "lm-evaluation-harness", "finaudit-cli"]), default="finaudit-cli")
@click.option("--out-dir", type=click.Path(path_type=Path), required=True)
@click.option("--tasks", "tasks_path", type=click.Path(path_type=Path), default=None)
def export_cmd(
    predictions_file: Path,
    model_id: str,
    display_name: str,
    organization: str,
    access: str,
    routing_mode: RoutingMode,
    extractor_model: str | None,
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
    stage_usage = []
    run_id = f"{model_id}-{routing_mode}-export"
    if extractor_model and routing_mode != "tiered_routed":
        raise click.ClickException("--extractor-model requires tiered_routed")
    route = None
    if any("usage" in item for item in items):
        try:
            route = Route(price_for(model_id).provider, model_id, routing_mode, extractor_model)
        except ValueError as exc:
            raise click.ClickException(str(exc)) from exc
        if routing_mode == "tiered_routed":
            extractor_model = route.extractor
    if extractor_model:
        run_id += f"-{extractor_model}"
    costs_known = all("cost_usd" in item for item in items)
    for item in items:
        pred = ModelPrediction.model_validate(item)
        if route:
            try:
                usage = item["usage"]
                required = {"audit", "extraction"} if routing_mode == "tiered_routed" else {"audit"}
                if not isinstance(usage, dict) or usage.keys() != required:
                    raise ValueError(f"Expected exactly {sorted(required)} for {routing_mode}")
                stages = []
                if routing_mode == "tiered_routed":
                    stages.append(StageUsage("extraction", route.extractor, **usage["extraction"]))
                stages.append(StageUsage("audit", model_id, **usage["audit"]))
                stage_usage.append(stages)
                pred.cost_usd = math.fsum(s.cost_usd for s in stages)
            except (KeyError, TypeError, ValueError) as exc:
                raise click.ClickException(f"Invalid stage usage for {pred.task_id}: {exc}") from exc
        if pred.cost_usd < 0 or not math.isfinite(pred.cost_usd):
            raise click.ClickException(f"Invalid cost for {pred.task_id}")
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
        costs_known=costs_known,
    )
    res_p, tr_p = export_site_bundle(
        tasks=tasks, model_results=[mr], traces=traces, output_dir=out_dir, stage_usage=stage_usage or None,
    )
    click.echo(f"Exported {res_p} and {tr_p}")
