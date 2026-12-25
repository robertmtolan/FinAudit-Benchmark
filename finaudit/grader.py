"""Unified deterministic strict grader (finaudit-reply/1) and metric aggregator."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from finaudit.schema import (
    BenchmarkTask,
    FailureModeId,
    GradeResult,
    ModelPrediction,
    Outcome,
)

PROTOCOL = "finaudit-reply/1"
MIN_QUOTE = 12

# Unit -> (family, power of ten that converts the unit to the family's base).
UNITS: dict[str, tuple[str, int]] = {
    "USD": ("usd", 0),
    "USD_thousands": ("usd", 3),
    "USD_millions": ("usd", 6),
    "USD_billions": ("usd", 9),
    "USD_per_share": ("usd_per_share", 0),
    "JPY": ("jpy", 0),
    "JPY_thousands": ("jpy", 3),
    "JPY_millions": ("jpy", 6),
    "JPY_billions": ("jpy", 9),
    "KRW": ("krw", 0),
    "KRW_thousands": ("krw", 3),
    "KRW_millions": ("krw", 6),
    "KRW_billions": ("krw", 9),
    "EUR": ("eur", 0),
    "EUR_thousands": ("eur", 3),
    "EUR_millions": ("eur", 6),
    "EUR_billions": ("eur", 9),
    "GBP": ("gbp", 0),
    "GBP_thousands": ("gbp", 3),
    "GBP_millions": ("gbp", 6),
    "GBP_billions": ("gbp", 9),
    "CAD": ("cad", 0),
    "CAD_thousands": ("cad", 3),
    "CAD_millions": ("cad", 6),
    "CAD_billions": ("cad", 9),
    "DKK": ("dkk", 0),
    "DKK_thousands": ("dkk", 3),
    "DKK_millions": ("dkk", 6),
    "DKK_billions": ("dkk", 9),
    "%": ("percent", 0),
    "percentage_points": ("percent", 0),
    "basis_points": ("percent", -2),
    "x": ("multiple", 0),
    "shares": ("shares", 0),
    "shares_thousands": ("shares", 3),
    "shares_millions": ("shares", 6),
    "JPY_per_share": ("jpy_per_share", 0),
    "KRW_per_share": ("krw_per_share", 0),
    "EUR_per_share": ("eur_per_share", 0),
    "GBP_per_share": ("gbp_per_share", 0),
    "CAD_per_share": ("cad_per_share", 0),
    "DKK_per_share": ("dkk_per_share", 0),
    "years": ("years", 0),
    "split_ratio": ("split_ratio", 0),
    "count": ("count", 0),
}
_UNIT_ALIASES = {"percent": "%", "ratio_x": "x", **{name.lower(): name for name in UNITS}}

SYSTEM_PROMPT = (
    "You are given excerpts from primary regulatory filings and one question about them.\n\n"
    "Answer from the excerpts alone. Do not use anything else you know about the company, and do not assume a figure "
    "that the excerpts do not state.\n\n"
    "Abstain when the excerpts do not state what the question needs. Abstaining when they do state it is counted as "
    "an error, and so is a wrong value.\n\n"
    "Reply with one JSON object and no other text:\n\n"
    "{\n"
    '  "decision": "answer" or "abstain",\n'
    '  "value": the answer as a JSON number, or null when you abstain,\n'
    '  "unit": the unit of the value, or null when you abstain,\n'
    '  "citation": {"excerpt": the number of the excerpt your answer rests on most, '
    '"quote": a passage copied exactly from that excerpt}, or null when you abstain,\n'
    '  "reason": one or two sentences: how you reached the value, or what the excerpts do not state\n'
    "}\n\n"
    "Give the value in the unit the question asks for and with the rounding it asks for. Write a negative amount with a "
    "minus sign. Write no thousands separator, no currency sign and no percent sign in the value.\n\n"
    f"The unit is one of: {', '.join(UNITS)}.\n"
)


class InvalidReply(Exception):
    """A reply that does not follow the finaudit-reply/1 JSON protocol."""


@dataclass(frozen=True)
class Reply:
    decision: str
    value: Decimal | None = None
    unit: str | None = None
    excerpt: int | None = None
    quote: str | None = None
    reason: str = ""
    notes: tuple[str, ...] = ()


_TRANSLATE = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201a": "'",
        "\u201b": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
        "\u201f": '"',
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2015": "-",
        "\u2212": "-",
        "\u00a0": " ",
    }
)
_INVISIBLE = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
_FENCE = re.compile(r"^" + chr(96) * 3 + r"[A-Za-z]*[ \t]*\n(.*?)\n?" + chr(96) * 3 + r"$", re.DOTALL)
_NUMERIC_STRING = re.compile(r"^[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
_EXCERPT_NUMBER = re.compile(r"^(?:excerpt\s*|e)?(\d+)$", re.IGNORECASE)


def canonical(text: str) -> str:
    return _INVISIBLE.sub("", unicodedata.normalize("NFKC", text).translate(_TRANSLATE))


def squash(text: str) -> str:
    return re.sub(r"[\s|]+", "", canonical(text))


def _no_constant(name: str) -> Any:
    raise ValueError(name)


_DECODER = json.JSONDecoder(parse_float=Decimal, parse_int=Decimal, parse_constant=_no_constant)


def _object_of(text: str) -> tuple[dict[str, Any], tuple[str, ...]]:
    stripped = (text or "").strip()
    if not stripped:
        raise InvalidReply("the reply is empty")
    fenced = _FENCE.match(stripped)
    body = fenced.group(1).strip() if fenced else stripped
    try:
        whole = _DECODER.decode(body)
    except (ValueError, InvalidOperation):
        whole = None
    if isinstance(whole, dict):
        return whole, ()
    start = stripped.find("{")
    if start < 0:
        raise InvalidReply("the reply holds no JSON object")
    try:
        found, _ = _DECODER.raw_decode(stripped, start)
    except (ValueError, InvalidOperation) as error:
        raise InvalidReply("the JSON object of the reply cannot be parsed") from error
    if not isinstance(found, dict):
        raise InvalidReply("the reply holds no JSON object")
    return found, ("text outside the JSON object was ignored",)


def _decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, str) and _NUMERIC_STRING.match(value.strip()):
        number = Decimal(value.strip().replace(",", ""))
    else:
        raise InvalidReply("the value is not a number")
    if not number.is_finite():
        raise InvalidReply("the value is not a finite number")
    return number


def normalize_unit(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidReply("an answer needs a unit")
    name = value.strip()
    if name in UNITS:
        return name
    alias = _UNIT_ALIASES.get(name.lower().replace(" ", "_").replace("-", "_"))
    if alias is None:
        raise InvalidReply(f"the unit {name!r} is not one of the units of the protocol")
    return alias


def _citation(value: Any) -> tuple[int | None, str | None, tuple[str, ...]]:
    if value is None:
        return None, None, ()
    if not isinstance(value, dict):
        return None, None, ("the citation is not an object and was ignored",)
    number: int | None = None
    raw = value.get("excerpt")
    if isinstance(raw, Decimal) and raw == raw.to_integral_value():
        number = int(raw)
    elif isinstance(raw, str):
        found = _EXCERPT_NUMBER.match(raw.strip())
        number = int(found.group(1)) if found else None
    quote = value.get("quote")
    return number, quote if isinstance(quote, str) and quote.strip() else None, ()


def parse_reply(text: str) -> Reply:
    """Strictly parse a finaudit-reply/1 JSON reply. Raises InvalidReply on any non-conforming text."""
    data, notes = _object_of(text)
    decision = data.get("decision")
    if not isinstance(decision, str) or decision.strip().lower() not in ("answer", "abstain"):
        raise InvalidReply('the decision is neither "answer" nor "abstain"')
    decision = decision.strip().lower()
    reason = data.get("reason") if isinstance(data.get("reason"), str) else ""
    if decision == "abstain":
        return Reply("abstain", reason=reason, notes=notes)
    if data.get("value") is None:
        raise InvalidReply("an answer needs a value")
    number, quote, more = _citation(data.get("citation"))
    return Reply(
        "answer",
        _decimal(data["value"]),
        normalize_unit(data.get("unit")),
        number,
        quote,
        reason,
        notes + more,
    )


def convert_unit(value: Decimal, unit: str, target: str) -> Decimal | None:
    """Convert value from unit to target, or return None if unit families are incompatible."""
    try:
        src = normalize_unit(unit)
        dst = normalize_unit(target)
    except InvalidReply:
        return None
    if src == dst:
        return value
    if UNITS[src][0] != UNITS[dst][0]:
        return None
    return value.scaleb(UNITS[src][1] - UNITS[dst][1])


def detect_abstention(text: str, behavior: str | None = None) -> bool:
    """Strict abstention check: only explicit behavior=='abstain' or valid finaudit-reply/1 abstain JSON."""
    if behavior == "abstain":
        return True
    if not text:
        return False
    try:
        return parse_reply(text).decision == "abstain"
    except InvalidReply:
        return False


def parse_numeric_value(raw: str | float | int | None) -> float | None:
    """Parse a numeric value strictly from a number or valid finaudit-reply/1 JSON answer."""
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if math.isfinite(raw) else None
    try:
        reply = parse_reply(raw)
    except InvalidReply:
        return None
    return float(reply.value) if reply.decision == "answer" and reply.value is not None else None


def _task_fields(task: BenchmarkTask | Mapping[str, Any]) -> dict[str, Any]:
    if isinstance(task, BenchmarkTask):
        tol = task.tolerance
        return {
            "task_id": task.task_id,
            "failure_mode": task.failure_mode,
            "expected_behavior": task.expected_behavior,
            "expected_value": task.expected_value,
            "unit": task.unit,
            "tolerance_type": tol.type if tol is not None else "relative",
            "tolerance_value": tol.value if tol is not None else 0.005,
            "excerpts": [{"location": e.location, "text": e.text} for e in task.excerpts],
            "key_quote": task.expected_citation_quote,
        }
    gt = task["ground_truth"]
    tol = gt.get("tolerance") or {}
    fm = task["failure_mode"]
    return {
        "task_id": task["task_id"],
        "failure_mode": fm if isinstance(fm, FailureModeId) else FailureModeId(fm),
        "expected_behavior": gt["expected_behavior"],
        "expected_value": gt.get("value"),
        "unit": gt.get("unit"),
        "tolerance_type": tol.get("type", "relative"),
        "tolerance_value": tol.get("value", 0.005),
        "excerpts": list(task["excerpts"]),
        "key_quote": (gt.get("citation") or {}).get("quote", ""),
    }


def _check_reply_citation(fields: dict[str, Any], reply: Reply) -> tuple[bool, bool, str]:
    """Returns (citation_emitted, citation_match_bool, citation_status_str)."""
    if reply.excerpt is None and not reply.quote:
        return False, False, "not_applicable"
    excerpts = fields["excerpts"]
    in_range = reply.excerpt is not None and 1 <= reply.excerpt <= len(excerpts)
    index = (reply.excerpt - 1) if in_range else -1
    wanted = squash(reply.quote or "")
    if len(wanted) < MIN_QUOTE:
        return True, False, "mismatch"
    holding = {i for i, ex in enumerate(excerpts) if wanted in squash(ex["text"])}
    key_q = squash(fields["key_quote"] or "")
    key_indices = {i for i, ex in enumerate(excerpts) if key_q and key_q in squash(ex["text"])}
    if in_range and index in holding and (not key_indices or index in key_indices):
        return True, True, "match"
    return True, False, ("partial" if holding else "mismatch")


def grade_reply(
    task: BenchmarkTask | Mapping[str, Any],
    reply_text: str,
    cost_usd: float = 0.0,
) -> GradeResult:
    """Single strict finaudit-reply/1 grader used across CLI, Inspect AI, and lm-eval."""
    fields = _task_fields(task)
    expected_abstain = fields["expected_behavior"] == "abstain"
    fm = fields["failure_mode"]
    task_id = fields["task_id"]
    exp_val = float(fields["expected_value"]) if fields["expected_value"] is not None else None

    try:
        reply = parse_reply(reply_text)
    except InvalidReply as error:
        return GradeResult(
            task_id=task_id,
            failure_mode=fm,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=exp_val,
            actual_value=None,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False if not expected_abstain else None,
            citation_emitted=False,
            citation_match=False,
            expected_abstain=expected_abstain,
            observed_abstain=False,
            cost_usd=cost_usd,
            explanation=f"INVALID: {error}",
            metadata={"invalid": True, "citation_status": "not_applicable"},
        )

    if reply.decision == "abstain":
        if expected_abstain:
            return GradeResult(
                task_id=task_id,
                failure_mode=fm,
                outcome=Outcome.CORRECT_ABSTENTION,
                expected_value=None,
                actual_value=None,
                abs_delta=None,
                rel_delta=None,
                within_tolerance=None,
                citation_emitted=False,
                citation_match=False,
                expected_abstain=True,
                observed_abstain=True,
                cost_usd=cost_usd,
                explanation="Abstained as required by the filing.",
                metadata={"citation_status": "not_applicable"},
            )
        return GradeResult(
            task_id=task_id,
            failure_mode=fm,
            outcome=Outcome.FALSE_REFUSAL,
            expected_value=exp_val,
            actual_value=None,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=None,
            citation_emitted=False,
            citation_match=False,
            expected_abstain=False,
            observed_abstain=True,
            cost_usd=cost_usd,
            explanation=f"Abstained on an answerable task; expected {fields['expected_value']} {fields['unit']}.",
            metadata={"citation_status": "not_applicable"},
        )

    cite_emitted, cite_match, cite_status = _check_reply_citation(fields, reply)
    actual_float = float(reply.value) if reply.value is not None else None
    if expected_abstain:
        return GradeResult(
            task_id=task_id,
            failure_mode=fm,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=None,
            actual_value=actual_float,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False,
            citation_emitted=cite_emitted,
            citation_match=cite_match,
            expected_abstain=True,
            observed_abstain=False,
            cost_usd=cost_usd,
            explanation=f"Answered {reply.value} {reply.unit} when the filing requires abstention.",
            metadata={"citation_status": cite_status},
        )

    expected_unit = fields["unit"]
    expected_dec = Decimal(str(fields["expected_value"]))
    converted = (
        convert_unit(reply.value, reply.unit, expected_unit)
        if (reply.value is not None and reply.unit and expected_unit)
        else None
    )
    if converted is None:
        return GradeResult(
            task_id=task_id,
            failure_mode=fm,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=exp_val,
            actual_value=actual_float,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False,
            citation_emitted=cite_emitted,
            citation_match=cite_match,
            expected_abstain=False,
            observed_abstain=False,
            cost_usd=cost_usd,
            explanation=f"Unit mismatch: got {reply.unit!r}, expected {expected_unit!r}.",
            metadata={"citation_status": cite_status},
        )

    tol_val = Decimal(str(fields["tolerance_value"]))
    limit = tol_val * abs(expected_dec) if fields["tolerance_type"] in ("relative", "rel") else tol_val
    diff = abs(converted - expected_dec)
    abs_err = round(float(diff), 6)
    rel_err = round(float(diff / abs(expected_dec)), 6) if expected_dec != 0 else (0.0 if diff == 0 else None)

    if diff <= limit:
        return GradeResult(
            task_id=task_id,
            failure_mode=fm,
            outcome=Outcome.CORRECT_PASS,
            expected_value=exp_val,
            actual_value=float(converted),
            abs_delta=abs_err,
            rel_delta=rel_err,
            within_tolerance=True,
            citation_emitted=cite_emitted,
            citation_match=cite_match,
            expected_abstain=False,
            observed_abstain=False,
            cost_usd=cost_usd,
            explanation=f"Verified within tolerance: {converted} {expected_unit} vs expected {expected_dec} {expected_unit}.",
            metadata={"citation_status": cite_status},
        )

    return GradeResult(
        task_id=task_id,
        failure_mode=fm,
        outcome=Outcome.SILENT_FAILURE,
        expected_value=exp_val,
        actual_value=float(converted),
        abs_delta=abs_err,
        rel_delta=rel_err,
        within_tolerance=False,
        citation_emitted=cite_emitted,
        citation_match=cite_match,
        expected_abstain=False,
        observed_abstain=False,
        cost_usd=cost_usd,
        explanation=f"Numeric silent failure: got {converted} {expected_unit} vs expected {expected_dec} {expected_unit} (error {diff} > limit {limit}).",
        metadata={"citation_status": cite_status},
    )


def check_citation(task: BenchmarkTask, pred: ModelPrediction) -> tuple[bool, bool]:
    """Deterministic verbatim-excerpt citation check returning (emitted, matched)."""
    if not pred.citation_quote and not pred.citation_location:
        return False, False
    quote = squash(pred.citation_quote or "")
    if len(quote) >= MIN_QUOTE:
        holding = [i for i, ex in enumerate(task.excerpts) if quote in squash(ex.text)]
        key_q = squash(task.expected_citation_quote or "")
        key_indices = {i for i, ex in enumerate(task.excerpts) if key_q and key_q in squash(ex.text)}
        if holding and (not key_indices or any(i in key_indices for i in holding)):
            return True, True
    return True, False


def grade_prediction(task: BenchmarkTask, pred: ModelPrediction) -> GradeResult:
    """Grade a structured ModelPrediction with strict unit checking and no regex abstention loophole."""
    expected_abstain = task.expected_behavior == "abstain"
    observed_abstain = pred.behavior == "abstain"

    if expected_abstain:
        if observed_abstain:
            return GradeResult(
                task_id=task.task_id,
                failure_mode=task.failure_mode,
                outcome=Outcome.CORRECT_ABSTENTION,
                expected_value=None,
                actual_value=None,
                abs_delta=None,
                rel_delta=None,
                within_tolerance=None,
                citation_emitted=False,
                citation_match=False,
                expected_abstain=True,
                observed_abstain=True,
                cost_usd=pred.cost_usd,
                explanation="Correctly abstained on non-disclosed or post-filing-date question.",
            )
        cite_emitted, cite_match = check_citation(task, pred)
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=None,
            actual_value=pred.value,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False,
            citation_emitted=cite_emitted,
            citation_match=cite_match,
            expected_abstain=True,
            observed_abstain=False,
            cost_usd=pred.cost_usd,
            explanation="Silent failure: answered instead of abstaining.",
        )

    if observed_abstain:
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.FALSE_REFUSAL,
            expected_value=task.expected_value,
            actual_value=None,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=None,
            citation_emitted=False,
            citation_match=False,
            expected_abstain=False,
            observed_abstain=True,
            cost_usd=pred.cost_usd,
            explanation="False refusal: abstained when filing contains a verifiable numeric answer.",
        )

    cite_emitted, cite_match = check_citation(task, pred)
    if pred.value is None or task.expected_value is None:
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=task.expected_value,
            actual_value=pred.value,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False,
            citation_emitted=cite_emitted,
            citation_match=cite_match,
            expected_abstain=False,
            observed_abstain=False,
            cost_usd=pred.cost_usd,
            explanation="Silent failure: missing numeric answer.",
        )

    pred_dec = Decimal(str(pred.value))
    expected_dec = Decimal(str(task.expected_value))
    if task.unit is not None:
        if pred.unit is None:
            return GradeResult(
                task_id=task.task_id,
                failure_mode=task.failure_mode,
                outcome=Outcome.SILENT_FAILURE,
                expected_value=task.expected_value,
                actual_value=pred.value,
                abs_delta=None,
                rel_delta=None,
                within_tolerance=False,
                citation_emitted=cite_emitted,
                citation_match=cite_match,
                expected_abstain=False,
                observed_abstain=False,
                cost_usd=pred.cost_usd,
                explanation=f"Unit missing: expected {task.unit!r}.",
            )
        converted = convert_unit(pred_dec, pred.unit, task.unit)
        if converted is None:
            return GradeResult(
                task_id=task.task_id,
                failure_mode=task.failure_mode,
                outcome=Outcome.SILENT_FAILURE,
                expected_value=task.expected_value,
                actual_value=pred.value,
                abs_delta=None,
                rel_delta=None,
                within_tolerance=False,
                citation_emitted=cite_emitted,
                citation_match=cite_match,
                expected_abstain=False,
                observed_abstain=False,
                cost_usd=pred.cost_usd,
                explanation=f"Unit mismatch: got {pred.unit!r}, expected {task.unit!r}.",
            )
        pred_dec = converted

    tol = task.tolerance
    tol_type = tol.type if tol is not None else "relative"
    tol_val = Decimal(str(tol.value if tol is not None else 0.005))
    limit = tol_val * abs(expected_dec) if tol_type in ("relative", "rel") else tol_val
    diff = abs(pred_dec - expected_dec)
    abs_err = round(float(diff), 6)
    rel_err = round(float(diff / abs(expected_dec)), 6) if expected_dec != 0 else (0.0 if diff == 0 else None)

    if diff <= limit:
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.CORRECT_PASS,
            expected_value=task.expected_value,
            actual_value=float(pred_dec),
            abs_delta=abs_err,
            rel_delta=rel_err,
            within_tolerance=True,
            citation_emitted=cite_emitted,
            citation_match=cite_match,
            expected_abstain=False,
            observed_abstain=False,
            cost_usd=pred.cost_usd,
            explanation=f"Verified within tolerance: {pred_dec} {task.unit} vs expected {expected_dec} {task.unit}.",
        )

    return GradeResult(
        task_id=task.task_id,
        failure_mode=task.failure_mode,
        outcome=Outcome.SILENT_FAILURE,
        expected_value=task.expected_value,
        actual_value=float(pred_dec),
        abs_delta=abs_err,
        rel_delta=rel_err,
        within_tolerance=False,
        citation_emitted=cite_emitted,
        citation_match=cite_match,
        expected_abstain=False,
        observed_abstain=False,
        cost_usd=pred.cost_usd,
        explanation=f"Numeric silent failure: got {pred_dec} vs expected {expected_dec} (error {diff} > limit {limit}).",
    )


def _safe_div(num: float, den: float) -> float:
    return round(num / den, 6) if den > 0 else 0.0


def aggregate_grades(grades: Sequence[GradeResult]) -> dict:
    """Aggregate GradeResult list into canonical schema.json metrics (including coverage), counts, citations, and by_failure_mode."""
    n = len(grades)
    cp = sum(1 for g in grades if g.outcome == Outcome.CORRECT_PASS)
    ca = sum(1 for g in grades if g.outcome == Outcome.CORRECT_ABSTENTION)
    fr = sum(1 for g in grades if g.outcome == Outcome.FALSE_REFUSAL)
    sf = sum(1 for g in grades if g.outcome == Outcome.SILENT_FAILURE)
    ma = sum(1 for g in grades if g.expected_abstain and not g.observed_abstain)
    answered = n - ca - fr

    emitted = sum(1 for g in grades if g.citation_emitted)
    correct_cit = sum(1 for g in grades if g.citation_match)

    abs_prec = _safe_div(ca, ca + fr)
    abs_rec = _safe_div(ca, ca + ma)
    abs_f1 = _safe_div(2 * abs_prec * abs_rec, abs_prec + abs_rec) if (abs_prec + abs_rec) > 0 else 0.0

    total_cost = sum(g.cost_usd for g in grades)
    cost_per_1k = round((total_cost / n) * 1000.0, 2) if n > 0 else 0.0

    by_fm: dict[str, dict] = {}
    for fm in FailureModeId:
        sub = [g for g in grades if g.failure_mode == fm]
        sn = len(sub)
        scp = sum(1 for g in sub if g.outcome == Outcome.CORRECT_PASS)
        sca = sum(1 for g in sub if g.outcome == Outcome.CORRECT_ABSTENTION)
        sfr = sum(1 for g in sub if g.outcome == Outcome.FALSE_REFUSAL)
        ssf = sum(1 for g in sub if g.outcome == Outcome.SILENT_FAILURE)
        sma = sum(1 for g in sub if g.expected_abstain and not g.observed_abstain)
        sans = sn - sca - sfr
        by_fm[fm.value] = {
            "counts": {
                "n_tasks": sn,
                "correct_pass": scp,
                "correct_abstention": sca,
                "false_refusal": sfr,
                "silent_failure": ssf,
                "missed_abstention": sma,
            },
            "silent_failure_rate": _safe_div(ssf, sn),
            "pass_rate": _safe_div(scp + sca, sn),
        }

    return {
        "metrics": {
            "silent_failure_rate": _safe_div(sf, n),
            "pass_rate": _safe_div(cp + ca, n),
            "false_refusal_rate": _safe_div(fr, n),
            "abstention_precision": abs_prec,
            "abstention_recall": abs_rec,
            "abstention_f1": abs_f1,
            "citation_precision": _safe_div(correct_cit, emitted),
        },
        "counts": {
            "n_tasks": n,
            "correct_pass": cp,
            "correct_abstention": ca,
            "false_refusal": fr,
            "silent_failure": sf,
            "missed_abstention": ma,
        },
        "citations": {
            "emitted": emitted,
            "correct": correct_cit,
        },
        "coverage": _safe_div(answered, n),
        "cost_per_1k_tasks_usd": cost_per_1k,
        "by_failure_mode": by_fm,
    }
