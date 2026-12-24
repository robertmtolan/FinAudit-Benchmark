"""Bounded cursor-agent (Grok Build CLI) provider adapter for FinAudit-Benchmark.

Executes single-shot, read-only (--mode ask) headless JSON evaluations via the
local cursor-agent CLI without requiring separate provider API keys, while
enforcing a hard --max-tasks cap, zero retry loops, exact token extraction,
and transparent list-rate $/1k task cost estimation.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from finaudit.schema import BenchmarkTask, RoutingMode

DEFAULT_MAX_TASKS = 10
HARD_MAX_TASKS_LIMIT = 50
DEFAULT_TIMEOUT_S = 180.0
COST_ESTIMATION_BASIS = "estimated_from_measured_tokens_x_published_list_rates"


@dataclass(frozen=True)
class RateCardEntry:
    """Published list-rate pricing (USD per 1M tokens) used to estimate $/1k tasks."""

    organization: str
    display_name: str
    input_per_m: float
    output_per_m: float
    cache_read_per_m: float
    cache_write_per_m: float
    access: Literal["frontier", "open_weights"] = "frontier"
    rate_source: str = "published provider list rates (estimated from measured tokens)"


# Transparent USD / 1M token list-rate table for cursor-agent model IDs.
# Actual Grok Build compute is billed through the user's subscription; these
# rates convert measured token counts into comparable $/1k task estimates.
CURSOR_AGENT_RATE_CARD: dict[str, RateCardEntry] = {
    # Fast / low-cost tier
    "gpt-5.4-mini-medium": RateCardEntry(
        organization="openai",
        display_name="GPT-5.4 Mini",
        input_per_m=0.25,
        output_per_m=2.00,
        cache_read_per_m=0.025,
        cache_write_per_m=0.25,
        rate_source="OpenAI published mini-tier list rates",
    ),
    "gpt-5.4-nano-medium": RateCardEntry(
        organization="openai",
        display_name="GPT-5.4 Nano",
        input_per_m=0.10,
        output_per_m=0.40,
        cache_read_per_m=0.01,
        cache_write_per_m=0.10,
        rate_source="OpenAI published nano-tier list rates",
    ),
    "claude-haiku-5-5-medium": RateCardEntry(
        organization="anthropic",
        display_name="Claude Haiku 5.5",
        input_per_m=1.00,
        output_per_m=5.00,
        cache_read_per_m=0.10,
        cache_write_per_m=1.25,
        rate_source="Anthropic published Haiku-tier list rates",
    ),
    "gemini-3-flash": RateCardEntry(
        organization="google",
        display_name="Gemini 3 Flash",
        input_per_m=0.15,
        output_per_m=0.60,
        cache_read_per_m=0.0375,
        cache_write_per_m=0.15,
        rate_source="Google published Flash-tier list rates",
    ),
    "grok-4.7-low": RateCardEntry(
        organization="xai",
        display_name="Grok 4.7 Low",
        input_per_m=0.50,
        output_per_m=2.50,
        cache_read_per_m=0.125,
        cache_write_per_m=0.50,
        rate_source="xAI published low-tier list rates",
    ),
    # Frontier reasoning tier
    "gpt-5.4-medium": RateCardEntry(
        organization="openai",
        display_name="GPT-5.4 Medium",
        input_per_m=2.50,
        output_per_m=15.00,
        cache_read_per_m=0.25,
        cache_write_per_m=2.50,
        rate_source="OpenAI published frontier list rates",
    ),
    "gpt-5.4-high": RateCardEntry(
        organization="openai",
        display_name="GPT-5.4 High",
        input_per_m=2.50,
        output_per_m=15.00,
        cache_read_per_m=0.25,
        cache_write_per_m=2.50,
        rate_source="OpenAI published frontier list rates",
    ),
    "claude-4.6-sonnet-high-thinking": RateCardEntry(
        organization="anthropic",
        display_name="Claude Sonnet 4.6 High Thinking",
        input_per_m=3.00,
        output_per_m=15.00,
        cache_read_per_m=0.30,
        cache_write_per_m=3.75,
        rate_source="Anthropic published Sonnet list rates",
    ),
    "claude-4.6-opus-high-thinking": RateCardEntry(
        organization="anthropic",
        display_name="Claude Opus 4.6 High Thinking",
        input_per_m=15.00,
        output_per_m=75.00,
        cache_read_per_m=1.50,
        cache_write_per_m=18.75,
        rate_source="Anthropic published Opus list rates",
    ),
    "grok-4.7-high": RateCardEntry(
        organization="xai",
        display_name="Grok 4.7 High",
        input_per_m=3.00,
        output_per_m=15.00,
        cache_read_per_m=0.75,
        cache_write_per_m=3.00,
        rate_source="xAI published frontier list rates",
    ),
}


def rate_card_for(model: str) -> RateCardEntry:
    if model not in CURSOR_AGENT_RATE_CARD:
        known = ", ".join(sorted(CURSOR_AGENT_RATE_CARD))
        raise ValueError(
            f"No cursor-agent rate-card entry for {model!r}. "
            f"Add it to CURSOR_AGENT_RATE_CARD before running. Known models: {known}"
        )
    return CURSOR_AGENT_RATE_CARD[model]


def _read_nonneg_int(mapping: dict[str, Any], *keys: str, required: bool = False) -> int:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            val = mapping[key]
            if type(val) is not int or val < 0:
                raise ValueError(f"Expected nonnegative integer for {key!r}, got {val!r}")
            return val
    if required:
        raise ValueError(f"Missing required token field (checked {keys})")
    return 0


@dataclass(frozen=True)
class CursorAgentUsage:
    """Exact token & latency telemetry parsed from cursor-agent JSON output."""

    model: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    reasoning_tokens: int = 0
    duration_ms: int | None = None

    def __post_init__(self) -> None:
        rate_card_for(self.model)
        counts = (
            self.input_tokens,
            self.output_tokens,
            self.cache_read_tokens,
            self.cache_write_tokens,
            self.reasoning_tokens,
        )
        for c in counts:
            if type(c) is not int or c < 0:
                raise ValueError("All token counts must be nonnegative integers")
        if sum(counts) == 0:
            raise ValueError("Empty token usage reported by cursor-agent")
        if self.duration_ms is not None and (type(self.duration_ms) is not int or self.duration_ms < 0):
            raise ValueError("duration_ms must be a nonnegative integer or None")

    @property
    def estimated_cost_usd(self) -> float:
        """Estimated USD cost from measured tokens x published list rates."""
        rc = rate_card_for(self.model)
        billable_output = self.output_tokens + self.reasoning_tokens
        return (
            self.input_tokens * rc.input_per_m
            + self.cache_read_tokens * rc.cache_read_per_m
            + self.cache_write_tokens * rc.cache_write_per_m
            + billable_output * rc.output_per_m
        ) / 1_000_000

    @classmethod
    def from_json_payload(cls, model: str, payload: dict[str, Any]) -> CursorAgentUsage:
        usage = payload.get("usage")
        if not isinstance(usage, dict):
            raise ValueError(f"Missing usage object in cursor-agent JSON output for {model}")
        input_tokens = _read_nonneg_int(usage, "inputTokens", "input_tokens", required=True)
        output_tokens = _read_nonneg_int(usage, "outputTokens", "output_tokens", required=True)
        cache_read = _read_nonneg_int(usage, "cacheReadTokens", "cache_read_tokens")
        cache_write = _read_nonneg_int(usage, "cacheWriteTokens", "cache_write_tokens")
        reasoning = _read_nonneg_int(usage, "reasoningTokens", "reasoning_tokens")

        duration_raw = payload.get("duration_ms", payload.get("durationMs", usage.get("duration_ms")))
        duration_ms: int | None = None
        if duration_raw is not None:
            if type(duration_raw) is not int or duration_raw < 0:
                raise ValueError(f"Invalid duration_ms value: {duration_raw!r}")
            duration_ms = duration_raw

        return cls(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
            reasoning_tokens=reasoning,
            duration_ms=duration_ms,
        )


@dataclass(frozen=True)
class CursorAgentResponse:
    """Parsed headless response from a single cursor-agent invocation."""

    text: str
    usage: CursorAgentUsage
    raw: dict[str, Any]


def _extract_json_object(stdout: str) -> dict[str, Any]:
    raw_text = stdout.strip()
    if not raw_text:
        raise ValueError("Empty stdout from cursor-agent")
    try:
        parsed = json.loads(raw_text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    # Fallback: scan lines from the end for a standalone JSON object (in case CLI emitted notices).
    for line in reversed(raw_text.splitlines()):
        candidate = line.strip()
        if candidate.startswith("{") and candidate.endswith("}"):
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue
    raise ValueError("Could not parse JSON object from cursor-agent stdout")


def parse_cursor_agent_json(stdout: str, model: str) -> CursorAgentResponse:
    """Parse cursor-agent --output-format json output into text + exact usage."""
    payload = _extract_json_object(stdout)
    if payload.get("is_error") is True:
        err_msg = payload.get("result") or payload.get("error") or "unknown error"
        raise RuntimeError(f"cursor-agent reported error for {model}: {err_msg}")

    text = payload.get("result")
    if not isinstance(text, str) or not text.strip():
        alt = payload.get("text")
        if isinstance(alt, str) and alt.strip():
            text = alt
        else:
            msg = payload.get("message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str) and msg["content"].strip():
                text = msg["content"]
            else:
                raise ValueError(f"Empty completion text in cursor-agent JSON output for {model}")

    usage = CursorAgentUsage.from_json_payload(model, payload)
    return CursorAgentResponse(text=text.strip(), usage=usage, raw=payload)


def resolve_agent_binary(agent_bin: str | Path | None = None) -> Path:
    """Locate the local cursor-agent CLI executable or PowerShell wrapper."""
    candidates: list[Path] = []
    if agent_bin is not None:
        candidates.append(Path(agent_bin))
    env_bin = os.environ.get("CURSOR_AGENT_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            candidates.append(Path(local_app) / "cursor-agent" / "agent.ps1")
        candidates.append(Path.home() / "AppData" / "Local" / "cursor-agent" / "agent.ps1")
    for name in ("agent", "cursor-agent"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))

    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        "Could not locate cursor-agent CLI. Pass --agent-bin or set CURSOR_AGENT_BIN."
    )


def build_agent_command(model: str, agent_bin: Path) -> list[str]:
    """Build single-shot read-only headless JSON invocation arguments."""
    cli_args = [
        "--print",
        "--trust",
        "--output-format",
        "json",
        "--mode",
        "ask",
        "--model",
        model,
    ]
    if agent_bin.suffix.lower() == ".ps1":
        return [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(agent_bin),
            *cli_args,
        ]
    return [str(agent_bin), *cli_args]


def select_bounded_tasks(
    tasks: Sequence[BenchmarkTask],
    *,
    max_tasks: int = DEFAULT_MAX_TASKS,
    task_ids: Sequence[str] | None = None,
) -> list[BenchmarkTask]:
    """Enforce hard --max-tasks safety cap before any model invocation."""
    if type(max_tasks) is not int or max_tasks < 1:
        raise ValueError(f"--max-tasks must be a positive integer, got {max_tasks!r}")
    if max_tasks > HARD_MAX_TASKS_LIMIT:
        raise ValueError(
            f"--max-tasks={max_tasks} exceeds hard safety limit of {HARD_MAX_TASKS_LIMIT} "
            "to prevent runaway compute usage."
        )

    selected = list(tasks)
    if task_ids is not None:
        wanted = [tid.strip() for tid in task_ids if tid.strip()]
        if not wanted:
            raise ValueError("--task-ids was provided but contained no valid task IDs")
        by_id = {t.task_id: t for t in tasks}
        missing = [tid for tid in wanted if tid not in by_id]
        if missing:
            raise ValueError(f"Unknown task_id(s): {', '.join(missing)}")
        selected = [by_id[tid] for tid in wanted]

    if not selected:
        raise ValueError("No tasks selected to run")
    if len(selected) > max_tasks:
        raise ValueError(
            f"Refusing to run {len(selected)} tasks: exceeds --max-tasks safety cap of {max_tasks}. "
            "Pass --task-ids to select a smaller subset or raise --max-tasks explicitly."
        )
    return selected


SubprocessRunner = Callable[..., subprocess.CompletedProcess[str]]


class CursorAgentRunner:
    """Strictly single-attempt, bounded runner around cursor-agent --print --output-format json."""

    def __init__(
        self,
        *,
        model: str,
        agent_bin: str | Path | None = None,
        timeout_s: float = DEFAULT_TIMEOUT_S,
        runner: SubprocessRunner | None = None,
    ) -> None:
        rate_card_for(model)
        self.model = model
        self.agent_bin = Path(agent_bin) if agent_bin is not None else resolve_agent_binary()
        self.timeout_s = timeout_s
        self._runner: SubprocessRunner = runner or subprocess.run

    def complete(self, system: str, prompt: str) -> CursorAgentResponse:
        """Execute exactly one single-shot invocation with zero retries."""
        cmd = build_agent_command(self.model, self.agent_bin)
        combined_prompt = f"{system}\n\n{prompt}"
        proc = self._runner(
            cmd,
            input=combined_prompt,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=self.timeout_s,
            check=False,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(
                f"cursor-agent exited with code {proc.returncode} for {self.model} (no retry): {err}"
            )
        return parse_cursor_agent_json(proc.stdout or "", self.model)


def summarize_cursor_agent_usage(
    *,
    model: str,
    run_id: str,
    usages: Sequence[tuple[str, CursorAgentUsage]],
    routing_mode: RoutingMode = "full_context",
) -> dict[str, Any]:
    """Build transparent token & list-rate $/1k task estimation report."""
    if not usages:
        raise ValueError("Expected at least one measured task usage record")
    rc = rate_card_for(model)
    total_cost = math.fsum(u.estimated_cost_usd for _, u in usages)
    n_tasks = len(usages)
    durations = [u.duration_ms for _, u in usages if u.duration_ms is not None]
    return {
        "provider": "cursor_agent",
        "run_id": run_id,
        "model": model,
        "display_name": rc.display_name,
        "organization": rc.organization,
        "routing_mode": routing_mode,
        "n_tasks": n_tasks,
        "cost_is_estimated": True,
        "cost_estimation_basis": COST_ESTIMATION_BASIS,
        "rate_card_usd_per_million": asdict(rc),
        "totals": {
            "input_tokens": sum(u.input_tokens for _, u in usages),
            "output_tokens": sum(u.output_tokens for _, u in usages),
            "cache_read_tokens": sum(u.cache_read_tokens for _, u in usages),
            "cache_write_tokens": sum(u.cache_write_tokens for _, u in usages),
            "reasoning_tokens": sum(u.reasoning_tokens for _, u in usages),
            "total_duration_ms": sum(durations) if durations else None,
        },
        "estimated_total_cost_usd": round(total_cost, 8),
        "estimated_cost_per_1k_tasks_usd": round(total_cost * 1000 / n_tasks, 8),
        "per_task": [
            {
                "task_id": tid,
                "input_tokens": u.input_tokens,
                "output_tokens": u.output_tokens,
                "cache_read_tokens": u.cache_read_tokens,
                "cache_write_tokens": u.cache_write_tokens,
                "reasoning_tokens": u.reasoning_tokens,
                "duration_ms": u.duration_ms,
                "estimated_cost_usd": round(u.estimated_cost_usd, 8),
            }
            for tid, u in usages
        ],
    }
