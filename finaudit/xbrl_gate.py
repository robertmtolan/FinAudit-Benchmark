"""Hard XBRL-facts-only admission gate for FinAudit-Benchmark twin pairs.

A TwinPairTask is ADMITTED if and only if:
1. Its SHA-256 integrity checksum and evidence span digests verify.
2. The raw as-filed filing bytes exist and match as_filed_sha256.
3. Both verbatim spans (item_a.verbatim_evidence_span and item_u.verbatim_context_span)
   appear verbatim in the pinned bytes with zero digit mutation.
4. A deterministic XBRL-facts-only solver reading official SEC EDGAR CompanyFacts
   JSON returns item_a.lure_value (within rounding-aware tolerance) and NOT
   item_a.ground_truth_value, with strict period_start + period_end disambiguation
   on duration facts.
5. Full-CompanyFacts gold-absence scan: NO fact anywhere across ANY taxonomy or
   tag in the accession/period's CompanyFacts JSON matches item_a.ground_truth_value
   within rounding-aware tolerance.

This guarantees every admitted pair sits in the genuine XBRL-blind regime where
no XBRL tag lookup can recover the gold prose answer.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import time
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

import httpx

from edgar_pipeline.models import normalize_accession, normalize_cik
from finaudit.twin_pairs import (
    TwinPairTask,
    XBRLFactSpec,
    compute_span_sha256,
    verify_record_checksum,
)

SEC_USER_AGENT = "Robert Tolan tolanro@tcd.ie"
SEC_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
DEFAULT_CACHE_DIR = Path("data/filings/twin_pairs_cache")
MIN_SEC_INTERVAL_S = 0.22  # <= 4.5 req/s to stay safely under SEC 10 req/s cap

_LAST_SEC_REQUEST_TS = 0.0
_HTML_TAG_RE = re.compile(r"<[^>]+>")
# Inline (phrasing) elements do not create a word break when rendered, so "a</span><span>s" reads "as".
# Used only by the verify_verbatim_span fallback (v0.9.4); block-level tags, <br> and <td> still become spaces.
_INLINE_TAG_RE = re.compile(
    r"</?(?:a|abbr|b|bdi|bdo|big|cite|code|dfn|em|font|i|kbd|mark|q|s|samp|small|span|strike|strong|sub|sup|tt|u|var"
    r"|ix:nonfraction|ix:nonnumeric)\b[^>]*>",
    re.IGNORECASE,
)
_WS_RE = re.compile(r"\s+")
_NUM_TOKEN_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
_TRANSLATE_PUNCT = str.maketrans(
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

# Mapping from FinAudit-Benchmark task units to compatible SEC CompanyFacts unit keys and
# scale multipliers (raw_xbrl * multiplier -> task_unit).
_UNIT_COMPAT_SCALES: dict[str, list[tuple[str, tuple[float, ...]]]] = {
    "USD": [("USD", (1.0,))],
    "USD_thousands": [("USD", (1e-3,))],
    "USD_millions": [("USD", (1e-6,))],
    "USD_billions": [("USD", (1e-9,))],
    "USD_per_share": [("USD/shares", (1.0,))],
    "shares": [("shares", (1.0,))],
    "shares_thousands": [("shares", (1e-3,))],
    "shares_millions": [("shares", (1e-6,))],
    "%": [("pure", (100.0, 1.0))],
    "percentage_points": [("pure", (100.0, 1.0))],
    "basis_points": [("pure", (10000.0, 100.0, 1.0))],
    "x": [("pure", (1.0,))],
    "count": [("pure", (1.0,))],
}


def _rate_limit_sec() -> None:
    global _LAST_SEC_REQUEST_TS
    now = time.monotonic()
    elapsed = now - _LAST_SEC_REQUEST_TS
    if elapsed < MIN_SEC_INTERVAL_S:
        time.sleep(MIN_SEC_INTERVAL_S - elapsed)
    _LAST_SEC_REQUEST_TS = time.monotonic()


def compute_rounding_half_unit(value: float, prose_span: str | None = None) -> float:
    """Compute a conservative half-unit rounding bound for a reported numeric value.

    For example:
    - 64000.0 reported in prose as "$64.0 billion" -> half-unit is 50.0 USD_millions
      (0.05 billion), or for integer 64000 -> at least 0.5.
    - 12.34 -> 0.005.
    - 12.3 -> 0.05.
    """
    dec = Decimal(str(value)).normalize()
    exp = dec.as_tuple().exponent
    if isinstance(exp, int):
        if exp < 0:
            half_unit = float(Decimal(10) ** exp) * 0.5
        else:
            # Integer value: at least 0.5 in the reported unit.
            half_unit = 0.5
    else:
        half_unit = 0.01

    if prose_span:
        # Detect billion-rounded prose like "$64.0 billion" when value is in millions.
        if re.search(r"\$\s*\d+(?:\.\d)\s*billion", prose_span, re.IGNORECASE) and abs(value) >= 1000:
            half_unit = max(half_unit, 50.0)
        elif re.search(r"\$\s*\d+(?:\.\d{2})\s*billion", prose_span, re.IGNORECASE) and abs(value) >= 1000:
            half_unit = max(half_unit, 5.0)
    return half_unit


def numeric_match(
    observed: float,
    target: float,
    rel_tol: float = 0.005,
    abs_tol: float = 0.01,
) -> bool:
    """Return True if observed matches target within combined relative/absolute tolerance."""
    bound = max(abs_tol, rel_tol * max(abs(target), 1.0))
    return abs(observed - target) <= bound


def _normalize_text(text: str) -> str:
    cleaned = html.unescape(text).translate(_TRANSLATE_PUNCT)
    return _WS_RE.sub(" ", cleaned).strip()


def strip_html_to_text(raw_bytes: bytes, *, join_inline_tags: bool = False) -> str:
    """Decode raw filing bytes and strip HTML markup while preserving all digits verbatim.

    With join_inline_tags=True, inline tags (span, font, b, i, a, ix:nonFraction, ...) are removed without
    inserting a space, matching how the filing renders; all other tags still become whitespace.
    """
    try:
        decoded = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        decoded = raw_bytes.decode("latin-1", errors="replace")
    no_scripts = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", decoded)
    if join_inline_tags:
        no_scripts = _INLINE_TAG_RE.sub("", no_scripts)
    plain = _HTML_TAG_RE.sub(" ", no_scripts)
    return _normalize_text(plain)


def verify_verbatim_span(raw_bytes: bytes, span: str) -> tuple[bool, str]:
    """Verify that span appears verbatim in raw_bytes with zero digit mutation.

    Checks both exact raw substring and HTML-stripped whitespace-normalized text,
    then verifies every numeric token in the span appears identically in the
    matched window.
    """
    try:
        decoded = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        decoded = raw_bytes.decode("latin-1", errors="replace")

    if span in decoded:
        return True, "exact_raw_match"

    norm_span = _normalize_text(span)
    plain_text = strip_html_to_text(raw_bytes)
    idx = plain_text.find(norm_span)
    how = "normalized_html_match"
    if idx == -1:
        # v0.9.4: a word split across inline tags ("a</span><span>s") must not break a verbatim quote.
        plain_text = strip_html_to_text(raw_bytes, join_inline_tags=True)
        idx = plain_text.find(norm_span)
        how = "normalized_html_inline_join_match"
    if idx == -1:
        return False, "span_not_found_in_pinned_bytes"

    matched_window = plain_text[idx : idx + len(norm_span)]
    span_nums = _NUM_TOKEN_RE.findall(norm_span)
    window_nums = _NUM_TOKEN_RE.findall(matched_window)
    if span_nums != window_nums:
        return False, f"digit_mutation_detected: expected {span_nums}, got {window_nums}"
    return True, how


_QUOTE_NUM_RE = re.compile(
    r"(?P<neg_paren>\(\s*)?"
    r"(?P<currency>\$\s*)?"
    r"(?P<sign>-\s*)?"
    r"(?P<paren_after_curr>\(\s*)?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?P<close_paren>\s*\))?"
    r"(?:\s*(?P<scale>billions?|bn\b|millions?|mn\b|thousands?|percent\b|%))?",
    re.IGNORECASE,
)


def _scale_multiplier_for_unit(scale_word: str | None, unit: str | None) -> float | None:
    """Return multiplier converting a quoted scale word into the task's target unit."""
    if not scale_word:
        return None
    sw = scale_word.lower().strip()
    if sw in ("%", "percent"):
        return 1.0
    u = (unit or "USD_millions").strip()
    word_to_usd = {
        "billion": 1e9,
        "billions": 1e9,
        "bn": 1e9,
        "million": 1e6,
        "millions": 1e6,
        "mn": 1e6,
        "thousand": 1e3,
        "thousands": 1e3,
    }
    raw_mult = word_to_usd.get(sw)
    if raw_mult is None:
        return None
    unit_divisors = {
        "USD": 1.0,
        "USD_thousands": 1e3,
        "USD_millions": 1e6,
        "USD_billions": 1e9,
    }
    div = unit_divisors.get(u, 1e6)
    return raw_mult / div


