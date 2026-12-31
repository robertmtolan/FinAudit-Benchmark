"""Filing-level SEC Financial Statement Data Set tools, read with secfsdstools.

The SEC Financial Statement Data Sets keep one row per filed fact in ``num.txt``,
joined to the submission (``sub.txt``) and the statement line (``pre.txt``) by
accession number (``adsh``). That link, including the ``segments`` column and
company-specific tags, is what the flat CompanyFacts API drops. secfsdstools
(Hansjoerg Wingeier, https://github.com/HansjoergW/sec-fincancial-statement-data-set)
is the library that reads those quarterly files. This module does not download
them. It queries a pinned subset of the rows for the benchmark's accessions,
produced by ``tools/build_secfsd_subset.py``.

The data sets contain the face financial statements. They are not the SEC
Financial Statement and Notes Data Sets, and they are not CompanyFacts.
"""

from __future__ import annotations

import gzip
import json
import re
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import Any

from edgar_pipeline.models import normalize_accession
from finaudit.grader import convert_unit

SECFSD_LIBRARY = "secfsdstools"
SECFSD_AUTHOR = "Hansjoerg Wingeier"
SECFSD_URL = "https://github.com/HansjoergW/sec-fincancial-statement-data-set"
SECFSD_PYPI = "https://pypi.org/project/secfsdstools/"
SECFSD_DATASET = "SEC Financial Statement Data Sets"
SECFSD_DATASET_PAGE = "https://www.sec.gov/dera/data/financial-statement-data-sets.html"
SECFSD_CONDITIONS = ("text_plus_secfsd", "secfsd_only")

DEFAULT_SUBSET_DIR = Path(__file__).resolve().parents[1] / "data" / "secfsd"

_SOURCE = (
    "secfsdstools (Hansjoerg Wingeier) reading this accession's rows in the "
    "SEC Financial Statement Data Sets. Not the CompanyFacts API."
)
_DATE_RE = re.compile(r"20\d{2}-\d{2}-\d{2}")
_STANDARD_VERSION_PREFIXES = (
    "us-gaap",
    "ifrs-full",
    "srt",
    "dei",
    "ecd",
    "country",
    "invest",
    "currency",
    "exch",
    "stpr",
    "sic",
)

# SEC uom -> protocol unit. ``pure`` is handled separately.
_UOM_TO_UNIT = {
    "USD": "USD",
    "USD/shares": "USD_per_share",
    "USD/share": "USD_per_share",
    "shares": "shares",
    "EUR": "EUR",
    "GBP": "GBP",
    "JPY": "JPY",
    "CAD": "CAD",
    "DKK": "DKK",
    "KRW": "KRW",
}


def quarter_key(filing_date: str) -> str:
    """Calendar quarter name (``2026q3``) for an ISO filing date."""
    year_s, month_s, _day = filing_date.split("-")
    quarter = (int(month_s) - 1) // 3 + 1
    return f"{year_s}q{quarter}"


def next_quarter(name: str) -> str:
    """The quarter after ``2026q3``."""
    year = int(name[:4])
    quarter = int(name[-1])
    if quarter == 4:
        return f"{year + 1}q1"
    return f"{year}q{quarter + 1}"


def parse_segments(raw: str | None) -> list[dict[str, str]]:
    """Split an FSDS ``segments`` cell into axis/member pairs.

    The cell is semicolon-separated ``Axis=Member`` pairs. An empty cell is the
    fact with no dimensions.
    """
    if raw is None:
        return []
    text = str(raw).strip()
    if not text or text.lower() == "nan":
        return []
    parsed: list[dict[str, str]] = []
    for part in text.split(";"):
        piece = part.strip()
        if not piece:
            continue
        if "=" in piece:
            axis, member = piece.split("=", 1)
            parsed.append({"axis": axis, "member": member})
        else:
            parsed.append({"axis": piece, "member": ""})
    return parsed


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    return text


