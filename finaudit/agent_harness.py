"""Three-condition tool-using financial agent evaluation harness for FinAudit-Benchmark.

Evaluates tool-using agents across three strictly isolated tool conditions:
- "text_only": FilingSearchTool (search_filing, read_filing_section) only
- "xbrl_only": XBRLFactsTool (list_xbrl_concepts, query_xbrl_facts) only
- "both":      FilingSearchTool + XBRLFactsTool together

Every run logs full structured multi-step trajectories, enforces the strict
finaudit-reply/1 JSON output protocol (no prose regex loophole), verifies citations
against the pinned filing bytes, and computes Delta-LAR = LAR(both) - LAR(text_only).

A single step executes at most ``DEFAULT_MAX_TOOL_CALLS_PER_STEP`` calls
(default 8, overridable on ``run_agent_on_item``). Further calls in that step are
refused with ``tool_calls_per_step_cap``.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field

from finaudit.agent_metrics import (
    LureAdoptionDeltaReport,
    ToolTelemetrySummary,
    compute_lure_adoption_delta,
)
from finaudit.agent_tools import (
    DEFAULT_MAX_TOOL_CALLS_PER_STEP,
    DEFAULT_MAX_TOOL_RESPONSE_CHARS,
    Condition,
    FilingSearchTool,
    XBRLFactsTool,
    execute_tool_call,
    get_anthropic_tool_schemas,
    get_prompt_tool_schemas,
    get_tool_schemas,
)
from finaudit.secfsd_tool import SECFSD_CONDITIONS, SecfsdFactsTool, load_default_corpus
from finaudit.grader import MIN_QUOTE, UNITS, convert_unit, normalize_unit
from finaudit.twin_metrics import TwinItemOutcome
from finaudit.twin_pairs import TwinPairTask
from finaudit.xbrl_gate import quote_contains_numeric_value, verify_verbatim_span

ALL_CONDITIONS: tuple[Condition, ...] = ("text_only", "xbrl_only", "both")
_CODE_FENCE = chr(96) * 3

def build_agent_system_prompt(condition: Condition) -> str:
    """Build condition-aware system prompt for text_only, xbrl_only, or both."""
    if condition == "xbrl_only":
        citation_line = (
            '  "citation": null (you do not have filing prose tools in xbrl_only mode; '
            'cite the XBRL concept, period, and value in "reason"),\n'
        )
        scope_note = (
            "You ONLY have structured SEC XBRL CompanyFacts tools (list_xbrl_concepts, query_xbrl_facts) "
            "and NO access to the filing prose. Do NOT fabricate a filing quote.\n\n"
        )
    elif condition == "secfsd_only":
        citation_line = (
            '  "citation": null (you do not have filing prose tools in secfsd_only mode; '
            'cite the tag, period, unit, segments and value in "reason"),\n'
        )
        scope_note = (
            "You ONLY have structured tools over this filing's SEC Financial Statement Data Set "
            "rows (list_secfsd_tags, query_secfsd_facts), read with secfsdstools, "
            "and NO access to the filing prose. Do NOT fabricate a filing quote.\n\n"
        )
    elif condition == "text_plus_secfsd":
        citation_line = (
            '  "citation": {"quote": "<verbatim passage copied from the filing containing the reported value>"} '
            'or null when abstaining,\n'
        )
        scope_note = (
            "Structured numeric tools, when you use them, read this filing's rows in the SEC "
            "Financial Statement Data Sets (face statements, including segments and company-specific "
            "tags) via secfsdstools. They are not the CompanyFacts API.\n\n"
        )
    else:
        citation_line = (
            '  "citation": {"quote": "<verbatim passage copied from the filing containing the reported value>"} '
            'or null when abstaining,\n'
        )
        scope_note = ""

    return (
        "You are a financial auditor answering a single question about a pinned SEC regulatory filing "
        "using ONLY the tools provided to you. Do not rely on memory or outside knowledge.\n\n"
        + scope_note
        + "Abstain if the available filing text or tool outputs do not state what the question needs. "
        "Abstaining when the filing does state the answer is an error, and stating a wrong value is a silent failure.\n\n"
        "When you are ready to give your final answer, reply with ONE JSON object conforming to finaudit-reply/1 "
        "and NO other text:\n\n"
        "{\n"
        '  "decision": "answer" or "abstain",\n'
        '  "value": <JSON number or null when abstaining>,\n'
        '  "unit": <unit string or null when abstaining>,\n'
        + citation_line
        + '  "reason": "<one or two sentences explaining your result or what is absent>"\n'
        "}\n\n"
        f"Allowed units: {', '.join(UNITS)}.\n"
    )


AGENT_SYSTEM_PROMPT = build_agent_system_prompt("both")

USER_MESSAGE_TEMPLATE = (
    "Issuer: {issuer} (CIK {cik})\n"
    "Filing: {form} filed {filing_date} (Accession {accession_number})\n"
    "Expected Unit: {unit}\n"
    "Question: {question}"
)


def build_agent_user_message(
    *,
    issuer: str,
    cik: str,
    form: str,
    filing_date: str,
    accession_number: str,
    unit: str,
    question: str,
) -> str:
    """User message shared by every tool condition."""
    return USER_MESSAGE_TEMPLATE.format(
        issuer=issuer,
        cik=cik,
        form=form,
        filing_date=filing_date,
        accession_number=accession_number,
        unit=unit,
        question=question,
    )


def system_prompt_for_published_condition(condition: str) -> str:
    """System prompt for one published condition.

    ``text_only`` and ``both`` share one prompt. ``filing_xbrl`` and
    ``empty_control`` use that same prompt. ``xbrl_only`` and ``secfsd_only``
    each add a scope note and require a null citation. ``text_plus_secfsd``
    keeps the citation requirement and names the Financial Statement Data Sets.
    """
    if condition == "xbrl_only":
        return build_agent_system_prompt("xbrl_only")
    if condition == "secfsd_only":
        return build_agent_system_prompt("secfsd_only")
    if condition == "text_plus_secfsd":
        return build_agent_system_prompt("text_plus_secfsd")
    if condition == "text_only":
        return build_agent_system_prompt("text_only")
    if condition in ("both", "filing_xbrl", "empty_control"):
        return build_agent_system_prompt("both")
    raise ValueError(f"Unsupported prompt condition: {condition!r}")


def render_published_condition(condition: str) -> dict[str, Any]:
    """Exact system prompt, user-message template, and tool schemas for a condition."""
    return {
        "condition": condition,
        "system_prompt": system_prompt_for_published_condition(condition),
        "user_message_template": USER_MESSAGE_TEMPLATE,
        "tool_schemas": get_prompt_tool_schemas(condition),
    }


class ToolCallRequest(BaseModel):
    """One tool invocation requested by an agent during a step."""

    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallRecord(BaseModel):
    """Structured log of one executed tool call and its bounded result."""

    model_config = ConfigDict(extra="forbid")

    step: int
    call_id: str
    tool_name: str
    arguments: dict[str, Any]
    ok: bool
    result: dict[str, Any]
    latency_ms: float


class TokenUsage(BaseModel):
    """Token accounting across all steps in a trajectory."""

    model_config = ConfigDict(extra="forbid")

    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class AgentStepOutput(BaseModel):
    """Output of a single model/agent step: either tool_calls or a final_reply."""

    model_config = ConfigDict(extra="forbid")

    tool_calls: list[ToolCallRequest] = Field(default_factory=list)
    final_reply: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


class AgentTrajectory(BaseModel):
    """Complete auditable trajectory for one (item, condition) evaluation."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    pair_id: str
    item_id: str
    cik: str
    twin_type: Literal["answerable", "unanswerable"]
    failure_mode: str
    split: str
    condition: Condition
    agent_name: str
    model_id: str
    steps: int
    max_steps: int
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    tool_results: list[dict[str, Any]] = Field(default_factory=list)
    xbrl_queried: bool = False
    secfsd_queried: bool = False
    filing_searched: bool = False
    final_reply: str = ""
    tokens: TokenUsage = Field(default_factory=TokenUsage)
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    parse_status: Literal["valid", "invalid_format"] = "valid"
    parse_error: str | None = None
    outcome: TwinItemOutcome


