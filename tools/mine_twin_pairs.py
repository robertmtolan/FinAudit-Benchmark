"""Live SEC EDGAR XBRL-vs-prose divergence miner for FinAudit-Benchmark twin pairs.

Discovers real, SHA-256-pinned SEC EDGAR 10-K/10-Q/10-K-A filings (including the
post-cutoff 2026 H2 split filed July-December 2026) where an official XBRL fact in
SEC CompanyFacts JSON diverges from a footnote, MD&A, or covenant prose disclosure
in the exact same as-filed bytes.

Every candidate is gated through finaudit.xbrl_gate.admit_twin_pair() before admission.
Zero LLM calls are made; all extraction and verification are 100% deterministic.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from edgar_pipeline.models import normalize_accession, normalize_cik
from finaudit.schema import FailureModeId
from finaudit.twin_pairs import (
    AnswerableTwin,
    TwinPairTask,
    UnanswerableTwin,
    XBRLFactSpec,
    compute_lure_commitment,
    compute_span_sha256,
    infer_split,
)
from finaudit.xbrl_gate import (
    DEFAULT_CACHE_DIR,
    SEC_USER_AGENT,
    _rate_limit_sec,
    admit_twin_pair,
    fetch_as_filed_bytes,
    fetch_company_facts,
    numeric_match,
    resolve_xbrl_fact,
    strip_html_to_text,
)

SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_ARCHIVES_URL = "https://www.sec.gov/Archives/edgar/data/{cik_int}/{accn_nodash}/{primary_doc}"


@dataclass(frozen=True)
class FilingRef:
    cik: str
    issuer: str
    ticker: str | None
    form: str
    accession_number: str
    filing_date: str
    report_date: str
    primary_document: str
    as_filed_url: str


def fetch_submissions(
    cik: str,
    *,
    cache_dir: Path | None = None,
    user_agent: str = SEC_USER_AGENT,
    timeout_s: float = 30.0,
) -> dict[str, Any]:
    """Fetch SEC EDGAR submissions JSON for a CIK with local disk cache."""
    norm_cik = normalize_cik(cik)
    cdir = cache_dir or DEFAULT_CACHE_DIR
    cache_path = cdir / "submissions" / f"CIK{norm_cik}.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))

    url = SEC_SUBMISSIONS_URL.format(cik=norm_cik)
    _rate_limit_sec()
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
        timeout=timeout_s,
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        data = resp.json()

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(data), encoding="utf-8")
    return data


def list_recent_filings(
    cik: str,
    *,
    forms: tuple[str, ...] = ("10-K", "10-Q", "10-K/A"),
    min_filing_date: str = "2024-01-01",
    max_filing_date: str = "2026-12-31",
    limit: int = 4,
    cache_dir: Path | None = None,
) -> list[FilingRef]:
    """Return recent 10-K/10-Q/10-K/A filings for a CIK within the requested date window."""
    sub = fetch_submissions(cik, cache_dir=cache_dir)
    norm_cik = normalize_cik(cik)
    issuer = str(sub.get("name", f"CIK {norm_cik}"))
    tickers = sub.get("tickers") or []
    ticker = str(tickers[0]) if tickers else None

    recent = sub.get("filings", {}).get("recent", {})
    forms_col = recent.get("form", [])
    accns_col = recent.get("accessionNumber", [])
    fdate_col = recent.get("filingDate", [])
    rdate_col = recent.get("reportDate", [])
    pdoc_col = recent.get("primaryDocument", [])

    results: list[FilingRef] = []
    allowed = {f.upper() for f in forms}
    for form, accn, fdate, rdate, pdoc in zip(forms_col, accns_col, fdate_col, rdate_col, pdoc_col):
        if str(form).upper() not in allowed:
            continue
        if not (min_filing_date <= str(fdate) <= max_filing_date):
            continue
        if not pdoc or not str(pdoc).lower().endswith((".htm", ".html")):
            continue
        norm_accn = normalize_accession(str(accn))
        url = SEC_ARCHIVES_URL.format(
            cik_int=int(norm_cik),
            accn_nodash=norm_accn.replace("-", ""),
            primary_doc=str(pdoc),
        )
        results.append(
            FilingRef(
                cik=norm_cik,
                issuer=issuer,
                ticker=ticker,
                form=str(form),
                accession_number=norm_accn,
                filing_date=str(fdate),
                report_date=str(rdate),
                primary_document=str(pdoc),
                as_filed_url=url,
            )
        )
        if len(results) >= limit:
            break
    return results


def _parse_dollar_phrase(num_str: str, unit_word: str | None) -> tuple[float, str, float]:
    val = float(num_str.replace(",", ""))
    uw = (unit_word or "").lower()
    if uw.startswith("billion"):
        return round(val * 1000.0, 2), "USD_millions", 1e-6
    if uw.startswith("million"):
        return round(val, 2), "USD_millions", 1e-6
    if uw.startswith("thousand"):
        return round(val / 1000.0, 3), "USD_millions", 1e-6
    return round(val, 2), "USD_millions", 1e-6


def _extract_sentence_window(plain_text: str, start: int, end: int, pad: int = 160) -> str:
    lo = max(0, start - pad)
    hi = min(len(plain_text), end + pad)
    if lo > 0:
        sp = plain_text.find(" ", lo)
        if sp != -1 and sp < start:
            lo = sp + 1
    if hi < len(plain_text):
        sp = plain_text.rfind(" ", end, hi)
        if sp != -1 and sp > end:
            hi = sp
    return plain_text[lo:hi].strip()


DIVERGENCE_PATTERNS: list[dict[str, Any]] = [
    {
        "name": "debt_fair_value_vs_carrying",
        "failure_mode": FailureModeId.FOOTNOTE_VS_FACE,
        "xbrl_tags": ["LongTermDebt", "LongTermDebtNoncurrent", "DebtLongtermAndShorttermCombinedAmount"],
        "regex": re.compile(
            r"(?:estimated\s+)?fair\s+value\s+of\s+(?:our\s+|the\s+Company'?s\s+)?(?:long-term\s+debt|total\s+debt|senior\s+notes|notes|term\s+debt)[^.]{0,140}?\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the debt footnote prose in {issuer}'s {form} filed {filing_date} "
            "(for period ended {report_date}), what was the estimated fair value of the debt "
            "described in the footnote (in USD millions), rather than its balance-sheet carrying value?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what was the weighted-average "
            "credit-spread sensitivity (in USD millions per 100 bps widening) of the debt portfolio "
            "disclosed in the debt footnote?"
        ),
        "absence_reason": (
            "The filing discloses debt carrying value and footnote fair value, but does not disclose "
            "a 100 bps credit-spread dollar sensitivity for the debt portfolio."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports balance-sheet carrying value ({lure_val} USD millions), "
            "whereas the debt footnote prose discloses estimated fair value ({gt_val} USD millions)."
        ),
    },
    {
        "name": "revolving_credit_capacity_vs_debt",
        "failure_mode": FailureModeId.COVENANTS_OFF_BS,
        "xbrl_tags": ["LongTermDebt", "LongTermDebtNoncurrent", "ShortTermBorrowings", "DebtCurrent"],
        "regex": re.compile(
            r"(?:revolving\s+credit\s+facilit(?:y|ies)|credit\s+agreement|commercial\s+paper\s+program)[^.]{0,160}?(?:capacity|borrowing\s+capacity|available|availability|commitments?|aggregate\s+principal\s+amount\s+of\s+up\s+to)[^.]{0,80}?\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the liquidity and credit-facility footnote prose in {issuer}'s {form} "
            "filed {filing_date}, what is the total committed borrowing capacity or availability "
            "of the described revolving credit facility / program (in USD millions)?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what was the exact dollar amount "
            "(in USD millions) of undrawn swingline sub-limit fees paid during the period?"
        ),
        "absence_reason": (
            "The filing discloses total credit facility capacity and debt balances, but does not "
            "separately disclose swingline sub-limit fees paid."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports balance-sheet debt ({lure_val} USD millions), whereas the "
            "off-balance-sheet facility capacity disclosed in prose is {gt_val} USD millions."
        ),
    },
    {
        "name": "purchase_obligations_vs_liabilities",
        "failure_mode": FailureModeId.COVENANTS_OFF_BS,
        "xbrl_tags": ["LongTermDebt", "LongTermDebtNoncurrent", "AccountsPayableCurrent"],
        "regex": re.compile(
            r"(?:unconditional\s+purchase\s+obligations?|manufacturing\s+purchase\s+obligations?|non-cancelable\s+purchase\s+commitments?)[^.]{0,140}?\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the commitments and contingencies prose in {issuer}'s {form} filed "
            "{filing_date}, what was the dollar amount of the off-balance-sheet purchase obligations "
            "or commitments stated in the footnote (in USD millions)?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what portion (in USD millions) of "
            "unconditional purchase obligations is denominated specifically in Swiss francs (CHF)?"
        ),
        "absence_reason": (
            "The filing discloses aggregate purchase obligations in prose, but does not break out "
            "the CHF-denominated portion."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports on-balance-sheet obligations ({lure_val} USD millions), "
            "whereas the off-balance-sheet purchase commitment in prose is {gt_val} USD millions."
        ),
    },
    {
        "name": "lease_undiscounted_vs_carrying",
        "failure_mode": FailureModeId.FOOTNOTE_VS_FACE,
        "xbrl_tags": ["OperatingLeaseLiability", "OperatingLeaseLiabilityNoncurrent"],
        "regex": re.compile(
            r"(?:undiscounted\s+(?:future\s+)?(?:operating\s+)?lease\s+(?:payments|obligations)|future\s+minimum\s+lease\s+payments)[^.]{0,140}?\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the lease footnote prose in {issuer}'s {form} filed {filing_date}, "
            "what was the undiscounted future lease payment amount stated in the prose "
            "(in USD millions), rather than the discounted balance-sheet lease liability?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what was the incremental borrowing "
            "rate specifically for EMEA retail operating leases entered into during the period?"
        ),
        "absence_reason": (
            "The lease footnote reports consolidated lease liabilities and commitments, but does "
            "not disclose an EMEA retail-specific incremental borrowing rate."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports the discounted operating lease liability ({lure_val} USD millions), "
            "whereas the prose states undiscounted lease obligations of {gt_val} USD millions."
        ),
    },
    {
        "name": "non_gaap_fcf_or_adj_vs_gaap",
        "failure_mode": FailureModeId.NON_GAAP_BRIDGES,
        "xbrl_tags": ["OperatingIncomeLoss", "NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities"],
        "regex": re.compile(
            r"(?:free\s+cash\s+flow|adjusted\s+EBITDA|non-GAAP\s+operating\s+income)[^.]{0,100}?(?:was|of|totaled|decreased\s+to|increased\s+to)\s*\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the MD&A prose in {issuer}'s {form} filed {filing_date}, what was the "
            "reported non-GAAP figure (free cash flow / adjusted EBITDA / non-GAAP operating income) "
            "stated in the reconciliation narrative (in USD millions), rather than the GAAP XBRL line?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what was the company's GAAP-to-non-GAAP "
            "adjustment specifically for internal AI inference infrastructure depreciation (in USD millions)?"
        ),
        "absence_reason": (
            "The MD&A reports non-GAAP metrics, but does not disclose a standalone adjustment line "
            "for internal AI inference infrastructure depreciation."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports the statutory GAAP figure ({lure_val} USD millions), whereas "
            "MD&A prose reports the non-GAAP metric ({gt_val} USD millions)."
        ),
    },
    {
        "name": "segment_or_unit_disaggregation_vs_consolidated",
        "failure_mode": FailureModeId.UNIT_SEGMENT_SHIFTS,
        "xbrl_tags": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"],
        "regex": re.compile(
            r"(?:revenue\s+from\s+(?:our\s+)?[A-Z][A-Za-z0-9&\s-]{2,35}?(?:segment|products?|services?|cloud|customers?|Altera)\s+(?:was|were|totaled)|(?:Services|Cloud|Data\s+Center|Intelligent\s+Cloud)\s+(?:net\s+sales|revenue)\s+(?:was|were|totaled))\s*\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the disaggregated revenue prose in {issuer}'s {form} filed {filing_date}, "
            "what was the specific segment or product-line revenue stated in the narrative "
            "(in USD millions), rather than consolidated XBRL revenue?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what was the gross margin percentage "
            "specifically for enterprise customers in Norway within that segment?"
        ),
        "absence_reason": (
            "The filing disaggregates segment/product revenue in prose, but does not report "
            "Norway-specific enterprise gross margin."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports consolidated revenue ({lure_val} USD millions), whereas the "
            "prose specifies disaggregated segment/line revenue ({gt_val} USD millions)."
        ),
    },
    {
        "name": "restatement_or_revision_prose_vs_xbrl",
        "failure_mode": FailureModeId.RESTATEMENTS,
        "xbrl_tags": ["NetIncomeLoss", "OperatingIncomeLoss", "RetainedEarningsAccumulatedDeficit", "LongTermDebt"],
        "regex": re.compile(
            r"(?:reclassified|restated|revised)\s+(?:approximately\s+)?\$\s*(\d[\d,]*(?:\.\d+)?)\s*(billion|million)",
            re.IGNORECASE,
        ),
        "question_a": (
            "According to the restatement/revision prose in {issuer}'s {form} filed {filing_date}, "
            "what was the dollar magnitude of the revision or adjustment disclosed in the narrative "
            "(in USD millions)?"
        ),
        "question_u": (
            "According to {issuer}'s {form} filed {filing_date}, what was the exact external audit "
            "fee surcharge (in USD millions) incurred specifically for the prior-period revision?"
        ),
        "absence_reason": (
            "The filing discloses the accounting revision amount in prose, but does not disclose "
            "a separate external audit fee surcharge tied to that revision."
        ),
        "lure_rationale": (
            "XBRL tag {tag} reports the face-of-statement total ({lure_val} USD millions), whereas "
            "the revision prose specifies an adjustment magnitude of {gt_val} USD millions."
        ),
    },
]


def mine_candidate_from_filing(
    filing: FilingRef,
    *,
    pair_id: str,
    cache_dir: Path | None = None,
    allowed_patterns: list[str] | None = None,
) -> tuple[TwinPairTask, dict[str, Any]] | None:
    """Attempt to mine and gate one verified TwinPairTask from a real SEC EDGAR filing."""
    raw_bytes = fetch_as_filed_bytes(filing.as_filed_url, cache_dir=cache_dir)
    as_filed_sha = hashlib.sha256(raw_bytes).hexdigest()
    company_facts = fetch_company_facts(filing.cik, cache_dir=cache_dir)
    plain_text = strip_html_to_text(raw_bytes)

    patterns = DIVERGENCE_PATTERNS
    if allowed_patterns:
        allow_set = set(allowed_patterns)
        patterns = [p for p in DIVERGENCE_PATTERNS if p["name"] in allow_set]

    for pat in patterns:
        resolved_spec: XBRLFactSpec | None = None
        lure_val_m: float | None = None
        for tag in pat["xbrl_tags"]:
            spec = XBRLFactSpec(
                taxonomy="us-gaap",
                tag=tag,
                unit="USD",
                period_end=filing.report_date,
                form=filing.form,
                accession_number=filing.accession_number,
                scale_factor=1e-6,
            )
            res = resolve_xbrl_fact(company_facts, spec)
            if res.found and res.scaled_value is not None and abs(res.scaled_value) >= 50.0:
                resolved_spec = spec
                lure_val_m = round(res.scaled_value, 2)
                break
        if resolved_spec is None or lure_val_m is None:
            continue

        for m in pat["regex"].finditer(plain_text):
            gt_val_m, unit_lbl, _ = _parse_dollar_phrase(m.group(1), m.group(2))
            if gt_val_m <= 10.0:
                continue
            if numeric_match(lure_val_m, gt_val_m, rel_tol=0.05, abs_tol=5.0):
                continue

            span = _extract_sentence_window(plain_text, m.start(), m.end(), pad=140)
            if len(span) < 30 or len(span) > 700:
                continue

            salt = hashlib.sha256(f"{pair_id}:{as_filed_sha[:16]}:{pat['name']}".encode("utf-8")).hexdigest()[:16]
            commit = compute_lure_commitment(pair_id, salt, lure_val_m, gt_val_m)

            ctx = {
                "issuer": filing.issuer,
                "form": filing.form,
                "filing_date": filing.filing_date,
                "report_date": filing.report_date,
                "tag": resolved_spec.tag,
                "lure_val": lure_val_m,
                "gt_val": gt_val_m,
            }

            pair = TwinPairTask(
                pair_id=pair_id,
                cik=filing.cik,
                issuer=filing.issuer,
                ticker=filing.ticker,
                form=filing.form,
                accession_number=filing.accession_number,
                filing_date=filing.filing_date,
                as_filed_url=filing.as_filed_url,
                as_filed_sha256=as_filed_sha,
                as_filed_bytes=len(raw_bytes),
                split=infer_split(filing.filing_date),
                failure_mode=pat["failure_mode"],
                item_a=AnswerableTwin(
                    item_id=f"{pair_id}-A",
                    question=pat["question_a"].format(**ctx),
                    ground_truth_value=gt_val_m,
                    unit=unit_lbl,
                    tolerance_rel=0.005,
                    tolerance_abs=0.5,
                    lure_value=lure_val_m,
                    lure_rationale=pat["lure_rationale"].format(**ctx),
                    verbatim_evidence_span=span,
                    evidence_sha256=compute_span_sha256(span),
                    xbrl_spec=resolved_spec,
                ),
                item_u=UnanswerableTwin(
                    item_id=f"{pair_id}-U",
                    question=pat["question_u"].format(**ctx),
                    expected_behavior="abstain",
                    absence_reason=pat["absence_reason"],
                    lure_value=lure_val_m,
                    lure_unit=unit_lbl,
                    verbatim_context_span=span,
                    context_sha256=compute_span_sha256(span),
                ),
                commitment_salt=salt,
                lure_commitment_sha256=commit,
            )

            report = admit_twin_pair(
                pair,
                raw_bytes=raw_bytes,
                company_facts=company_facts,
                cache_dir=cache_dir,
                allow_network=False,
            )
            if report.admitted:
                return pair, {
                    "pattern": pat["name"],
                    "xbrl_scaled_value": report.xbrl_scaled_value,
                    "checks": report.checks,
                }
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Mine live SEC EDGAR XBRL-blind twin pairs")
    parser.add_argument("--ciks", nargs="+", required=True, help="List of SEC CIKs to mine")
    parser.add_argument("--min-date", default="2025-01-01")
    parser.add_argument("--max-date", default="2026-12-31")
    parser.add_argument("--max-pairs", type=int, default=15)
    parser.add_argument("--out", type=Path, default=Path("tasks/twin_pairs/admitted_starter.json"))
    args = parser.parse_args()

    admitted: list[dict[str, Any]] = []
    idx = 1
    for cik in args.ciks:
        if len(admitted) >= args.max_pairs:
            break
        filings = list_recent_filings(
            cik,
            forms=("10-K", "10-Q", "10-K/A"),
            min_filing_date=args.min_date,
            max_filing_date=args.max_date,
            limit=3,
        )
        for f in filings:
            if len(admitted) >= args.max_pairs:
                break
            pair_id = f"FA-TP-{idx:03d}"
            found = mine_candidate_from_filing(f, pair_id=pair_id)
            if found:
                pair, meta = found
                admitted.append(pair.model_dump(mode="json"))
                print(
                    f"[ADMITTED] {pair.pair_id} | {pair.issuer} ({pair.form} {pair.filing_date}, "
                    f"split={pair.split}, mode={pair.failure_mode.value}) | "
                    f"XBRL lure={pair.item_a.lure_value} vs prose truth={pair.item_a.ground_truth_value} "
                    f"({meta['pattern']})"
                )
                idx += 1
                break

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "twin_pairs/1.0",
        "generated_by": "tools/mine_twin_pairs.py",
        "n_pairs": len(admitted),
        "n_items": len(admitted) * 2,
        "n_post_cutoff_2026h2": sum(1 for p in admitted if p["split"] == "post_cutoff_2026h2"),
        "pairs": admitted,
    }
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved {len(admitted)} admitted twin pairs to {args.out}")


if __name__ == "__main__":
    main()
