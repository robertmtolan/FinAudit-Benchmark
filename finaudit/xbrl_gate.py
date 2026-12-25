"""Hard XBRL-facts-only admission gate for FinAudit-Benchmark twin pairs.

A TwinPairTask is ADMITTED if and only if:
1. Its salted lure pre-commitment and evidence SHA-256 digests verify.
2. The raw as-filed filing bytes exist and match as_filed_sha256.
3. Both verbatim spans (item_a.verbatim_evidence_span and item_u.verbatim_context_span)
   appear verbatim in the pinned bytes with zero digit mutation.
4. A deterministic XBRL-facts-only solver reading official SEC EDGAR CompanyFacts
   JSON returns item_a.lure_value (within tolerance) and NOT item_a.ground_truth_value.

This guarantees every admitted pair sits in the exact XBRL-blind regime where
XBRL-only verifiers certify the wrong answer.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import httpx

from edgar_pipeline.models import normalize_accession, normalize_cik
from finaudit.twin_pairs import (
    TwinPairTask,
    XBRLFactSpec,
    compute_span_sha256,
    verify_lure_commitment,
)

SEC_USER_AGENT = "Robert Tolan tolanro@tcd.ie"
SEC_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
DEFAULT_CACHE_DIR = Path("data/filings/twin_pairs_cache")
MIN_SEC_INTERVAL_S = 0.22  # <= 4.5 req/s to stay safely under SEC 10 req/s cap

_LAST_SEC_REQUEST_TS = 0.0
_HTML_TAG_RE = re.compile(r"<[^>]+>")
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


def _rate_limit_sec() -> None:
    global _LAST_SEC_REQUEST_TS
    now = time.monotonic()
    elapsed = now - _LAST_SEC_REQUEST_TS
    if elapsed < MIN_SEC_INTERVAL_S:
        time.sleep(MIN_SEC_INTERVAL_S - elapsed)
    _LAST_SEC_REQUEST_TS = time.monotonic()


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


def strip_html_to_text(raw_bytes: bytes) -> str:
    """Decode raw filing bytes and strip HTML markup while preserving all digits verbatim."""
    try:
        decoded = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        decoded = raw_bytes.decode("latin-1", errors="replace")
    no_scripts = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", decoded)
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
    if idx == -1:
        return False, "span_not_found_in_pinned_bytes"

    matched_window = plain_text[idx : idx + len(norm_span)]
    span_nums = _NUM_TOKEN_RE.findall(norm_span)
    window_nums = _NUM_TOKEN_RE.findall(matched_window)
    if span_nums != window_nums:
        return False, f"digit_mutation_detected: expected {span_nums}, got {window_nums}"
    return True, "exact_normalized_text_match"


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
) -> XBRLResolutionResult:
    """Deterministically resolve an XBRLFactSpec from SEC CompanyFacts JSON."""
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
    if spec.period_start is not None:
        start_filtered = [r for r in candidates if r.get("start") == spec.period_start]
        if start_filtered:
            candidates = start_filtered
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

    if not candidates:
        return XBRLResolutionResult(
            found=False,
            reason=f"no fact for {spec.taxonomy}:{spec.tag} ending {spec.period_end}",
        )

    # Deterministic tie-break: exact accession match, exact form match, latest filed date.
    def _rank(row: dict[str, Any]) -> tuple[int, int, str]:
        accn_ok = (
            1
            if spec.accession_number
            and row.get("accn")
            and normalize_accession(str(row["accn"])) == spec.accession_number
            else 0
        )
        form_ok = 1 if spec.form and str(row.get("form", "")).upper() == spec.form.upper() else 0
        filed = str(row.get("filed", ""))
        return (accn_ok, form_ok, filed)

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


@dataclass
class AdmissionReport:
    """Result of running the hard XBRL-facts-only admission gate on a TwinPairTask."""

    pair_id: str
    status: Literal["ADMITTED", "REJECTED"]
    checks: dict[str, bool] = field(default_factory=dict)
    xbrl_raw_value: float | None = None
    xbrl_scaled_value: float | None = None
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
) -> AdmissionReport:
    """Run all hard admission gates on a TwinPairTask.

    Returns ADMITTED only if:
    1. Salted lure commitment & span SHA-256 digests verify.
    2. Raw as-filed bytes match pair.as_filed_sha256.
    3. Both verbatim evidence/context spans appear in the pinned bytes with zero digit mutation.
    4. The XBRL-facts-only solver returns item_a.lure_value (within tolerance) and
       NOT item_a.ground_truth_value.
    """
    checks: dict[str, bool] = {
        "commitment_ok": False,
        "bytes_pin_ok": False,
        "evidence_verbatim_ok": False,
        "context_verbatim_ok": False,
        "xbrl_returns_lure": False,
        "xbrl_rejects_truth": False,
    }
    reasons: list[str] = []

    # 1. Commitment & span digests
    commit_ok = (
        verify_lure_commitment(pair)
        and compute_span_sha256(pair.item_a.verbatim_evidence_span) == pair.item_a.evidence_sha256
        and compute_span_sha256(pair.item_u.verbatim_context_span) == pair.item_u.context_sha256
    )
    checks["commitment_ok"] = commit_ok
    if not commit_ok:
        reasons.append("Salted lure commitment or span SHA-256 verification failed.")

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

    # 4 & 5. Hard XBRL-facts-only admission gate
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
        res = resolve_xbrl_fact(company_facts, pair.item_a.xbrl_spec)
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
                abs_tol=pair.item_a.tolerance_abs,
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

    admitted = all(checks.values())
    return AdmissionReport(
        pair_id=pair.pair_id,
        status="ADMITTED" if admitted else "REJECTED",
        checks=checks,
        xbrl_raw_value=xbrl_raw,
        xbrl_scaled_value=xbrl_scaled,
        reasons=reasons,
    )