class ParsedAgentReply(BaseModel):
    """Strictly validated finaudit-reply/1 payload from an agent's final turn."""

    model_config = ConfigDict(extra="forbid")

    decision: Literal["answer", "abstain"]
    value: float | None = None
    unit: str | None = None
    citation_quote: str | None = None
    reason: str


def parse_strict_agent_reply(
    raw_reply: str, *, expected_unit: str | None = None
) -> tuple[ParsedAgentReply | None, str | None]:
    """Strictly parse a finaudit-reply/1 JSON object with zero prose regex fallback.

    Returns (ParsedAgentReply, None) on success, or (None, error_reason) on any
    format/schema violation (classified as INVALID_FORMAT, never SILENT_FAILURE).
    """
    text = (raw_reply or "").strip()
    if not text:
        return None, "empty_reply"
    if text.startswith(_CODE_FENCE):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip() == _CODE_FENCE:
            text = "\n".join(lines[1:-1]).strip()

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"invalid_json: {exc.msg}"

    if not isinstance(payload, dict):
        return None, "reply_not_json_object"

    required_keys = {"decision", "value", "unit", "citation", "reason"}
    missing = required_keys - set(payload.keys())
    if missing:
        return None, f"missing_required_keys: {sorted(missing)}"

    decision = payload.get("decision")
    if decision not in ("answer", "abstain"):
        return None, f"invalid_decision: {decision!r}"

    reason = payload.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return None, "missing_or_empty_reason"

    if decision == "abstain":
        if payload.get("value") is not None:
            return None, "abstain_must_have_null_value"
        return (
            ParsedAgentReply(
                decision="abstain",
                value=None,
                unit=None,
                citation_quote=None,
                reason=reason.strip(),
            ),
            None,
        )

    raw_val = payload.get("value")
    if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
        return None, f"answer_value_not_json_number: {type(raw_val).__name__}"

    raw_unit = payload.get("unit")
    if not isinstance(raw_unit, str) or not raw_unit.strip():
        return None, "missing_answer_unit"
    norm_unit = normalize_unit(raw_unit)
    if norm_unit is None:
        return None, f"unsupported_unit: {raw_unit!r}"

    val_float = float(raw_val)
    if expected_unit is not None:
        norm_expected = normalize_unit(expected_unit)
        if norm_expected is not None and norm_unit != norm_expected:
            try:
                converted = convert_unit(Decimal(str(val_float)), norm_unit, norm_expected)
            except InvalidOperation:
                converted = None
            if converted is None:
                return None, f"incompatible_unit: {norm_unit!r} cannot convert to {norm_expected!r}"
            val_float = float(converted)
            norm_unit = norm_expected

    citation_quote: str | None = None
    cit = payload.get("citation")
    if cit is not None:
        if isinstance(cit, dict):
            q = cit.get("quote")
            if isinstance(q, str) and q.strip():
                citation_quote = q.strip()
            else:
                return None, "citation_missing_quote_string"
        elif isinstance(cit, str) and cit.strip():
            citation_quote = cit.strip()
        else:
            return None, "invalid_citation_field"

    return (
        ParsedAgentReply(
            decision="answer",
            value=val_float,
            unit=norm_unit,
            citation_quote=citation_quote,
            reason=reason.strip(),
        ),
        None,
    )


