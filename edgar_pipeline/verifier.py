"""Deterministic answer-key, safe AST formula, and verbatim citation verifier."""

from __future__ import annotations

import ast
import json
import math
import operator
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml

from edgar_pipeline.models import (
    ALLOWED_UNITS,
    DATE_RE,
    BenchmarkTask,
    EvidenceItem,
    FilingManifest,
    TaskVerificationResult,
    VerificationCheck,
    VerificationReport,
    normalize_accession,
    normalize_cik,
)
from edgar_pipeline.parser import extract_visible_text, normalize_whitespace
from edgar_pipeline.sec_client import IntegrityError, SecEdgarClient
from edgar_pipeline.xbrl import XBRLAmbiguityError, XBRLHelper, XBRLNotFoundError

DEFAULT_EPSILON = 1e-6
MAX_EXPONENT = 100.0
MIN_QUOTE_LENGTH = 8

_BINARY_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _safe_div(numerator: float, denominator: float) -> float:
    if denominator == 0:
        raise FormulaEvaluationError("Division by zero in safe_div().")
    return numerator / denominator


def _safe_sum(*args: Any) -> float:
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        return float(sum(args[0]))
    return float(sum(args))


def _safe_round(value: float, ndigits: float | int | None = None) -> float:
    if ndigits is None:
        return float(round(value))
    if float(ndigits) != int(ndigits):
        raise FormulaEvaluationError(f"round() ndigits must be an integer, got {ndigits}.")
    return float(round(value, int(ndigits)))


_SAFE_FUNCTIONS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "min": min,
    "max": max,
    "round": _safe_round,
    "sum": _safe_sum,
    "pow": pow,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "safe_div": _safe_div,
}


class FormulaSecurityError(ValueError):
    """Raised when a formula AST contains disallowed syntax, names, or calls."""


class FormulaEvaluationError(ValueError):
    """Raised when a formula cannot be numerically evaluated (missing var, div/0, NaN)."""