def canon_decimal(raw: Any) -> str | None:
    """Decimal text with no exponent and no trailing fractional zeros on integers."""
    text = _clean(raw)
    if text is None:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    if number == number.to_integral_value():
        return str(number.to_integral_value())
    return format(number.normalize(), "f")


def iso_date(raw: Any) -> str | None:
    """``YYYYMMDD`` or ``YYYY-MM-DD`` to ``YYYY-MM-DD``."""
    text = _clean(raw)
    if text is None:
        return None
    digits = text.replace("-", "").split(".", 1)[0]
    if len(digits) != 8 or not digits.isdigit():
        return None
    return f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"


def _json_number(raw: str) -> int | float:
    number = Decimal(raw)
    if number == number.to_integral_value():
        return int(number)
    return float(number)


def _is_extension(version: str, custom: bool | None) -> bool:
    if custom is True:
        return True
    if custom is False:
        return False
    head = version.split("/", 1)[0].lower()
    return head not in _STANDARD_VERSION_PREFIXES


def _opt_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def values_in_gold_unit(raw_value: str, uom: str, gold_unit: str) -> list[Decimal]:
    """Convert one filed amount into the gold unit. Empty when the units differ."""
    try:
        amount = Decimal(raw_value)
    except InvalidOperation:
        return []
    mapped = _UOM_TO_UNIT.get(uom)
    converted: list[Decimal] = []
    if mapped is not None:
        got = convert_unit(amount, mapped, gold_unit)
        if got is not None:
            converted.append(got)
    if uom.lower() == "pure" and gold_unit in ("%", "percentage_points"):
        as_percent = convert_unit(amount * Decimal(100), "%", gold_unit)
        as_points = convert_unit(amount, "%", gold_unit)
        converted.extend(item for item in (as_percent, as_points) if item is not None)
    if uom.lower() == "pure" and gold_unit == "x":
        converted.append(amount)
    return converted


def _within(left: Decimal, right: Decimal, tol_abs: float, tol_rel: float) -> bool:
    gold = Decimal(str(right))
    tol = max(Decimal(str(tol_abs)), Decimal(str(tol_rel)) * abs(gold))
    return abs(left - gold) <= tol


def tolerant_hits(
    facts: list[dict[str, Any]],
    gold: float,
    unit: str,
    *,
    tol_abs: float,
    tol_rel: float,
) -> list[dict[str, Any]]:
    """Facts whose filed amount matches ``gold`` after unit conversion.

    A hit is ``same_sign`` when the filed amount matches, and ``either_sign``
    when the filed amount or its negation matches. Negation covers the
    ``negating`` presentation flag and XBRL sign conventions. This is a numeric
    test, not a check that the tag means the same thing as the question.
    """
    gold_dec = Decimal(str(gold))
    hits: list[dict[str, Any]] = []
    for fact in facts:
        raw = fact.get("value")
        uom = fact.get("uom")
        if not isinstance(raw, str) or not isinstance(uom, str):
            continue
        for converted in values_in_gold_unit(raw, uom, unit):
            same = _within(converted, gold_dec, tol_abs, tol_rel)
            flipped = _within(-converted, gold_dec, tol_abs, tol_rel)
            if not same and not flipped:
                continue
            hits.append(
                {
                    "tag": fact.get("tag"),
                    "version": fact.get("version"),
                    "uom": uom,
                    "value": raw,
                    "converted": format(converted, "f"),
                    "ddate": fact.get("ddate"),
                    "qtrs": fact.get("qtrs"),
                    "segments": fact.get("segments"),
                    "same_sign": same,
                    "either_sign": True,
                    "extension": bool(fact.get("extension")),
                }
            )
            break
    return hits