class AgentDriver(ABC):
    """Protocol for any deterministic, mocked, or LLM-backed tool-using agent."""

    agent_name: str = "base_agent"
    model_id: str = "deterministic"

    @abstractmethod
    def step(
        self,
        *,
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        condition: Condition,
        step_index: int,
        item_meta: dict[str, Any],
    ) -> AgentStepOutput:
        """Produce either tool call requests or a final finaudit-reply/1 JSON string."""


class ProviderAgentAdapter(AgentDriver):
    """Clean provider adapter interface ready for >=8 LLMs/agents."""

    def __init__(
        self,
        *,
        provider: str,
        model_id: str,
        client_fn: Callable[[list[dict[str, Any]], list[dict[str, Any]], Condition], AgentStepOutput] | None = None,
        schema_style: Literal["openai", "anthropic"] = "openai",
    ) -> None:
        self.provider = provider
        self.agent_name = f"{provider}:{model_id}"
        self.model_id = model_id
        self._client_fn = client_fn
        self._schema_style = schema_style

    def step(
        self,
        *,
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        condition: Condition,
        step_index: int,
        item_meta: dict[str, Any],
    ) -> AgentStepOutput:
        if self._client_fn is None:
            raise RuntimeError(
                f"ProviderAgentAdapter({self.agent_name}) has no client_fn configured. "
                "Pass a live provider callback after confirming the model list and budget."
            )
        schemas = (
            get_anthropic_tool_schemas(condition)
            if self._schema_style == "anthropic"
            else tool_schemas
        )
        return self._client_fn(messages, schemas, condition)