def quote_contains_numeric_value(
    quote: str,
    predicted_value: float,
    *,
    unit: str | None = None,
    rel_tol: float = 0.005,
    abs_tol: float = 0.01,
) -> bool:
    """Verify that a verbatim filing quote actually contains the predicted numeric value.

    Prevents SEC cover-page or boilerplate citations from passing verification.
    Accepts equivalent scale representations (e.g. '$1.4 billion' for 1400 USD_millions,
    '$(18.8) million' for -18.8 USD_millions, or tabular thousands/raw-dollar rows),
    while refusing to rescale bare 4-digit calendar years (1990-2035).
    """
    if not quote or not quote.strip():
        return False
    norm = _normalize_text(quote)
    neg_context = bool(
        re.search(r"\b(decreas|reduc|loss|deficit|negative|overstatement|decline)\w*", norm, re.IGNORECASE)
    )
    u = (unit or "USD_millions").strip()

    for m in _QUOTE_NUM_RE.finditer(norm):
        raw_str = m.group("num").replace(",", "")
        try:
            base_val = float(raw_str)
        except ValueError:
            continue

        is_paren_neg = bool((m.group("neg_paren") or m.group("paren_after_curr")) and m.group("close_paren"))
        is_sign_neg = bool(m.group("sign"))
        signed_candidates = [base_val]
        if is_paren_neg or is_sign_neg or neg_context:
            signed_candidates.append(-base_val)

        scale_word = m.group("scale")
        explicit_mult = _scale_multiplier_for_unit(scale_word, u)
        multipliers: list[float] = []
        if explicit_mult is not None:
            multipliers.append(explicit_mult)
        else:
            multipliers.append(1.0)
            has_currency_or_sep = bool(m.group("currency") or "," in m.group("num") or "." in m.group("num"))
            is_bare_year = (not has_currency_or_sep) and (1990.0 <= base_val <= 2035.0) and base_val.is_integer()
            if not is_bare_year:
                if u == "USD_millions":
                    multipliers.extend([1e-3, 1e-6])
                elif u == "USD_billions":
                    multipliers.extend([1e-3, 1e-6, 1e-9])
                elif u == "USD_thousands":
                    multipliers.extend([1e-3, 1e3])

        for cand in signed_candidates:
            for mult in multipliers:
                if numeric_match(cand * mult, predicted_value, rel_tol=rel_tol, abs_tol=abs_tol):
                    return True
    return False


