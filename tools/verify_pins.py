#!/usr/bin/env python3
"""Pin gate: every published task agrees with the filing it pins, as filed on EDGAR.

A task that says "answer from this filing" makes promises a reader can test
with a browser. This gate tests them before a reader does:

==========  ===========================================================
Code        Reported when
==========  ===========================================================
P0-RECORD   A record is malformed, names a registry this gate cannot
            read, or one task ID carries different content in two traces.
P1-HEADER   The CIK, form, filing date, period of report or document
            name differs from the filing's own header, or the link does
            not lead to the pinned filing.
P2-DIGEST   The pinned SHA-256 is neither the digest of the named
            document as filed nor that of the complete submission file.
P3-EXCERPT  Text shown as an excerpt of the filing is not in the filing.
P3-QUOTE    The quotation the answer key cites is not in the filing.
P4-FIGURE   A figure in an excerpt, in the cited quotation or among the
            inputs of the key is printed nowhere in the filing. A figure
            that only the question states is a warning: it may be an
            assumption the question gives.
P5-PERIOD   An answerable task asks the filing about a reporting period
            that ended after the filing was made.
P6-NOTE     A cited note number carries a different title in the filing
            (warning).
P7-GIVEN    The question states every figure the key's formula uses, so
            the task tests arithmetic and not reading (warning).
==========  ===========================================================

The unit of evidence is the complete submission text file,
``https://www.sec.gov/Archives/edgar/data/<CIK>/<accession>/<accession>.txt``.
It holds every document of the filing, and EDGAR returned the same bytes for it
on every request made while this gate was written. A document fetched on its
own from the Archives did not: on 2026-12-24 each one arrived with a script
element inserted before ``</body>`` that is not part of the document as filed,
so a digest of the download does not describe the filing. The document "as
filed" is therefore taken out of the submission file.

An excerpt is verbatim when it occurs in the visible text of a document of the
filing after white space and table-cell separators are removed and typographic
quotation marks and dashes are read as their plain forms. An excerpt may leave
text out in two ways, as a quotation does: each line of a ``table`` excerpt is
one row and is matched on its own, and a line holding only ``[...]`` separates
two passages. When a part is not verbatim, the report gives its *support*: the
share of its five-word sequences that occur in the filing. A faithful summary
of a table scores high; a sentence the filing never contained scores near zero.

A task may pin more than one filing (data format 1.1.0): ``additional_filings``
lists the others, and an excerpt names its filing by ``accession_number``.
Every pinned filing is checked against its header and its digest. A figure of
the key or of the question may be printed in any of them.

Input is a traces file in the published data format (``kind`` =
``finaudit.traces``), a JSON list of task records with the same fields
(``task_id``, ``question``, ``filing``, ``excerpts``, ``ground_truth``), or a
corpus file (``kind`` = ``finaudit.corpus``), whose entries pin a filing and
publish no question: each is checked against its header and its digest::

    python tools/verify_pins.py --traces traces.json --cache filings \\
        --user-agent "Your Name you@example.org"
    python tools/verify_pins.py --tasks tasks.json --cache filings --offline
    python tools/verify_pins.py --corpus corpus.json --cache filings --offline

A task on a registry other than EDGAR is reported as not checked. It is not
counted as passed, and the gate does not exit with status 0: what the gate
cannot read has not been shown to be pinned.

``--cache`` holds one directory per accession number, the layout the task
linter reads as its evidence directory, so the two share downloads. The SEC
asks automated clients to declare a user agent that names the requester and to
stay under ten requests a second; ``--user-agent`` has no default.

Exit status: 0 every task was checked and none has an error, 1 at least one
error or one task that could not be checked, 2 usage or input error, including
a filing that could not be fetched.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

ARCHIVES = "https://www.sec.gov/Archives/edgar/data"
SUPPORTED_REGISTRIES = frozenset({"sec_edgar"})
TEXT_SUFFIXES = (".htm", ".html", ".txt")
# Document types EDGAR generates itself or that hold no text a reader can quote.
GENERATED_TYPES = frozenset({"XML", "GRAPHIC", "ZIP", "EXCEL", "JSON", "PDF"})
# Numbers a formula uses as arithmetic constants, not as figures read from a filing:
# percentages, unit conversions and day counts.
FORMULA_CONSTANTS = frozenset({100, 360, 365} | {10**power for power in range(3, 13)})
SHINGLE = 5
DEFAULT_MIN_SUPPORT = 0.5
ELISION = "[...]"
DIGEST_BASES = ("edgar_submission", "edgar_document")

ERROR, WARNING = "error", "warning"
PASS, FAIL, UNCHECKED = "pass", "fail", "unchecked"
_STATUS_LABEL = {PASS: "PASS", FAIL: "FAIL", UNCHECKED: "SKIP"}

_TRANSLATE = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u00a0": " ",
    }
)
_INVISIBLE = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
_HEADER_FIELD = re.compile(r"^[ \t]*([A-Z][A-Z0-9 .\-]*):[ \t]+(\S.*?)[ \t]*$", re.MULTILINE)
_BLOCK_TAG = re.compile(r"^<(TYPE|SEQUENCE|FILENAME|DESCRIPTION)>(.*)$", re.MULTILINE)
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_WORD = re.compile(r"[a-z]+|\d+(?:[.,]\d+)*")
_NOTE_HEADING = re.compile(r"^\s*Note\s+(\d{1,2})\s*[-.:]\s*(\S.{2,120}?)\s*$", re.IGNORECASE | re.MULTILINE)
_NOTE_REFERENCE = re.compile(r"\bNote\s+(\d{1,2})\b", re.IGNORECASE)
_MONTHS = {
    name: number
    for number, name in enumerate(
        ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"), start=1
    )
}
_QUARTER = re.compile(r"\bQ([1-4])\s+(?:of\s+)?(?:fiscal\s+)?((?:19|20)\d\d)\b", re.IGNORECASE)
_PERIOD_ENDED = re.compile(
    r"\b(?:months?|quarters?|years?|weeks?|periods?)\s+end(?:ed|ing)\s+(" + "|".join(_MONTHS) + r")\s+(\d{1,2}),?\s+((?:19|20)\d\d)\b",
    re.IGNORECASE,
)


class InputError(Exception):
    """The input could not be read or a filing could not be obtained (exit status 2)."""


@dataclass(frozen=True)
class Finding:
    code: str
    level: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "level": self.level, "message": self.message}


@dataclass(frozen=True)
class FiledDocument:
    name: str
    type: str
    raw: bytes

    @property
    def as_filed(self) -> bytes:
        """The document's own bytes: what lies between <TEXT> and </TEXT>, without the <XBRL> wrapper lines.

        The line feed that ends the document belongs to it: the Archives serve the file with it.
        """
        body = self.raw
        if body.startswith(b"<XBRL>\n") and body.endswith(b"</XBRL>\n"):
            body = body[len(b"<XBRL>\n") : -len(b"</XBRL>\n")]
        return body

    @property
    def is_text(self) -> bool:
        return self.name.lower().endswith(TEXT_SUFFIXES) and self.type.upper() not in GENERATED_TYPES


@dataclass
class Submission:
    """A complete submission text file: header fields and documents by file name."""

    raw: bytes
    header: Mapping[str, tuple[str, ...]]
    documents: Mapping[str, FiledDocument]
    _texts: dict[str, str] = field(default_factory=dict, repr=False)
    _squashed: dict[str, str] = field(default_factory=dict, repr=False)
    _flat: dict[str, str] = field(default_factory=dict, repr=False)
    _shingles: set[tuple[str, ...]] | None = field(default=None, repr=False)

    def text_documents(self) -> list[FiledDocument]:
        return [document for document in self.documents.values() if document.is_text]

    def visible(self, name: str) -> str:
        if name not in self._texts:
            self._texts[name] = visible_text(self.documents[name].as_filed)
        return self._texts[name]

    def squashed(self, name: str) -> str:
        if name not in self._squashed:
            self._squashed[name] = squash(self.visible(name))
        return self._squashed[name]

    def flat(self, name: str) -> str:
        if name not in self._flat:
            self._flat[name] = re.sub(r"[\s|]+", " ", canonical(self.visible(name)))
        return self._flat[name]

    def shingles(self) -> set[tuple[str, ...]]:
        if self._shingles is None:
            found: set[tuple[str, ...]] = set()
            for document in self.text_documents():
                found.update(_shingles(self.visible(document.name)))
            self._shingles = found
        return self._shingles

    def contains_verbatim(self, text: str) -> str | None:
        """Name of the first document whose visible text holds ``text`` verbatim, if any."""
        needle = squash(text)
        if not needle:
            return None
        for document in self.text_documents():
            if needle in self.squashed(document.name):
                return document.name
        return None

    def prints_number(self, token: str) -> bool:
        """Whether ``token`` is printed as a number of its own in any text document."""
        pattern = re.compile(r"(?<![\d.,])" + re.escape(token) + r"(?![\d]|[.,]\d)")
        for document in self.text_documents():
            flat = self.flat(document.name)
            if token in flat and pattern.search(flat):
                return True
        return False


@dataclass
class Evidence:
    """The filings one task pins, the primary filing first."""

    filings: list[tuple[Mapping[str, Any], Submission]]

    @property
    def primary(self) -> Submission:
        return self.filings[0][1]

    def by_accession(self, accession: str) -> Submission | None:
        return next((sub for record, sub in self.filings if record.get("accession_number") == accession), None)

    def shingles(self) -> set[tuple[str, ...]]:
        if len(self.filings) == 1:
            return self.primary.shingles()
        return set().union(*(submission.shingles() for _, submission in self.filings))

    def contains_verbatim(self, text: str) -> str | None:
        for _, submission in self.filings:
            found = submission.contains_verbatim(text)
            if found is not None:
                return found
        return None

    def prints_number(self, token: str) -> bool:
        return any(submission.prints_number(token) for _, submission in self.filings)

    def latest_filing_date(self) -> date | None:
        dates = [
            date.fromisoformat(_iso(value))
            for _, submission in self.filings
            for value in submission.header.get("FILED AS OF DATE", ())[:1]
            if len(value) == 8 and value.isdigit()
        ]
        return max(dates) if dates else None


class _VisibleText(HTMLParser):
    """Text a reader of the page sees. The inline-XBRL header is not rendered, so it is skipped."""

    _SKIPPED = frozenset({"script", "style", "head", "ix:header"})
    _CELLS = frozenset({"td", "th"})
    _BLOCKS = frozenset({"p", "div", "br", "tr", "table", "li", "ul", "ol", "hr", "h1", "h2", "h3", "h4", "h5", "h6"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._skipping = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self._SKIPPED:
            self._skipping += 1
        elif tag in self._CELLS:
            self._parts.append(" | ")
        elif tag in self._BLOCKS:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIPPED:
            self._skipping = max(0, self._skipping - 1)
        elif tag in self._BLOCKS:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skipping:
            self._parts.append(data)

    def text(self) -> str:
        return "".join(self._parts)


def visible_text(document: bytes) -> str:
    markup = document.decode("utf-8", "replace")
    if "<" not in markup:
        return markup
    parser = _VisibleText()
    parser.feed(markup)
    parser.close()
    return parser.text()


def canonical(text: str) -> str:
    return _INVISIBLE.sub("", unicodedata.normalize("NFKC", text).translate(_TRANSLATE))


def squash(text: str) -> str:
    """Form in which an excerpt is compared with a filing: no white space, no cell separators."""
    return re.sub(r"[\s|]+", "", canonical(text))


def _shingles(text: str) -> Iterator[tuple[str, ...]]:
    words = _WORD.findall(canonical(text).lower())
    for start in range(len(words) - SHINGLE + 1):
        yield tuple(words[start : start + SHINGLE])


def support(text: str, scope: Submission | Evidence) -> float:
    """Share of the five-word sequences of ``text`` that occur in the filing. 1.0 for a text too short to have one."""
    own = list(_shingles(text))
    if not own:
        return 1.0
    known = scope.shingles()
    return sum(1 for shingle in own if shingle in known) / len(own)


def parts(text: str, fmt: str | None = None) -> list[str]:
    """The passages of an excerpt: split at elision lines, and at every line of a table."""
    found: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if line.strip() == ELISION or fmt == "table":
            if current:
                found.append("\n".join(current))
                current = []
            if line.strip() != ELISION and line.strip():
                found.append(line)
        else:
            current.append(line)
    if current:
        found.append("\n".join(current))
    return [part for part in found if part.strip()]


def figures(text: str, *, constants: frozenset[int] = frozenset()) -> list[str]:
    """Numbers in ``text`` that a filing would have to print: not years, day numbers or small counts."""
    found: list[str] = []
    for match in _NUMBER.finditer(canonical(text)):
        token = match.group(0).rstrip(",")
        if "." not in token:
            value = int(token.replace(",", ""))
            if value in constants or ("," not in token and (value < 100 or 1900 <= value <= 2100)):
                continue
        if token not in found:
            found.append(token)
    return found


def parse_submission(raw: bytes) -> Submission:
    first = raw.find(b"<DOCUMENT>")
    head = raw[: first if first >= 0 else len(raw)].decode("latin-1")
    header: dict[str, list[str]] = {}
    for name, value in _HEADER_FIELD.findall(head):
        header.setdefault(name.strip(), []).append(value)
    documents: dict[str, FiledDocument] = {}
    position = max(first, 0)
    while True:
        start = raw.find(b"<DOCUMENT>", position)
        end = raw.find(b"</DOCUMENT>", start) if start >= 0 else -1
        if end < 0:
            break
        block = raw[start:end]
        position = end + len(b"</DOCUMENT>")
        body = block.find(b"<TEXT>\n")
        if body < 0:
            continue
        tags = {tag: value.strip() for tag, value in _BLOCK_TAG.findall(block[:body].decode("latin-1"))}
        name = tags.get("FILENAME", "")
        if not name:
            continue
        content = block[body + len(b"<TEXT>\n") :]
        close = content.rfind(b"</TEXT>")
        documents.setdefault(name, FiledDocument(name, tags.get("TYPE", ""), content if close < 0 else content[:close]))
    return Submission(raw, {key: tuple(values) for key, values in header.items()}, documents)


def submission_url(cik: str, accession: str) -> str:
    return f"{ARCHIVES}/{int(cik)}/{accession.replace('-', '')}/{accession}.txt"


class FilingCache:
    """Complete submission text files, one directory per accession number."""

    def __init__(self, root: Path, *, user_agent: str | None, offline: bool, delay: float = 0.5) -> None:
        self.root = root
        self.user_agent = user_agent
        self.offline = offline
        self.delay = delay
        self._parsed: dict[str, Submission] = {}

    def path(self, accession: str) -> Path:
        return self.root / accession / f"{accession}.txt"

    def get(self, cik: str, accession: str) -> Submission:
        if accession in self._parsed:
            return self._parsed[accession]
        path = self.path(accession)
        if path.is_file():
            raw = path.read_bytes()
        elif self.offline:
            raise InputError(f"{accession}: {path} is absent and --offline forbids a download")
        else:
            raw = self._fetch(cik, accession)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        submission = parse_submission(raw)
        if accession not in submission.header.get("ACCESSION NUMBER", ()):
            raise InputError(f"{accession}: {path} is not the submission text file of that accession number")
        self._parsed[accession] = submission
        return submission

    def _fetch(self, cik: str, accession: str) -> bytes:
        if not self.user_agent:
            raise InputError("--user-agent is required to download from sec.gov (or use --offline with a filled cache)")
        request = urllib.request.Request(submission_url(cik, accession), headers={"User-Agent": self.user_agent, "Accept-Encoding": "gzip"})
        time.sleep(self.delay)
        try:
            with urllib.request.urlopen(request, timeout=300) as response:  # noqa: S310 - fixed https host
                body = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
        except urllib.error.HTTPError as error:
            raise InputError(f"{accession}: sec.gov answered HTTP {error.code} for {request.full_url}") from error
        except (urllib.error.URLError, OSError) as error:
            raise InputError(f"{accession}: {request.full_url} could not be fetched: {error}") from error
        return body


def _iso(yyyymmdd: str) -> str:
    return f"{yyyymmdd[:4]}-{yyyymmdd[4:6]}-{yyyymmdd[6:]}" if len(yyyymmdd) == 8 and yyyymmdd.isdigit() else yyyymmdd


def check_header(filing: Mapping[str, Any], submission: Submission) -> list[Finding]:
    header = submission.header
    recorded = (
        ("cik", "CENTRAL INDEX KEY", filing.get("cik"), header.get("CENTRAL INDEX KEY", ())),
        ("form", "CONFORMED SUBMISSION TYPE", filing.get("form"), header.get("CONFORMED SUBMISSION TYPE", ())),
        ("filing_date", "FILED AS OF DATE", filing.get("filing_date"), tuple(_iso(d) for d in header.get("FILED AS OF DATE", ()))),
        (
            "period_of_report",
            "CONFORMED PERIOD OF REPORT",
            filing.get("period_of_report"),
            tuple(_iso(d) for d in header.get("CONFORMED PERIOD OF REPORT", ())),
        ),
    )
    findings = [
        Finding("P1-HEADER", ERROR, f"{name} is {value!r} in the task; the filing's header gives {' or '.join(in_filing)} ({label})")
        for name, label, value, in_filing in recorded
        if isinstance(value, str) and in_filing and value not in in_filing
    ]
    document = filing.get("document")
    if isinstance(document, str) and document not in submission.documents:
        findings.append(Finding("P1-HEADER", ERROR, f"the filing has no document named {document!r}"))
    accession = submission.header.get("ACCESSION NUMBER", ("",))[0]
    folder = f"/{accession.replace('-', '')}/"
    for name in ("edgar_url", "source_url"):
        url = filing.get(name)
        if isinstance(url, str) and url and not (url.startswith("https://www.sec.gov/Archives/edgar/data/") and folder in url):
            findings.append(Finding("P1-HEADER", ERROR, f"{name} {url!r} does not lead to the folder of accession {accession} on sec.gov"))
    return findings


def digests(filing: Mapping[str, Any], submission: Submission) -> dict[str, dict[str, Any]]:
    """Digests a pin may legitimately hold, by basis."""
    found: dict[str, dict[str, Any]] = {
        "edgar_submission": {"sha256": hashlib.sha256(submission.raw).hexdigest(), "bytes": len(submission.raw)},
    }
    document = submission.documents.get(str(filing.get("document")))
    if document is not None:
        body = document.as_filed
        found["edgar_document"] = {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
    return found


def check_digest(filing: Mapping[str, Any], submission: Submission) -> tuple[list[Finding], dict[str, dict[str, Any]], str | None]:
    available = digests(filing, submission)
    pinned = filing.get("sha256")
    accession = filing.get("accession_number")
    basis = next((name for name, entry in available.items() if entry["sha256"] == pinned), None)
    stated = filing.get("sha256_basis")
    if stated is not None and stated not in DIGEST_BASES:
        return (
            [Finding("P2-DIGEST", ERROR, f"{accession}: sha256_basis {stated!r} is not one of {', '.join(DIGEST_BASES)}")],
            available,
            basis,
        )
    length = filing.get("byte_length")
    length = length if isinstance(length, int) and not isinstance(length, bool) else None
    if basis is not None and stated in (None, basis):
        if length is not None and length != available[basis]["bytes"]:
            message = f"{accession}: byte_length is {length:,} and the pinned bytes are {available[basis]['bytes']:,} long"
            return [Finding("P2-DIGEST", ERROR, message)], available, basis
        return [], available, basis
    if basis is not None:
        message = f"{accession}: sha256_basis says {stated} and the digest is that of {basis}"
        return [Finding("P2-DIGEST", ERROR, message)], available, basis
    listed = [f"{name} {entry['sha256']} ({entry['bytes']:,} bytes)" for name, entry in available.items()]
    message = f"sha256 {pinned} is the digest of neither the document as filed nor the submission file; EDGAR gives " + "; ".join(listed)
    if length is not None and "edgar_document" in available:
        # A download of the document carries what the delivery layer inserted that day; the excess is its length.
        message += f"; byte_length {length:,} is {length - available['edgar_document']['bytes']:+,} against the document as filed"
    return [Finding("P2-DIGEST", ERROR, message)], available, None


def _missing_figures(text: str, scope: Submission | Evidence) -> list[str]:
    return [token for token in figures(text) if not scope.prints_number(token)]


def check_passage(
    code: str,
    label: str,
    text: str,
    scope: Submission | Evidence,
    *,
    allow_paraphrase: bool,
    min_support: float,
    fmt: str | None = None,
) -> tuple[list[Finding], dict[str, Any]]:
    """An excerpt or a cited quotation against the filing, part by part."""
    pieces = parts(text, fmt) or [text]
    record: dict[str, Any] = {"label": label, "parts": len(pieces), "verbatim_in": None, "support": 1.0}
    findings: list[Finding] = []
    missing_all: list[str] = []
    for number, piece in enumerate(pieces, start=1):
        found_in = scope.contains_verbatim(piece)
        if found_in is not None:
            record["verbatim_in"] = record["verbatim_in"] or found_in
            continue
        name = label if len(pieces) == 1 else f"{label}, part {number}"
        share = support(piece, scope)
        missing = _missing_figures(piece, scope)
        record["support"] = min(record["support"], round(share, 4))
        missing_all.extend(token for token in missing if token not in missing_all)
        findings.extend(Finding("P4-FIGURE", ERROR, f"{name}: {token} is printed nowhere in the filing") for token in missing)
        paraphrase = share >= min_support and not missing
        level = WARNING if allow_paraphrase and paraphrase else ERROR
        kind = "is a summary, not the filing's words" if paraphrase else "is not in the filing"
        findings.append(Finding(code, level, f"{name} {kind}: {share:.0%} of its {SHINGLE}-word sequences occur in the filing"))
    if findings:
        record["verbatim_in"] = None
        record["figures_not_in_filing"] = missing_all
    return findings, record


def _formula_inputs(ground_truth: Mapping[str, Any]) -> list[str]:
    tokens: list[str] = []
    formula = ground_truth.get("formula")
    if isinstance(formula, str):
        left = formula.rsplit("=", 1)[0] if "=" in formula else formula
        tokens.extend(figures(left, constants=FORMULA_CONSTANTS))
    return tokens


def _renderings(value: float) -> list[str]:
    """Ways a filing may print ``value``: with or without separators and trailing zeros."""
    magnitude = abs(value)
    exact = next((d for d in range(9) if float(f"{magnitude:.{d}f}") == magnitude), None)
    if exact is None:
        return []
    found: list[str] = []
    for decimals in range(exact, exact + 4):
        for rendering in (f"{magnitude:,.{decimals}f}", f"{magnitude:.{decimals}f}"):
            if rendering not in found:
                found.append(rendering)
    return found


def _printed(token: str, scope: Submission | Evidence) -> bool:
    """Whether the number ``token`` is printed, in the form written or with other separators and trailing zeros."""
    if scope.prints_number(token):
        return True
    try:
        value = float(token.replace(",", ""))
    except ValueError:
        return False
    return any(scope.prints_number(rendering) for rendering in _renderings(value))


def check_key_inputs(ground_truth: Mapping[str, Any], scope: Submission | Evidence) -> list[Finding]:
    findings = [
        Finding("P4-FIGURE", ERROR, f"answer key: {token}, an input of the formula, is printed nowhere in the filing")
        for token in _formula_inputs(ground_truth)
        if not _printed(token, scope)
    ]
    for entry in ground_truth.get("inputs") or ():
        value = entry.get("value") if isinstance(entry, Mapping) else None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        if not any(scope.prints_number(rendering) for rendering in _renderings(float(value))):
            label = entry.get("label", "input")
            findings.append(Finding("P4-FIGURE", ERROR, f"answer key: {label} = {value} is printed nowhere in the filing"))
    return findings


def check_question(task: Mapping[str, Any], scope: Submission | Evidence) -> list[Finding]:
    """Figures the question states: whether the filing prints them, and whether they are the whole answer."""
    question = str(task.get("question", ""))
    stated = figures(question)
    findings = [
        Finding("P4-FIGURE", WARNING, f"question: {token} is printed nowhere in the filing; if it is not an assumption, it is a claim")
        for token in stated
        if not scope.prints_number(token)
    ]
    needed = _formula_inputs(task.get("ground_truth") or {})
    if len(needed) >= 2 and all(token in stated for token in needed):
        findings.append(Finding("P7-GIVEN", WARNING, f"the question states every figure the key's formula uses ({', '.join(needed)})"))
    return findings


def _fiscal_year_end(submission: Submission) -> tuple[int, int]:
    for value in submission.header.get("FISCAL YEAR END", ()):
        if len(value) == 4 and value.isdigit() and 1 <= int(value[:2]) <= 12:
            return int(value[:2]), int(value[2:])
    return 12, 31


def _month_end(year: int, month: int) -> date:
    following = date(year + (month == 12), month % 12 + 1, 1)
    return date.fromordinal(following.toordinal() - 1)


def later_periods(text: str, filed: date, fiscal_year_end: tuple[int, int]) -> list[tuple[str, date]]:
    """Reporting periods named in ``text`` that end after ``filed``.

    Only reporting-period phrases count: a forward-looking date such as a conversion date
    is not a period the filing reports on. A quarter written as "Q3 2026" is dated only
    for an issuer whose fiscal year ends in December. For any other issuer the label is
    the issuer's own and the header does not say how it is counted, so the gate stays
    silent rather than guess; a period written as "ended <month> <day>, <year>" is dated
    for every issuer.
    """
    found: list[tuple[str, date]] = []
    if fiscal_year_end[0] == 12:
        for match in _QUARTER.finditer(text):
            end = _month_end(int(match.group(2)), 3 * int(match.group(1)))
            if end > filed:
                found.append((match.group(0), end))
    for match in _PERIOD_ENDED.finditer(text):
        try:
            end = date(int(match.group(3)), _MONTHS[match.group(1).lower()], int(match.group(2)))
        except ValueError:
            continue
        if end > filed:
            found.append((match.group(0), end))
    return found


def check_period(task: Mapping[str, Any], evidence: Evidence) -> list[Finding]:
    ground_truth = task.get("ground_truth") or {}
    if ground_truth.get("expected_behavior") == "abstain":
        return []  # A question about a later period is the design of an abstention task.
    filed = evidence.latest_filing_date()
    if filed is None:
        return []
    texts = [("question", str(task.get("question", "")))]
    texts.extend((f"excerpt {index}", str(excerpt.get("text", ""))) for index, excerpt in enumerate(task.get("excerpts") or (), start=1))
    findings: list[Finding] = []
    seen: set[tuple[str, date]] = set()
    made = "the filing was made" if len(evidence.filings) == 1 else "the latest pinned filing was made"
    for label, text in texts:
        for phrase, end in later_periods(canonical(text), filed, _fiscal_year_end(evidence.primary)):
            if (phrase.lower(), end) in seen:
                continue
            seen.add((phrase.lower(), end))
            findings.append(
                Finding(
                    "P5-PERIOD", ERROR, f"{label} refers to {phrase!r}, a period ending {end.isoformat()}; {made} on {filed.isoformat()}"
                )
            )
    return findings


def _title_words(title: str) -> set[str]:
    return {
        word
        for word in re.findall(r"[a-z]{4,}", canonical(title).lower().replace("'s", ""))
        if word not in {"note", "notes", "with", "from"}
    }


def _note_titles(record: Mapping[str, Any], submission: Submission) -> dict[int, str]:
    document = str(record.get("document"))
    titles: dict[int, str] = {}
    if document in submission.documents:
        for number, title in _NOTE_HEADING.findall(canonical(submission.visible(document))):
            titles.setdefault(int(number), title.strip())
    return titles


def check_notes(task: Mapping[str, Any], evidence: Evidence) -> list[Finding]:
    """Note numbers cited in locations, against the headings of the document the location refers to."""
    primary_record, primary = evidence.filings[0]
    citation = (task.get("ground_truth") or {}).get("citation") or {}
    located: list[tuple[str, Mapping[str, Any], Submission]] = [(str(citation.get("location", "")), primary_record, primary)]
    for excerpt in task.get("excerpts") or ():
        accession = excerpt.get("accession_number")
        pair = next(((r, sub) for r, sub in evidence.filings if r.get("accession_number") == accession), (primary_record, primary))
        located.append((str(excerpt.get("location", "")), *pair))
    findings: list[Finding] = []
    reported: set[tuple[str, int]] = set()
    titles_of: dict[int, dict[int, str]] = {}
    for location, record, submission in located:
        for match in _NOTE_REFERENCE.finditer(location):
            if id(submission) not in titles_of:
                titles_of[id(submission)] = _note_titles(record, submission)
            titles = titles_of[id(submission)]
            number = int(match.group(1))
            claimed = _title_words(location[match.end() :])
            actual = titles.get(number)
            key = (str(record.get("accession_number")), number)
            if key in reported or actual is None or not claimed or claimed & _title_words(actual):
                continue
            reported.add(key)
            better = [f"Note {other} is {title!r}" for other, title in sorted(titles.items()) if claimed & _title_words(title)]
            hint = f"; {better[0]}" if better else ""
            findings.append(Finding("P6-NOTE", WARNING, f"Note {number} is {actual!r} in the filing, not what {location!r} says{hint}"))
    return findings


def _well_formed(record: Any) -> bool:
    return (
        isinstance(record, Mapping)
        and isinstance(record.get("cik"), str)
        and re.fullmatch(r"\d{10}", record["cik"]) is not None
        and isinstance(record.get("accession_number"), str)
        and re.fullmatch(r"\d{10}-\d{2}-\d{6}", record["accession_number"]) is not None
    )


def check_task(task: Mapping[str, Any], cache: FilingCache, *, allow_paraphrase: bool, min_support: float) -> dict[str, Any]:
    filing = task.get("filing") or {}
    records = [filing, *(task.get("additional_filings") or ())]
    result: dict[str, Any] = {"task_id": task.get("task_id"), "accession_number": filing.get("accession_number"), "findings": []}
    findings: list[Finding] = []
    registries = {(record.get("registry") if isinstance(record, Mapping) else None) or "sec_edgar" for record in records}
    accessions = [record.get("accession_number") for record in records if isinstance(record, Mapping)]
    checked = registries <= SUPPORTED_REGISTRIES
    if not checked:
        other = ", ".join(sorted(registries - SUPPORTED_REGISTRIES))
        findings.append(Finding("P0-RECORD", WARNING, f"registry {other} is not read by this gate; the task was not checked"))
    elif not all(_well_formed(record) for record in records):
        findings.append(Finding("P0-RECORD", ERROR, "every filing needs a ten-digit cik and an accession_number NNNNNNNNNN-YY-NNNNNN"))
    elif len(set(accessions)) != len(accessions):
        findings.append(Finding("P0-RECORD", ERROR, "one filing is pinned twice"))
    else:
        evidence = Evidence([(record, cache.get(record["cik"], record["accession_number"])) for record in records])
        result["filings"] = []
        for record, submission in evidence.filings:
            findings.extend(check_header(record, submission))
            digest_findings, available, basis = check_digest(record, submission)
            findings.extend(digest_findings)
            result["filings"].append({"accession_number": record["accession_number"], "digest_basis": basis, "digests": available})
        result["digest_basis"] = result["filings"][0]["digest_basis"]
        passages: list[dict[str, Any]] = []
        for index, excerpt in enumerate(task.get("excerpts") or (), start=1):
            accession = excerpt.get("accession_number")
            scope = evidence.primary if accession is None else evidence.by_accession(accession)
            if scope is None:
                findings.append(Finding("P0-RECORD", ERROR, f"excerpt {index} names {accession}, which the task does not pin"))
                continue
            found, record = check_passage(
                "P3-EXCERPT",
                f"excerpt {index}",
                str(excerpt.get("text", "")),
                scope,
                allow_paraphrase=allow_paraphrase,
                min_support=min_support,
                fmt=excerpt.get("format"),
            )
            findings.extend(found)
            passages.append(record)
        ground_truth = task.get("ground_truth") or {}
        quote = (ground_truth.get("citation") or {}).get("quote")
        if isinstance(quote, str) and quote.strip():
            found, record = check_passage(
                "P3-QUOTE", "cited quotation", quote, evidence, allow_paraphrase=allow_paraphrase, min_support=min_support
            )
            findings.extend(found)
            passages.append(record)
        result["passages"] = passages
        findings.extend(check_key_inputs(ground_truth, evidence))
        findings.extend(check_question(task, evidence))
        findings.extend(check_period(task, evidence))
        findings.extend(check_notes(task, evidence))
    unique: list[Finding] = []
    for finding in findings:
        if finding not in unique:
            unique.append(finding)
    result["findings"] = [finding.as_dict() for finding in unique]
    result["status"] = FAIL if any(finding.level == ERROR for finding in unique) else PASS if checked else UNCHECKED
    return result


_TASK_FIELDS = ("question", "filing", "additional_filings", "excerpts", "ground_truth")


def load_tasks(path: Path, *, traces: bool) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Task records by first appearance, and record-level results for malformed or inconsistent input."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error
    if traces:
        if not isinstance(data, dict) or data.get("kind") != "finaudit.traces" or not isinstance(data.get("traces"), list):
            raise InputError(f'{path}: expected a file of kind "finaudit.traces" with a "traces" list')
        records = data["traces"]
    else:
        records = data.get("tasks") if isinstance(data, dict) else data
        if not isinstance(records, list):
            raise InputError(f'{path}: expected a list of task records, or an object with a "tasks" list')
    tasks: dict[str, dict[str, Any]] = {}
    problems: list[dict[str, Any]] = []
    for position, record in enumerate(records):
        task_id = record.get("task_id") if isinstance(record, dict) else None
        if not isinstance(task_id, str) or not isinstance(record.get("filing"), dict):
            finding = Finding("P0-RECORD", ERROR, f"record {position} has no task_id or no filing object")
            problems.append({"task_id": task_id, "status": FAIL, "findings": [finding.as_dict()]})
            continue
        task = {"task_id": task_id, **{name: record.get(name) for name in _TASK_FIELDS}}
        if task_id not in tasks:
            tasks[task_id] = task
        elif tasks[task_id] != task:
            differing = ", ".join(name for name in _TASK_FIELDS if tasks[task_id].get(name) != task.get(name))
            finding = Finding("P0-RECORD", ERROR, f"{task_id} carries different {differing} in two records")
            problems.append({"task_id": task_id, "status": FAIL, "findings": [finding.as_dict()]})
    return list(tasks.values()), problems


_CORPUS_FILING_FIELDS = (
    "registry",
    "cik",
    "form",
    "filing_date",
    "period_of_report",
    "document",
    "sha256",
    "sha256_basis",
    "byte_length",
    "source_url",
    "edgar_url",
)
_ARCHIVE_FOLDER = re.compile(r"^https://www\.sec\.gov/Archives/edgar/data/(\d{1,10})/")


def load_corpus(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """One task record per entry of a corpus file: the filing it pins and nothing else.

    An entry names its filing by ``filing_identifier`` and carries no CIK. For a
    filing on EDGAR the CIK is the folder of ``source_url``; the header check
    then compares it with the filing's own.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error
    if not isinstance(data, dict) or data.get("kind") != "finaudit.corpus" or not isinstance(data.get("tasks"), list):
        raise InputError(f'{path}: expected a file of kind "finaudit.corpus" with a "tasks" list')
    tasks: dict[str, dict[str, Any]] = {}
    problems: list[dict[str, Any]] = []
    for position, entry in enumerate(data["tasks"]):
        task_id = entry.get("task_id") if isinstance(entry, dict) else None
        if not isinstance(task_id, str) or task_id in tasks:
            reason = "has no task_id" if not isinstance(task_id, str) else f"repeats the task_id {task_id}"
            finding = Finding("P0-RECORD", ERROR, f"entry {position} {reason}")
            problems.append({"task_id": task_id, "status": FAIL, "findings": [finding.as_dict()]})
            continue
        filing = {name: entry[name] for name in _CORPUS_FILING_FIELDS if entry.get(name) is not None}
        filing["accession_number"] = entry.get("accession_number") or entry.get("filing_identifier")
        folder = _ARCHIVE_FOLDER.match(str(entry.get("source_url") or ""))
        if "cik" not in filing and folder:
            filing["cik"] = folder.group(1).zfill(10)
        tasks[task_id] = {"task_id": task_id, "filing": filing}
    return list(tasks.values()), problems


