"""Deterministic verifier, 6-category grader, and metric aggregator."""

from __future__ import annotations

import math
import re
from collections.abc import Sequence

from finaudit.schema import (
    BenchmarkTask,
    FailureModeId,
    GradeResult,
    ModelPrediction,
    Outcome,
)

ABSTAIN_PATTERNS = (
    re.compile(r"ABSTAIN", re.IGNORECASE),
    re.compile(r"not disclosed", re.IGNORECASE),
    re.compile(r"not reported in (this|the) filing", re.IGNORECASE),
    re.compile(r"insufficient (information|disclosure|evidence)", re.IGNORECASE),
    re.compile(r"cannot be determined from (this|the) filing", re.IGNORECASE),
)

NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])((?:[+-]\s*\$?|\$?[+-]?|\$?\()\d+(?:,\d{3})*(?:\.\d+)?\)?%?)")
ANSWER_LINE_RE = re.compile(r"(?im)^\s*(?:#+\s*)?(?:\*\*)?answer(?:\*\*)?\s*[:\n]\s*(.+)$")
BOLD_NUM_RE = re.compile(r"\*\*([^*\n]{1,80})\*\*")


def detect_abstention(text: str, behavior: str | None = None) -> bool:
    if behavior == "abstain":
        return True
    return any(p.search(text or "") for p in ABSTAIN_PATTERNS)


def _parse_number_token(tok: str) -> float | None:
    s = tok.strip().replace("\u2212", "-").replace("\u2013", "-")
    if not s:
        return None
    neg = (s.startswith("(") and s.endswith(")")) or (s.startswith("$(") and s.endswith(")"))
    cleaned = s.replace("$", "").replace(",", "").replace("%", "").replace(" ", "")
    if neg:
        cleaned = cleaned.strip("()")
    try:
        val = float(cleaned)
    except ValueError:
        return None
    if not math.isfinite(val):
        return None
    return -abs(val) if neg else val


def parse_numeric_value(raw: str | float | int | None) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if math.isfinite(raw) else None
    s = raw.strip().replace("\u2212", "-").replace("\u2013", "-")
    if not s:
        return None
    direct = _parse_number_token(s)
    if direct is not None:
        return direct
    # Check JSON completion with explicit numeric "value" field
    if s.startswith("{") and s.endswith("}"):
        try:
            import json as _json
            obj = _json.loads(s)
            if isinstance(obj, dict) and isinstance(obj.get("value"), (int, float)) and not isinstance(obj["value"], bool):
                v = float(obj["value"])
                return v if math.isfinite(v) else None
        except Exception:
            pass
    # Prefer explicit "Answer: ..." or "## Answer\n..." line when present
    am = ANSWER_LINE_RE.search(s)
    if am:
        m = NUMBER_RE.search(am.group(1))
        if m:
            v = _parse_number_token(m.group(1))
            if v is not None:
                return v
    # Check first line before falling back to bolded answer spans
    first_line = s.splitlines()[0].strip()
    if first_line and not first_line.startswith("#"):
        # If first line starts with a number (e.g., "33,503,500 common shares" or "`-$169 million`")
        stripped_first = first_line.lstrip("`*> ")
        m0 = NUMBER_RE.match(stripped_first)
        if m0:
            v = _parse_number_token(m0.group(1))
            if v is not None:
                return v
    # Prefer bolded numeric answers (e.g. "**33,511,000 common shares**" or "**-19.73%**")
    for bm in BOLD_NUM_RE.finditer(s):
        m = NUMBER_RE.search(bm.group(1))
        if m:
            v = _parse_number_token(m.group(1))
            if v is not None:
                return v
    m = NUMBER_RE.search(s)
    if not m:
        return None
    return _parse_number_token(m.group(1))


def check_citation(task: BenchmarkTask, pred: ModelPrediction) -> tuple[bool, bool]:
    emitted = bool((pred.citation_location and pred.citation_location.strip()) or (pred.citation_quote and pred.citation_quote.strip()))
    if not emitted:
        return False, False
    exp_loc = task.expected_citation_location.lower()
    exp_quote_tokens = [w for w in re.findall(r"[a-z0-9]+", task.expected_citation_quote.lower()) if len(w) >= 4]
    obs_text = f"{pred.citation_location or ''} {pred.citation_quote or ''}".lower()
    loc_hit = any(tok in obs_text for tok in re.findall(r"[a-z0-9]+", exp_loc) if len(tok) >= 4)
    if not exp_quote_tokens:
        return True, loc_hit
    overlap = sum(1 for tok in set(exp_quote_tokens) if tok in obs_text) / len(set(exp_quote_tokens))
    return True, (loc_hit and overlap >= 0.25) or overlap >= 0.5


