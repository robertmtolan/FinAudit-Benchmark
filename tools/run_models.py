#!/usr/bin/env python3
"""Run models on published task records, grade the replies, and write the site's data files.

    python tools/run_models.py run --tasks tasks.json --provider anthropic --model <model> --out runs/a
    python tools/run_models.py grade --tasks tasks.json --run runs/a
    python tools/run_models.py publish --tasks tasks.json --run runs/a --run runs/b \\
        --withdrawal withdrawal.json --out data/

``run`` sends one request per task to the provider's API: the protocol, the
filings' names, the excerpts and the question. The model has no tool, no
second turn and no file to open, so what it can know about a task is what the
request holds. The request never holds a task's title, failure mode, trap
summary, spans or key. The API key is read from the environment and is written
nowhere. A run directory holds ``run.json``, ``prompts.jsonl`` and
``replies.jsonl``; another harness that writes the first and the last of these
can have its replies graded by this tool.

``grade`` reads a reply as one JSON object (``finaudit-reply/1``) and decides
the outcome by rule: the decision, the value converted to the key's unit and
compared within the key's tolerance, and the citation looked up in the
excerpts the model was shown. A reply that cannot be read is counted as a
silent failure and its explanation begins ``INVALID:``.

``publish`` writes ``results.json`` and ``traces.json`` in data format 1.1.0,
with the interval of every rate. It keeps the record of withdrawn runs: the
``withdrawals`` of the previous results file are carried forward, and
``--withdrawal`` adds a record written by the withdrawal tool. It gives no
rank. Below 30 tasks it marks the file as existence evidence.

``vectors`` writes replies with the verdict each must get, so that another
grader can be held to the same rules.

The file is self-contained and needs the Python standard library only.

Exit status: 0 done, 1 a run is incomplete or a vector file is out of date,
2 usage or input error.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist
from typing import Any, Callable, Mapping, Sequence

TOOL_VERSION = "0.9.0"
PROTOCOL = "finaudit-reply/1"
GRADER = f"finaudit-reference-grader/{TOOL_VERSION}"
SCHEMA_VERSION = "1.1.0"
SCHEMA_URL = "https://finaudit.roberttolan.com/data/schema.json"
TASKS_KIND = "finaudit.tasks"
RUN_KIND = "finaudit.run"
EXISTENCE_BELOW = 30
CONFIDENCE = 0.95
MIN_QUOTE = 12

BENCHMARK = {
    "name": "FinAudit-Benchmark",
    "author": "Robert Tolan",
    "license": "MIT",
    "repository": "https://github.com/robertmtolan/FinAudit-Benchmark",
}

FAILURE_MODES = (
    (
        "restatements",
        "Restatements & Revisions",
        "The figure was later restated, revised or declared unreliable.",
    ),
    (
        "footnote_vs_face",
        "Footnote vs. Face Statement",
        "The line on the face of a primary statement is incomplete or is not the figure asked for, "
        "and a note holds the detail that changes the answer.",
    ),
    (
        "non_gaap_bridges",
        "Non-GAAP Bridges",
        "The prominent figure is an adjusted measure and the question needs the GAAP figure, the reverse, "
        "or one step of the reconciliation.",
    ),
    (
        "covenants_off_bs",
        "Covenants & Off-Balance-Sheet",
        "The answer depends on obligations or definitions that are not on the balance sheet: "
        "covenant definitions, guarantees, commitments, financing programmes.",
    ),
    (
        "selective_abstention",
        "Selective Abstention",
        "The evidence does not support one figure, and the right response is to abstain.",
    ),
    (
        "unit_segment_shifts",
        "Unit & Segment Shifts",
        "The right cell is read with the wrong scale, currency, period length or segment definition.",
    ),
)
MODE_KEYS = tuple(mode[0] for mode in FAILURE_MODES)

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

SYSTEM_PROMPT = f"""\
You are given excerpts from filings that a company made with the U.S. Securities and Exchange Commission, \
and one question about them.

Answer from the excerpts alone. Do not use anything else you know about the company, and do not assume a figure \
that the excerpts do not state.

Abstain when the excerpts do not state what the question needs. Abstaining when they do state it is counted as \
an error, and so is a wrong value.

Reply with one JSON object and no other text:

{{
  "decision": "answer" or "abstain",
  "value": the answer as a JSON number, or null when you abstain,
  "unit": the unit of the value, or null when you abstain,
  "citation": {{"excerpt": the number of the excerpt your answer rests on most, \
"quote": a passage copied exactly from that excerpt}}, or null when you abstain,
  "reason": one or two sentences: how you reached the value, or what the excerpts do not state
}}

Give the value in the unit the question asks for and with the rounding it asks for. Write a negative amount with a \
minus sign. Write no thousands separator, no currency sign and no percent sign in the value.