def run(tasks: Sequence[Mapping[str, Any]], cache: FilingCache, *, allow_paraphrase: bool, min_support: float) -> list[dict[str, Any]]:
    return [check_task(task, cache, allow_paraphrase=allow_paraphrase, min_support=min_support) for task in tasks]


def summarise(results: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    results = list(results)
    codes: dict[str, int] = {}
    for result in results:
        for finding in result["findings"]:
            codes[finding["code"]] = codes.get(finding["code"], 0) + 1
    failed = [result["task_id"] for result in results if result["status"] == FAIL]
    unchecked = [result["task_id"] for result in results if result["status"] == UNCHECKED]
    return {
        "tasks": len(results),
        "passed": len(results) - len(failed) - len(unchecked),
        "failed": failed,
        "unchecked": unchecked,
        "findings_by_code": dict(sorted(codes.items())),
    }


def render(results: Sequence[Mapping[str, Any]]) -> str:
    lines: list[str] = []
    for result in results:
        lines.append(f"{_STATUS_LABEL[result['status']]}  {result['task_id']}  {result.get('accession_number') or ''}".rstrip())
        for pinned in result.get("filings") or ():
            if pinned["digest_basis"]:
                lines.append(f"      {pinned['accession_number']}  digest basis: {pinned['digest_basis']}")
        for finding in result["findings"]:
            mark = "x" if finding["level"] == ERROR else "!"
            lines.append(f"    {mark} [{finding['code']}] {finding['message']}")
    summary = summarise(results)
    lines.append("")
    tail = f", {len(summary['unchecked'])} not checked" if summary["unchecked"] else ""
    lines.append(f"{summary['tasks']} task(s): {summary['passed']} passed, {len(summary['failed'])} failed{tail}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check every task against the filing it pins, as filed on EDGAR.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--traces", type=Path, help='a data file of kind "finaudit.traces"')
    source.add_argument("--tasks", type=Path, help="a JSON list of task records (task_id, question, filing, excerpts, ground_truth)")
    source.add_argument("--corpus", type=Path, help='a data file of kind "finaudit.corpus": the filing of each entry, by header and digest')
    parser.add_argument(
        "--cache", type=Path, required=True, help="directory of submission text files, one sub-directory per accession number"
    )
    parser.add_argument("--user-agent", help="declared to sec.gov on every download: a name and a contact address")
    parser.add_argument("--offline", action="store_true", help="never download; a missing filing is an input error")
    parser.add_argument("--delay", type=float, default=0.5, help="seconds between downloads (default 0.5)")
    parser.add_argument("--allow-paraphrase", action="store_true", help="a faithful summary of the filing is a warning, not an error")
    parser.add_argument(
        "--min-support",
        type=float,
        default=DEFAULT_MIN_SUPPORT,
        help=f"share of five-word sequences a summary must share with the filing (default {DEFAULT_MIN_SUPPORT})",
    )
    parser.add_argument("--json", type=Path, help="also write the findings to this file")
    args = parser.parse_args(argv)
    if not 0 <= args.min_support <= 1:
        parser.error("--min-support must be between 0 and 1")

    try:
        if args.corpus is not None:
            tasks, problems = load_corpus(args.corpus)
        else:
            tasks, problems = load_tasks(args.traces or args.tasks, traces=args.traces is not None)
        cache = FilingCache(args.cache, user_agent=args.user_agent, offline=args.offline, delay=args.delay)
        results = problems + run(tasks, cache, allow_paraphrase=args.allow_paraphrase, min_support=args.min_support)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(render(results))
    if args.json:
        payload = {"tool": "verify_pins", "format": 1, "summary": summarise(results), "tasks": results}
        args.json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if all(result["status"] == PASS for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())