def _validate_numeric(val: Any, context: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise FormulaEvaluationError(f"{context} must be a finite int or float, got {type(val).__name__}.")
    fval = float(val)
    if not math.isfinite(fval):
        raise FormulaEvaluationError(f"{context} produced non-finite value: {fval}.")
    return fval


def eval_formula(expression: str, variables: dict[str, float | int] | None = None) -> float:
    """Safely evaluate an arithmetic financial formula using a strictly restricted AST.

    Supports numeric literals, variable lookup from `variables`, standard arithmetic
    operators (+, -, *, /, //, %, **), unary +/-, and whitelisted pure math functions.
    Blocks attribute access, subscripts, imports, lambdas, comprehensions, and dunders.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise FormulaEvaluationError("Formula expression must be a non-empty string.")

    env: dict[str, float] = {}
    for k, v in (variables or {}).items():
        if not isinstance(k, str) or not k.isidentifier() or k.startswith("__"):
            raise FormulaSecurityError(f"Illegal variable identifier: {k!r}")
        env[k] = _validate_numeric(v, f"Variable {k!r}")

    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except SyntaxError as exc:
        raise FormulaEvaluationError(f"Invalid formula syntax: {exc}") from exc

    def _eval_node(node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise FormulaSecurityError(
                    f"Disallowed constant type in formula: {type(node.value).__name__}"
                )
            return _validate_numeric(node.value, "Constant")

        if isinstance(node, ast.Name):
            if not isinstance(node.ctx, ast.Load):
                raise FormulaSecurityError("Only variable reads are allowed in formulas.")
            if node.id.startswith("__"):
                raise FormulaSecurityError(f"Dunder identifier {node.id!r} is forbidden.")
            if node.id not in env:
                raise FormulaEvaluationError(f"Undefined variable in formula: {node.id!r}")
            return env[node.id]

        if isinstance(node, ast.UnaryOp):
            op_fn = _UNARY_OPS.get(type(node.op))
            if op_fn is None:
                raise FormulaSecurityError(f"Disallowed unary operator: {type(node.op).__name__}")
            val = _validate_numeric(_eval_node(node.operand), "Unary operand")
            return _validate_numeric(op_fn(val), "Unary result")

        if isinstance(node, ast.BinOp):
            op_fn = _BINARY_OPS.get(type(node.op))
            if op_fn is None:
                raise FormulaSecurityError(f"Disallowed binary operator: {type(node.op).__name__}")
            left = _validate_numeric(_eval_node(node.left), "Left operand")
            right = _validate_numeric(_eval_node(node.right), "Right operand")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0.0:
                raise FormulaEvaluationError("Division or modulo by zero in formula.")
            if isinstance(node.op, ast.Pow) and abs(right) > MAX_EXPONENT:
                raise FormulaSecurityError(
                    f"Exponent {right} exceeds safety limit (+/-{MAX_EXPONENT})."
                )
            try:
                res = op_fn(left, right)
            except (ZeroDivisionError, OverflowError, ValueError) as exc:
                raise FormulaEvaluationError(f"Arithmetic error in formula: {exc}") from exc
            return _validate_numeric(res, "Binary result")

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise FormulaSecurityError(
                    "Only direct calls to whitelisted math functions are permitted."
                )
            func_name = node.func.id
            if func_name.startswith("__") or func_name not in _SAFE_FUNCTIONS:
                raise FormulaSecurityError(f"Disallowed function call in formula: {func_name!r}")
            if node.keywords:
                raise FormulaSecurityError("Keyword arguments are not permitted in formula calls.")
            args = [_eval_node(arg) for arg in node.args]
            if func_name == "pow" and len(args) >= 2 and abs(float(args[1])) > MAX_EXPONENT:
                raise FormulaSecurityError(
                    f"Exponent {args[1]} exceeds safety limit (+/-{MAX_EXPONENT})."
                )
            try:
                res = _SAFE_FUNCTIONS[func_name](*args)
            except (TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
                raise FormulaEvaluationError(f"Error calling {func_name}(): {exc}") from exc
            return _validate_numeric(res, f"Call {func_name}()")

        if isinstance(node, (ast.List, ast.Tuple)):
            return [_validate_numeric(_eval_node(elt), "Sequence element") for elt in node.elts]

        raise FormulaSecurityError(f"Disallowed AST node in formula: {type(node).__name__}")

    result = _eval_node(tree)
    return _validate_numeric(result, "Formula result")


@dataclass
class QuoteMatchResult:
    matched: bool
    match_mode: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    snippet: str | None = None


_TYPO_TRANSLATION = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
    }
)


def verify_quote_in_document(
    quote: str,
    raw_html: str,
    visible_text: str | None = None,
) -> QuoteMatchResult:
    """Verify whether a verbatim quote exists in a pinned SEC filing (exact or whitespace-normalized)."""
    if not quote or not quote.strip():
        return QuoteMatchResult(matched=False)

    # 1. Exact substring match in raw HTML.
    idx = raw_html.find(quote)
    if idx != -1:
        return QuoteMatchResult(
            matched=True,
            match_mode="exact_raw",
            char_start=idx,
            char_end=idx + len(quote),
            snippet=raw_html[max(0, idx - 40) : idx + len(quote) + 40],
        )

    vis = visible_text if visible_text is not None else extract_visible_text(raw_html)

    # 2. Exact match in extracted visible text.
    idx_vis = vis.find(quote)
    if idx_vis != -1:
        return QuoteMatchResult(
            matched=True,
            match_mode="exact_visible",
            char_start=idx_vis,
            char_end=idx_vis + len(quote),
            snippet=vis[max(0, idx_vis - 40) : idx_vis + len(quote) + 40],
        )

    # 3. Whitespace-normalized match (handles line wraps, NBSP, HTML entities).
    norm_quote = normalize_whitespace(quote)
    norm_vis = normalize_whitespace(vis)
    if norm_quote:
        idx_norm = norm_vis.find(norm_quote)
        if idx_norm != -1:
            return QuoteMatchResult(
                matched=True,
                match_mode="whitespace_normalized",
                char_start=idx_norm,
                char_end=idx_norm + len(norm_quote),
                snippet=norm_vis[max(0, idx_norm - 40) : idx_norm + len(norm_quote) + 40],
            )

        # 4. Typographic punctuation + whitespace normalized fallback.
        typo_quote = norm_quote.translate(_TYPO_TRANSLATION)
        typo_vis = norm_vis.translate(_TYPO_TRANSLATION)
        idx_typo = typo_vis.find(typo_quote)
        if idx_typo != -1:
            return QuoteMatchResult(
                matched=True,
                match_mode="whitespace_and_punctuation_normalized",
                char_start=idx_typo,
                char_end=idx_typo + len(typo_quote),
                snippet=norm_vis[max(0, idx_typo - 40) : idx_typo + len(typo_quote) + 40],
            )

    return QuoteMatchResult(matched=False)


def load_tasks_from_path(path: str | Path) -> list[BenchmarkTask]:
    """Load one or more candidate tasks from a YAML/JSON file or directory."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"Task path does not exist: {target}")

    files: list[Path]
    if target.is_dir():
        files = sorted(
            p
            for p in target.rglob("*")
            if p.is_file() and p.suffix.lower() in {".yaml", ".yml", ".json", ".jsonl"}
        )
    else:
        files = [target]

    tasks: list[BenchmarkTask] = []
    for file_path in files:
        suffix = file_path.suffix.lower()
        text = file_path.read_text(encoding="utf-8")
        if suffix == ".jsonl":
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                tasks.append(BenchmarkTask.model_validate(json.loads(line)))
        elif suffix == ".json":
            payload = json.loads(text)
            if isinstance(payload, list):
                tasks.extend(BenchmarkTask.model_validate(item) for item in payload)
            else:
                tasks.append(BenchmarkTask.model_validate(payload))
        else:
            payload = yaml.safe_load(text)
            if payload is None:
                continue
            if isinstance(payload, list):
                tasks.extend(BenchmarkTask.model_validate(item) for item in payload)
            else:
                tasks.append(BenchmarkTask.model_validate(payload))
    return tasks


class TaskVerifier:
    """Deterministically validates benchmark tasks against pinned SEC filings and AST formulas."""

    def __init__(
        self,
        data_dir: str | Path = Path("data/filings"),
        epsilon: float = DEFAULT_EPSILON,
        min_quote_length: int = MIN_QUOTE_LENGTH,
    ) -> None:
        if epsilon <= 0:
            raise ValueError(f"epsilon must be > 0, got {epsilon}")
        self.data_dir = Path(data_dir)
        self.epsilon = float(epsilon)
        self.min_quote_length = min_quote_length
        # In-memory cache per verifier instance to avoid re-decoding the same 10-K repeatedly.
        self._doc_cache: dict[Path, tuple[str, str]] = {}
        self._xbrl_cache: dict[Path, XBRLHelper] = {}

    def _load_document_texts(self, doc_path: Path) -> tuple[str, str]:
        if doc_path not in self._doc_cache:
            raw_bytes = doc_path.read_bytes()
            try:
                raw_html = raw_bytes.decode("utf-8")
            except UnicodeDecodeError:
                raw_html = raw_bytes.decode("latin-1")
            visible_text = extract_visible_text(raw_html)
            self._doc_cache[doc_path] = (raw_html, visible_text)
        return self._doc_cache[doc_path]

    def _load_xbrl(self, cf_path: Path) -> XBRLHelper:
        if cf_path not in self._xbrl_cache:
            self._xbrl_cache[cf_path] = XBRLHelper.from_file(cf_path)
        return self._xbrl_cache[cf_path]

    def verify_task(self, task: BenchmarkTask) -> TaskVerificationResult:
        """Run all deterministic provenance, integrity, citation, XBRL, and formula checks."""
        checks: list[VerificationCheck] = []
        errors: list[str] = []

        # 1. Provenance & unit schema completeness check.
        prov_errors: list[str] = []
        norm_cik: str | None = None
        norm_acc: str | None = None

        try:
            norm_cik = normalize_cik(task.cik)
        except ValueError as exc:
            prov_errors.append(str(exc))

        try:
            norm_acc = normalize_accession(task.accession_number)
        except ValueError as exc:
            prov_errors.append(str(exc))

        if not DATE_RE.match(task.filing_date.strip()):
            prov_errors.append(f"Invalid filing_date format (expected YYYY-MM-DD): {task.filing_date!r}")
        if not task.question or not task.question.strip():
            prov_errors.append("Task question must be non-empty.")
        if not task.evidence:
            prov_errors.append("Task must include at least one verifiable evidence item.")
        if task.expected_unit not in ALLOWED_UNITS:
            prov_errors.append(
                f"Ambiguous or unsupported expected_unit {task.expected_unit!r}. "
                f"Must be one of: {sorted(ALLOWED_UNITS)}"
            )
        if not task.formula or not task.formula.strip():
            prov_errors.append("Task must include a deterministic formula.")
        if not math.isfinite(task.ground_truth_value):
            prov_errors.append(f"ground_truth_value must be finite, got {task.ground_truth_value}")

        checks.append(
            VerificationCheck(
                name="provenance_and_units",
                passed=len(prov_errors) == 0,
                message="Provenance fields and unit specification valid."
                if not prov_errors
                else "; ".join(prov_errors),
                details={"cik": norm_cik, "accession_number": norm_acc, "unit": task.expected_unit},
            )
        )
        errors.extend(prov_errors)

        # 2. Pinned filing existence & manifest SHA-256 integrity.
        manifest: FilingManifest | None = None
        filing_dir: Path | None = None
        if norm_cik and norm_acc:
            filing_dir = self.data_dir / norm_cik / norm_acc
            try:
                manifest = SecEdgarClient.verify_manifest(filing_dir)
                pin_mismatches: list[str] = []
                if manifest.cik != norm_cik:
                    pin_mismatches.append(f"manifest CIK {manifest.cik} != task CIK {norm_cik}")
                if manifest.accession_number != norm_acc:
                    pin_mismatches.append(
                        f"manifest accession {manifest.accession_number} != task {norm_acc}"
                    )
                if manifest.form_type.strip().upper() != task.form_type.strip().upper():
                    pin_mismatches.append(
                        f"manifest form_type {manifest.form_type!r} != task {task.form_type!r}"
                    )
                if manifest.filing_date != task.filing_date:
                    pin_mismatches.append(
                        f"manifest filing_date {manifest.filing_date!r} != task {task.filing_date!r}"
                    )

                if pin_mismatches:
                    msg = "; ".join(pin_mismatches)
                    checks.append(
                        VerificationCheck(
                            name="manifest_integrity",
                            passed=False,
                            message=f"Pinned manifest metadata mismatch: {msg}",
                        )
                    )
                    errors.append(msg)
                else:
                    checks.append(
                        VerificationCheck(
                            name="manifest_integrity",
                            passed=True,
                            message=f"Manifest SHA-256 verified ({manifest.sha256[:16]}...).",
                            details={
                                "sha256": manifest.sha256,
                                "primary_document": manifest.primary_document,
                            },
                        )
                    )
            except (FileNotFoundError, IntegrityError, ValueError) as exc:
                msg = f"Pinned filing verification failed for {filing_dir}: {exc}"
                checks.append(
                    VerificationCheck(
                        name="manifest_integrity",
                        passed=False,
                        message=msg,
                    )
                )
                errors.append(msg)
        else:
            checks.append(
                VerificationCheck(
                    name="manifest_integrity",
                    passed=False,
                    message="Skipped manifest check due to invalid CIK or accession number.",
                )
            )

        # 3. Verbatim citation & optional XBRL fact verification.
        if manifest is not None and filing_dir is not None and task.evidence:
            doc_path = filing_dir / manifest.primary_document
            raw_html, visible_text = self._load_document_texts(doc_path)
            cf_path = filing_dir / "companyfacts.json"

            citation_failures: list[str] = []
            matched_details: list[dict[str, Any]] = []

            for idx, item in enumerate(task.evidence):
                quote_clean = item.verbatim_quote.strip()
                if item.source_type == "html_quote" and len(quote_clean) < self.min_quote_length:
                    citation_failures.append(
                        f"evidence[{idx}]: quote too short ({len(quote_clean)} chars < {self.min_quote_length})."
                    )
                    continue

                q_res = verify_quote_in_document(item.verbatim_quote, raw_html, visible_text)
                if not q_res.matched:
                    citation_failures.append(
                        f"evidence[{idx}]: verbatim quote not found in pinned filing "
                        f"{manifest.primary_document}: {item.verbatim_quote[:80]!r}"
                    )
                else:
                    matched_details.append(
                        {
                            "index": idx,
                            "match_mode": q_res.match_mode,
                            "char_start": q_res.char_start,
                            "char_end": q_res.char_end,
                        }
                    )

                if item.xbrl_concept:
                    xbrl_err = self._verify_xbrl_evidence(
                        idx=idx,
                        item=item,
                        cf_path=cf_path,
                        accession_number=manifest.accession_number,
                    )
                    if xbrl_err:
                        citation_failures.append(xbrl_err)

            checks.append(
                VerificationCheck(
                    name="citation_verification",
                    passed=len(citation_failures) == 0,
                    message=(
                        f"All {len(task.evidence)} verbatim citation(s) verified in pinned filing."
                        if not citation_failures
                        else "; ".join(citation_failures)
                    ),
                    details={"matches": matched_details},
                )
            )
            errors.extend(citation_failures)
        else:
            checks.append(
                VerificationCheck(
                    name="citation_verification",
                    passed=False,
                    message="Cannot verify citations without a valid pinned filing and evidence list.",
                )
            )
            if manifest is not None and not task.evidence:
                errors.append("No evidence items supplied for citation verification.")

        # 4. Safe AST formula evaluation & epsilon match.
        computed_val: float | None = None
        abs_error: float | None = None
        effective_eps = min(self.epsilon, task.tolerance) if task.tolerance > 0 else self.epsilon

        try:
            computed_val = eval_formula(task.formula, task.variables)
            abs_error = abs(computed_val - float(task.ground_truth_value))
            within_tol = abs_error <= effective_eps
            if within_tol:
                checks.append(
                    VerificationCheck(
                        name="formula_verification",
                        passed=True,
                        message=(
                            f"Formula output {computed_val} matches ground_truth_value "
                            f"{task.ground_truth_value} (abs_error={abs_error:.3e} <= {effective_eps:.1e})."
                        ),
                        details={
                            "computed_value": computed_val,
                            "declared_value": task.ground_truth_value,
                            "abs_error": abs_error,
                            "epsilon": effective_eps,
                        },
                    )
                )
            else:
                msg = (
                    f"Arithmetic mismatch: formula evaluated to {computed_val}, "
                    f"declared ground_truth_value is {task.ground_truth_value} "
                    f"(abs_error={abs_error:.6g} > epsilon={effective_eps:.1e})."
                )
                checks.append(
                    VerificationCheck(
                        name="formula_verification",
                        passed=False,
                        message=msg,
                        details={
                            "computed_value": computed_val,
                            "declared_value": task.ground_truth_value,
                            "abs_error": abs_error,
                            "epsilon": effective_eps,
                        },
                    )
                )
                errors.append(msg)
        except (FormulaSecurityError, FormulaEvaluationError) as exc:
            msg = f"Formula evaluation failed: {exc}"
            checks.append(
                VerificationCheck(
                    name="formula_verification",
                    passed=False,
                    message=msg,
                )
            )
            errors.append(msg)

        passed = all(c.passed for c in checks) and len(errors) == 0
        return TaskVerificationResult(
            task_id=task.task_id,
            accession_number=norm_acc or task.accession_number,
            cik=norm_cik or task.cik,
            passed=passed,
            computed_value=computed_val,
            declared_value=task.ground_truth_value,
            abs_error=abs_error,
            checks=checks,
            errors=errors,
        )

    def _verify_xbrl_evidence(
        self,
        idx: int,
        item: EvidenceItem,
        cf_path: Path,
        accession_number: str,
    ) -> str | None:
        if not cf_path.exists():
            return f"evidence[{idx}]: XBRL concept {item.xbrl_concept!r} requested, but companyfacts.json is missing."
        if not item.xbrl_period_end:
            return f"evidence[{idx}]: XBRL concept {item.xbrl_concept!r} requires xbrl_period_end."
        try:
            helper = self._load_xbrl(cf_path)
            fact = helper.get_exact_fact(
                concept=item.xbrl_concept or "",
                period_end=item.xbrl_period_end,
                accession_number=accession_number,
                taxonomy=item.xbrl_taxonomy,
                unit=item.xbrl_unit,
                fiscal_period=item.xbrl_fiscal_period,
            )
        except (XBRLNotFoundError, XBRLAmbiguityError) as exc:
            return f"evidence[{idx}]: XBRL verification failed: {exc}"

        if item.expected_value is not None:
            if not isinstance(fact.value, (int, float)):
                return f"evidence[{idx}]: XBRL fact {fact.concept} has non-numeric value {fact.value!r}."
            diff = abs(float(fact.value) - float(item.expected_value))
            if diff > self.epsilon:
                return (
                    f"evidence[{idx}]: XBRL fact {fact.concept} value {fact.value} != "
                    f"expected_value {item.expected_value} (diff={diff:.6g})."
                )
        return None

    def verify_tasks(
        self,
        tasks: list[BenchmarkTask],
        report_path: str | Path | None = None,
    ) -> VerificationReport:
        """Verify a batch of tasks and optionally write `verification_report.json`."""
        results = [self.verify_task(t) for t in tasks]
        passed_count = sum(1 for r in results if r.passed)
        total = len(results)
        report = VerificationReport(
            generated_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            total_tasks=total,
            passed_tasks=passed_count,
            failed_tasks=total - passed_count,
            pass_rate=(passed_count / total) if total > 0 else 0.0,
            results=results,
        )
        if report_path is not None:
            out = Path(report_path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(
                json.dumps(report.model_dump(), indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        return report
