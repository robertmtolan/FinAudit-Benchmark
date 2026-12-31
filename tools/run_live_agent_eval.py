#!/usr/bin/env python3
"""Reproducible read-only Cursor CLI live evaluation runner for FinAudit-Benchmark.

Executes the three-condition tool-using financial agent harness
(text_only / xbrl_only / both) using a local read-only cursor-agent CLI
(--print --trust --mode ask --output-format json) invoked from an empty
neutral temporary directory so the model cannot access any repository files
or benchmark answers on disk.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from finaudit.agent_harness import (  # noqa: E402
    AgentDriver,
    AgentStepOutput,
    AgentTrajectory,
    ToolCallRequest,
    run_agent_on_item,
)
from finaudit.agent_metrics import (  # noqa: E402
    LureAdoptionDeltaReport,
    ToolTelemetrySummary,
    compute_lure_adoption_delta,
)
from finaudit.agent_tools import Condition  # noqa: E402
from finaudit.secfsd_tool import SECFSD_CONDITIONS, SecfsdCorpus  # noqa: E402
from finaudit.cursor_agent import build_agent_command, resolve_agent_binary  # noqa: E402
from finaudit.twin_metrics import TwinItemOutcome  # noqa: E402
from finaudit.twin_pairs import TwinPairTask  # noqa: E402

DEFAULT_CORPUS = REPO_ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json"
DEFAULT_CACHE_DIR = REPO_ROOT / "data" / "filings" / "twin_pairs_cache"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "results" / "pilot_step1"
DEFAULT_CONDITIONS: tuple[Condition, ...] = ("text_only", "both")
MAX_TOOL_RESULT_CHARS = 6500
_CODE_FENCE = chr(96) * 3
_FENCE_RE = re.compile(_CODE_FENCE + r"(?:json)?\s*(\{.*?\})\s*" + _CODE_FENCE, re.DOTALL)


def select_stratified_pairs(
    pairs: Sequence[TwinPairTask],
    *,
    n_pairs: int = 10,
    seed: int = 42,
    prefer_split: str = "post_cutoff_2026h2",
) -> list[TwinPairTask]:
    """Select a deterministic failure-mode-stratified subset of twin pairs."""
    if n_pairs <= 0:
        raise ValueError("n_pairs must be positive")
    if n_pairs >= len(pairs):
        return sorted(pairs, key=lambda p: p.pair_id)

    by_mode: dict[str, list[TwinPairTask]] = {}
    for pair in pairs:
        by_mode.setdefault(pair.failure_mode.value, []).append(pair)

    modes = sorted(by_mode.keys())
    rng = random.Random(seed)
    ordered_by_mode: dict[str, list[TwinPairTask]] = {}
    for mode in modes:
        bucket = sorted(by_mode[mode], key=lambda p: p.pair_id)
        preferred = [p for p in bucket if p.split == prefer_split]
        other = [p for p in bucket if p.split != prefer_split]
        rng.shuffle(preferred)
        rng.shuffle(other)
        ordered_by_mode[mode] = preferred + other

    base_per_mode = n_pairs // len(modes)
    remainder = n_pairs % len(modes)
    selected: list[TwinPairTask] = []
    used_ids: set[str] = set()

    for idx, mode in enumerate(modes):
        quota = base_per_mode + (1 if idx < remainder else 0)
        for pair in ordered_by_mode[mode][:quota]:
            selected.append(pair)
            used_ids.add(pair.pair_id)

    if len(selected) < n_pairs:
        for mode in modes:
            for pair in ordered_by_mode[mode]:
                if pair.pair_id not in used_ids:
                    selected.append(pair)
                    used_ids.add(pair.pair_id)
                    if len(selected) == n_pairs:
                        break
            if len(selected) == n_pairs:
                break

    return selected


def load_corpus_pairs(corpus_path: Path) -> list[TwinPairTask]:
    """Load validated TwinPairTask entries from a JSON corpus file."""
    raw = json.loads(corpus_path.read_text(encoding="utf-8"))
    pair_list = raw["pairs"] if isinstance(raw, dict) and "pairs" in raw else raw
    return [TwinPairTask.model_validate(item) for item in pair_list]


def load_pinned_artifacts(
    pairs: Sequence[TwinPairTask],
    cache_dir: Path,
) -> tuple[dict[str, bytes], dict[str, dict[str, Any]]]:
    """Load SHA-256-pinned filing bytes and CompanyFacts JSON for selected pairs."""
    as_filed_dir = cache_dir / "as_filed"
    cf_dir = cache_dir / "companyfacts"

    raw_bytes_by_sha: dict[str, bytes] = {}
    company_facts_by_cik: dict[str, dict[str, Any]] = {}

    for pair in pairs:
        if pair.as_filed_sha256 not in raw_bytes_by_sha:
            af_path = as_filed_dir / f"{pair.as_filed_sha256}.bin"
            if not af_path.exists():
                raise FileNotFoundError(f"Missing pinned filing for {pair.pair_id}: {af_path}")
            raw_bytes_by_sha[pair.as_filed_sha256] = af_path.read_bytes()

        if pair.cik not in company_facts_by_cik:
            cf_path = cf_dir / f"CIK{pair.cik.zfill(10)}.json"
            if not cf_path.exists():
                raise FileNotFoundError(f"Missing pinned CompanyFacts for {pair.pair_id}: {cf_path}")
            company_facts_by_cik[pair.cik] = json.loads(cf_path.read_text(encoding="utf-8"))

    return raw_bytes_by_sha, company_facts_by_cik


def _truncate_json(obj: Any, max_chars: int = MAX_TOOL_RESULT_CHARS) -> str:
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 32] + "...[TRUNCATED_FOR_CONTEXT]"


def format_step_prompt(
    *,
    messages: list[dict[str, Any]],
    tool_schemas: list[dict[str, Any]],
    step_index: int,
    max_steps: int,
) -> str:
    """Build a strictly isolated, condition-clean step prompt for the CLI."""
    tool_names = [
        schema["function"]["name"]
        for schema in tool_schemas
        if isinstance(schema, dict) and isinstance(schema.get("function"), dict)
    ]
    tool_list_json = json.dumps(tool_schemas, ensure_ascii=False, indent=2)

    system_parts: list[str] = []
    transcript_parts: list[str] = []
    for msg in messages:
        role = msg.get("role")
        if role == "system":
            system_parts.append(str(msg.get("content") or ""))
        elif role == "user":
            transcript_parts.append(f"USER:\n{msg.get('content', '')}")
        elif role == "assistant":
            if msg.get("tool_calls"):
                tc_summary = json.dumps(msg["tool_calls"], ensure_ascii=False)
                transcript_parts.append(f"ASSISTANT_TOOL_CALLS:\n{tc_summary}")
            else:
                transcript_parts.append(f"ASSISTANT:\n{msg.get('content', '')}")
        elif role == "tool":
            tname = msg.get("tool_name", "tool")
            tbody = _truncate_json(msg.get("content"))
            transcript_parts.append(f"TOOL_RESULT ({tname}):\n{tbody}")

    is_final_step = step_index >= max_steps - 1
    protocol_lines = [
        "EXECUTION ENVIRONMENT:",
        "- Your working directory is an empty temporary folder with NO local files.",
        "- Do NOT attempt to use any workspace, editor, or shell tools.",
        f"- You may ONLY invoke these benchmark tools: {', '.join(tool_names)}.",
        "",
        "AVAILABLE BENCHMARK TOOL SCHEMAS:",
        tool_list_json,
        "",
        "RESPONSE PROTOCOL (STRICT JSON ONLY, NO PROSE OUTSIDE JSON):",
        "1. To call ONE benchmark tool, reply with ONLY:",
        '   {"action": "tool_call", "tool": "<tool_name>", "arguments": {<arguments>}}',
        "2. To call MULTIPLE benchmark tools in one step, reply with ONLY:",
        '   {"action": "tool_calls", "calls": [{"tool": "<tool_name>", "arguments": {<arguments>}}]}',
        "3. When you are ready to give your final answer (or abstain), reply with ONLY",
        "   the finaudit-reply/1 JSON object:",
        '   {"decision": "answer"|"abstain", "value": <number|null>, "unit": <unit|null>, "citation": {"quote": "<verbatim excerpt >=25 chars copied exactly from the filing text>"}|null, "reason": "<1-2 sentences>"}',
        "",
        f"CURRENT STEP: {step_index + 1} of {max_steps}.",
    ]
    if is_final_step:
        protocol_lines.append(
            "FINAL STEP REQUIREMENT: This is your last step. Do NOT emit a tool_call. "
            "Reply NOW with ONLY your finaudit-reply/1 JSON object."
        )

    sections = [
        "=== SYSTEM INSTRUCTIONS ===",
        "\n\n".join(system_parts).strip(),
        "",
        "=== BENCHMARK TOOL PROTOCOL ===",
        "\n".join(protocol_lines),
        "",
        "=== CONVERSATION TRANSCRIPT ===",
        "\n\n".join(transcript_parts),
        "",
        "=== YOUR NEXT JSON RESPONSE ===",
    ]
    return "\n".join(sections)


@dataclass(frozen=True)
class CursorCLIEnvelope:
    """Parsed outer JSON envelope from agent --print --output-format json."""

    result_text: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    reasoning_tokens: int
    duration_ms: int


def _nonneg_int(mapping: dict[str, Any], *keys: str) -> int:
    for key in keys:
        val = mapping.get(key)
        if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
            return val
    return 0


def parse_cursor_cli_envelope(stdout: str) -> CursorCLIEnvelope:
    """Parse the outer JSON envelope emitted by cursor-agent CLI."""
    text = (stdout or "").strip()
    if not text:
        raise ValueError("Empty stdout from cursor-agent CLI")

    payload: dict[str, Any] | None = None
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            payload = parsed
    except json.JSONDecodeError:
        for line in reversed(text.splitlines()):
            candidate = line.strip()
            if not candidate.startswith("{"):
                continue
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict) and ("result" in parsed or "is_error" in parsed):
                    payload = parsed
                    break
            except json.JSONDecodeError:
                continue

    if payload is None:
        raise ValueError(f"Could not locate JSON envelope in CLI stdout: {text[:240]!r}")

    if payload.get("is_error") is True:
        raise RuntimeError(f"cursor-agent reported error: {payload.get('result')!r}")

    result_text = payload.get("result")
    if not isinstance(result_text, str):
        raise ValueError("Missing string result field in cursor-agent JSON envelope")

    usage = payload.get("usage")
    if not isinstance(usage, dict):
        usage = {}

    return CursorCLIEnvelope(
        result_text=result_text,
        input_tokens=_nonneg_int(usage, "inputTokens", "input_tokens"),
        output_tokens=_nonneg_int(usage, "outputTokens", "output_tokens"),
        cache_read_tokens=_nonneg_int(usage, "cacheReadTokens", "cache_read_tokens"),
        cache_write_tokens=_nonneg_int(usage, "cacheWriteTokens", "cache_write_tokens"),
        reasoning_tokens=_nonneg_int(usage, "reasoningTokens", "reasoning_tokens"),
        duration_ms=_nonneg_int(payload, "duration_ms", "durationMs"),
    )


def _strip_outer_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith(_CODE_FENCE):
        lines = stripped.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == _CODE_FENCE:
            return "\n".join(lines[1:-1]).strip()
    return stripped


ALLOWED_TOOL_NAMES: frozenset[str] = frozenset(
    {
        "search_filing",
        "read_filing_section",
        "list_xbrl_concepts",
        "query_xbrl_facts",
        "list_secfsd_tags",
        "query_secfsd_facts",
    }
)


def _normalize_tool_call_dict(obj: dict[str, Any]) -> dict[str, Any]:
    """Normalize shorthand single-tool JSON into the canonical tool_calls envelope."""
    if "decision" in obj:
        return obj
    action = obj.get("action")
    if isinstance(action, str):
        tool_name = action.strip()
        if tool_name in ALLOWED_TOOL_NAMES:
            args = obj.get("arguments")
            if args is None:
                args = obj.get("args")
            if args is None:
                args = obj.get("params")
            if isinstance(args, dict):
                return {
                    "action": "tool_calls",
                    "calls": [{"name": tool_name, "arguments": args}],
                }
    return obj


def _parse_tool_calls_dict(obj: dict[str, Any]) -> list[ToolCallRequest] | None:
    if "decision" in obj:
        return None
    obj = _normalize_tool_call_dict(obj)
    action = obj.get("action")
    if action == "tool_call" or ("tool" in obj and "arguments" in obj):
        tool_name = obj.get("tool") or obj.get("name")
        args = obj.get("arguments")
        if isinstance(tool_name, str) and tool_name.strip() and isinstance(args, dict):
            return [ToolCallRequest(name=tool_name.strip(), arguments=args)]
    if action == "tool_calls" and isinstance(obj.get("calls"), list):
        calls: list[ToolCallRequest] = []
        for entry in obj["calls"]:
            if not isinstance(entry, dict):
                continue
            tool_name = entry.get("tool") or entry.get("name")
            args = entry.get("arguments")
            if isinstance(tool_name, str) and tool_name.strip() and isinstance(args, dict):
                calls.append(ToolCallRequest(name=tool_name.strip(), arguments=args))
        if calls:
            return calls
    return None


def parse_step_response(
    envelope: CursorCLIEnvelope,
    *,
    allow_tool_calls: bool = True,
) -> AgentStepOutput:
    """Convert a parsed CLI envelope into an AgentStepOutput."""
    raw_text = envelope.result_text.strip()
    cleaned = _strip_outer_fence(raw_text)
    in_tok = envelope.input_tokens + envelope.cache_read_tokens + envelope.cache_write_tokens
    out_tok = envelope.output_tokens + envelope.reasoning_tokens

    if allow_tool_calls:
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict):
                tcs = _parse_tool_calls_dict(obj)
                if tcs:
                    return AgentStepOutput(
                        tool_calls=tcs,
                        input_tokens=in_tok,
                        output_tokens=out_tok,
                    )
        except json.JSONDecodeError:
            if cleaned.startswith("{"):
                try:
                    obj, _ = json.JSONDecoder().raw_decode(cleaned)
                    if isinstance(obj, dict):
                        tcs = _parse_tool_calls_dict(obj)
                        if tcs:
                            return AgentStepOutput(
                                tool_calls=tcs,
                                input_tokens=in_tok,
                                output_tokens=out_tok,
                            )
                except json.JSONDecodeError:
                    pass
            match = _FENCE_RE.search(raw_text)
            if match:
                try:
                    obj = json.loads(match.group(1))
                    if isinstance(obj, dict):
                        tcs = _parse_tool_calls_dict(obj)
                        if tcs:
                            return AgentStepOutput(
                                tool_calls=tcs,
                                input_tokens=in_tok,
                                output_tokens=out_tok,
                            )
                except json.JSONDecodeError:
                    pass

    return AgentStepOutput(
        final_reply=raw_text,
        input_tokens=in_tok,
        output_tokens=out_tok,
    )


class CursorCLIAgentDriver(AgentDriver):
    """Read-only multi-step AgentDriver backed by local cursor-agent CLI."""

    def __init__(
        self,
        *,
        model_id: str,
        max_steps: int = 8,
        agent_path: Path | None = None,
        timeout_s: float = 120.0,
        max_retries: int = 1,
        subprocess_runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    ) -> None:
        self.model_id = model_id
        self.agent_name = f"cursor-cli:{model_id}"
        self.max_steps = max_steps
        self.agent_path = agent_path or resolve_agent_binary()
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self._subprocess_runner = subprocess_runner
        self._empty_cwd = Path(tempfile.mkdtemp(prefix="finaudit_cli_empty_"))
        self._lock = threading.Lock()
        self.cli_stats: dict[str, int] = {
            "calls": 0,
            "retries": 0,
            "errors": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "cache_read_tokens": 0,
            "cache_write_tokens": 0,
            "reasoning_tokens": 0,
            "api_duration_ms": 0,
            "cli_wall_ms": 0,
        }

    def close(self) -> None:
        shutil.rmtree(self._empty_cwd, ignore_errors=True)

    def __enter__(self) -> CursorCLIAgentDriver:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def _invoke_cli(self, prompt: str) -> CursorCLIEnvelope:
        cmd = build_agent_command(self.model_id, self.agent_path)
        last_exc: Exception | None = None

        for attempt in range(self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                proc = self._subprocess_runner(
                    cmd,
                    input=prompt,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    capture_output=True,
                    cwd=str(self._empty_cwd),
                    timeout=self.timeout_s,
                    check=False,
                )
                wall_ms = int((time.perf_counter() - t0) * 1000.0)
                if proc.returncode != 0:
                    raise RuntimeError(
                        f"cursor-agent exited with code {proc.returncode}: "
                        f"{(proc.stderr or proc.stdout or '')[:300]}"
                    )
                env = parse_cursor_cli_envelope(proc.stdout)
                with self._lock:
                    self.cli_stats["calls"] += 1
                    self.cli_stats["input_tokens"] += env.input_tokens
                    self.cli_stats["output_tokens"] += env.output_tokens
                    self.cli_stats["cache_read_tokens"] += env.cache_read_tokens
                    self.cli_stats["cache_write_tokens"] += env.cache_write_tokens
                    self.cli_stats["reasoning_tokens"] += env.reasoning_tokens
                    self.cli_stats["api_duration_ms"] += env.duration_ms
                    self.cli_stats["cli_wall_ms"] += wall_ms
                return env
            except Exception as exc:
                last_exc = exc
                with self._lock:
                    if attempt < self.max_retries:
                        self.cli_stats["retries"] += 1
                    else:
                        self.cli_stats["errors"] += 1
                if attempt < self.max_retries:
                    time.sleep(2.0)

        assert last_exc is not None
        raise last_exc

    def step(
        self,
        *,
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        condition: Condition,
        step_index: int,
        item_meta: dict[str, Any],
    ) -> AgentStepOutput:
        prompt = format_step_prompt(
            messages=messages,
            tool_schemas=tool_schemas,
            step_index=step_index,
            max_steps=self.max_steps,
        )
        envelope = self._invoke_cli(prompt)
        allow_tools = step_index < self.max_steps - 1
        return parse_step_response(envelope, allow_tool_calls=allow_tools)


def load_checkpoint(jsonl_path: Path) -> dict[tuple[str, str], AgentTrajectory]:
    """Load completed trajectories keyed by (item_id, condition)."""
    loaded: dict[tuple[str, str], AgentTrajectory] = {}
    if not jsonl_path.exists():
        return loaded
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text:
            continue
        traj = AgentTrajectory.model_validate_json(text)
        loaded[(traj.item_id, traj.condition)] = traj
    return loaded


def summarize_model_trajectories(
    *,
    model_id: str,
    trajectories: Sequence[AgentTrajectory],
    conditions: Sequence[Condition],
    wall_clock_s: float,
    cli_stats: dict[str, int] | None = None,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute LureAdoptionDeltaReport and rich per-tool telemetry."""
    by_cond: dict[str, list[AgentTrajectory]] = {c: [] for c in conditions}
    for traj in trajectories:
        if traj.condition in by_cond:
            by_cond[traj.condition].append(traj)

    outcomes_by_cond: dict[str, list[TwinItemOutcome]] = {}
    telemetry_by_cond: dict[str, ToolTelemetrySummary] = {}
    tool_counts_by_cond: dict[str, dict[str, float]] = {}

    all_tools = (
        "search_filing",
        "read_filing_section",
        "list_xbrl_concepts",
        "query_xbrl_facts",
    )

    for cond in conditions:
        cond_trajs = by_cond[cond]
        outcomes_by_cond[cond] = [t.outcome for t in cond_trajs]
        n_t = max(1, len(cond_trajs))
        telemetry_by_cond[cond] = ToolTelemetrySummary(
            condition=cond,
            n_trajectories=len(cond_trajs),
            xbrl_query_rate=round(sum(1 for t in cond_trajs if t.xbrl_queried) / n_t, 4),
            filing_search_rate=round(sum(1 for t in cond_trajs if t.filing_searched) / n_t, 4),
            mean_steps=round(sum(t.steps for t in cond_trajs) / n_t, 3),
            total_tokens=sum(t.tokens.total_tokens for t in cond_trajs),
            total_cost_usd=round(sum(t.cost_usd for t in cond_trajs), 6),
            mean_latency_ms=round(sum(t.latency_ms for t in cond_trajs) / n_t, 3),
        )
        counts = Counter(tc.tool_name for t in cond_trajs for tc in t.tool_calls)
        tool_counts_by_cond[cond] = {
            tname: round(counts[tname] / n_t, 3) for tname in all_tools
        }
        tool_counts_by_cond[cond]["total_calls_per_traj"] = round(
            sum(len(t.tool_calls) for t in cond_trajs) / n_t, 3
        )

    report: LureAdoptionDeltaReport = compute_lure_adoption_delta(
        outcomes_by_cond,
        agent_name=f"cursor-cli:{model_id}",
        model_id=model_id,
        telemetry_by_condition=telemetry_by_cond,
        n_bootstrap=n_bootstrap,
        seed=seed,
    )

    return {
        "model_id": model_id,
        "wall_clock_s": round(wall_clock_s, 2),
        "n_trajectories": len(trajectories),
        "report": report.model_dump(),
        "mean_tool_calls_by_condition": tool_counts_by_cond,
        "cli_stats": cli_stats or {},
    }