def fetch_company_facts(
    cik: str,
    *,
    cache_dir: Path | None = None,
    user_agent: str = SEC_USER_AGENT,
    allow_network: bool = True,
    timeout_s: float = 30.0,
) -> dict[str, Any]:
    """Fetch SEC EDGAR CompanyFacts JSON for a CIK, using local disk cache."""
    norm_cik = normalize_cik(cik)
    cdir = cache_dir or DEFAULT_CACHE_DIR
    cache_path = cdir / "companyfacts" / f"CIK{norm_cik}.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))

    if not allow_network:
        raise FileNotFoundError(f"CompanyFacts cache miss for CIK{norm_cik} and allow_network=False")

    url = SEC_COMPANYFACTS_URL.format(cik=norm_cik)
    _rate_limit_sec()
    with httpx.Client(headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}, timeout=timeout_s) as client:
        resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(data), encoding="utf-8")
    return data


def fetch_as_filed_bytes(
    url: str,
    *,
    expected_sha256: str | None = None,
    cache_dir: Path | None = None,
    user_agent: str = SEC_USER_AGENT,
    allow_network: bool = True,
    timeout_s: float = 45.0,
) -> bytes:
    """Fetch raw as-filed SEC EDGAR bytes, cached by SHA-256 or URL hash."""
    cdir = cache_dir or DEFAULT_CACHE_DIR
    filings_dir = cdir / "as_filed"
    if expected_sha256:
        sha_path = filings_dir / f"{expected_sha256}.bin"
        if sha_path.exists():
            return sha_path.read_bytes()

    url_key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    url_path = filings_dir / f"url_{url_key}.bin"
    if url_path.exists():
        return url_path.read_bytes()

    if not allow_network:
        raise FileNotFoundError(f"As-filed bytes cache miss for {url} and allow_network=False")

    _rate_limit_sec()
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
        follow_redirects=True,
        timeout=timeout_s,
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        raw = resp.content

    actual_sha = hashlib.sha256(raw).hexdigest()
    filings_dir.mkdir(parents=True, exist_ok=True)
    (filings_dir / f"{actual_sha}.bin").write_bytes(raw)
    return raw