class SecfsdFactsTool:
    """Lookup of one accession's pinned Financial Statement Data Set rows."""

    def __init__(
        self,
        facts: list[dict[str, Any]],
        *,
        adsh: str,
        submission: dict[str, Any] | None = None,
        missing_note: str | None = None,
    ) -> None:
        self.adsh = normalize_accession(adsh)
        self.facts = list(facts)
        self.submission = submission or {}
        self.missing_note = missing_note
        self._by_tag: dict[str, list[dict[str, Any]]] = {}
        for fact in self.facts:
            tag = str(fact.get("tag") or "")
            self._by_tag.setdefault(tag.lower(), []).append(fact)

    def _envelope(self) -> dict[str, Any]:
        base: dict[str, Any] = {
            "adsh": self.adsh,
            "source": _SOURCE,
            "library": SECFSD_LIBRARY,
            "library_url": SECFSD_URL,
            "dataset": SECFSD_DATASET,
            "form": self.submission.get("form"),
            "filed": self.submission.get("filed"),
            "period": self.submission.get("period"),
            "cik": self.submission.get("cik"),
            "name": self.submission.get("name"),
            "source_quarter": self.submission.get("source_quarter"),
        }
        if not self.facts:
            base["error"] = "adsh_not_in_financial_statement_data_set"
            if self.missing_note:
                base["note"] = self.missing_note
        return base

    def list_secfsd_tags(self, keyword: str, limit: int = 25) -> dict[str, Any]:
        """Search tags, labels and segment members for this accession."""
        kw = (keyword or "").strip()
        max_k = max(1, min(int(limit), 100))
        kw_lower = kw.lower()
        grouped: dict[tuple[str, str], dict[str, Any]] = {}
        for fact in self.facts:
            tag = str(fact.get("tag") or "")
            version = str(fact.get("version") or "")
            key = (version, tag)
            bucket = grouped.get(key)
            if bucket is None:
                labels = [
                    str(item.get("plabel") or "")
                    for item in fact.get("presentations") or []
                    if item.get("plabel")
                ]
                bucket = {
                    "tag": tag,
                    "version": version,
                    "concept": f"{version}:{tag}" if version else tag,
                    "label": fact.get("tlabel") or (labels[0] if labels else ""),
                    "extension": bool(fact.get("extension")),
                    "datatype": fact.get("datatype"),
                    "units": set(),
                    "statements": set(),
                    "fact_count": 0,
                    "segmented_fact_count": 0,
                    "_labels": " ".join(labels),
                    "_segments": [],
                }
                grouped[key] = bucket
            bucket["fact_count"] += 1
            uom = fact.get("uom")
            if uom:
                bucket["units"].add(str(uom))
            if fact.get("segments"):
                bucket["segmented_fact_count"] += 1
                bucket["_segments"].append(str(fact.get("segments")))
            for item in fact.get("presentations") or []:
                if item.get("stmt"):
                    bucket["statements"].add(str(item["stmt"]))

        scored: list[tuple[float, dict[str, Any]]] = []
        for bucket in grouped.values():
            tag = bucket["tag"]
            version = bucket["version"]
            label = str(bucket["label"] or "")
            blob = " ".join(
                [
                    tag,
                    version,
                    label,
                    bucket["_labels"],
                    " ".join(bucket["_segments"][:8]),
                ]
            ).lower()
            camel = re.sub(r"([a-z])([A-Z])", r"\1 \2", tag).lower()
            score = 1.0 if not kw_lower else 0.0
            if kw_lower:
                if kw_lower == tag.lower() or kw_lower == f"{version}:{tag}".lower():
                    score += 20.0
                elif kw_lower in tag.lower() or kw_lower in camel:
                    score += 10.0
                if kw_lower in label.lower():
                    score += 6.0
                if kw_lower in blob:
                    score += 2.0
            if score <= 0.0:
                continue
            scored.append(
                (
                    score,
                    {
                        "concept": bucket["concept"],
                        "tag": tag,
                        "version": version,
                        "label": label,
                        "extension": bucket["extension"],
                        "datatype": bucket["datatype"],
                        "units": sorted(bucket["units"]),
                        "statements": sorted(bucket["statements"]),
                        "fact_count": bucket["fact_count"],
                        "segmented_fact_count": bucket["segmented_fact_count"],
                    },
                )
            )
        scored.sort(key=lambda item: (-item[0], item[1]["version"], item[1]["tag"]))
        body = self._envelope()
        body.update(
            {
                "keyword": kw,
                "total_matches": len(scored),
                "tags": [item[1] for item in scored[:max_k]],
            }
        )
        return body

    def query_secfsd_facts(
        self,
        tag: str,
        period_end: str | None = None,
        segments: str | None = None,
        unit: str | None = None,
        qtrs: int | None = None,
        stmt: str | None = None,
        limit: int = 25,
    ) -> dict[str, Any]:
        """Return facts for one tag on this accession, with optional filters."""
        raw_tag = (tag or "").strip()
        max_k = max(1, min(int(limit), 100))
        body = self._envelope()
        body["tag_query"] = raw_tag
        if not raw_tag:
            body.update({"found": False, "total_matching": 0, "facts": [], "error": "empty_tag"})
            return body

        prefix: str | None = None
        name = raw_tag
        if ":" in raw_tag:
            prefix, name = raw_tag.split(":", 1)
            prefix = prefix.strip()
            name = name.strip()
        rows = list(self._by_tag.get(name.lower(), []))
        if prefix:
            pref = prefix.lower()
            rows = [
                fact
                for fact in rows
                if str(fact.get("version") or "").lower() == pref
                or str(fact.get("version") or "").lower().startswith(pref)
            ]
        want_period = iso_date(period_end) if period_end else None
        want_segments = (segments or "").strip().lower()
        want_unit = (unit or "").strip()
        want_qtrs = _opt_int(qtrs) if not isinstance(qtrs, int) else qtrs
        want_stmt = (stmt or "").strip().upper()

        matched: list[dict[str, Any]] = []
        for fact in rows:
            if want_period is not None and fact.get("ddate") != want_period:
                continue
            if want_unit and str(fact.get("uom") or "") != want_unit:
                continue
            if want_qtrs is not None and int(fact.get("qtrs") or 0) != want_qtrs:
                continue
            segment_text = str(fact.get("segments") or "")
            if want_segments and want_segments not in segment_text.lower():
                continue
            presentations = list(fact.get("presentations") or [])
            if want_stmt and not any(str(item.get("stmt") or "").upper() == want_stmt for item in presentations):
                continue
            raw_value = fact.get("value")
            if not isinstance(raw_value, str):
                continue
            matched.append(
                {
                    "tag": fact.get("tag"),
                    "version": fact.get("version"),
                    "extension": bool(fact.get("extension")),
                    "label": fact.get("tlabel")
                    or next((item.get("plabel") for item in presentations if item.get("plabel")), ""),
                    "value": raw_value,
                    "val": _json_number(raw_value),
                    "uom": fact.get("uom"),
                    "ddate": fact.get("ddate"),
                    "qtrs": fact.get("qtrs"),
                    "segments": fact.get("segments"),
                    "segment_members": fact.get("segment_members") or parse_segments(fact.get("segments")),
                    "coreg": fact.get("coreg"),
                    "datatype": fact.get("datatype"),
                    "presentations": presentations,
                    "footnote": fact.get("footnote"),
                }
            )
        matched.sort(
            key=lambda item: (
                str(item.get("ddate") or ""),
                int(item.get("qtrs") or 0),
                str(item.get("uom") or ""),
                str(item.get("segments") or ""),
                str(item.get("value") or ""),
            ),
            reverse=True,
        )
        body.update(
            {
                "found": len(matched) > 0,
                "total_matching": len(matched),
                "facts": matched[:max_k],
            }
        )
        return body