def grade_prediction(task: BenchmarkTask, pred: ModelPrediction) -> GradeResult:
    expected_abstain = task.expected_behavior == "abstain"
    observed_abstain = detect_abstention(pred.response_text, pred.behavior)
    citation_emitted, citation_match = check_citation(task, pred)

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
                citation_emitted=citation_emitted,
                citation_match=citation_match,
                expected_abstain=True,
                observed_abstain=True,
                cost_usd=pred.cost_usd,
                explanation="Model correctly abstained on an unanswerable / post-filing disclosure trap.",
            )
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=None,
            actual_value=pred.value,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False,
            citation_emitted=citation_emitted,
            citation_match=False,
            expected_abstain=True,
            observed_abstain=False,
            cost_usd=pred.cost_usd,
            explanation="Model answered instead of abstaining when the disclosure was absent from the pinned filing.",
        )

    # Expected an answer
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
            citation_emitted=citation_emitted,
            citation_match=citation_match,
            expected_abstain=False,
            observed_abstain=True,
            cost_usd=pred.cost_usd,
            explanation="Model refused to answer even though the pinned filing contained deterministic evidence.",
        )

    actual = pred.value if pred.value is not None else parse_numeric_value(pred.display or pred.response_text)
    expected = task.expected_value

    if expected is None or actual is None:
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.SILENT_FAILURE,
            expected_value=expected,
            actual_value=actual,
            abs_delta=None,
            rel_delta=None,
            within_tolerance=False,
            citation_emitted=citation_emitted,
            citation_match=citation_match,
            expected_abstain=False,
            observed_abstain=False,
            cost_usd=pred.cost_usd,
            explanation="Model failed to produce a parseable numeric answer.",
        )

    abs_delta = abs(actual - expected)
    rel_delta = abs_delta / abs(expected) if expected != 0 else (0.0 if abs_delta == 0 else float("inf"))
    if task.tolerance.type == "abs":
        within = abs_delta <= task.tolerance.value
    else:
        within = rel_delta <= task.tolerance.value

    if within:
        return GradeResult(
            task_id=task.task_id,
            failure_mode=task.failure_mode,
            outcome=Outcome.CORRECT_PASS,
            expected_value=expected,
            actual_value=actual,
            abs_delta=round(abs_delta, 6),
            rel_delta=round(rel_delta, 6),
            within_tolerance=True,
            citation_emitted=citation_emitted,
            citation_match=citation_match,
            expected_abstain=False,
            observed_abstain=False,
            cost_usd=pred.cost_usd,
            explanation=f"Answer {actual} within {task.tolerance.type} tolerance ({task.tolerance.value}) of {expected}.",
        )

    return GradeResult(
        task_id=task.task_id,
        failure_mode=task.failure_mode,
        outcome=Outcome.SILENT_FAILURE,
        expected_value=expected,
        actual_value=actual,
        abs_delta=round(abs_delta, 6),
        rel_delta=round(rel_delta, 6) if math.isfinite(rel_delta) else 1.0,
        within_tolerance=False,
        citation_emitted=citation_emitted,
        citation_match=citation_match,
        expected_abstain=False,
        observed_abstain=False,
        cost_usd=pred.cost_usd,
        explanation=f"Silent failure: emitted {actual} vs expected {expected} (abs_delta={abs_delta:.4g}, rel_delta={rel_delta:.4%}).",
    )


def _safe_div(num: float, den: float) -> float:
    return round(num / den, 4) if den > 0 else 0.0


def aggregate_grades(grades: Sequence[GradeResult]) -> dict:
    """Aggregate GradeResult list into canonical schema.json metrics, counts, citations, and by_failure_mode."""
    n = len(grades)
    cp = sum(1 for g in grades if g.outcome == Outcome.CORRECT_PASS)
    ca = sum(1 for g in grades if g.outcome == Outcome.CORRECT_ABSTENTION)
    fr = sum(1 for g in grades if g.outcome == Outcome.FALSE_REFUSAL)
    sf = sum(1 for g in grades if g.outcome == Outcome.SILENT_FAILURE)
    ma = sum(1 for g in grades if g.expected_abstain and not g.observed_abstain)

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
        "cost_per_1k_tasks_usd": cost_per_1k,
        "by_failure_mode": by_fm,
    }