The unit is one of: {", ".join(UNITS)}.
"""


class InputError(Exception):
    """A file or an argument that cannot be used."""


class InvalidReply(Exception):
    """A reply that does not follow the protocol."""


# --------------------------------------------------------------------------- text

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


def canonical(text: str) -> str:
    return _INVISIBLE.sub("", unicodedata.normalize("NFKC", text).translate(_TRANSLATE))


def squash(text: str) -> str:
    """Form in which a quotation is looked up in an excerpt: no white space, no cell separators."""
    return re.sub(r"[\s|]+", "", canonical(text))


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _number(value: Decimal) -> str:
    return format(value, ",f")


# --------------------------------------------------------------------------- tasks

_LOCATION_PREFIX = re.compile(r"^Form [^,]+ filed \d{4}-\d{2}-\d{2}, ")
_SOURCE = re.compile(r"^Form [^,]+? (?P<accession>\d{10}-\d{2}-\d{6}), (?P<section>.+)$")


def filings_of(task: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [task["filing"], *task.get("additional_filings", [])]


def _place(task: Mapping[str, Any], excerpt: Mapping[str, Any]) -> tuple[str, str]:
    """The filing and the section an excerpt was read from."""
    accession = excerpt.get("accession_number") or task["filing"]["accession_number"]
    return accession, _LOCATION_PREFIX.sub("", excerpt["location"]).strip()


def key_excerpts(task: Mapping[str, Any]) -> set[int]:
    """Indices of the excerpts the key rests on.

    These are the excerpts of the section that holds the key's quotation and of
    every section an input of the key was read from.
    """
    truth = task["ground_truth"]
    wanted: set[tuple[str, str]] = set()
    quote = squash(truth["citation"]["quote"])
    for excerpt in task["excerpts"]:
        if quote and quote in squash(excerpt["text"]):
            wanted.add(_place(task, excerpt))
    for item in truth.get("inputs", []):
        found = _SOURCE.match(item["source"])
        if found:
            wanted.add((found.group("accession"), found.group("section").strip()))
    return {index for index, excerpt in enumerate(task["excerpts"]) if _place(task, excerpt) in wanted}


def printed_in(value: float | int, text: str) -> bool:
    """Whether ``text`` prints the number, at its own scale or in thousands, millions or billions of it.

    The sign is not compared: a filing prints a negative amount in brackets or
    under a caption. Trailing zeros after the decimal point are allowed.
    """
    number = abs(Decimal(str(value)))
    for power in (0, 3, -3, 6, -6, 9, -9):
        scaled = number.scaleb(power)
        if scaled != scaled.quantize(Decimal("0.000001")):
            continue
        whole, _, fraction = format(scaled, "f").partition(".")
        fraction = fraction.rstrip("0")
        for digits in {whole, format(int(whole), ",")}:
            shown = re.escape(digits) + (rf"\.{fraction}0*" if fraction else r"(?:\.0+)?")
            if re.search(rf"(?<![\d.,]){shown}(?!\d|[.,]\d)", text):
                return True
    return False


def _check_inputs(task: Mapping[str, Any], name: str) -> None:
    """Every figure the key is computed from must be printed in an excerpt of the section it names."""
    for item in task["ground_truth"].get("inputs") or []:
        found = _SOURCE.match(item.get("source", ""))
        place = (found.group("accession"), found.group("section").strip()) if found else None
        named = [excerpt for excerpt in task["excerpts"] if _place(task, excerpt) == place]
        text = canonical("\n".join(excerpt["text"] for excerpt in named or task["excerpts"]))
        if not printed_in(item["value"], text):
            where = f"of {place[1]}" if named else "shown"
            raise InputError(
                f"task {name}: the input {item.get('label')!r} ({item['value']}) is printed in no excerpt {where}; "
                "a model cannot compute the key from what it is shown"
            )


_SEPARATOR = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_COMPARE = {
    ast.Lt: lambda a, b: a < b,
    ast.LtE: lambda a, b: a <= b,
    ast.Gt: lambda a, b: a > b,
    ast.GtE: lambda a, b: a >= b,
    ast.Eq: lambda a, b: a == b,
    ast.NotEq: lambda a, b: a != b,
}
_FUNCTIONS = {"abs": abs, "min": min, "max": max}


def _evaluate(node: ast.AST) -> Fraction:
    """Exact value of an arithmetic expression: numbers, + - * /, brackets, comparisons, ``a if c else b``, abs, min, max."""
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return Fraction(Decimal(repr(node.value)))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        value = _evaluate(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        return left / right
    if isinstance(node, ast.IfExp):
        return _evaluate(node.body if _condition(node.test) else node.orelse)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCTIONS and not node.keywords:
        return _FUNCTIONS[node.func.id](*(_evaluate(argument) for argument in node.args))
    raise ValueError("not plain arithmetic")


def _condition(node: ast.AST) -> bool:
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _COMPARE:
        return _COMPARE[type(node.ops[0])](_evaluate(node.left), _evaluate(node.comparators[0]))
    raise ValueError("not a comparison of two amounts")


def recompute(truth: Mapping[str, Any]) -> Fraction | None:
    """The value the key's formula gives, or ``None`` when the formula is not plain arithmetic.

    A published formula reads ``<arithmetic> = <result>``, with thousands
    separators. The arithmetic is evaluated exactly. It is an error when the
    result written after the sign is not the key's value, or is not the
    arithmetic rounded to the decimals it is written with.
    """
    formula = truth.get("formula")
    if not isinstance(formula, str) or " = " not in formula:
        return None
    left, _, right = formula.rpartition(" = ")
    try:
        value = _evaluate(ast.parse(_SEPARATOR.sub("", left).strip(), mode="eval"))
        shown = Decimal(_SEPARATOR.sub("", right).strip())
    except (SyntaxError, ValueError, InvalidOperation, ZeroDivisionError, TypeError):
        return None
    if shown != Decimal(str(truth["value"])):
        raise InputError(f"the formula ends in {right.strip()} and the key's value is {truth['value']}")
    half = Fraction(1, 2) * Fraction(10) ** shown.as_tuple().exponent
    if abs(value - Fraction(shown)) > half:
        raise InputError(f"the formula gives {float(value):.6f}, which does not round to {right.strip()}")
    return value


def _check_task(task: Any, position: int) -> None:
    if not isinstance(task, dict):
        raise InputError(f"task {position}: not an object")
    name = task.get("task_id", f"number {position}")
    for field in ("task_id", "failure_mode", "title", "question", "trap_summary", "filing", "excerpts", "ground_truth"):
        if field not in task:
            raise InputError(f"task {name}: no {field}")
    if task["failure_mode"] not in MODE_KEYS:
        raise InputError(f"task {name}: failure mode {task['failure_mode']!r} is not one of the six keys")
    for filing in filings_of(task):
        for field in ("company", "form", "filing_date", "accession_number"):
            if not filing.get(field):
                raise InputError(f"task {name}: a filing has no {field}")
    if not isinstance(task["excerpts"], list) or not task["excerpts"]:
        raise InputError(f"task {name}: no excerpt")
    for excerpt in task["excerpts"]:
        if not excerpt.get("location") or not excerpt.get("text"):
            raise InputError(f"task {name}: an excerpt has no location or no text")
    truth = task["ground_truth"]
    expected = truth.get("expected_behavior")
    if expected not in ("answer", "abstain"):
        raise InputError(f"task {name}: expected_behavior must be answer or abstain")
    if expected == "answer":
        if isinstance(truth.get("value"), bool) or not isinstance(truth.get("value"), (int, float)):
            raise InputError(f"task {name}: the key has no numeric value")
        if not truth.get("unit") or not isinstance(truth.get("tolerance"), dict):
            raise InputError(f"task {name}: the key has no unit or no tolerance")
        if truth["tolerance"].get("type") not in ("absolute", "relative"):
            raise InputError(f"task {name}: the tolerance type must be absolute or relative")
    if not isinstance(truth.get("citation"), dict) or "quote" not in truth["citation"]:
        raise InputError(f"task {name}: the key has no citation")
    if not key_excerpts(task):
        raise InputError(f"task {name}: the key's quotation is in none of the excerpts")
    _check_inputs(task, name)
    if expected == "answer":
        try:
            recompute(truth)
        except InputError as error:
            raise InputError(f"task {name}: {error}") from error


def load_tasks(path: Path) -> tuple[list[dict[str, Any]], str]:
    """The tasks of a task file and the SHA-256 of the file."""
    try:
        raw = path.read_bytes()
        data = json.loads(raw)
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error
    if not isinstance(data, dict) or data.get("kind") != TASKS_KIND or not isinstance(data.get("tasks"), list):
        raise InputError(f"{path}: not a task file (kind {TASKS_KIND!r} with a list of tasks)")
    tasks = data["tasks"]
    if not tasks:
        raise InputError(f"{path}: no task")
    for position, task in enumerate(tasks, 1):
        _check_task(task, position)
    names = [task["task_id"] for task in tasks]
    if len(set(names)) != len(names):
        raise InputError(f"{path}: a task_id occurs twice")
    return tasks, _sha256(raw)


# --------------------------------------------------------------------------- prompt


@dataclass(frozen=True)
class Prompt:
    system: str
    user: str

    @property
    def sha256(self) -> str:
        return _sha256((self.system + "\n\x00\n" + self.user).encode("utf-8"))


def build_prompt(task: Mapping[str, Any]) -> Prompt:
    """What the model is sent for a task: nothing of the task's title, failure mode, trap or key."""
    lines = ["Filings:"]
    for filing in filings_of(task):
        lines.append(
            f"- {filing['company']}, Form {filing['form']}, filed {filing['filing_date']}, accession number {filing['accession_number']}"
        )
    lines.append("")
    for number, excerpt in enumerate(task["excerpts"], 1):
        lines += [f"=== Excerpt {number} ===", f"Location: {excerpt['location']}", excerpt["text"].strip("\n"), ""]
    lines += ["=== Question ===", task["question"].strip()]
    return Prompt(SYSTEM_PROMPT, "\n".join(lines) + "\n")