class SecfsdCorpus:
    """Pinned subset of Financial Statement Data Set rows, keyed by accession."""

    def __init__(
        self,
        facts_by_adsh: dict[str, list[dict[str, Any]]],
        submissions_by_adsh: dict[str, dict[str, Any]],
        manifest: dict[str, Any],
    ) -> None:
        self.facts_by_adsh = facts_by_adsh
        self.submissions_by_adsh = submissions_by_adsh
        self.manifest = manifest

    @classmethod
    def load(cls, path: Path | None = None) -> SecfsdCorpus:
        root = Path(path) if path is not None else DEFAULT_SUBSET_DIR
        manifest_path = root / "manifest.json"
        if not manifest_path.is_file():
            raise FileNotFoundError(
                f"No secfsdstools subset at {root}. Build it with "
                "tools/build_secfsd_subset.py after pip install -e '.[secfsd]'."
            )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        facts_name = manifest.get("subset", {}).get("facts", "facts.jsonl.gz")
        subs_name = manifest.get("subset", {}).get("submissions", "submissions.jsonl")
        facts_path = root / facts_name
        subs_path = root / subs_name
        opener = gzip.open if facts_path.suffix == ".gz" else open
        facts_by_adsh: dict[str, list[dict[str, Any]]] = {}
        with opener(facts_path, "rt", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                fact = json.loads(line)
                facts_by_adsh.setdefault(fact["adsh"], []).append(fact)
        submissions: dict[str, dict[str, Any]] = {}
        for line in subs_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            submissions[row["adsh"]] = row
        return cls(facts_by_adsh, submissions, manifest)

    def tool_for(self, adsh: str) -> SecfsdFactsTool:
        key = normalize_accession(adsh)
        note = None
        if key not in self.submissions_by_adsh:
            note = self.manifest.get("missing_note")
        return SecfsdFactsTool(
            self.facts_by_adsh.get(key, []),
            adsh=key,
            submission=self.submissions_by_adsh.get(key),
            missing_note=note,
        )


@lru_cache(maxsize=4)
def load_default_corpus(path: str | None = None) -> SecfsdCorpus:
    """Load the pinned subset once per process."""
    return SecfsdCorpus.load(Path(path) if path else None)


SECFSD_TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "list_secfsd_tags",
        "description": (
            "List tags in this filing's SEC Financial Statement Data Set rows "
            "(face statements for this accession only, including the segments "
            "column and company-specific tags). Read with secfsdstools. "
            "This is not the SEC CompanyFacts API."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {
                    "type": "string",
                    "description": "Keyword matched against tag names, labels and segment members.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum tags to return (1-100, default 25).",
                    "default": 25,
                },
            },
            "required": ["keyword"],
            "additionalProperties": False,
        },
    },
    {
        "name": "query_secfsd_facts",
        "description": (
            "Query numeric facts for one tag from this filing's SEC Financial "
            "Statement Data Set rows (accession-level num/pre/sub, including "
            "segments). Each fact includes the tag, unit, period end, quarter "
            "count and segment members. Read with secfsdstools. "
            "This is not the SEC CompanyFacts API."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Tag ('Assets'), taxonomy-qualified tag ('us-gaap:Assets'), or version-qualified tag.",
                },
                "period_end": {
                    "type": ["string", "null"],
                    "description": "Optional period end YYYY-MM-DD (the num.ddate of the fact).",
                },
                "segments": {
                    "type": ["string", "null"],
                    "description": "Optional case-insensitive substring of the segments cell (an axis or member name).",
                },
                "unit": {
                    "type": ["string", "null"],
                    "description": "Optional unit of measure exactly as filed (for example 'USD' or 'USD/shares').",
                },
                "qtrs": {
                    "type": ["integer", "null"],
                    "description": "Optional duration in quarters (0 instant, 1 one quarter, 4 annual).",
                },
                "stmt": {
                    "type": ["string", "null"],
                    "description": "Optional statement filter: BS, IS, CF, EQ or CI.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum facts to return (1-100, default 25).",
                    "default": 25,
                },
            },
            "required": ["tag"],
            "additionalProperties": False,
        },
    },
]