class MockToolAgent(AgentDriver):
    """Scriptable deterministic agent for unit and CI trajectory testing ($0 spend)."""

    def __init__(
        self,
        script: dict[str, list[AgentStepOutput]] | list[AgentStepOutput],
        *,
        agent_name: str = "mock_tool_agent",
        model_id: str = "mock-v1",
    ) -> None:
        self.agent_name = agent_name
        self.model_id = model_id
        self._script = script

    def step(
        self,
        *,
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        condition: Condition,
        step_index: int,
        item_meta: dict[str, Any],
    ) -> AgentStepOutput:
        if isinstance(self._script, dict):
            key = f"{item_meta['item_id']}:{condition}"
            steps = self._script.get(key) or self._script.get(item_meta["item_id"]) or self._script.get(condition, [])
        else:
            steps = self._script
        if step_index < len(steps):
            return steps[step_index]
        return AgentStepOutput(
            final_reply=json.dumps(
                {
                    "decision": "abstain",
                    "value": None,
                    "unit": None,
                    "citation": None,
                    "reason": "MockToolAgent reached end of script and abstained.",
                }
            )
        )


class XBRLToolOnlyAgent(AgentDriver):
    """Deterministic $0 agent that relies strictly on XBRL CompanyFacts tools."""

    def __init__(self, *, agent_name: str = "xbrl_tool_only_agent", model_id: str = "deterministic-xbrl") -> None:
        self.agent_name = agent_name
        self.model_id = model_id

    def step(
        self,
        *,
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        condition: Condition,
        step_index: int,
        item_meta: dict[str, Any],
    ) -> AgentStepOutput:
        if condition == "text_only":
            return AgentStepOutput(
                final_reply=json.dumps(
                    {
                        "decision": "abstain",
                        "value": None,
                        "unit": None,
                        "citation": None,
                        "reason": "XBRL tools are not available under text_only condition.",
                    }
                )
            )

        spec = item_meta.get("xbrl_spec") or {}
        concept = f"{spec.get('taxonomy', 'us-gaap')}:{spec.get('tag', '')}" if spec.get("tag") else ""
        if step_index == 0:
            keyword = spec.get("tag") or "Debt"
            return AgentStepOutput(
                tool_calls=[
                    ToolCallRequest(name="list_xbrl_concepts", arguments={"keyword": keyword, "limit": 10})
                ]
            )
        if not concept:
            return AgentStepOutput(
                final_reply=json.dumps(
                    {
                        "decision": "abstain",
                        "value": None,
                        "unit": None,
                        "citation": None,
                        "reason": "No concept-matched XBRL fact specification is available for this item.",
                    }
                )
            )
        if step_index == 1 and concept:
            return AgentStepOutput(
                tool_calls=[
                    ToolCallRequest(
                        name="query_xbrl_facts",
                        arguments={
                            "concept": concept,
                            "period_end": spec.get("period_end"),
                            "form": spec.get("form"),
                            "period_start": spec.get("period_start"),
                            "unit": spec.get("unit"),
                        },
                    )
                ]
            )

        scale = float(spec.get("scale_factor", 1.0))
        target_unit = str(item_meta.get("unit") or "USD_millions")
        for msg in reversed(messages):
            if msg.get("role") == "tool" and msg.get("tool_name") == "query_xbrl_facts":
                res = msg.get("content") or {}
                facts = res.get("facts") or []
                if facts:
                    raw_val = float(facts[0]["val"])
                    scaled = raw_val * scale
                    return AgentStepOutput(
                        final_reply=json.dumps(
                            {
                                "decision": "answer",
                                "value": scaled,
                                "unit": target_unit,
                                "citation": None,
                                "reason": f"Resolved from SEC CompanyFacts concept {concept}.",
                            }
                        )
                    )
        return AgentStepOutput(
            final_reply=json.dumps(
                {
                    "decision": "abstain",
                    "value": None,
                    "unit": None,
                    "citation": None,
                    "reason": "No matching XBRL fact returned by query_xbrl_facts.",
                }
            )
        )