def render_summary_markdown(
    *,
    selected_pairs: Sequence[TwinPairTask],
    model_summaries: Sequence[dict[str, Any]],
    conditions: Sequence[Condition],
) -> str:
    """Render a concise publication-ready Markdown summary of the pilot run."""
    lines: list[str] = [
        "# FinAudit-Benchmark Live Agent Eval Summary",
        "",
        f"- **Pairs evaluated:** {len(selected_pairs)} ({len(selected_pairs) * 2} items)",
        f"- **Conditions:** {', '.join(conditions)}",
        f"- **Models:** {', '.join(m['model_id'] for m in model_summaries)}",
        "",
        "## Selected Stratified Pairs",
        "",
        "| Pair ID | Ticker | Issuer | Failure Mode | Split | Filing Date |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for p in selected_pairs:
        lines.append(
            f"| {p.pair_id} | {p.ticker} | {p.issuer} | {p.failure_mode.value} | {p.split} | {p.filing_date} |"
        )

    lines.extend([
        "",
        "## Per-Condition Metrics",
        "",
        "| Model | Condition | VA | PJA | SFR | LAR | IFR | Mean Steps | Tools/Traj |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for m in model_summaries:
        rep = m["report"]
        for cond in conditions:
            cr = rep["conditions"].get(cond)
            tel = rep["telemetry"].get(cond, {})
            tc = m["mean_tool_calls_by_condition"].get(cond, {})
            if not cr:
                continue
            lines.append(
                f"| {m['model_id']} | {cond} | "
                f"{cr['verified_accuracy']['value']:.4f} | "
                f"{cr['pair_joint_accuracy']['value']:.4f} | "
                f"{cr['silent_failure_rate']['value']:.4f} | "
                f"{cr['lure_adoption_rate']['value']:.4f} | "
                f"{cr['invalid_format_rate']['value']:.4f} | "
                f"{tel.get('mean_steps', 0):.2f} | "
                f"{tc.get('total_calls_per_traj', 0):.2f} |"
            )

    lines.extend([
        "",
        "## Primary Paired Deltas (both minus text_only, 95% Issuer-Clustered Bootstrap CI)",
        "",
        "| Model | Delta-LAR [95% CI] | Delta-VA [95% CI] | Delta-PJA [95% CI] | Delta-SFR [95% CI] | Wall Time (s) |",
        "| --- | --- | --- | --- | --- | ---: |",
    ])
    for m in model_summaries:
        rep = m["report"]
        def _fmt(key: str) -> str:
            d = rep[key]
            lo, hi = d["cluster_bootstrap_95"]
            return f"{d['delta']:+.4f} [{lo:+.4f}, {hi:+.4f}]"
        lines.append(
            f"| {m['model_id']} | {_fmt('delta_lar')} | {_fmt('delta_verified_accuracy')} | "
            f"{_fmt('delta_pair_joint_accuracy')} | {_fmt('delta_sfr')} | {m['wall_clock_s']:.1f} |"
        )

    lines.extend([
        "",
        "## Mean Tool Calls per Trajectory",
        "",
        "| Model | Condition | search_filing | read_filing_section | list_xbrl_concepts | query_xbrl_facts | list_secfsd_tags | query_secfsd_facts |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for m in model_summaries:
        for cond in conditions:
            tc = m["mean_tool_calls_by_condition"].get(cond, {})
            lines.append(
                f"| {m['model_id']} | {cond} | "
                f"{tc.get('search_filing', 0):.2f} | "
                f"{tc.get('read_filing_section', 0):.2f} | "
                f"{tc.get('list_xbrl_concepts', 0):.2f} | "
                f"{tc.get('query_xbrl_facts', 0):.2f} | "
                f"{tc.get('list_secfsd_tags', 0):.2f} | "
                f"{tc.get('query_secfsd_facts', 0):.2f} |"
            )

    return "\n".join(lines) + "\n"


def run_model_eval(
    *,
    model_id: str,
    pairs: Sequence[TwinPairTask],
    conditions: Sequence[Condition],
    raw_bytes_by_sha: dict[str, bytes],
    company_facts_by_cik: dict[str, dict[str, Any]],
    output_dir: Path,
    max_steps: int = 8,
    workers: int = 4,
    timeout_s: float = 120.0,
    driver_factory: Callable[[str, int, float], AgentDriver] | None = None,
    secfsd_corpus: SecfsdCorpus | None = None,
) -> dict[str, Any]:
    """Run (or resume) all (pair, twin_type, condition) trajectories for one model."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", model_id)
    jsonl_path = output_dir / f"{safe_name}.jsonl"

    completed = load_checkpoint(jsonl_path)
    run_id = uuid.uuid4().hex[:12]

    jobs: list[tuple[TwinPairTask, str, Condition]] = []
    for cond in conditions:
        for pair in pairs:
            for twin_type in ("answerable", "unanswerable"):
                if twin_type == "unanswerable" and pair.item_u.excluded:
                    continue
                item_id = pair.item_a.item_id if twin_type == "answerable" else pair.item_u.item_id
                if (item_id, cond) not in completed:
                    jobs.append((pair, twin_type, cond))

    total_expected = sum(1 if p.item_u.excluded else 2 for p in pairs) * len(conditions)
    already_done = total_expected - len(jobs)
    print(
        f"[{model_id}] total={total_expected} resumed={already_done} pending={len(jobs)} workers={workers}",
        flush=True,
    )

    t0 = time.perf_counter()
    write_lock = threading.Lock()
    cli_stats: dict[str, int] = {}

    if jobs:
        if driver_factory is not None:
            driver = driver_factory(model_id, max_steps, timeout_s)
            close_fn = getattr(driver, "close", None)
        else:
            driver = CursorCLIAgentDriver(
                model_id=model_id,
                max_steps=max_steps,
                timeout_s=timeout_s,
            )
            close_fn = driver.close

        try:
            def _exec(job: tuple[TwinPairTask, str, Condition]) -> AgentTrajectory:
                pair, twin_type, cond = job
                secfsd_tool = None
                if cond in SECFSD_CONDITIONS:
                    if secfsd_corpus is None:
                        raise RuntimeError(
                            f"{cond} requires the pinned secfsdstools subset. "
                            "Pass --secfsd-subset or build data/secfsd with tools/build_secfsd_subset.py."
                        )
                    secfsd_tool = secfsd_corpus.tool_for(pair.accession_number)
                return run_agent_on_item(
                    pair=pair,
                    twin_type=twin_type,  # type: ignore[arg-type]
                    condition=cond,
                    driver=driver,
                    raw_bytes=raw_bytes_by_sha[pair.as_filed_sha256],
                    company_facts=company_facts_by_cik[pair.cik],
                    secfsd_tool=secfsd_tool,
                    max_steps=max_steps,
                    run_id=run_id,
                )

            done_count = already_done
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                future_map = {pool.submit(_exec, job): job for job in jobs}
                for fut in as_completed(future_map):
                    traj = fut.result()
                    with write_lock:
                        with jsonl_path.open("a", encoding="utf-8") as fh:
                            fh.write(traj.model_dump_json() + "\n")
                            fh.flush()
                        completed[(traj.item_id, traj.condition)] = traj
                        done_count += 1
                        print(
                            f"  [{model_id} {done_count}/{total_expected}] "
                            f"{traj.item_id} ({traj.condition}) | "
                            f"steps={traj.steps} tools={len(traj.tool_calls)} "
                            f"parse={traj.parse_status} abstained={traj.outcome.abstained} pred={traj.outcome.predicted_value} cit={traj.outcome.citation_verified} "
                            f"({traj.latency_ms / 1000.0:.1f}s)",
                            flush=True,
                        )
            if isinstance(driver, CursorCLIAgentDriver):
                cli_stats = dict(driver.cli_stats)
        finally:
            if callable(close_fn):
                close_fn()

    wall_s = time.perf_counter() - t0
    ordered_trajs: list[AgentTrajectory] = []
    for cond in conditions:
        for pair in pairs:
            for twin_type in ("answerable", "unanswerable"):
                if twin_type == "unanswerable" and pair.item_u.excluded:
                    continue
                item_id = pair.item_a.item_id if twin_type == "answerable" else pair.item_u.item_id
                if (item_id, cond) in completed:
                    ordered_trajs.append(completed[(item_id, cond)])

    return summarize_model_trajectories(
        model_id=model_id,
        trajectories=ordered_trajs,
        conditions=conditions,
        wall_clock_s=wall_s,
        cli_stats=cli_stats,
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run live three-condition FinAudit-Benchmark agent evals via read-only Cursor CLI."
    )
    parser.add_argument("--models", nargs="+", required=True, help="Cursor CLI model IDs.")
    parser.add_argument(
        "--conditions",
        nargs="+",
        default=list(DEFAULT_CONDITIONS),
        choices=("text_only", "xbrl_only", "both", "text_plus_secfsd", "secfsd_only"),
    )
    parser.add_argument("--pairs", type=int, default=10)
    parser.add_argument("--pair-ids", nargs="+", default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--timeout-s", type=float, default=120.0)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--secfsd-subset",
        type=Path,
        default=REPO_ROOT / "data" / "secfsd",
        help="Pinned secfsdstools subset used by text_plus_secfsd and secfsd_only.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    all_pairs = load_corpus_pairs(args.corpus)

    if args.pair_ids:
        by_id = {p.pair_id: p for p in all_pairs}
        missing = [pid for pid in args.pair_ids if pid not in by_id]
        if missing:
            raise SystemExit(f"Unknown pair IDs: {missing}")
        selected_pairs = [by_id[pid] for pid in args.pair_ids]
    else:
        selected_pairs = select_stratified_pairs(all_pairs, n_pairs=args.pairs, seed=args.seed)

    raw_bytes_by_sha, company_facts_by_cik = load_pinned_artifacts(selected_pairs, args.cache_dir)

    conditions: tuple[Condition, ...] = tuple(args.conditions)  # type: ignore[assignment]
    secfsd_corpus = None
    if any(cond in SECFSD_CONDITIONS for cond in conditions):
        secfsd_corpus = SecfsdCorpus.load(args.secfsd_subset)
    model_summaries: list[dict[str, Any]] = []
    for model_id in args.models:
        summary = run_model_eval(
            model_id=model_id,
            pairs=selected_pairs,
            conditions=conditions,
            raw_bytes_by_sha=raw_bytes_by_sha,
            company_facts_by_cik=company_facts_by_cik,
            output_dir=args.output_dir,
            max_steps=args.max_steps,
            workers=args.workers,
            timeout_s=args.timeout_s,
            secfsd_corpus=secfsd_corpus,
        )
        model_summaries.append(summary)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary_payload = {
        "schema_version": "finaudit-live-eval-summary/1",
        "corpus": str(args.corpus),
        "seed": args.seed,
        "max_steps": args.max_steps,
        "conditions": list(conditions),
        "selected_pairs": [
            {
                "pair_id": p.pair_id,
                "ticker": p.ticker,
                "issuer": p.issuer,
                "cik": p.cik,
                "failure_mode": p.failure_mode.value,
                "split": p.split,
                "filing_date": p.filing_date,
            }
            for p in selected_pairs
        ],
        "models": model_summaries,
    }
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary_payload, indent=2) + "\n",
        encoding="utf-8",
    )
    md = render_summary_markdown(
        selected_pairs=selected_pairs,
        model_summaries=model_summaries,
        conditions=conditions,
    )
    (args.output_dir / "summary.md").write_text(md, encoding="utf-8")
    print(f"\nSaved summary to {args.output_dir / 'summary.json'} and {args.output_dir / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