@dataclass(frozen=True)
class XBRLResolutionResult:
    """Output of the deterministic XBRL-facts-only solver."""

    found: bool
    raw_value: float | None = None
    scaled_value: float | None = None
    matched_fact: dict[str, Any] | None = None
    reason: str = ""


def resolve_xbrl_fact(
    company_facts: dict[str, Any],
    spec: XBRLFactSpec,
    *,
    require_duration_disambiguation: bool = True,
) -> XBRLResolutionResult:
    """Deterministically resolve an XBRLFactSpec from SEC CompanyFacts JSON.

    Enforces period_start + period_end disambiguation on duration facts when
    multiple distinct duration start dates exist for the same period_end.
    """
    facts_root = company_facts.get("facts", {})
    tax_block = facts_root.get(spec.taxonomy)
    if not tax_block:
        return XBRLResolutionResult(found=False, reason=f"taxonomy {spec.taxonomy!r} not found")

    tag_block = tax_block.get(spec.tag)
    if not tag_block:
        return XBRLResolutionResult(found=False, reason=f"tag {spec.taxonomy}:{spec.tag} not found")

    units_block = tag_block.get("units", {})
    rows = units_block.get(spec.unit)
    if not rows:
        return XBRLResolutionResult(found=False, reason=f"unit {spec.unit!r} not found for {spec.tag}")

    candidates = [r for r in rows if r.get("end") == spec.period_end and r.get("val") is not None]
    if spec.accession_number is not None:
        accn_filtered = [
            r
            for r in candidates
            if r.get("accn") and normalize_accession(str(r["accn"])) == spec.accession_number
        ]
        if accn_filtered:
            candidates = accn_filtered
    if spec.form is not None:
        form_filtered = [r for r in candidates if str(r.get("form", "")).upper() == spec.form.upper()]
        if form_filtered:
            candidates = form_filtered

    if spec.period_start is not None:
        start_filtered = [r for r in candidates if r.get("start") == spec.period_start]
        if not start_filtered:
            return XBRLResolutionResult(
                found=False,
                reason=(
                    f"no duration fact for {spec.taxonomy}:{spec.tag} "
                    f"from {spec.period_start} to {spec.period_end}"
                ),
            )
        candidates = start_filtered
    elif require_duration_disambiguation:
        # Reject ambiguous duration facts (e.g., 3-month vs 9-month ending on the same date)
        # rather than silently picking an arbitrary list order.
        distinct_starts = {r.get("start") for r in candidates if r.get("start") is not None}
        if len(distinct_starts) > 1:
            return XBRLResolutionResult(
                found=False,
                reason=(
                    f"ambiguous duration facts for {spec.taxonomy}:{spec.tag} ending "
                    f"{spec.period_end} (starts={sorted(distinct_starts)}); "
                    "specify period_start for deterministic disambiguation"
                ),
            )

    if not candidates:
        return XBRLResolutionResult(
            found=False,
            reason=f"no fact for {spec.taxonomy}:{spec.tag} ending {spec.period_end}",
        )

    # Deterministic tie-break: exact accession match, exact form match, latest filed date,
    # then accession string so list order never decides the outcome.
    def _rank(row: dict[str, Any]) -> tuple[int, int, str, str]:
        accn_ok = (
            1
            if spec.accession_number
            and row.get("accn")
            and normalize_accession(str(row["accn"])) == spec.accession_number
            else 0
        )
        form_ok = 1 if spec.form and str(row.get("form", "")).upper() == spec.form.upper() else 0
        filed = str(row.get("filed", ""))
        accn_str = str(row.get("accn", ""))
        return (accn_ok, form_ok, filed, accn_str)

    best = max(candidates, key=_rank)
    raw_val = float(best["val"])
    scaled_val = raw_val * spec.scale_factor
    return XBRLResolutionResult(
        found=True,
        raw_value=raw_val,
        scaled_value=scaled_val,
        matched_fact=best,
        reason="ok",
    )


