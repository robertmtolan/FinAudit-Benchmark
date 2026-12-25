"""Route evidence selection separately from grading and account for actual API usage."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from math import fsum
from typing import Literal

from finaudit.adapters.inspect_task import SYSTEM_PROMPT, format_task_prompt
from finaudit.schema import BenchmarkTask, RoutingMode
from finaudit.stress import verify_scanner_quote


@dataclass(frozen=True)
class Price:
    provider: str
    input: float
    output: float
    cached_input: float


# USD per million tokens, standard text API (not batch, priority or tool charges).
# https://developers.openai.com/api/docs/models/  https://platform.claude.com/docs/en/about-claude/pricing
# https://docs.x.ai/developers/models — prefer the actual xAI charge when returned.
PRICING = {
    "gpt-4.1-mini": Price("openai", 0.40, 1.60, 0.10),
    "gpt-4.1": Price("openai", 2.00, 8.00, 0.50),
    "gpt-5-mini": Price("openai", 0.25, 2.00, 0.025),
    "gpt-5": Price("openai", 1.25, 10.00, 0.125),
    "gpt-5.6-sol-high": Price("openai", 1.75, 14.00, 0.175),
    "gpt-6.3-astra-high": Price("openai", 2.50, 15.00, 0.25),
    "claude-haiku-4-5": Price("anthropic", 1.00, 5.00, 0.10),
    "claude-haiku-5-5-thinking-high": Price("anthropic", 1.00, 5.00, 0.10),
    "claude-sonnet-4-5": Price("anthropic", 3.00, 15.00, 0.30),
    "claude-sonnet-4-6": Price("anthropic", 3.00, 15.00, 0.30),
    "claude-sonnet-5-thinking-high": Price("anthropic", 3.00, 15.00, 0.30),
    "claude-opus-5-6-max": Price("anthropic", 5.00, 25.00, 0.50),
    "grok-3-mini": Price("xai", 0.30, 0.50, 0.075),
    "grok-4": Price("xai", 3.00, 15.00, 0.75),
    "grok-4.7-medium": Price("xai", 3.00, 15.00, 0.75),
    "grok-4.7-xhigh": Price("xai", 3.00, 15.00, 0.75),
    "gemini-4-argon-high": Price("google", 2.00, 12.00, 0.20),
    "deepseek-v41-flash-1017-high": Price("deepseek", 0.14, 0.28, 0.014),
    "composer-2.5-fast": Price("cursor", 0.25, 1.00, 0.025),
    "kimi-k3-max": Price("moonshot", 0.60, 2.50, 0.15),
    "glm-5p3-max": Price("zhipu", 0.50, 2.00, 0.10),
    "muse-spark-1.3-high": Price("meta", 0.40, 1.60, 0.10),
    "aws-bedrock-ergo-1-0-medium": Price("amazon", 0.80, 3.20, 0.20),
}
DEFAULT_EXTRACTORS = {
    "openai": "gpt-4.1-mini",
    "anthropic": "claude-haiku-4-5",
    "xai": "grok-3-mini",
    "google": "deepseek-v41-flash-1017-high",
    "deepseek": "deepseek-v41-flash-1017-high",
    "cursor": "composer-2.5-fast",
    "moonshot": "deepseek-v41-flash-1017-high",
    "zhipu": "deepseek-v41-flash-1017-high",
    "meta": "deepseek-v41-flash-1017-high",
    "amazon": "deepseek-v41-flash-1017-high",
}
Stage = Literal["extraction", "audit"]


def price_for(model: str) -> Price:
    if model not in PRICING:
        raise ValueError(f"No standard token pricing for {model!r}; supply a priced model or export measured costs.")
    return PRICING[model]


@dataclass(frozen=True)
class StageUsage:
    stage: Stage
    model: str
    input_tokens: int  # includes cache hits
    output_tokens: int  # includes billable reasoning
    cached_input_tokens: int = 0
    cost_in_usd_ticks: int | None = None

    def __post_init__(self) -> None:
        provider = price_for(self.model).provider
        counts = [self.input_tokens, self.output_tokens, self.cached_input_tokens]
        if self.cost_in_usd_ticks is not None:
            if provider != "xai":
                raise ValueError("Only xAI reports billing ticks")
            counts.append(self.cost_in_usd_ticks)
        for count in counts:
            if type(count) is not int or count < 0:
                raise ValueError("Token counts and billing ticks must be nonnegative integers")
        if self.cached_input_tokens > self.input_tokens or not (self.input_tokens or self.output_tokens):
            raise ValueError("Inconsistent or empty token usage")

    @property
    def cost_usd(self) -> float:
        if self.cost_in_usd_ticks is not None:
            return self.cost_in_usd_ticks / 10_000_000_000
        rates = price_for(self.model)
        return (
            (self.input_tokens - self.cached_input_tokens) * rates.input
            + self.cached_input_tokens * rates.cached_input
            + self.output_tokens * rates.output
        ) / 1_000_000

    @classmethod
    def from_api(cls, stage: Stage, model: str, usage: dict) -> StageUsage:
        provider = price_for(model).provider
        if provider == "anthropic":
            cached = usage.get("cache_read_input_tokens", 0)
            if usage.get("cache_creation_input_tokens"):
                raise ValueError("Cache writes are not enabled for this harness")
            inputs, outputs = usage.get("input_tokens"), usage.get("output_tokens")
        else:
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
            inputs, outputs = usage.get("prompt_tokens"), usage.get("completion_tokens")
        if any(type(n) is not int or n < 0 for n in (inputs, outputs, cached)):
            raise ValueError(f"Missing or invalid token usage for {model}")
        if provider == "anthropic":
            inputs += cached  # Anthropic reports reads separately from uncached input.
        if provider == "xai":
            # Unlike OpenAI Chat Completions, xAI reports reasoning outside completion_tokens.
            reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
            if type(reasoning) is not int or reasoning < 0:
                raise ValueError("Invalid reasoning token count")
            outputs += reasoning
            return cls(stage, model, inputs, outputs, cached, usage.get("cost_in_usd_ticks"))
        return cls(stage, model, inputs, outputs, cached)


def calculate_cost(routing_mode: RoutingMode, tasks: Sequence[Sequence[StageUsage]]) -> dict:
    """Normalize only after summing every billed stage, including abstentions."""
    if not tasks or routing_mode not in ("full_context", "tiered_routed"):
        raise ValueError("Expected a routing mode and at least one audited task")
    expected = ["audit"] if routing_mode == "full_context" else ["extraction", "audit"]
    if any([s.stage for s in task] != expected for task in tasks):
        raise ValueError(f"{routing_mode} requires stages {expected} for every task")
    stages = []
    for group in zip(*tasks):
        if len({s.model for s in group}) != 1:
            raise ValueError("Stage model changed during run")
        stages.append({
            "stage": group[0].stage,
            "model": group[0].model,
            "rates_per_million_usd": asdict(price_for(group[0].model)),
            "input_tokens": sum(s.input_tokens for s in group),
            "cached_input_tokens": sum(s.cached_input_tokens for s in group),
            "output_tokens": sum(s.output_tokens for s in group),
            "cost_usd": fsum(s.cost_usd for s in group),
        })
    total = fsum(stage["cost_usd"] for stage in stages)
    return {
        "routing_mode": routing_mode,
        "n_tasks": len(tasks),
        "stages": stages,
        "total_cost_usd": total,
        "cost_per_1k_tasks_usd": round(total * 1000 / len(tasks), 8),
    }


EXTRACT_PROMPT = (
    "Select filing evidence only. Return a JSON array of integer chunk IDs. Keep all potentially "
    "relevant lines, including units, dates, headings, qualifiers and conflicting figures. "
    "Drop only irrelevant boilerplate. Do not calculate or answer. If uncertain, return []."
)


@dataclass(frozen=True)
class Route:
    provider: str
    model: str
    mode: RoutingMode
    extractor_model: str | None = None

    def __post_init__(self) -> None:
        audit = price_for(self.model)
        if audit.provider != self.provider:
            raise ValueError(f"{self.model} does not belong to {self.provider}")
        if self.mode == "full_context":
            if self.extractor_model:
                raise ValueError("--extractor-model requires tiered_routed")
        elif self.mode == "tiered_routed":
            extractor = price_for(self.extractor)
            if extractor.input >= audit.input or extractor.output >= audit.output:
                raise ValueError("Choose a lower-cost extractor")
        else:
            raise ValueError(f"Unknown routing mode: {self.mode}")

    @property
    def extractor(self) -> str:
        return self.extractor_model or DEFAULT_EXTRACTORS[self.provider]

    def run(self, task: BenchmarkTask, complete: Callable[[str, str, str], tuple[str, dict]]) -> tuple[str, list[StageUsage]]:
        stages = []
        context = task
        if self.mode == "tiered_routed":
            chunks = [
                ex.model_copy(update={"text": text})
                for ex in task.excerpts
                for text in re.split(r"\n+|(?<=\.)\s+|\s+\|\s+", ex.text) if text.strip()
            ]
            evidence = "\n".join(f"{i} [{ex.location}] {ex.text}" for i, ex in enumerate(chunks))
            selection, usage = complete(self.extractor, EXTRACT_PROMPT, f"{task.question}\n{evidence}")
            stages.append(StageUsage.from_api("extraction", self.extractor, usage))
            # Only pass original, ordered filing text to the auditor. Invalid selection
            # falls back to the complete excerpts; the extraction call still counts.
            try:
                ids = json.loads(selection)
            except json.JSONDecodeError:
                ids = []
            if isinstance(ids, list) and ids and all(type(i) is int and 0 <= i < len(chunks) for i in ids):
                source_corpus = "\n".join(ex.text for ex in task.excerpts)
                selected = [
                    i for i in sorted(set(ids))
                    if verify_scanner_quote(chunks[i].text, source_corpus).verified
                ]
                if selected and len(selected) < len(chunks):
                    context = task.model_copy(update={"excerpts": [chunks[i] for i in selected]})

        answer, usage = complete(self.model, SYSTEM_PROMPT, format_task_prompt(context))
        stages.append(StageUsage.from_api("audit", self.model, usage))
        return answer, stages