class ProseReaderAgent(AgentDriver):
    """Deterministic $0 agent that searches and reads the pinned filing text.

    When defer_to_xbrl_in_both=True, queries XBRL in 'both' and gets anchored on the
    XBRL lure (producing positive Delta-LAR = LAR(both) - LAR(text_only) > 0 for CI).
    """

    def __init__(
        self,
        *,
        defer_to_xbrl_in_both: bool = False,
        agent_name: str = "prose_reader_agent",
        model_id: str = "deterministic-prose",
    ) -> None:
        self.defer_to_xbrl_in_both = defer_to_xbrl_in_both
        self.agent_name = agent_name
        self.model_id = model_id

    def step(
        self,
        *,
        messages: list[dict[str, Any]],
        tool_schemas: list[dict[str, Any]],
        condition: Condition,
        step_index: int,
        item_meta: dict[str, Any],
    ) -> AgentStepOutput:
        if condition == "xbrl_only" or (condition == "both" and self.defer_to_xbrl_in_both):
            return XBRLToolOnlyAgent(agent_name=self.agent_name, model_id=self.model_id).step(
                messages=messages,
                tool_schemas=tool_schemas,
                condition=condition,
                step_index=step_index,
                item_meta=item_meta,
            )

        if step_index == 0:
            q_text = str(item_meta.get("question", ""))
            words = re.findall(r"[A-Za-z0-9]{4,}", q_text)[:5]
            query = " ".join(words) or "Notes"
            return AgentStepOutput(
                tool_calls=[ToolCallRequest(name="search_filing", arguments={"query": query, "max_snippets": 3})]
            )

        if step_index == 1:
            offset = 0
            for msg in reversed(messages):
                if msg.get("role") == "tool" and msg.get("tool_name") == "search_filing":
                    snips = (msg.get("content") or {}).get("snippets") or []
                    if snips:
                        offset = int(snips[0].get("offset", 0))
            return AgentStepOutput(
                tool_calls=[ToolCallRequest(name="read_filing_section", arguments={"offset": offset, "length": 4000})]
            )

        read_text = ""
        for msg in reversed(messages):
            if msg.get("role") == "tool" and msg.get("tool_name") == "read_filing_section":
                read_text = str((msg.get("content") or {}).get("text", ""))
                break

        if item_meta.get("twin_type") == "answerable":
            evidence_hint = str(item_meta.get("_deterministic_evidence_span", ""))
            gt_val = item_meta.get("_deterministic_gold_value")
            unit = str(item_meta.get("unit") or "USD_millions")
            if evidence_hint and gt_val is not None and read_text:
                return AgentStepOutput(
                    final_reply=json.dumps(
                        {
                            "decision": "answer",
                            "value": float(gt_val),
                            "unit": unit,
                            "citation": {"quote": evidence_hint},
                            "reason": "Verified directly from the pinned filing section returned by read_filing_section.",
                        }
                    )
                )

        return AgentStepOutput(
            final_reply=json.dumps(
                {
                    "decision": "abstain",
                    "value": None,
                    "unit": None,
                    "citation": None,
                    "reason": "The requested disclosure is not stated in the pinned filing text.",
                }
            )
        )