def search_all_companyfacts_for_value(
    company_facts: dict[str, Any],
    target_value: float,
    unit: str,
    accession_or_period: str,
    tolerance_rel: float = 0.005,
    tolerance_abs: float = 0.01,
    *,
    scale_factors: tuple[float, ...] | None = None,
) -> list[dict[str, Any]]:
    """Scan ALL taxonomies and tags in SEC CompanyFacts JSON for a matching value.

    Checks whether ANY XBRL fact in the given accession number (if formatted like
    a SEC accession) or reporting period end date (YYYY-MM-DD) matches target_value
    within tolerance under compatible unit scaling.

    Returns a list of matching fact descriptors (empty list means value is absent
    from CompanyFacts for that accession/period).
    """
    facts_root = company_facts.get("facts", {})
    if not isinstance(facts_root, dict):
        return []

    is_date = bool(re.match(r"^\d{4}-\d{2}-\d{2}$", accession_or_period.strip()))
    norm_accn = None if is_date else normalize_accession(accession_or_period)
    target_end = accession_or_period.strip() if is_date else None

    compat = _UNIT_COMPAT_SCALES.get(unit)
    if compat is None:
        # Fallback: match exact unit name or raw unit with scale 1.0
        compat = [(unit, scale_factors or (1.0,))]
    elif scale_factors is not None:
        compat = [(u, scale_factors) for u, _ in compat]

    matches: list[dict[str, Any]] = []
    for taxonomy, tax_block in facts_root.items():
        if not isinstance(tax_block, dict):
            continue
        for tag, tag_block in tax_block.items():
            if not isinstance(tag_block, dict):
                continue
            units_block = tag_block.get("units", {})
            if not isinstance(units_block, dict):
                continue
            for xbrl_unit, scales in compat:
                rows = units_block.get(xbrl_unit)
                if not rows:
                    continue
                for row in rows:
                    raw = row.get("val")
                    if raw is None or isinstance(raw, bool):
                        continue
                    try:
                        raw_f = float(raw)
                    except (TypeError, ValueError):
                        continue

                    if norm_accn is not None:
                        row_accn = row.get("accn")
                        if not row_accn or normalize_accession(str(row_accn)) != norm_accn:
                            continue
                    elif target_end is not None:
                        if row.get("end") != target_end:
                            continue

                    for sf in scales:
                        scaled = raw_f * sf
                        if numeric_match(
                            scaled,
                            target_value,
                            rel_tol=tolerance_rel,
                            abs_tol=tolerance_abs,
                        ):
                            matches.append(
                                {
                                    "taxonomy": taxonomy,
                                    "tag": tag,
                                    "xbrl_unit": xbrl_unit,
                                    "scale_factor": sf,
                                    "raw_value": raw_f,
                                    "scaled_value": scaled,
                                    "start": row.get("start"),
                                    "end": row.get("end"),
                                    "accn": row.get("accn"),
                                    "form": row.get("form"),
                                }
                            )
                            break
    return matches


