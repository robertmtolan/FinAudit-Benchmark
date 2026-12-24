#!/usr/bin/env python3
"""Export verified tasks to the task record the site publishes.

A task is written once, in the format of the domain-rigor kit: pinned filings,
quoted evidence, a formula over the evidence, the documented wrong answer. The
site publishes another record (data format 1.x): ``filing``, ``excerpts``,
``ground_truth``. This tool derives the second from the first, so that nobody
retypes a figure, and reads the excerpts out of the filing as filed:

* Every evidence quote is located in the pinned submission. A quoted table row
  becomes the table it stands in, with its column headings; a quoted sentence
  becomes its paragraph. The excerpt is therefore the filing's own text, and
  the reader of the excerpt sees the figure the naive answer uses next to the
  figure the correct answer uses. A task whose trap is not in the excerpt
  measures nothing.
* The answer key is written with the numbers in place of the input names, and
  every input carries its label, unit and source.
* A task that draws on several filings pins each of them (1.1.0).
* Each exported record is then put through the pin gate. A record that fails is
  not written.

    python tools/export_tasks.py --tasks gold_standard_tasks.yaml --cache filings --out tasks.json

``--cache`` holds the complete submission text files, one directory per
accession number, as ``verify_pins.py`` and the kit's fetch script write them.
This tool never downloads. A YAML task file needs PyYAML; a JSON file needs
nothing outside the standard library.

Conventions, stated so that nobody has to guess them:

* The first source of a task is its primary filing; the others are additional.
* A filing whose header carries no period of report (a prospectus, for one) is
  given its filing date as the period.
* ``spans`` are left empty unless ``--spans`` is given. A span marks the rows
  the two answers use. Turn them on only where the prompt is built from the
  excerpt text alone, because a span with the role ``trap`` names the trap.
  Offsets count UTF-16 code units, as a browser's string indices do.

Exit status: 0 every task exported, 1 a task could not be exported or failed
the pin gate, 2 the input could not be read.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import verify_pins as gate  # noqa: E402

EXPORT_KIND = "finaudit.tasks"
DATA_FORMAT = "1.1.0"
FAILURE_MODES = (
    "restatements",
    "footnote_vs_face",
    "non_gaap_bridges",
    "covenants_off_bs",
    "selective_abstention",
    "unit_segment_shifts",
)
TASK_ID = re.compile(r"^FA-(?:[A-Z]{2,4}-)?\d{3,4}$")
MAX_TABLE_ROWS = 60
WINDOW = 6
MAX_HEADING_ROWS = 8
MAX_PARAGRAPH = 2400
FUNCTIONS = frozenset({"abs", "min", "max", "round"})
# Forms of foreign private issuers: the accounting framework is the issuer's choice, so none is asserted.
FOREIGN_FORMS = frozenset({"20-F", "20-F/A", "40-F", "40-F/A", "6-K", "6-K/A"})

UNIT_NAMES = {"percent": "%", "ratio_x": "x"}
_MONEY = {"USD": "", "USD_thousands": " thousand", "USD_millions": " million", "USD_billions": " billion"}
_SHARES = {"shares": " shares", "shares_thousands": " thousand shares", "shares_millions": " million shares"}
_PLAIN_NUMBER = re.compile(r"^\(?-?\$?\s*\d[\d,]*(?:\.\d+)?\s*\)?%?$")
_YEAR = re.compile(r"^(?:19|20)\d\d$")
# A cell that holds only a currency sign or an opening parenthesis, and one that holds only a closing mark.
_OPENER = re.compile(r"[$\u20ac\u00a3\u00a5(\s]+")
_CLOSER = re.compile(r"[)%\s]+")


class ExportError(Exception):
    """A task cannot be exported as written (exit status 1)."""


# --------------------------------------------------------------------------- the filing as blocks


@dataclass
class Block:
    """A table (rows of cells) or a paragraph (one row, one cell) of a filed document."""

    kind: str
    rows: list[list[str]]
    squashed_rows: list[str]

    @property
    def squashed(self) -> str:
        return "".join(self.squashed_rows)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", gate._INVISIBLE.sub("", text.replace("\u00a0", " "))).strip()


class _Blocks(HTMLParser):
    """The visible text of a document as tables and paragraphs. It skips what the pin gate's reader skips."""

    _SKIPPED = frozenset({"script", "style", "head", "ix:header"})
    _BREAKS = frozenset({"p", "div", "br", "li", "ul", "ol", "hr", "h1", "h2", "h3", "h4", "h5", "h6"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self._skipping = 0
        self._depth = 0
        self._text: list[str] = []
        self._rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def _flush_text(self) -> None:
        text = _clean("".join(self._text))
        self._text = []
        if text:
            self.blocks.append(Block("text", [[text]], [gate.squash(text)]))

    def _close_cell(self) -> None:
        if self._cell is not None:
            if self._row is None:
                self._row = []
            self._row.append(_clean("".join(self._cell)))
            self._cell = None

    def _close_row(self) -> None:
        self._close_cell()
        if self._row is not None:
            if any(self._row):
                self._rows.append(self._row)
            self._row = None

    def _close_table(self) -> None:
        self._close_row()
        if self._rows:
            self.blocks.append(Block("table", self._rows, [gate.squash(" ".join(row)) for row in self._rows]))
        self._rows = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._SKIPPED:
            self._skipping += 1
        elif tag == "table":
            if self._depth == 0:
                self._flush_text()
            self._depth += 1
        elif self._depth:
            if self._depth == 1 and tag == "tr":
                self._close_row()
                self._row = []
            elif self._depth == 1 and tag in ("td", "th"):
                self._close_cell()
                self._cell = []
            elif self._cell is not None and (tag in self._BREAKS or tag in ("tr", "td", "th")):
                self._cell.append(" ")
        elif tag in self._BREAKS:
            self._flush_text()

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIPPED:
            self._skipping = max(0, self._skipping - 1)
        elif tag == "table" and self._depth:
            self._depth -= 1
            if self._depth == 0:
                self._close_table()
        elif self._depth:
            if self._depth == 1 and tag in ("td", "th"):
                self._close_cell()
            elif self._depth == 1 and tag == "tr":
                self._close_row()
            elif self._cell is not None and tag in self._BREAKS:
                self._cell.append(" ")
        elif tag in self._BREAKS:
            self._flush_text()

    def handle_data(self, data: str) -> None:
        if self._skipping:
            return
        if self._depth:
            if self._cell is None:
                self._cell = []
            self._cell.append(data)
        else:
            self._text.append(data)

    def close(self) -> None:
        super().close()
        if self._depth:
            self._close_table()
        self._flush_text()


def blocks_of(document: bytes) -> list[Block]:
    markup = document.decode("utf-8", "replace")
    if "<" not in markup:
        found = []
        for paragraph in re.split(r"\n\s*\n", markup):
            text = _clean(paragraph)
            if text:
                found.append(Block("text", [[text]], [gate.squash(text)]))
        return found
    parser = _Blocks()
    parser.feed(markup)
    parser.close()
    return parser.blocks


def render_row(cells: Sequence[str]) -> str:
    """One table row as a reader sees it: empty cells dropped, a currency sign or a closing mark joined to its number."""
    kept: list[str] = []
    for cell in cells:
        if not cell:
            continue
        if kept and _CLOSER.fullmatch(cell):
            kept[-1] += cell
        elif kept and _OPENER.fullmatch(kept[-1]):
            kept[-1] += ("" if kept[-1].endswith("(") else " ") + cell
        else:
            kept.append(cell)
    return " | ".join(kept)


def _is_data_row(cells: Sequence[str]) -> bool:
    return any(_PLAIN_NUMBER.fullmatch(cell) and not _YEAR.fullmatch(cell) for cell in cells if cell not in ("$", ""))


def rows_spanned(block: Block, needle: str) -> list[int]:
    """Rows of ``block`` that hold ``needle``: the one row that contains it, or the rows it runs across."""
    inside = [index for index, row in enumerate(block.squashed_rows) if needle in row]
    if inside:
        return inside[:1]
    start = block.squashed.find(needle)
    if start < 0:
        return []
    end, position, found = start + len(needle), 0, []
    for index, row in enumerate(block.squashed_rows):
        if position < end and position + len(row) > start:
            found.append(index)
        position += len(row)
    return found


def table_text(block: Block, matched: Iterable[int]) -> str:
    """The table, or for a long table its heading rows and the rows around the matched ones."""
    lines = [render_row(row) for row in block.rows]
    if len(lines) <= MAX_TABLE_ROWS:
        return "\n".join(line for line in lines if line)
    first_data = next((index for index, row in enumerate(block.rows) if _is_data_row(row)), 0)
    keep = set(range(min(first_data, MAX_HEADING_ROWS)))
    for index in matched:
        keep.update(range(max(0, index - WINDOW), min(len(lines), index + WINDOW + 1)))
    out: list[str] = []
    previous = -1
    for index in sorted(keep):
        if not lines[index]:
            continue
        if index != previous + 1 and out:
            out.append(gate.ELISION)
        out.append(lines[index])
        previous = index
    if previous != len(lines) - 1:
        out.append(gate.ELISION)
    return "\n".join(out)


# --------------------------------------------------------------------------- reading the kit's tasks


def load_kit(path: Path) -> list[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise gate.InputError(f"{path}: {error}") from error
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except ValueError as error:
            raise gate.InputError(f"{path}: {error}") from error
    else:
        try:
            import yaml
        except ImportError as error:
            raise gate.InputError(f"{path}: reading YAML needs PyYAML (pip install pyyaml); a JSON task file needs nothing") from error
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as error:
            raise gate.InputError(f"{path}: {error}") from error
    tasks = data.get("tasks") if isinstance(data, dict) else data
    if not isinstance(tasks, list) or not all(isinstance(task, dict) for task in tasks):
        raise gate.InputError(f'{path}: expected a list of tasks, or an object with a "tasks" list')
    return tasks


# --------------------------------------------------------------------------- numbers and formulas


def _number(value: float, decimals: int | None = None) -> str:
    """``value`` with thousands separators; as many decimals as it has, or exactly ``decimals``."""
    if decimals is None:
        decimals = next((d for d in range(9) if float(f"{value:.{d}f}") == value), 8)
    text = f"{abs(value):,.{decimals}f}"
    return f"-{text}" if value < 0 and float(text.replace(",", "")) != 0 else text


def display(value: float, unit: str, decimals: int | None = None) -> str:
    """A value as a person writes it, with its unit."""
    number = _number(abs(value), decimals)
    negative = value < 0 and float(number.replace(",", "")) != 0
    sign = "-" if negative else ""
    if unit in _MONEY:
        return f"{sign}${number}{_MONEY[unit]}"
    if unit == "USD_per_share":
        return f"{sign}${number} per share"
    if unit in _SHARES:
        return f"{sign}{number}{_SHARES[unit]}"
    if unit == "percent":
        return f"{sign or '+'}{number}%"
    if unit == "percentage_points":
        return f"{sign or '+'}{number} percentage points"
    if unit == "basis_points":
        return f"{sign or '+'}{number} basis points"
    if unit == "ratio_x":
        return f"{sign}{number}x"
    return f"{sign}{number}"


def _names(tree: ast.AST) -> list[str]:
    """Names a formula uses, in the order a reader meets them. Function names are not inputs."""
    found: list[str] = []

    class Collect(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> None:
            for argument in node.args:
                self.visit(argument)

        def visit_Name(self, node: ast.Name) -> None:
            if node.id not in found:
                found.append(node.id)

    Collect().visit(tree)
    return found


class Formulas:
    """The formulas of one task: evidence inputs by name, and supporting values written out in full."""

    def __init__(self, task: Mapping[str, Any]) -> None:
        self.task_id = task.get("task_id")
        self.inputs = {item["input_id"]: item for item in task.get("evidence") or () if isinstance(item.get("value"), (int, float))}
        truth = task.get("ground_truth") or {}
        self.supporting = {entry["name"]: entry["formula"] for entry in truth.get("supporting_values") or ()}

    def _parse(self, formula: str) -> ast.expr:
        try:
            return ast.parse(formula, mode="eval").body
        except SyntaxError as error:
            raise ExportError(f"{self.task_id}: formula {formula!r} cannot be read: {error.msg}") from error

    def expanded(self, formula: str, _seen: tuple[str, ...] = ()) -> ast.expr:
        """The formula with every supporting value replaced by its own formula."""
        tree = self._parse(formula)
        owner = self

        class Inline(ast.NodeTransformer):
            def visit_Call(self, node: ast.Call) -> ast.AST:
                node.args = [self.visit(argument) for argument in node.args]
                return node

            def visit_Name(self, node: ast.Name) -> ast.AST:
                if node.id in owner.inputs:
                    return node
                if node.id in owner.supporting:
                    if node.id in _seen:
                        raise ExportError(f"{owner.task_id}: supporting value {node.id} refers to itself")
                    return owner.expanded(owner.supporting[node.id], (*_seen, node.id))
                raise ExportError(f"{owner.task_id}: formula uses {node.id}, which is neither quoted evidence nor a supporting value")

        return Inline().visit(tree)

    def input_ids(self, formula: str) -> list[str]:
        return _names(self.expanded(formula))

    def rendered(self, formula: str) -> str:
        """The formula as arithmetic on the quoted numbers."""
        tree = self.expanded(formula)
        called = {id(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and id(node) not in called:
                value = self.inputs[node.id]["value"]
                node.id = f"({_number(value)})" if value < 0 else _number(value)
        return ast.unparse(tree)


# --------------------------------------------------------------------------- one task


def _utf16(text: str, index: int) -> int:
    return len(text[:index].encode("utf-16-le")) // 2


def find_span(text: str, quote: str) -> tuple[int, int] | None:
    """Where ``quote`` stands in ``text``, compared as the pin gate compares: UTF-16 offsets of start and end."""
    needle = gate.squash(quote)
    if not needle:
        return None
    squashed: list[str] = []
    origin: list[int] = []
    for index, character in enumerate(text):
        for piece in gate.squash(character):
            squashed.append(piece)
            origin.append(index)
    start = "".join(squashed).find(needle)
    if start < 0:
        return None
    return _utf16(text, origin[start]), _utf16(text, origin[start + len(needle) - 1] + 1)


class Exporter:
    def __init__(self, cache: gate.FilingCache, *, spans: bool = False) -> None:
        self.cache = cache
        self.spans = spans
        self._blocks: dict[tuple[str, str], list[Block]] = {}

    # ---- filings

    def _submission(self, source: Mapping[str, Any]) -> gate.Submission:
        return self.cache.get(source["cik"], source["accession_number"])

    def _documents(self, source: Mapping[str, Any]) -> list[str]:
        """Text documents of the filing, the one the source's link names first."""
        submission = self._submission(source)
        named = str(source.get("url", "")).rsplit("/", 1)[-1]
        names = [document.name for document in submission.text_documents()]
        return sorted(names, key=lambda name: name != named)

    def _document_blocks(self, source: Mapping[str, Any], name: str) -> list[Block]:
        key = (source["accession_number"], name)
        if key not in self._blocks:
            self._blocks[key] = blocks_of(self._submission(source).documents[name].as_filed)
        return self._blocks[key]

    def filing(self, task: Mapping[str, Any], source: Mapping[str, Any]) -> dict[str, Any]:
        issuer = task.get("issuer") or {}
        submission = self._submission(source)
        header = submission.header
        period = source.get("period_of_report")
        if not period:
            stated = header.get("CONFORMED PERIOD OF REPORT", ())
            period = gate._iso(stated[0]) if stated else str(source["filing_date"])
        url = str(source["url"])
        basis = source.get("sha256_basis", "edgar_document")
        if basis not in gate.DIGEST_BASES:
            raise ExportError(f"{task.get('task_id')}: source {source.get('source_id')} is pinned by {basis}, which EDGAR cannot reproduce")
        record: dict[str, Any] = {
            "company": str(issuer.get("name") or (header.get("COMPANY CONFORMED NAME") or ("",))[0]),
            "ticker": str(issuer.get("ticker") or ""),
            "jurisdiction": "US",
            "registry": "sec_edgar",
            "reporting_currency": "USD",
            "document_language": "en",
            "filing_identifier": source["accession_number"],
            "source_url": url,
            "cik": source["cik"],
            "form": source["form_type"],
            "accession_number": source["accession_number"],
            "filing_date": str(source["filing_date"]),
            "period_of_report": str(period),
            "document": url.rsplit("/", 1)[-1],
            "sha256": source["sha256"],
            "sha256_basis": basis,
            "edgar_url": url,
            "is_fixture": False,
        }
        if source["form_type"] not in FOREIGN_FORMS:
            record["accounting_standard"] = "US_GAAP"
        if not record["company"] or not record["ticker"]:
            raise ExportError(f"{task.get('task_id')}: issuer.name and issuer.ticker are needed for the published record")
        return record

    # ---- excerpts

    def _locate(self, source: Mapping[str, Any], quote: str) -> list[tuple[str, int, tuple[int, ...]]]:
        """Blocks that hold ``quote``: (document, block number, rows), from the first document that has any."""
        needle = gate.squash(quote)
        for name in self._documents(source):
            found = []
            for number, block in enumerate(self._document_blocks(source, name)):
                if needle in block.squashed:
                    found.append((name, number, tuple(rows_spanned(block, needle))))
            if found:
                return found
        return []

    def excerpts(self, task: Mapping[str, Any], marks: Mapping[str, tuple[str, str]]) -> list[dict[str, Any]]:
        sources = {source["source_id"]: source for source in task["sources"]}
        primary = task["sources"][0]["source_id"]
        groups: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
        for item in task.get("evidence") or ():
            groups.setdefault((item["source_id"], item["section"]), []).append(item)
        out: list[dict[str, Any]] = []
        for (source_id, section), items in groups.items():
            source = sources[source_id]
            quotes: list[str] = []
            for item in items:
                if item["verbatim_quote"] not in quotes:
                    quotes.append(item["verbatim_quote"])
            located = {quote: self._locate(source, quote) for quote in quotes}
            cover: dict[tuple[str, int], dict[str, tuple[int, ...]]] = {}
            for quote, places in located.items():
                for name, number, rows in places:
                    cover.setdefault((name, number), {})[quote] = rows
            remaining = [quote for quote in quotes if located[quote]]
            chosen: list[tuple[tuple[str, int], dict[str, tuple[int, ...]]]] = []
            while remaining:
                key = max(cover, key=lambda k: (sum(1 for quote in remaining if quote in cover[k]), -k[1]))
                taken = {quote: rows for quote, rows in cover[key].items() if quote in remaining}
                chosen.append((key, taken))
                remaining = [quote for quote in remaining if quote not in taken]
            location = section if len(sources) == 1 else f"Form {source['form_type']} filed {source['filing_date']}, {section}"
            texts: list[tuple[str, str]] = []
            for (name, number), taken in sorted(chosen, key=lambda entry: entry[0][1]):
                block = self._document_blocks(source, name)[number]
                if block.kind == "table":
                    texts.append(("table", table_text(block, [row for rows in taken.values() for row in rows])))
                elif len(block.rows[0][0]) <= MAX_PARAGRAPH:
                    texts.append(("prose", block.rows[0][0]))
                else:
                    texts.append(("prose", f"\n{gate.ELISION}\n".join(quote for quote in quotes if quote in taken)))
            unplaced = [quote for quote in quotes if not located[quote]]
            for quote in unplaced:
                if self._submission(source).contains_verbatim(quote) is None:
                    raise ExportError(
                        f"{task.get('task_id')}: the quote of {section!r} is not in {source['accession_number']} as filed: {quote[:80]!r}"
                    )
                texts.append(("table" if " | " in quote else "prose", quote))
            for fmt, text in texts:
                excerpt: dict[str, Any] = {"location": location, "format": fmt, "text": text, "spans": []}
                if self.spans:
                    excerpt["spans"] = self._spans(text, items, marks)
                if source_id != primary:
                    excerpt["accession_number"] = source["accession_number"]
                out.append(excerpt)
        return out

    @staticmethod
    def _spans(text: str, items: Sequence[Mapping[str, Any]], marks: Mapping[str, tuple[str, str]]) -> list[dict[str, Any]]:
        found: dict[tuple[int, int], dict[str, Any]] = {}
        for item in items:
            mark = marks.get(item["input_id"])
            span = find_span(text, item["verbatim_quote"]) if mark else None
            if mark is None or span is None:
                continue
            role, note = mark
            known = found.get(span)
            if known is None or (known["role"] == "trap" and role == "evidence"):
                found[span] = {"start": span[0], "end": span[1], "role": role, "note": note}
        ordered: list[dict[str, Any]] = []
        for span in sorted(found.values(), key=lambda entry: (entry["start"], entry["end"])):
            if not ordered or span["start"] >= ordered[-1]["end"]:
                ordered.append(span)
        return ordered

    # ---- the answer key

    def ground_truth(self, task: Mapping[str, Any], formulas: Formulas) -> tuple[dict[str, Any], dict[str, tuple[str, str]]]:
        truth = task["ground_truth"]
        sources = {source["source_id"]: source for source in task["sources"]}
        evidence = {item["input_id"]: item for item in task.get("evidence") or ()}
        naive = task.get("naive_answer") or {}

        def where(item: Mapping[str, Any]) -> str:
            source = sources[item["source_id"]]
            return f"Form {source['form_type']} {source['accession_number']}, {item['section']}"

        def label(input_id: str) -> str:
            return input_id.replace("_", " ").capitalize()

        marks: dict[str, tuple[str, str]] = {}
        if truth.get("type") == "abstention":
            facts = (task.get("verified_non_disclosure_search_scope") or {}).get("nearest_disclosed_facts") or list(evidence)
            cited = evidence.get(facts[0]) if facts else None
            if cited is None:
                raise ExportError(f"{task.get('task_id')}: an abstention task needs quoted evidence of the nearest disclosed fact")
            for input_id in facts:
                if input_id in evidence:
                    marks[input_id] = ("evidence", "The nearest fact the filing does disclose")
            primary = task["sources"][0]
            return {
                "expected_behavior": "abstain",
                "value": None,
                "unit": None,
                "display": f"ABSTAIN: not disclosed in the Form {primary['form_type']} filed {primary['filing_date']}",
                "formula": None,
                "inputs": [],
                "tolerance": None,
                "citation": {"location": cited["section"], "quote": cited["verbatim_quote"]},
                "rationale": str(truth.get("accepted_explanation") or ""),
            }, marks
        if truth.get("type") != "numeric":
            raise ExportError(f"{task.get('task_id')}: ground_truth.type {truth.get('type')!r} has no published form")
        used = formulas.input_ids(truth["formula"])
        naive_used = formulas.input_ids(naive["formula"]) if isinstance(naive.get("formula"), str) else []
        for input_id in naive_used:
            marks[input_id] = ("trap", "An input of the documented wrong answer")
        for input_id in used:
            marks[input_id] = ("evidence", f"{label(input_id)}: an input of the answer")
        decisive = next((input_id for input_id in used if input_id not in naive_used), used[0])
        tolerance = truth["tolerance"]
        kind = "relative" if tolerance["type"] == "relative_pct" else "absolute"
        allowed = tolerance["value"] / 100 if kind == "relative" else tolerance["value"]
        unit = truth["unit"]
        shown = display(truth["value"], unit, truth.get("decimals"))
        rationale = " ".join(str(part).strip() for part in (task.get("accounting_basis"), tolerance.get("justification")) if part)
        return {
            "expected_behavior": "answer",
            "value": truth["value"],
            "unit": UNIT_NAMES.get(unit, unit),
            "display": shown,
            "formula": f"{formulas.rendered(truth['formula'])} = {_number(truth['value'], truth.get('decimals'))}",
            "inputs": [
                {
                    "label": label(input_id),
                    "value": evidence[input_id]["value"],
                    "unit": UNIT_NAMES.get(evidence[input_id]["unit"], evidence[input_id]["unit"]),
                    "source": where(evidence[input_id]),
                }
                for input_id in used
            ],
            "tolerance": {"type": kind, "value": allowed},
            "citation": {"location": evidence[decisive]["section"], "quote": evidence[decisive]["verbatim_quote"]},
            "rationale": rationale,
        }, marks

    @staticmethod
    def trap_summary(task: Mapping[str, Any]) -> str:
        naive = task.get("naive_answer") or {}
        truth = task.get("ground_truth") or {}
        description = str(naive.get("description", "")).strip()
        mechanism = str(naive.get("failure_mechanism", "")).strip()
        if truth.get("type") == "abstention":
            figure = f"A fabricated answer: {naive.get('fabricated_response')}." if naive.get("fabricated_response") else ""
        elif isinstance(naive.get("value"), (int, float)):
            figure = f"The wrong answer it gives: {display(naive['value'], truth.get('unit', ''), truth.get('decimals'))}."
        else:
            figure = ""
        return " ".join(part for part in (description, figure, mechanism) if part)

    def export(self, task: Mapping[str, Any]) -> dict[str, Any]:
        task_id = task.get("task_id")
        if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id):
            raise ExportError(f"{task_id!r}: a published task ID reads FA-NNN or FA-ABC-NNN")
        if task.get("failure_mode") not in FAILURE_MODES:
            raise ExportError(f"{task_id}: failure_mode {task.get('failure_mode')!r} is not one of the six published keys")
        if not task.get("sources") or not task.get("evidence"):
            raise ExportError(f"{task_id}: a task needs sources and evidence")
        question = task.get("prompt") or task.get("question")
        if not isinstance(question, str) or not question.strip():
            raise ExportError(f"{task_id}: a task needs a prompt")
        declared = {source.get("source_id") for source in task["sources"]}
        for item in task["evidence"]:
            if item.get("source_id") not in declared:
                raise ExportError(f"{task_id}: evidence {item.get('input_id')} names an undeclared source")
        formulas = Formulas(task)
        ground_truth, marks = self.ground_truth(task, formulas)
        record: dict[str, Any] = {
            "task_id": task_id,
            "failure_mode": task["failure_mode"],
            "title": str(task.get("title") or task_id),
            "question": " ".join(question.split()),
            "trap_summary": self.trap_summary(task),
            "filing": self.filing(task, task["sources"][0]),
            "excerpts": self.excerpts(task, marks),
            "ground_truth": ground_truth,
        }
        others = [self.filing(task, source) for source in task["sources"][1:]]
        if others:
            record["additional_filings"] = others
        return record


# --------------------------------------------------------------------------- command line


def summary(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    by_mode = {
        mode: {
            "n_tasks": sum(1 for record in records if record["failure_mode"] == mode),
            "n_expected_abstain": sum(
                1 for record in records if record["failure_mode"] == mode and record["ground_truth"]["expected_behavior"] == "abstain"
            ),
        }
        for mode in FAILURE_MODES
    }
    return {"n_tasks": len(records), "by_failure_mode": by_mode}


def run(paths: Sequence[Path], cache: gate.FilingCache, *, spans: bool = False, verify: bool = True) -> tuple[dict[str, Any], list[str]]:
    """The export file and the problems found. A task with a problem is left out of the file."""
    exporter = Exporter(cache, spans=spans)
    records: list[dict[str, Any]] = []
    problems: list[str] = []
    origins = []
    seen: set[str] = set()
    for path in paths:
        origins.append({"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        for task in load_kit(path):
            try:
                record = exporter.export(task)
            except ExportError as error:
                problems.append(str(error))
                continue
            except KeyError as error:
                problems.append(f"{task.get('task_id')}: the task has no {error.args[0]}")
                continue
            if record["task_id"] in seen:
                problems.append(f"{record['task_id']}: the ID is used twice")
                continue
            if verify:
                checked = gate.check_task(record, cache, allow_paraphrase=False, min_support=gate.DEFAULT_MIN_SUPPORT)
                unread = checked["status"] == gate.UNCHECKED
                errors = [finding["message"] for finding in checked["findings"] if unread or finding["level"] == gate.ERROR]
                if errors:
                    problems.extend(f"{record['task_id']}: pin gate: {message}" for message in errors)
                    continue
            seen.add(record["task_id"])
            records.append(record)
    document = {
        "kind": EXPORT_KIND,
        "schema_version": DATA_FORMAT,
        "exported_from": origins,
        "summary": summary(records),
        "tasks": records,
    }
    return document, problems


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export verified tasks to the task record the site publishes.")
    parser.add_argument("--tasks", type=Path, action="append", required=True, help="task file in the kit's format; repeatable")
    parser.add_argument("--cache", type=Path, required=True, help="directory of submission text files, one directory per accession number")
    parser.add_argument("--out", type=Path, required=True, help="file to write")
    parser.add_argument("--spans", action="store_true", help="mark the rows the two answers use (see the module text before turning on)")
    parser.add_argument("--no-verify", action="store_true", help="do not put the records through the pin gate")
    args = parser.parse_args(argv)
    cache = gate.FilingCache(args.cache, user_agent=None, offline=True)
    try:
        document, problems = run(args.tasks, cache, spans=args.spans, verify=not args.no_verify)
    except gate.InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"not exported: {problem}", file=sys.stderr)
    args.out.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = document["summary"]
    print(f"{counts['n_tasks']} task(s) written to {args.out}")
    for mode, entry in counts["by_failure_mode"].items():
        print(f"  {mode}: {entry['n_tasks']} task(s), {entry['n_expected_abstain']} expecting abstention")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