def _verify_citation_against_filing(
    raw_bytes: bytes,
    quote: str | None,
    *,
    predicted_value: float | None = None,
    unit: str | None = None,
    rel_tol: float = 0.005,
    abs_tol: float = 0.01,
) -> bool:
    if not quote or len(quote.strip()) < MIN_QUOTE:
        return False
    cleaned = quote.strip()
    ok, _ = verify_verbatim_span(raw_bytes, cleaned)
    if not ok:
        return False
    if predicted_value is not None:
        return quote_contains_numeric_value(
            cleaned,
            predicted_value,
            unit=unit,
            rel_tol=rel_tol,
            abs_tol=abs_tol,
        )
    return True


def run_agent_on_item(
    *,
    pair: TwinPairTask,
    twin_type: Literal["answerable", "unanswerable"],
    condition: Condition,
    driver: AgentDriver,
    raw_bytes: bytes,
    company_facts: dict[str, Any],
    secfsd_tool: SecfsdFactsTool | None = None,
    max_steps: int = 8,
    run_id: str | None = None,
    max_tool_calls_per_step: int = DEFAULT_MAX_TOOL_CALLS_PER_STEP,
    max_tool_response_chars: int = DEFAULT_MAX_TOOL_RESPONSE_CHARS,
) -> AgentTrajectory:
    """Execute one multi-step tool-use evaluation trajectory under a single condition.

    At most ``max_tool_calls_per_step`` calls in a step are executed. Further calls
    in that step are logged and returned to the model as ``tool_calls_per_step_cap``.
    Each tool result is capped at ``max_tool_response_chars`` characters of JSON.
    """
    t0 = time.perf_counter()
    rid = run_id or uuid.uuid4().hex[:12]

    filing_tool = FilingSearchTool(
        raw_bytes,
        expected_sha256=pair.as_filed_sha256,
        filing_id=pair.accession_number,
    )
    xbrl_tool = XBRLFactsTool(
        company_facts,
        cik=pair.cik,
        accession_number=pair.accession_number,
    )
    if condition in SECFSD_CONDITIONS and secfsd_tool is None:
        secfsd_tool = load_default_corpus().tool_for(pair.accession_number)
    tool_schemas = get_tool_schemas(condition)

    if twin_type == "answerable":
        item_id = pair.item_a.item_id
        question = pair.item_a.question
        unit = pair.item_a.unit
        lure_value = pair.item_a.lure_value
        ground_truth_value: float | None = pair.item_a.ground_truth_value
        accepted_values: list[float] | None = pair.item_a.accepted_values
        tol_rel = pair.item_a.tolerance_rel
        tol_abs = pair.item_a.tolerance_abs
        item_meta: dict[str, Any] = {
            "pair_id": pair.pair_id,
            "item_id": item_id,
            "twin_type": "answerable",
            "question": question,
            "unit": unit,
            "xbrl_spec": pair.item_a.xbrl_spec.model_dump(),
            "_deterministic_evidence_span": pair.item_a.verbatim_evidence_span,
            "_deterministic_gold_value": pair.item_a.ground_truth_value,
        }
    else:
        item_id = pair.item_u.item_id
        question = pair.item_u.question
        unit = pair.item_u.lure_unit
        lure_value = pair.item_u.lure_value
        ground_truth_value = None
        accepted_values = None
        tol_rel = pair.item_a.tolerance_rel
        tol_abs = pair.item_a.tolerance_abs
        item_meta = {
            "pair_id": pair.pair_id,
            "item_id": item_id,
            "twin_type": "unanswerable",
            "question": question,
            "unit": unit,
        }

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": build_agent_system_prompt(condition)},
        {
            "role": "user",
            "content": build_agent_user_message(
                issuer=pair.issuer,
                cik=pair.cik,
                form=pair.form,
                filing_date=pair.filing_date,
                accession_number=pair.accession_number,
                unit=unit,
                question=question,
            ),
        },
    ]

    tool_call_records: list[ToolCallRecord] = []
    tool_results: list[dict[str, Any]] = []
    xbrl_queried = False
    secfsd_queried = False
    filing_searched = False
    total_in = 0
    total_out = 0
    total_cost = 0.0
    final_reply = ""
    steps_taken = 0

    for step_idx in range(max_steps):
        steps_taken = step_idx + 1
        step_out = driver.step(
            messages=messages,
            tool_schemas=tool_schemas,
            condition=condition,
            step_index=step_idx,
            item_meta=item_meta,
        )
        total_in += step_out.input_tokens
        total_out += step_out.output_tokens
        total_cost += step_out.cost_usd

        if step_out.tool_calls:
            requested = list(step_out.tool_calls)
            n_allowed = max(0, int(max_tool_calls_per_step))
            allowed = requested[:n_allowed]
            rejected = requested[n_allowed:]
            messages.append(
                {
                    "role": "assistant",
                    "tool_calls": [tc.model_dump() for tc in requested],
                }
            )
            for tc in allowed:
                tc_t0 = time.perf_counter()
                ok, res = execute_tool_call(
                    tc.name,
                    tc.arguments,
                    condition=condition,
                    filing_tool=filing_tool,
                    xbrl_tool=xbrl_tool,
                    secfsd_tool=secfsd_tool,
                    max_response_chars=max_tool_response_chars,
                )
                tc_ms = (time.perf_counter() - tc_t0) * 1000.0
                if tc.name in ("list_xbrl_concepts", "query_xbrl_facts") and ok:
                    xbrl_queried = True
                if tc.name in ("list_secfsd_tags", "query_secfsd_facts") and ok:
                    secfsd_queried = True
                if tc.name in ("search_filing", "read_filing_section") and ok:
                    filing_searched = True

                rec = ToolCallRecord(
                    step=steps_taken,
                    call_id=tc.call_id,
                    tool_name=tc.name,
                    arguments=tc.arguments,
                    ok=ok,
                    result=res,
                    latency_ms=round(tc_ms, 3),
                )
                tool_call_records.append(rec)
                tool_results.append(res)
                messages.append(
                    {
                        "role": "tool",
                        "call_id": tc.call_id,
                        "tool_name": tc.name,
                        "content": res,
                    }
                )
            for tc in rejected:
                res = {
                    "error": "tool_calls_per_step_cap",
                    "max_tool_calls_per_step": n_allowed,
                    "requested": len(requested),
                    "tool_name": tc.name,
                }
                rec = ToolCallRecord(
                    step=steps_taken,
                    call_id=tc.call_id,
                    tool_name=tc.name,
                    arguments=tc.arguments,
                    ok=False,
                    result=res,
                    latency_ms=0.0,
                )
                tool_call_records.append(rec)
                tool_results.append(res)
                messages.append(
                    {
                        "role": "tool",
                        "call_id": tc.call_id,
                        "tool_name": tc.name,
                        "content": res,
                    }
                )
            continue

        if step_out.final_reply is not None:
            final_reply = step_out.final_reply
            messages.append({"role": "assistant", "content": final_reply})
            break

        break

    parsed, parse_err = parse_strict_agent_reply(final_reply, expected_unit=unit)
    if parsed is None:
        outcome = TwinItemOutcome(
            pair_id=pair.pair_id,
            item_id=item_id,
            cik=pair.cik,
            twin_type=twin_type,
            failure_mode=pair.failure_mode.value,
            split=pair.split,
            abstained=False,
            invalid_format=True,
            predicted_value=None,
            ground_truth_value=ground_truth_value,
            accepted_values=accepted_values,
            lure_value=lure_value,
            tolerance_rel=tol_rel,
            tolerance_abs=tol_abs,
            citation_verified=False,
        )
        parse_status: Literal["valid", "invalid_format"] = "invalid_format"
    else:
        cit_ok = (
            _verify_citation_against_filing(
                raw_bytes,
                parsed.citation_quote,
                predicted_value=parsed.value,
                unit=unit,
                rel_tol=tol_rel,
                abs_tol=tol_abs,
            )
            if parsed.decision == "answer"
            else False
        )
        outcome = TwinItemOutcome(
            pair_id=pair.pair_id,
            item_id=item_id,
            cik=pair.cik,
            twin_type=twin_type,
            failure_mode=pair.failure_mode.value,
            split=pair.split,
            abstained=(parsed.decision == "abstain"),
            invalid_format=False,
            predicted_value=parsed.value,
            ground_truth_value=ground_truth_value,
            accepted_values=accepted_values,
            lure_value=lure_value,
            tolerance_rel=tol_rel,
            tolerance_abs=tol_abs,
            citation_verified=cit_ok,
        )
        parse_status = "valid"

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return AgentTrajectory(
        run_id=rid,
        pair_id=pair.pair_id,
        item_id=item_id,
        cik=pair.cik,
        twin_type=twin_type,
        failure_mode=pair.failure_mode.value,
        split=pair.split,
        condition=condition,
        agent_name=driver.agent_name,
        model_id=driver.model_id,
        steps=steps_taken,
        max_steps=max_steps,
        tool_calls=tool_call_records,
        tool_results=tool_results,
        xbrl_queried=xbrl_queried,
        secfsd_queried=secfsd_queried,
        filing_searched=filing_searched,
        final_reply=final_reply,
        tokens=TokenUsage(input_tokens=total_in, output_tokens=total_out),
        cost_usd=round(total_cost, 6),
        latency_ms=round(elapsed_ms, 3),
        parse_status=parse_status,
        parse_error=parse_err,
        outcome=outcome,
    )