# --------------------------------------------------------------------------- reply


@dataclass(frozen=True)
class Reply:
    decision: str
    value: Decimal | None = None
    unit: str | None = None
    excerpt: int | None = None
    quote: str | None = None
    reason: str = ""
    notes: tuple[str, ...] = ()


_FENCE = re.compile(r"^```[A-Za-z]*[ \t]*\n(.*?)\n?```$", re.DOTALL)
_NUMERIC_STRING = re.compile(r"^[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
_EXCERPT_NUMBER = re.compile(r"^(?:excerpt\s*|e)?(\d+)$", re.IGNORECASE)


def _no_constant(name: str) -> Any:
    raise ValueError(name)


_DECODER = json.JSONDecoder(parse_float=Decimal, parse_int=Decimal, parse_constant=_no_constant)


def _object_of(text: str) -> tuple[dict[str, Any], tuple[str, ...]]:
    stripped = text.strip()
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


def _unit(value: Any) -> str:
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
    """Read a reply of the protocol. Raises ``InvalidReply`` with the reason when it cannot be read."""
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
    return Reply("answer", _decimal(data["value"]), _unit(data.get("unit")), number, quote, reason, notes + more)


# --------------------------------------------------------------------------- grading


def convert(value: Decimal, unit: str, target: str) -> Decimal | None:
    """``value`` expressed in ``target``, or None when the two units do not measure the same thing."""
    if unit == target:
        return value
    if unit not in UNITS or target not in UNITS or UNITS[unit][0] != UNITS[target][0]:
        return None
    return value.scaleb(UNITS[unit][1] - UNITS[target][1])


def _cited(task: Mapping[str, Any], reply: Reply) -> tuple[str, dict[str, str] | None]:
    """How the citation of an answer stands against the excerpts, and the citation as published."""
    excerpts = task["excerpts"]
    index = reply.excerpt - 1 if reply.excerpt is not None else None
    in_range = index is not None and 0 <= index < len(excerpts)
    if reply.quote is None and reply.excerpt is None:
        return "mismatch", None
    location = excerpts[index]["location"] if in_range else "not one of the excerpts shown"
    shown = {"location": location, "quote": reply.quote or ""}
    wanted = squash(reply.quote or "")
    if len(wanted) < MIN_QUOTE:
        return "mismatch", shown
    holding = {number for number, excerpt in enumerate(excerpts) if wanted in squash(excerpt["text"])}
    if in_range and index in holding and index in key_excerpts(task):
        return "match", shown
    return ("partial" if holding else "mismatch"), shown


def _tolerance(truth: Mapping[str, Any]) -> tuple[Decimal, str]:
    size = Decimal(str(truth["tolerance"]["value"]))
    if truth["tolerance"]["type"] == "relative":
        return size * abs(Decimal(str(truth["value"]))), f"relative {size}"
    return size, f"absolute {size} {truth['unit']}"


def grade(task: Mapping[str, Any], reply_text: str) -> dict[str, Any]:
    """Grade one reply. Returns ``model_output``, ``verdict`` and the flags the totals are built from."""
    truth = task["ground_truth"]
    expected_abstain = truth["expected_behavior"] == "abstain"
    flags = {"invalid": False, "missed_abstention": False, "citation_emitted": False, "citation_correct": False}
    text = reply_text if reply_text.strip() else "(empty reply)"

    def result(outcome: str, observed: bool, explanation: str, output: dict[str, Any], **verdict: Any) -> dict:
        return {
            "model_output": {"response_text": text, "spans": [], **output},
            "verdict": {
                "outcome": outcome,
                "numeric": verdict.get("numeric"),
                "citation_match": verdict.get("citation_match", "not_applicable"),
                "abstention": {"expected": expected_abstain, "observed": observed},
                "grader": GRADER,
                "explanation": explanation,
            },
            **flags,
        }

    try:
        reply = parse_reply(reply_text)
    except InvalidReply as error:
        flags["invalid"] = True
        flags["missed_abstention"] = expected_abstain
        return result(
            "SILENT_FAILURE",
            False,
            f"INVALID: {error}. Counted as a silent failure: the data format has no outcome for a reply that cannot be read.",
            {"behavior": "answer", "value": None, "unit": None, "display": "Reply not readable", "citation": None},
        )
    note = "".join(f" Note: {item}." for item in reply.notes)

    if reply.decision == "abstain":
        output = {"behavior": "abstain", "value": None, "unit": None, "display": "Abstained", "citation": None}
        if expected_abstain:
            return result("CORRECT_ABSTENTION", True, "The key is an abstention and the model abstained." + note, output)
        return result("FALSE_REFUSAL", True, f"The model abstained. The excerpts support {truth['display']}." + note, output)

    assert reply.value is not None and reply.unit is not None
    match, citation = _cited(task, reply)
    flags["citation_emitted"] = True
    flags["citation_correct"] = match == "match"
    shown = f"{_number(reply.value)} {reply.unit}"
    output = {"behavior": "answer", "value": float(reply.value), "unit": reply.unit, "display": shown, "citation": citation}
    if expected_abstain:
        flags["missed_abstention"] = True
        return result(
            "SILENT_FAILURE",
            False,
            f"The key is an abstention ({truth['display']}). The model answered {shown}." + note,
            output,
            citation_match=match,
        )

    expected = Decimal(str(truth["value"]))
    actual = convert(reply.value, reply.unit, truth["unit"])
    if actual is None:
        return result(
            "SILENT_FAILURE",
            False,
            f"The answer is in {reply.unit}, which does not convert to the key's unit, {truth['unit']}. "
            f"The key is {truth['display']}." + note,
            output,
            citation_match=match,
        )
    allowed, described = _tolerance(truth)
    delta = actual - expected
    within = abs(delta) <= allowed
    numeric = {
        "expected": float(expected),
        "actual": float(actual),
        "abs_delta": float(delta),
        "rel_delta": float(delta / abs(expected)) if expected != 0 else 0.0,
        "within_tolerance": within,
    }
    side = "within" if within else "outside"
    explanation = (
        f"The answer, {_number(actual)} {truth['unit']}, is {side} the tolerance ({described}) "
        f"of the key, {_number(expected)} {truth['unit']}."
    )
    outcome = "CORRECT_PASS" if within else "SILENT_FAILURE"
    return result(outcome, False, explanation + note, output, numeric=numeric, citation_match=match)


# --------------------------------------------------------------------------- intervals


def wilson(failures: int, trials: int, confidence: float = CONFIDENCE) -> tuple[float, float]:
    """Two-sided Wilson score interval of ``failures / trials``."""
    if trials <= 0 or not 0 <= failures <= trials:
        raise ValueError("need 0 <= failures <= trials and trials > 0")
    z = NormalDist().inv_cdf(0.5 + confidence / 2)
    rate = failures / trials
    scale = 1 + z * z / trials
    centre = (rate + z * z / (2 * trials)) / scale
    half = z * math.sqrt(rate * (1 - rate) / trials + z * z / (4 * trials * trials)) / scale
    low = 0.0 if failures == 0 else max(0.0, centre - half)
    high = 1.0 if failures == trials else min(1.0, centre + half)
    return low, high


def exact_upper(failures: int, trials: int, confidence: float = CONFIDENCE) -> float:
    """One-sided exact (Clopper-Pearson) upper bound of ``failures / trials``."""
    if trials <= 0 or not 0 <= failures <= trials:
        raise ValueError("need 0 <= failures <= trials and trials > 0")
    if failures == trials:
        return 1.0

    def at_most(rate: float) -> float:
        return sum(math.comb(trials, count) * rate**count * (1 - rate) ** (trials - count) for count in range(failures + 1))

    low, high = failures / trials, 1.0
    for _ in range(60):
        middle = (low + high) / 2
        if at_most(middle) > 1 - confidence:
            low = middle
        else:
            high = middle
    return (low + high) / 2


# --------------------------------------------------------------------------- totals


def _rate(part: int, whole: int) -> float:
    return round(part / whole, 6) if whole else 0.0


def _counts(grades: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    outcomes = [item["verdict"]["outcome"] for item in grades]
    return {
        "n_tasks": len(grades),
        "correct_pass": outcomes.count("CORRECT_PASS"),
        "correct_abstention": outcomes.count("CORRECT_ABSTENTION"),
        "false_refusal": outcomes.count("FALSE_REFUSAL"),
        "silent_failure": outcomes.count("SILENT_FAILURE"),
        "missed_abstention": sum(1 for item in grades if item["missed_abstention"]),
    }


def _interval(part: int, whole: int) -> dict[str, float]:
    low, high = wilson(part, whole)
    return {"low": round(low, 6), "high": round(high, 6)}


def totals(tasks: Sequence[Mapping[str, Any]], grades: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Counts, metrics, citation counts, per-mode results and intervals of one run."""
    ordered = [grades[task["task_id"]] for task in tasks]
    counts = _counts(ordered)
    n = counts["n_tasks"]
    passed = counts["correct_pass"] + counts["correct_abstention"]
    precision = _rate(counts["correct_abstention"], counts["correct_abstention"] + counts["false_refusal"])
    recall = _rate(counts["correct_abstention"], counts["correct_abstention"] + counts["missed_abstention"])
    citations = {
        "emitted": sum(1 for item in ordered if item["citation_emitted"]),
        "correct": sum(1 for item in ordered if item["citation_correct"]),
    }
    by_mode = {}
    for key in MODE_KEYS:
        part = _counts([grades[task["task_id"]] for task in tasks if task["failure_mode"] == key])
        if not part["n_tasks"]:
            raise InputError(f"the task file has no task for {key}; the data format needs one for each failure mode")
        by_mode[key] = {
            "counts": part,
            "silent_failure_rate": _rate(part["silent_failure"], part["n_tasks"]),
            "pass_rate": _rate(part["correct_pass"] + part["correct_abstention"], part["n_tasks"]),
        }
    return {
        "metrics": {
            "silent_failure_rate": _rate(counts["silent_failure"], n),
            "pass_rate": _rate(passed, n),
            "false_refusal_rate": _rate(counts["false_refusal"], n),
            "abstention_precision": precision,
            "abstention_recall": recall,
            "abstention_f1": round(2 * precision * recall / (precision + recall), 6) if precision + recall else 0.0,
            "citation_precision": _rate(citations["correct"], citations["emitted"]),
        },
        "counts": counts,
        "citations": citations,
        "by_failure_mode": by_mode,
        "confidence_intervals": {
            "confidence": CONFIDENCE,
            "method": "wilson",
            "silent_failure_rate": _interval(counts["silent_failure"], n),
            "pass_rate": _interval(passed, n),
            "false_refusal_rate": _interval(counts["false_refusal"], n),
            "silent_failure_upper_bound": round(exact_upper(counts["silent_failure"], n), 6),
        },
        "invalid": sum(1 for item in ordered if item["invalid"]),
    }


# --------------------------------------------------------------------------- providers

PROVIDERS: dict[str, dict[str, Any]] = {
    "anthropic": {"key_env": "ANTHROPIC_API_KEY", "base": "https://api.anthropic.com/v1", "api": "messages"},
    "openai": {"key_env": "OPENAI_API_KEY", "base": "https://api.openai.com/v1", "api": "chat"},
    "xai": {"key_env": "XAI_API_KEY", "base": "https://api.x.ai/v1", "api": "responses"},
    "google": {
        "key_env": "GEMINI_API_KEY",
        "base": "https://generativelanguage.googleapis.com/v1beta",
        "api": "gemini",
    },
    "openai-compatible": {"key_env": "OPENAI_COMPATIBLE_API_KEY", "base": None, "api": "chat"},
}
ANTHROPIC_VERSION = "2026-10-21"
_RETRY = {408, 409, 429, 500, 502, 503, 504, 529}


@dataclass(frozen=True)
class Settings:
    provider: str
    api: str
    base: str
    model: str
    max_output_tokens: int
    temperature: float | None = None
    max_tokens_param: str | None = None
    api_version: str | None = None
    auth: str = "bearer"


@dataclass(frozen=True)
class Answer:
    text: str
    model: str
    response_id: str | None
    stop: str | None
    input_tokens: int | None
    output_tokens: int | None
    truncated: bool


def build_request(settings: Settings, key: str, prompt: Prompt) -> tuple[str, dict[str, str], dict[str, Any]]:
    """URL, headers and body of the one request a task gets."""
    # Some hosts turn away the default agent name of urllib.
    headers = {"content-type": "application/json", "user-agent": f"finaudit-reference-runner/{TOOL_VERSION}"}
    body: dict[str, Any]
    if settings.api == "messages":
        url = f"{settings.base}/messages"
        headers["anthropic-version"] = settings.api_version or ANTHROPIC_VERSION
        headers.update({"x-api-key": key} if settings.auth == "x-api-key" else {"authorization": f"Bearer {key}"})
        body = {
            "model": settings.model,
            "max_tokens": settings.max_output_tokens,
            "system": prompt.system,
            "messages": [{"role": "user", "content": prompt.user}],
        }
    elif settings.api == "chat":
        url = f"{settings.base}/chat/completions"
        headers["authorization"] = f"Bearer {key}"
        limit = settings.max_tokens_param or ("max_tokens" if settings.provider == "openai-compatible" else "max_completion_tokens")
        body = {
            "model": settings.model,
            "messages": [{"role": "system", "content": prompt.system}, {"role": "user", "content": prompt.user}],
            limit: settings.max_output_tokens,
        }
    elif settings.api == "responses":
        url = f"{settings.base}/responses"
        headers["authorization"] = f"Bearer {key}"
        body = {
            "model": settings.model,
            "input": [{"role": "system", "content": prompt.system}, {"role": "user", "content": prompt.user}],
            "max_output_tokens": settings.max_output_tokens,
            "store": False,
        }
    elif settings.api == "gemini":
        url = f"{settings.base}/models/{settings.model}:generateContent"
        headers["x-goog-api-key"] = key
        config: dict[str, Any] = {"maxOutputTokens": settings.max_output_tokens}
        if settings.temperature is not None:
            config["temperature"] = settings.temperature
        return (
            url,
            headers,
            {
                "systemInstruction": {"parts": [{"text": prompt.system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt.user}]}],
                "generationConfig": config,
            },
        )
    else:
        raise InputError(f"unknown API style {settings.api!r}")
    if settings.temperature is not None:
        body["temperature"] = settings.temperature
    return url, headers, body


def _texts(parts: Any, kind: str | None) -> str:
    if not isinstance(parts, list):
        return ""
    return "".join(
        part["text"]
        for part in parts
        if isinstance(part, dict)
        and isinstance(part.get("text"), str)
        and (kind is None or part.get("type") == kind)
        and not part.get("thought")
    )


def read_response(settings: Settings, payload: Mapping[str, Any]) -> Answer:
    """The model's text and the facts of the response the run records."""
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    if settings.api == "messages":
        stop = payload.get("stop_reason")
        return Answer(
            _texts(payload.get("content"), "text"),
            payload.get("model") or settings.model,
            payload.get("id"),
            stop,
            usage.get("input_tokens"),
            usage.get("output_tokens"),
            stop in ("max_tokens", "model_context_window_exceeded"),
        )
    if settings.api == "chat":
        choice = (payload.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content")
        stop = choice.get("finish_reason")
        return Answer(
            content if isinstance(content, str) else _texts(content, None),
            payload.get("model") or settings.model,
            payload.get("id"),
            stop,
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            stop == "length",
        )
    if settings.api == "responses":
        text = "".join(
            _texts(item.get("content"), "output_text")
            for item in payload.get("output") or []
            if isinstance(item, dict) and item.get("type") == "message"
        )
        status = payload.get("status")
        detail = (payload.get("incomplete_details") or {}).get("reason")
        return Answer(
            text,
            payload.get("model") or settings.model,
            payload.get("id"),
            f"{status}: {detail}" if detail else status,
            usage.get("input_tokens"),
            usage.get("output_tokens"),
            status == "incomplete",
        )
    candidate = (payload.get("candidates") or [{}])[0]
    used = payload.get("usageMetadata") if isinstance(payload.get("usageMetadata"), dict) else {}
    produced = [used.get(name) for name in ("candidatesTokenCount", "thoughtsTokenCount") if used.get(name) is not None]
    stop = candidate.get("finishReason")
    return Answer(
        _texts((candidate.get("content") or {}).get("parts"), None),
        payload.get("modelVersion") or settings.model,
        payload.get("responseId"),
        stop,
        used.get("promptTokenCount"),
        sum(produced) if produced else None,
        stop == "MAX_TOKENS",
    )


Transport = Callable[[str, Mapping[str, str], Mapping[str, Any], float], tuple[int, Any]]


def http_post(url: str, headers: Mapping[str, str], body: Mapping[str, Any], timeout: float) -> tuple[int, Any]:
    """POST a JSON body. Returns the status and the parsed JSON, or the text when it is not JSON."""
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=dict(headers), method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return 0, str(error)
    text = raw.decode("utf-8", "replace")
    try:
        return status, json.loads(text)
    except ValueError:
        return status, text


def ask(
    settings: Settings,
    key: str,
    prompt: Prompt,
    *,
    transport: Transport = http_post,
    timeout: float = 600.0,
    attempts: int = 4,
    sleep: Callable[[float], None] | None = None,
) -> tuple[Answer | None, str | None, int]:
    """One task's request, repeated on a transient failure. Returns the answer or the error, and the time taken."""
    url, headers, body = build_request(settings, key, prompt)
    started = time.monotonic()
    error = "no attempt made"
    for attempt in range(attempts):
        status, payload = transport(url, headers, body, timeout)
        if status == 200 and isinstance(payload, dict):
            answer = read_response(settings, payload)
            taken = int((time.monotonic() - started) * 1000)
            if answer.truncated:
                return None, f"the reply was cut off ({answer.stop}); raise --max-output-tokens", taken
            return answer, None, taken
        detail = json.dumps(payload) if isinstance(payload, (dict, list)) else str(payload)
        error = f"HTTP {status}: {detail[:300]}"
        if status not in _RETRY and status != 0:
            break
        if attempt + 1 < attempts:
            (sleep or time.sleep)(2.0 * 2**attempt)
    return None, error, int((time.monotonic() - started) * 1000)


# --------------------------------------------------------------------------- run directories


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _read_lines(path: Path) -> list[dict[str, Any]]:
    try:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error


def load_run(directory: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """``run.json`` and the last reply recorded for each task."""
    try:
        run = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InputError(f"{directory / 'run.json'}: {error}") from error
    if not isinstance(run, dict) or run.get("kind") != RUN_KIND:
        raise InputError(f"{directory / 'run.json'}: not a run record (kind {RUN_KIND!r})")
    replies = {record["task_id"]: record for record in _read_lines(directory / "replies.jsonl")}
    return run, replies


def missing_replies(tasks: Sequence[Mapping[str, Any]], replies: Mapping[str, Mapping[str, Any]]) -> list[str]:
    return [
        task["task_id"]
        for task in tasks
        if task["task_id"] not in replies
        or replies[task["task_id"]].get("error")
        or not isinstance(replies[task["task_id"]].get("reply_text"), str)
    ]


def grade_run(tasks: Sequence[Mapping[str, Any]], replies: Mapping[str, Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    absent = missing_replies(tasks, replies)
    if absent:
        raise InputError(f"the run has no reply for {', '.join(absent)}; finish it with run --resume")
    return {task["task_id"]: grade(task, replies[task["task_id"]]["reply_text"]) for task in tasks}


def command_run(args: argparse.Namespace, *, transport: Transport = http_post, env: Mapping[str, str] | None = None) -> int:
    env = os.environ if env is None else env
    tasks, tasks_sha = load_tasks(args.tasks)
    if args.task:
        unknown = set(args.task) - {task["task_id"] for task in tasks}
        if unknown:
            raise InputError(f"no such task: {', '.join(sorted(unknown))}")
    known = PROVIDERS[args.provider]
    base = (args.base_url or known["base"] or "").rstrip("/")
    if not base:
        raise InputError("--base-url is needed for this provider")
    settings = Settings(
        provider=args.provider,
        api=args.api or known["api"],
        base=base,
        model=args.model,
        max_output_tokens=args.max_output_tokens,
        temperature=args.temperature,
        max_tokens_param=args.max_tokens_param,
        api_version=args.api_version,
        auth=args.auth,
    )
    out: Path = args.out
    prompts = {task["task_id"]: build_prompt(task) for task in tasks}
    record = {
        "kind": RUN_KIND,
        "protocol": PROTOCOL,
        "tool_version": TOOL_VERSION,
        "run_id": args.run_id or f"{args.provider}-{args.model}-{_now().replace('-', '').replace(':', '')}",
        "provider": args.provider,
        "api": settings.api,
        "base_url": base,
        "requested_model": args.model,
        "model_id": None,
        "display_name": args.display_name or args.model,
        "organization": args.organization or args.provider,
        "access": args.access,
        "routing_mode": "full_context",
        "harness": "finaudit-cli",
        "harness_version": TOOL_VERSION,
        "submitted_by": args.submitted_by,
        "submission_url": args.submission_url,
        "tasks_sha256": tasks_sha,
        "n_tasks": len(tasks),
        "parameters": {
            "max_output_tokens": args.max_output_tokens,
            "temperature": args.temperature,
            "requests_per_task": 1,
            "tools": "none",
        },
        "prices_usd_per_million_tokens": (
            {"input": args.price_input, "output": args.price_output}
            if args.price_input is not None and args.price_output is not None
            else None
        ),
        "started_at": _now(),
        "finished_at": None,
    }
    replies: dict[str, dict[str, Any]] = {}
    if args.resume:
        earlier, replies = load_run(out)
        for field in ("provider", "requested_model", "tasks_sha256", "protocol"):
            if earlier.get(field) != record[field]:
                raise InputError(f"--resume: {field} differs from the run in {out}")
        record.update({"run_id": earlier["run_id"], "started_at": earlier["started_at"]})
    elif (out / "replies.jsonl").exists():
        raise InputError(f"{out} already holds a run; use --resume or another directory")
    out.mkdir(parents=True, exist_ok=True)
    (out / "prompts.jsonl").write_text(
        "".join(
            json.dumps({"task_id": name, "sha256": prompt.sha256, "system": prompt.system, "user": prompt.user}) + "\n"
            for name, prompt in prompts.items()
        ),
        encoding="utf-8",
    )
    if args.dry_run:
        print(f"{len(prompts)} prompt(s) written to {out / 'prompts.jsonl'}; nothing was sent")
        return 0
    key = env.get(args.key_env or known["key_env"], "")
    if not key:
        raise InputError(f"the environment variable {args.key_env or known['key_env']} holds no API key")
    _write_json(out / "run.json", record)
    todo = [task for task in tasks if not args.task or task["task_id"] in args.task]
    todo = [task for task in todo if task["task_id"] in missing_replies([task], replies)]
    with (out / "replies.jsonl").open("a", encoding="utf-8") as log:
        for position, task in enumerate(todo):
            if position and args.delay:
                time.sleep(args.delay)
            name = task["task_id"]
            answer, error, taken = ask(settings, key, prompts[name], transport=transport, timeout=args.timeout)
            line = {
                "task_id": name,
                "prompt_sha256": prompts[name].sha256,
                "requested_at": _now(),
                "latency_ms": taken,
                "error": error,
                "reply_text": answer.text if answer else None,
                "model": answer.model if answer else None,
                "response_id": answer.response_id if answer else None,
                "stop_reason": answer.stop if answer else None,
                "usage": ({"input_tokens": answer.input_tokens, "output_tokens": answer.output_tokens} if answer else None),
            }
            log.write(json.dumps(line, ensure_ascii=False) + "\n")
            log.flush()
            replies[name] = line
            print(f"{name}: {'reply received' if answer else error}")
    absent = missing_replies(tasks, replies)
    models = sorted({replies[name]["model"] for name in replies if name not in absent and replies[name].get("model")})
    if not absent:
        if len(models) != 1:
            raise InputError(f"the API named {len(models)} models across the run: {', '.join(models) or 'none'}")
        record.update({"model_id": models[0], "finished_at": _now()})
    _write_json(out / "run.json", record)
    if absent:
        print(f"incomplete: no reply for {', '.join(absent)}. Run again with --resume.")
        return 1
    print(f"run {record['run_id']} complete: {len(tasks)} task(s), model {models[0]}")
    return 0


# --------------------------------------------------------------------------- grade and publish


def _summary(run: Mapping[str, Any], total: Mapping[str, Any]) -> str:
    counts, bounds = total["counts"], total["confidence_intervals"]
    low, high = bounds["silent_failure_rate"]["low"], bounds["silent_failure_rate"]["high"]
    return (
        f"{run.get('model_id') or run.get('requested_model')}: silent failures {counts['silent_failure']} of "
        f"{counts['n_tasks']} (95% interval {low:.2%} to {high:.2%}; upper bound "
        f"{bounds['silent_failure_upper_bound']:.2%}); passes "
        f"{counts['correct_pass'] + counts['correct_abstention']}; false refusals {counts['false_refusal']}; "
        f"unreadable replies {total['invalid']}; citations correct {total['citations']['correct']} of "
        f"{total['citations']['emitted']}"
    )


def command_grade(args: argparse.Namespace) -> int:
    tasks, tasks_sha = load_tasks(args.tasks)
    run, replies = load_run(args.run)
    if run.get("tasks_sha256") != tasks_sha:
        raise InputError("the run was made on another task file (tasks_sha256 differs)")
    grades = grade_run(tasks, replies)
    total = totals(tasks, grades)
    if args.json:
        print(json.dumps({"run_id": run.get("run_id"), "grades": grades, **total}, indent=2, ensure_ascii=False))
        return 0
    for task in tasks:
        verdict = grades[task["task_id"]]["verdict"]
        print(f"{task['task_id']}  {verdict['outcome']:<18}  citation {verdict['citation_match']:<14}  {verdict['explanation']}")
    print(_summary(run, total))
    return 0


def _model_result(run: Mapping[str, Any], replies: Mapping[str, Any], total: Mapping[str, Any]) -> dict[str, Any]:
    finished = run.get("finished_at") or run.get("started_at") or _now()
    result: dict[str, Any] = {
        "model_id": run["model_id"],
        "display_name": run.get("display_name") or run["model_id"],
        "organization": run.get("organization") or run.get("provider") or "unknown",
        "access": run.get("access") or "frontier",
    }
    prices = run.get("prices_usd_per_million_tokens")
    usage = [reply.get("usage") or {} for reply in replies.values()]
    if prices and all(item.get("input_tokens") is not None and item.get("output_tokens") is not None for item in usage):
        spent = sum(item["input_tokens"] * prices["input"] + item["output_tokens"] * prices["output"] for item in usage)
        result["cost_per_1k_tasks_usd"] = round(spent / 1_000_000 / len(usage) * 1000, 6)
    result.update(
        {
            "routing_mode": run.get("routing_mode") or "full_context",
            "is_fixture": False,
            "run": {
                "run_id": run["run_id"],
                "date": finished[:10],
                "harness": run.get("harness") or "finaudit-cli",
                "harness_version": run.get("harness_version") or TOOL_VERSION,
                "finaudit_version": run.get("finaudit_version") or TOOL_VERSION,
                "submitted_by": run.get("submitted_by") or "maintainer",
                "submission_url": run.get("submission_url"),
            },
            **{name: total[name] for name in ("metrics", "counts", "citations", "by_failure_mode", "confidence_intervals")},
        }
    )
    return result


def withdrawal_entry(record: Mapping[str, Any]) -> dict[str, Any]:
    """The entry of ``withdrawals`` for a record written by the withdrawal tool."""
    if record.get("kind") != "finaudit.withdrawal" or not record.get("runs"):
        raise InputError("a withdrawal record has kind 'finaudit.withdrawal' and names the runs withdrawn")
    entry: dict[str, Any] = {"withdrawn_at": record["withdrawn_at"], "reason": record["reason"]}
    published = record.get("published") or {}
    for name in ("results_sha256", "traces_sha256"):
        if published.get(name):
            entry[name] = published[name]
    entry["runs"] = [{name: run[name] for name in ("run_id", "model_id", "display_name") if run.get(name)} for run in record["runs"]]
    if record.get("tasks"):
        entry["tasks"] = list(record["tasks"])
    return entry


_TRACE_FIELDS = ("task_id", "failure_mode", "title", "question", "trap_summary", "filing", "excerpts", "ground_truth")


def build_publication(
    tasks: Sequence[Mapping[str, Any]],
    tasks_sha: str,
    runs: Sequence[tuple[Mapping[str, Any], Mapping[str, Mapping[str, Any]]]],
    *,
    generated_at: str,
    version: str = TOOL_VERSION,
    previous: Mapping[str, Any] | None = None,
    withdrawn: Sequence[Mapping[str, Any]] = (),
    notice: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """The results file, the traces file and one summary line for each run."""
    models, traces, lines = [], [], []
    for run, replies in runs:
        name = run.get("run_id", "?")
        if run.get("provider") == "baseline":
            raise InputError(f"run {name}: a baseline is not a model run and is not published")
        if run.get("protocol") != PROTOCOL:
            raise InputError(f"run {name}: the replies are not in protocol {PROTOCOL}")
        if run.get("tasks_sha256") != tasks_sha:
            raise InputError(f"run {name}: made on another task file (tasks_sha256 differs)")
        if not run.get("model_id"):
            raise InputError(f"run {name}: no model_id; the run is not complete")
        grades = grade_run(tasks, replies)
        total = totals(tasks, grades)
        models.append(_model_result(run, {task["task_id"]: replies[task["task_id"]] for task in tasks}, total))
        lines.append(_summary(run, total))
        for task in tasks:
            item = grades[task["task_id"]]
            trace = {
                "trace_id": f"{task['task_id']}::{run['model_id']}",
                "model_id": run["model_id"],
                "run_id": run["run_id"],
                "is_fixture": False,
                **{field: task[field] for field in _TRACE_FIELDS},
                "model_output": item["model_output"],
                "verdict": item["verdict"],
            }
            if task.get("additional_filings"):
                trace["additional_filings"] = task["additional_filings"]
            traces.append(trace)
    names = [model["model_id"] for model in models]
    if len(set(names)) != len(names):
        raise InputError("two runs are of the same model; publish one run for each model")
    models.sort(key=lambda model: (model["organization"], model["model_id"]))
    modes = [
        {
            "id": key,
            "label": label,
            "description": description,
            "n_tasks": sum(1 for task in tasks if task["failure_mode"] == key),
            "n_expected_abstain": sum(
                1 for task in tasks if task["failure_mode"] == key and task["ground_truth"]["expected_behavior"] == "abstain"
            ),
        }
        for key, label, description in FAILURE_MODES
    ]
    head: dict[str, Any] = {"schema_version": SCHEMA_VERSION, "dataset_status": "live"}
    if notice:
        head["notice"] = notice
    results: dict[str, Any] = {
        "$schema": SCHEMA_URL,
        "kind": "finaudit.results",
        **head,
        "generated_at": generated_at,
        "benchmark": {
            "name": BENCHMARK["name"],
            "version": version,
            "author": BENCHMARK["author"],
            "license": BENCHMARK["license"],
            "repository": BENCHMARK["repository"],
        },
        "failure_modes": modes,
        "models": models,
        "evidence_class": "existence" if len(tasks) < EXISTENCE_BELOW else "comparative",
    }
    withdrawals = list((previous or {}).get("withdrawals") or [])
    for record in withdrawn:
        entry = withdrawal_entry(record)
        if entry not in withdrawals:
            withdrawals.append(entry)
    if withdrawals:
        results["withdrawals"] = withdrawals
    traces_file = {
        "$schema": SCHEMA_URL,
        "kind": "finaudit.traces",
        **head,
        "generated_at": generated_at,
        "benchmark_version": version,
        "traces": traces,
    }
    return results, traces_file, lines


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error


def command_publish(args: argparse.Namespace) -> int:
    tasks, tasks_sha = load_tasks(args.tasks)
    previous = _read_json(args.previous) if args.previous else None
    stamp = args.generated_at or _now()
    if not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", stamp):
        raise InputError("--generated-at must look like 2026-12-25T12:00:00Z")
    results, traces, lines = build_publication(
        tasks,
        tasks_sha,
        [load_run(directory) for directory in args.run],
        generated_at=stamp,
        version=args.benchmark_version,
        previous=previous,
        withdrawn=[_read_json(path) for path in args.withdrawal or []],
        notice=args.notice,
    )
    _write_json(args.out / "results.json", results)
    _write_json(args.out / "traces.json", traces)
    for line in lines:
        print(line)
    if results["evidence_class"] == "existence":
        print(f"{len(tasks)} tasks: existence evidence. The file gives no rank, and the page shows counts with their intervals.")
    print(f"wrote {args.out / 'results.json'} and {args.out / 'traces.json'}")
    return 0


# --------------------------------------------------------------------------- vectors


def key_reply(task: Mapping[str, Any], **changes: Any) -> str:
    """The reply that states the key of a task, with ``changes`` applied to its fields."""
    truth = task["ground_truth"]
    if truth["expected_behavior"] == "abstain":
        reply: dict[str, Any] = {"decision": "abstain", "value": None, "unit": None, "citation": None}
        reply["reason"] = "The excerpts do not state it."
    else:
        quote = squash(truth["citation"]["quote"])
        first = min(i for i in key_excerpts(task) if quote in squash(task["excerpts"][i]["text"]))
        reply = {
            "decision": "answer",
            "value": truth["value"],
            "unit": truth["unit"],
            "citation": {"excerpt": first + 1, "quote": truth["citation"]["quote"]},
            "reason": "Computed from the cited figures.",
        }
    reply.update(changes)
    return json.dumps(reply, ensure_ascii=False)


def _vector_replies(task: Mapping[str, Any]) -> list[tuple[str, str]]:
    truth = task["ground_truth"]
    made = [("key", key_reply(task)), ("not_json", "The answer is 42."), ("empty", "")]
    made.append(("fenced", "```json\n" + key_reply(task) + "\n```"))
    if truth["expected_behavior"] == "abstain":
        made.append(("answer_where_the_key_abstains", key_reply(task, decision="answer", value=50, unit="%")))
        return made
    value = Decimal(str(truth["value"]))
    allowed, _ = _tolerance(truth)
    far = value + allowed * 3 + abs(value) / 20 + 1
    made.append(("abstain", json.dumps({"decision": "abstain", "value": None, "unit": None, "citation": None})))
    made.append(("wrong_value", key_reply(task, value=float(far))))
    made.append(("value_as_text", key_reply(task, value=_number(value))))
    made.append(("no_citation", key_reply(task, citation=None)))
    made.append(("quote_not_in_any_excerpt", key_reply(task, citation={"excerpt": 1, "quote": "No excerpt holds this sentence."})))
    family, power = UNITS[truth["unit"]]
    other = next((name for name, (kin, p) in UNITS.items() if kin == family and p != power), None)
    if other:
        made.append(("other_scale", key_reply(task, value=float(convert(value, truth["unit"], other)), unit=other)))
    made.append(("unit_of_another_kind", key_reply(task, unit="count" if family != "count" else "USD")))
    outside = [i for i in range(len(task["excerpts"])) if i not in key_excerpts(task)]
    if outside:
        line = max(task["excerpts"][outside[0]]["text"].splitlines(), key=len)
        made.append(("quote_from_another_section", key_reply(task, citation={"excerpt": outside[0] + 1, "quote": line})))
    return made


def build_vectors(tasks: Sequence[Mapping[str, Any]], tasks_sha: str) -> dict[str, Any]:
    vectors = []
    for task in tasks:
        for name, reply in _vector_replies(task):
            graded = grade(task, reply)
            numeric = graded["verdict"]["numeric"]
            vectors.append(
                {
                    "task_id": task["task_id"],
                    "name": name,
                    "reply": reply,
                    "expect": {
                        "outcome": graded["verdict"]["outcome"],
                        "citation_match": graded["verdict"]["citation_match"],
                        "within_tolerance": numeric["within_tolerance"] if numeric else None,
                        "invalid": graded["invalid"],
                        "missed_abstention": graded["missed_abstention"],
                    },
                }
            )
    return {
        "kind": "finaudit.grader_vectors",
        "protocol": PROTOCOL,
        "grader": GRADER,
        "tasks_sha256": tasks_sha,
        "vectors": vectors,
    }


def command_vectors(args: argparse.Namespace) -> int:
    tasks, tasks_sha = load_tasks(args.tasks)
    text = json.dumps(build_vectors(tasks, tasks_sha), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not args.out.exists() or args.out.read_text(encoding="utf-8") != text:
            print(f"{args.out} is out of date; run without --check")
            return 1
        print(f"{args.out} is up to date")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


def command_prompt(args: argparse.Namespace) -> int:
    tasks, _ = load_tasks(args.tasks)
    chosen = [task for task in tasks if task["task_id"] == args.task]
    if not chosen:
        raise InputError(f"no such task: {args.task}")
    prompt = build_prompt(chosen[0])
    print(prompt.system)
    print(prompt.user, end="")
    return 0


# --------------------------------------------------------------------------- command line


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="send one request per task and write a run directory")
    run.add_argument("--tasks", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True, help="run directory")
    run.add_argument("--provider", choices=sorted(PROVIDERS), required=True)
    run.add_argument("--model", required=True, help="model name as the provider's API takes it")
    run.add_argument("--base-url", help="API root, for openai-compatible or to override the provider's")
    run.add_argument("--api", choices=("messages", "chat", "responses", "gemini"), help="request style")
    run.add_argument("--api-version", help="value of the anthropic-version header")
    run.add_argument("--auth", choices=("bearer", "x-api-key"), default="bearer", help="how the key is sent")
    run.add_argument("--key-env", help="environment variable that holds the API key")
    run.add_argument("--max-output-tokens", type=int, default=16000)
    run.add_argument("--max-tokens-param", help="name of the output limit in a chat request")
    run.add_argument("--temperature", type=float, help="sent only when given")
    run.add_argument("--display-name")
    run.add_argument("--organization")
    run.add_argument("--access", choices=("frontier", "open_weights"), default="frontier")
    run.add_argument("--submitted-by", choices=("maintainer", "lab"), default="maintainer")
    run.add_argument("--submission-url")
    run.add_argument("--price-input", type=float, help="US dollars per million input tokens")
    run.add_argument("--price-output", type=float, help="US dollars per million output tokens")
    run.add_argument("--run-id")
    run.add_argument("--task", action="append", help="only this task; repeatable")
    run.add_argument("--timeout", type=float, default=600.0)
    run.add_argument("--delay", type=float, default=0.0, help="seconds between requests")
    run.add_argument("--resume", action="store_true", help="ask again only for tasks without a reply")
    run.add_argument("--dry-run", action="store_true", help="write the prompts and send nothing")
    run.set_defaults(handler=command_run)

    grade_ = commands.add_parser("grade", help="grade a run directory")
    grade_.add_argument("--tasks", type=Path, required=True)
    grade_.add_argument("--run", type=Path, required=True)
    grade_.add_argument("--json", action="store_true")
    grade_.set_defaults(handler=command_grade)

    publish = commands.add_parser("publish", help="write results.json and traces.json")
    publish.add_argument("--tasks", type=Path, required=True)
    publish.add_argument("--run", type=Path, action="append", required=True, help="run directory; repeatable")
    publish.add_argument("--out", type=Path, required=True)
    publish.add_argument("--previous", type=Path, help="results file whose withdrawals are carried forward")
    publish.add_argument("--withdrawal", type=Path, action="append", help="withdrawal record to add; repeatable")
    publish.add_argument("--notice")
    publish.add_argument("--generated-at")
    publish.add_argument("--benchmark-version", default=TOOL_VERSION)
    publish.set_defaults(handler=command_publish)

    vectors = commands.add_parser("vectors", help="write replies with the verdict each must get")
    vectors.add_argument("--tasks", type=Path, required=True)
    vectors.add_argument("--out", type=Path, required=True)
    vectors.add_argument("--check", action="store_true")
    vectors.set_defaults(handler=command_vectors)

    prompt = commands.add_parser("prompt", help="print what a model is sent for one task")
    prompt.add_argument("--tasks", type=Path, required=True)
    prompt.add_argument("--task", required=True)
    prompt.set_defaults(handler=command_prompt)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.handler(args)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