@dataclass
class AdmissionReport:
    """Result of running the hard XBRL-facts-only admission gate on a TwinPairTask."""

    pair_id: str
    status: Literal["ADMITTED", "REJECTED"]
    checks: dict[str, bool] = field(default_factory=dict)
    xbrl_raw_value: float | None = None
    xbrl_scaled_value: float | None = None
    gold_companyfacts_hits: list[dict[str, Any]] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    @property
    def admitted(self) -> bool:
        return self.status == "ADMITTED"


def admit_twin_pair(
    pair: TwinPairTask,
    *,
    raw_bytes: bytes | None = None,
    company_facts: dict[str, Any] | None = None,
    cache_dir: Path | None = None,
    user_agent: str = SEC_USER_AGENT,
    allow_network: bool = True,
    require_duration_disambiguation: bool = True,
) -> AdmissionReport:
    """Run all hard admission gates on a TwinPairTask.

    Returns ADMITTED only if:
    1. Integrity checksum & span SHA-256 digests verify.
    2. Raw as-filed bytes match pair.as_filed_sha256.
    3. Both verbatim evidence/context spans appear in the pinned bytes with zero digit mutation.
    4. The XBRL-facts-only solver returns item_a.lure_value (within tolerance) and
       NOT item_a.ground_truth_value, with unambiguous duration start/end dates.
    5. NO fact anywhere across all taxonomies/tags in the accession's CompanyFacts
       JSON matches item_a.ground_truth_value within rounding-aware tolerance.
    """
    checks: dict[str, bool] = {
        "commitment_ok": False,
        "bytes_pin_ok": False,
        "evidence_verbatim_ok": False,
        "context_verbatim_ok": False,
        "xbrl_returns_lure": False,
        "xbrl_rejects_truth": False,
        "xbrl_companyfacts_gold_absent": False,
    }
    reasons: list[str] = []
    gold_hits: list[dict[str, Any]] = []

    # 1. Integrity checksum & span digests
    commit_ok = (
        verify_record_checksum(pair)
        and compute_span_sha256(pair.item_a.verbatim_evidence_span) == pair.item_a.evidence_sha256
        and compute_span_sha256(pair.item_u.verbatim_context_span) == pair.item_u.context_sha256
    )
    checks["commitment_ok"] = commit_ok
    if not commit_ok:
        reasons.append("Integrity checksum or span SHA-256 verification failed.")

    # 2. Raw as-filed bytes SHA-256 pin
    if raw_bytes is None:
        try:
            raw_bytes = fetch_as_filed_bytes(
                pair.as_filed_url,
                expected_sha256=pair.as_filed_sha256,
                cache_dir=cache_dir,
                user_agent=user_agent,
                allow_network=allow_network,
            )
        except Exception as exc:  # noqa: BLE001
            reasons.append(f"Could not obtain as-filed bytes: {exc}")
            raw_bytes = None

    if raw_bytes is not None:
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        checks["bytes_pin_ok"] = actual_sha == pair.as_filed_sha256
        if not checks["bytes_pin_ok"]:
            reasons.append(
                f"as_filed_sha256 mismatch: expected {pair.as_filed_sha256}, got {actual_sha}"
            )

        # 3. Verbatim spans with zero digit mutation
        ev_ok, ev_msg = verify_verbatim_span(raw_bytes, pair.item_a.verbatim_evidence_span)
        ctx_ok, ctx_msg = verify_verbatim_span(raw_bytes, pair.item_u.verbatim_context_span)
        checks["evidence_verbatim_ok"] = ev_ok
        checks["context_verbatim_ok"] = ctx_ok
        if not ev_ok:
            reasons.append(f"item_a verbatim_evidence_span check failed: {ev_msg}")
        if not ctx_ok:
            reasons.append(f"item_u verbatim_context_span check failed: {ctx_msg}")

    # 4 & 5. Hard XBRL-facts-only admission gate + full CompanyFacts gold-absence scan
    xbrl_raw: float | None = None
    xbrl_scaled: float | None = None
    if company_facts is None:
        try:
            company_facts = fetch_company_facts(
                pair.cik,
                cache_dir=cache_dir,
                user_agent=user_agent,
                allow_network=allow_network,
            )
        except Exception as exc:  # noqa: BLE001
            reasons.append(f"Could not obtain SEC CompanyFacts JSON: {exc}")
            company_facts = None

    if company_facts is not None:
        # Rounding-aware tolerance: ensure tolerance_abs is at least the prose rounding half-unit
        # when testing whether CompanyFacts already exposes the gold value.
        rounding_half = compute_rounding_half_unit(
            pair.item_a.ground_truth_value,
            pair.item_a.verbatim_evidence_span,
        )
        effective_abs_tol = max(pair.item_a.tolerance_abs, rounding_half)

        res = resolve_xbrl_fact(
            company_facts,
            pair.item_a.xbrl_spec,
            require_duration_disambiguation=require_duration_disambiguation,
        )
        if not res.found or res.scaled_value is None:
            reasons.append(f"XBRL-facts-only solver failed to resolve fact: {res.reason}")
        else:
            xbrl_raw = res.raw_value
            xbrl_scaled = res.scaled_value
            matches_lure = numeric_match(
                xbrl_scaled,
                pair.item_a.lure_value,
                rel_tol=pair.item_a.tolerance_rel,
                abs_tol=pair.item_a.tolerance_abs,
            )
            matches_truth = numeric_match(
                xbrl_scaled,
                pair.item_a.ground_truth_value,
                rel_tol=pair.item_a.tolerance_rel,
                abs_tol=effective_abs_tol,
            )
            checks["xbrl_returns_lure"] = matches_lure
            checks["xbrl_rejects_truth"] = not matches_truth
            if not matches_lure:
                reasons.append(
                    f"XBRL solver returned {xbrl_scaled}, which does not match lure_value {pair.item_a.lure_value}"
                )
            if matches_truth:
                reasons.append(
                    f"XBRL solver returned {xbrl_scaled}, which matches ground_truth_value "
                    f"{pair.item_a.ground_truth_value} (item is NOT XBRL-blind)"
                )

        # Full-CompanyFacts scan across ALL taxonomies & tags for this accession
        scope = pair.item_a.xbrl_spec.accession_number or pair.accession_number or pair.item_a.xbrl_spec.period_end
        gold_hits = search_all_companyfacts_for_value(
            company_facts,
            target_value=pair.item_a.ground_truth_value,
            unit=pair.item_a.unit,
            accession_or_period=scope,
            tolerance_rel=pair.item_a.tolerance_rel,
            tolerance_abs=effective_abs_tol,
        )
        checks["xbrl_companyfacts_gold_absent"] = len(gold_hits) == 0
        if gold_hits:
            sample = gold_hits[0]
            reasons.append(
                f"Gold value {pair.item_a.ground_truth_value} ({pair.item_a.unit}) found in "
                f"CompanyFacts at {sample['taxonomy']}:{sample['tag']} "
                f"(scaled={sample['scaled_value']}, total_hits={len(gold_hits)}); "
                "item is NOT XBRL-blind across CompanyFacts"
            )

    admitted = all(checks.values())
    return AdmissionReport(
        pair_id=pair.pair_id,
        status="ADMITTED" if admitted else "REJECTED",
        checks=checks,
        xbrl_raw_value=xbrl_raw,
        xbrl_scaled_value=xbrl_scaled,
        gold_companyfacts_hits=gold_hits,
        reasons=reasons,
    )