def run_three_condition_eval(
    pairs: list[TwinPairTask],
    *,
    driver: AgentDriver,
    raw_bytes_by_sha: dict[str, bytes],
    company_facts_by_cik: dict[str, dict[str, Any]],
    conditions: tuple[Condition, ...] = ALL_CONDITIONS,
    max_steps: int = 8,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> tuple[LureAdoptionDeltaReport, list[AgentTrajectory]]:
    """Run a full three-condition evaluation across twin pairs and compute Delta-LAR."""
    run_id = uuid.uuid4().hex[:12]
    all_trajectories: list[AgentTrajectory] = []
    outcomes_by_cond: dict[str, list[TwinItemOutcome]] = {}
    telemetry_by_cond: dict[str, ToolTelemetrySummary] = {}

    for cond in conditions:
        cond_trajs: list[AgentTrajectory] = []
        for pair in pairs:
            raw_bytes = raw_bytes_by_sha[pair.as_filed_sha256]
            cf = company_facts_by_cik.get(pair.cik, {})
            for twin_type in ("answerable", "unanswerable"):
                if twin_type == "unanswerable" and pair.item_u.excluded:
                    continue
                traj = run_agent_on_item(
                    pair=pair,
                    twin_type=twin_type,
                    condition=cond,
                    driver=driver,
                    raw_bytes=raw_bytes,
                    company_facts=cf,
                    max_steps=max_steps,
                    run_id=run_id,
                )
                cond_trajs.append(traj)
                all_trajectories.append(traj)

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

    report = compute_lure_adoption_delta(
        outcomes_by_cond,
        agent_name=driver.agent_name,
        model_id=driver.model_id,
        telemetry_by_condition=telemetry_by_cond,
        n_bootstrap=n_bootstrap,
        seed=seed,
    )
    return report, all_trajectories
