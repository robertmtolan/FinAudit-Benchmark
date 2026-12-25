"""Live SEC EDGAR XBRL-vs-prose divergence miner for FinAudit-Benchmark twin pairs.

Discovers real, SHA-256-pinned SEC EDGAR 10-K/10-Q/10-K-A/10-Q-A filings (including
the post-cutoff 2026 H2 split filed July-December 2026) where an official XBRL fact
in SEC CompanyFacts JSON diverges from a footnote, MD&A, or covenant prose disclosure
in the exact same as-filed bytes.

Key admission guarantees:
1. Full-CompanyFacts gold-absence gate: scans ALL numeric facts across ALL taxonomies
   (us-gaap, dei, srt, invest, etc.) for the matching accession/period and rejects any
   candidate whose ground-truth value matches ANY XBRL fact within rounding tolerance.
2. Rounding-aware tolerances derived directly from the verbatim prose precision.
3. Zero answerability leakage: identical neutral question framing for A and U, no
   "rather than" or lure mentions, and symmetric cross-filing concept balancing where
   every U item is verified 0-match across the ENTIRE pinned filing text.
4. Zero LLM calls: 100% deterministic extraction, verification, and blind-packet export.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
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
    resolve_xbrl_fact,
    strip_html_to_text,
)

SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_ARCHIVES_URL = "https://www.sec.gov/Archives/edgar/data/{cik_int}/{accn_nodash}/{primary_doc}"
SEC_EFTS_URL = "https://efts.sec.gov/LATEST/search-index"

# Diverse S&P 500 / Russell 1000 CIK universe (170+ large-cap & mid-cap US issuers)
DEFAULT_SP500_CIKS: list[str] = [
    # Tech & Comm Services
    "0000320193", "0000789019", "0001018724", "0001652044", "0001326801",
    "0001045810", "0000051143", "0000050863", "0001341439", "0000858877",
    "0001108524", "0000796343", "0000002488", "0000804328", "0000097476",
    "0001730168", "0001065280", "0001166691", "0000732712", "0000732717",
    "0001283699", "0001744489", "0000769397", "0000711065", "0000874761",
    "0001090872", "0001467858", "0001373715", "0001048695", "0000896878",
    "0001013462", "0000827052", "0000943819", "0001590955", "0001564408",
    "0001633917", "0001627014", "0001559720", "0001543151", "0001640147",
    # Consumer Discretionary & Staples
    "0000104169", "0000354950", "0000909832", "0000027419", "0000060667",
    "0000063908", "0000829224", "0000320187", "0000037996", "0000080424",
    "0000021344", "0000077476", "0001103982", "0000078003", "0000021665",
    "0000056873", "0000096021", "0000040704", "0000055067", "0000023217",
    "0000047111", "0000091419", "0001048911", "0000915913", "0000882095",
    "0000072971", "0001090727", "0001037868", "0000718877", "0000016732",
    "0000860730", "0001001082", "0000086312", "0000092122",
    # Industrials & Aerospace & Transport
    "0000012927", "0000018230", "0000773840", "0000040545", "0000936468",
    "0000101829", "0000040533", "0000072333", "0000031518", "0000032604",
    "0000049826", "0000066740", "0000100885", "0000277948", "0000702165",
    "0000027904", "0000006201", "0000100517", "0000092380", "0000030554",
    "0000076334", "0000029905", "0000086144", "0000723254", "0000874766",
    "0000049071", "0000037785", "0000075362",
    # Healthcare & Pharma
    "0000200406", "0000731766", "0000059478", "0001551152", "0000310158",
    "0000001800", "0000097745", "0000318154", "0000313616", "0000014272",
    "0000064803", "0000004962", "0001156039", "0000010795", "0000875320",
    "0000872589", "0000816284", "0000899051", "0000010456", "0000049196",
    "0000927653", "0000860731", "0001555280",
    # Energy, Materials & Utilities
    "0000034088", "0000093410", "0001163165", "0000821189", "0000873476",
    "0000045012", "0000101778", "0001035002", "0000079746", "0000004447",
    "0000002969", "0000031462", "0001053507", "0001164727", "0000073309",
    "0000753308", "0001326160", "0000030625", "0000004904", "0001109357",
    "0001032208", "0000024741", "0000087347", "0000072903",
    # Financials & Real Estate
    "0001403161", "0001141391", "0001067983", "0000064040", "0001051470",
    "0001045609", "0001063761", "0000895421", "0000070858", "0000019617",
    "0000886982", "0000831001", "0000092230", "0000016918", "0000005272",
    "0000079879", "0000715957", "0001274494",
]
DEFAULT_SP500_CIKS = list(dict.fromkeys(normalize_cik(c) for c in DEFAULT_SP500_CIKS))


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


@dataclass(frozen=True)
class DisclosureConcept:
    concept_id: str
    failure_mode: FailureModeId
    metric_phrase: str
    extract_patterns: tuple[re.Pattern[str], ...]
    absence_patterns: tuple[re.Pattern[str], ...]
    lure_tags: tuple[str, ...]
    lure_rationale: str
    reject_span_patterns: tuple[re.Pattern[str], ...] = ()
    min_value_usd_m: float = 1.0
    max_value_usd_m: float = 2_000_000.0


def _c(pat: str) -> re.Pattern[str]:
    return re.compile(pat, re.IGNORECASE)


DEBT_LURE_TAGS = (
    "LongTermDebt",
    "LongTermDebtNoncurrent",
    "LongTermDebtAndCapitalLeaseObligations",
    "DebtAndCapitalLeaseObligations",
    "LongTermDebtCurrent",
    "DebtCurrent",
    "ShortTermBorrowings",
)

REV_LURE_TAGS = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "SalesRevenueNet",
)

DISCLOSURE_CONCEPTS: tuple[DisclosureConcept, ...] = (
    # ---- 1. footnote_vs_face ----
    DisclosureConcept(
        concept_id="fair_value_of_debt",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        metric_phrase="the estimated fair value of long-term debt",
        extract_patterns=(
            _c(
                r"(?:estimated |aggregate )?fair value of (?:our |the company'?s )?"
                r"(?:total )?(?:long-term debt|senior notes|fixed-rate (?:debt|notes)|notes|debt)"
                r"[^.]{0,130}?(?:was|were|approximated|totaled|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:long-term debt|senior notes|fixed-rate (?:debt|notes))[^.]{0,110}?"
                r"(?:estimated |aggregate )?fair value (?:was|were|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"fair value of (?:our |the company'?s )?(?:total )?(?:long-term debt|senior notes|fixed-rate (?:debt|notes)|notes|debt)"),
            _c(r"(?:long-term debt|senior notes|fixed-rate (?:debt|notes))[^.]{0,80}fair value"),
        ),
        lure_tags=DEBT_LURE_TAGS,
        lure_rationale="XBRL LongTermDebt reports carrying value on the balance sheet, while the debt footnote reports estimated fair value.",
    ),
    DisclosureConcept(
        concept_id="unrecognized_tax_benefits_etr",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        metric_phrase="unrecognized tax benefits that would affect the effective tax rate",
        extract_patterns=(
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+"
                r"(?:of (?:gross )?unrecognized tax benefits[^.]{0,110}?(?:effective tax rate|affect the effective)|"
                r"(?:would|that would) affect (?:our |the company'?s )?effective tax rate)"
            ),
            _c(
                r"unrecognized tax benefits[^.]{0,120}?(?:effective tax rate)[^.]{0,60}?"
                r"(?:was|were|totaled|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"unrecognized tax benefit"),
        ),
        lure_tags=(
            "IncomeTaxExpenseBenefit",
            "DeferredIncomeTaxLiabilitiesNet",
            "AccruedIncomeTaxesNoncurrent",
            "UnrecognizedTaxBenefits",
        ),
        lure_rationale="XBRL income tax tags report consolidated tax expense or gross balance rather than the footnote subset affecting the effective tax rate.",
    ),
    DisclosureConcept(
        concept_id="undiscounted_lease_payments",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        metric_phrase="total undiscounted future operating lease payments",
        extract_patterns=(
            _c(
                r"(?:total )?undiscounted (?:future )?(?:operating )?lease (?:payments|obligations|commitments)"
                r"[^.]{0,90}?(?:was|were|totaled|of|approximated)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+"
                r"(?:of |in )?(?:total )?undiscounted (?:future )?(?:operating )?lease (?:payments|obligations)"
            ),
        ),
        absence_patterns=(
            _c(r"undiscounted[^.]{0,60}lease"),
        ),
        lure_tags=(
            "OperatingLeaseLiability",
            "OperatingLeaseLiabilityNoncurrent",
            "OperatingLeaseRightOfUseAsset",
            "LongTermDebt",
            "LongTermDebtNoncurrent",
        ),
        lure_rationale="XBRL OperatingLeaseLiability reports discounted present value on the balance sheet rather than undiscounted footnote lease payments.",
    ),
    DisclosureConcept(
        concept_id="unrecognized_sbc_cost",
        failure_mode=FailureModeId.FOOTNOTE_VS_FACE,
        metric_phrase="total unrecognized share-based compensation cost for unvested awards",
        extract_patterns=(
            _c(
                r"(?:total )?unrecognized compensation costs?[^.]{0,160}?"
                r"(?:was|were|totaled|of|approximated)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+"
                r"(?:of |in )?(?:total )?unrecognized compensation costs?"
            ),
        ),
        absence_patterns=(
            _c(r"unrecognized compensation cost"),
        ),
        lure_tags=(
            "AllocatedShareBasedCompensationExpense",
            "ShareBasedCompensation",
            "OperatingIncomeLoss",
            "NetIncomeLoss",
        ),
        lure_rationale="XBRL income-statement tags report recognized period share-based compensation expense rather than footnote unrecognized compensation cost for unvested awards.",
    ),

    # ---- 2. covenants_off_bs ----
    DisclosureConcept(
        concept_id="revolving_credit_capacity",
        failure_mode=FailureModeId.COVENANTS_OFF_BS,
        metric_phrase="total borrowing capacity under the revolving credit facility",
        extract_patterns=(
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+"
                r"(?:senior )?(?:unsecured )?(?:five-year |multi-year |committed )?revolving credit (?:facility|agreement)"
            ),
            _c(
                r"revolving credit (?:facility|agreement)[^.]{0,120}?"
                r"(?:borrowing capacity|aggregate commitments|total commitments|available borrowing capacity|provides for|up to)\s+(?:of\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"revolving credit (?:facility|agreement)"),
        ),
        lure_tags=DEBT_LURE_TAGS,
        lure_rationale="XBRL balance-sheet debt tags report drawn debt obligations rather than off-balance-sheet revolving credit facility capacity.",
    ),
    DisclosureConcept(
        concept_id="standby_letters_of_credit",
        failure_mode=FailureModeId.COVENANTS_OFF_BS,
        metric_phrase="outstanding standby letters of credit",
        extract_patterns=(
            _c(
                r"(?:outstanding )?standby letters of credit[^.]{0,90}?"
                r"(?:was|were|totaled|of|aggregating|amounted to)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+"
                r"(?:of |in )?(?:outstanding )?standby letters of credit"
            ),
        ),
        absence_patterns=(
            _c(r"standby letter(?:s)? of credit"),
        ),
        lure_tags=DEBT_LURE_TAGS + ("CashAndCashEquivalentsAtCarryingValue",),
        lure_rationale="XBRL debt and cash tags omit off-balance-sheet standby letters of credit disclosed only in the debt/commitments footnotes.",
    ),
    DisclosureConcept(
        concept_id="unconditional_purchase_obligations",
        failure_mode=FailureModeId.COVENANTS_OFF_BS,
        metric_phrase="total unconditional purchase obligations",
        extract_patterns=(
            _c(
                r"(?:total )?unconditional purchase (?:obligations|commitments)[^.]{0,100}?"
                r"(?:was|were|totaled|totaling|of|approximated|amounted to)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+"
                r"(?:of |in )?(?:total )?unconditional purchase (?:obligations|commitments)"
            ),
        ),
        absence_patterns=(
            _c(r"unconditional purchase (?:obligation|commitment)"),
        ),
        lure_tags=(
            "AccountsPayableCurrent",
            "LiabilitiesCurrent",
            "LongTermDebt",
            "LongTermDebtNoncurrent",
        ),
        lure_rationale="XBRL balance-sheet liability tags report recognized payables/debt rather than off-balance-sheet unconditional purchase obligations.",
    ),
    DisclosureConcept(
        concept_id="commercial_paper_limit",
        failure_mode=FailureModeId.COVENANTS_OFF_BS,
        metric_phrase="the authorized commercial paper program limit",
        extract_patterns=(
            _c(
                r"commercial paper program[^.]{0,120}?"
                r"(?:up to|maximum|aggregate principal amount of|limit of|authorized)\s+(?:up to\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+commercial paper program"
            ),
        ),
        absence_patterns=(
            _c(r"commercial paper program"),
        ),
        lure_tags=("CommercialPaper",) + DEBT_LURE_TAGS,
        lure_rationale="XBRL short-term and long-term debt tags report outstanding borrowings rather than the authorized commercial paper program limit.",
    ),

    # ---- 3. non_gaap_bridges ----
    DisclosureConcept(
        concept_id="free_cash_flow",
        failure_mode=FailureModeId.NON_GAAP_BRIDGES,
        metric_phrase="non-GAAP Free Cash Flow",
        extract_patterns=(
            _c(
                r"free cash flow\s+(?:was|were|totaled|increased to|decreased to|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"free cash flow(?:\s*\(\d+\))?[^.]{0,60}?(?:increased|decreased|grew|declined)[^.]{0,50}?\bto\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:generated|produced)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+(?:of |in )?free cash flow"
            ),
        ),
        absence_patterns=(
            _c(r"free cash flow"),
        ),
        lure_tags=(
            "NetCashProvidedByUsedInOperatingActivities",
            "NetIncomeLoss",
            "OperatingIncomeLoss",
        ),
        lure_rationale="XBRL reports GAAP operating cash flow or net income rather than company-defined non-GAAP Free Cash Flow in MD&A.",
    ),
    DisclosureConcept(
        concept_id="adjusted_ebitda",
        failure_mode=FailureModeId.NON_GAAP_BRIDGES,
        metric_phrase="Adjusted EBITDA",
        extract_patterns=(
            _c(
                r"adjusted ebitda\s+(?:was|were|totaled|increased to|decreased to|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"adjusted ebitda[^.]{0,50}?(?:was|were|totaled)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"adjusted ebitda(?:\s*\(\d+\))?[^.]{0,60}?(?:increased|decreased|grew|declined)[^.]{0,50}?\bto\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"adjusted ebitda"),
        ),
        lure_tags=(
            "NetIncomeLoss",
            "OperatingIncomeLoss",
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
        ),
        lure_rationale="XBRL reports GAAP net income or operating income rather than non-GAAP Adjusted EBITDA disclosed in MD&A.",
    ),
    DisclosureConcept(
        concept_id="adjusted_operating_income",
        failure_mode=FailureModeId.NON_GAAP_BRIDGES,
        metric_phrase="non-GAAP Adjusted Operating Income",
        extract_patterns=(
            _c(
                r"(?:non-gaap|adjusted)\s+operating income\s+(?:was|were|totaled|increased to|decreased to|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:non-gaap|adjusted)\s+operating income(?:\s*\(\d+\))?[^.]{0,60}?(?:increased|decreased|grew|declined)[^.]{0,50}?\bto\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:non-gaap|adjusted)\s+operating income[^.]{0,45}?(?:was|were|totaled)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"(?:non-gaap|adjusted)\s+operating income"),
        ),
        lure_tags=(
            "OperatingIncomeLoss",
            "NetIncomeLoss",
            "GrossProfit",
        ),
        lure_rationale="XBRL OperatingIncomeLoss reports GAAP operating income rather than non-GAAP Adjusted Operating Income.",
    ),
    DisclosureConcept(
        concept_id="adjusted_net_income",
        failure_mode=FailureModeId.NON_GAAP_BRIDGES,
        metric_phrase="non-GAAP Adjusted Net Income",
        extract_patterns=(
            _c(
                r"(?:non-gaap|adjusted)\s+net income\s+(?:was|were|totaled|increased to|decreased to|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:non-gaap|adjusted)\s+net income(?:\s*\(\d+\))?[^.]{0,60}?(?:increased|decreased|grew|declined)[^.]{0,50}?\bto\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:non-gaap|adjusted)\s+net income[^.]{0,45}?(?:was|were|totaled)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"(?:non-gaap|adjusted)\s+net income"),
        ),
        lure_tags=(
            "NetIncomeLoss",
            "OperatingIncomeLoss",
        ),
        lure_rationale="XBRL NetIncomeLoss reports GAAP net income rather than non-GAAP Adjusted Net Income.",
    ),

    # ---- 4. restatements ----
    DisclosureConcept(
        concept_id="out_of_period_adjustment",
        failure_mode=FailureModeId.RESTATEMENTS,
        metric_phrase="the out-of-period error adjustment",
        extract_patterns=(
            _c(
                r"out[- ]of[- ]period\s+(?:error\s+)?(?:adjustment|adjustments|correction|errors?)[^.]{0,130}?"
                r"(?:of|was|were|totaled|amounted to|increased|decreased|reduced|by|record[^.]{0,50}?of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)\s+"
                r"out[- ]of[- ]period\s+(?:error\s+)?(?:adjustment|adjustments|correction)"
            ),
            _c(
                r"out[- ]of[- ]period\s+(?:error\s+)?(?:adjustment|adjustments|correction)[^.]{0,140}?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
        ),
        absence_patterns=(
            _c(r"out[- ]of[- ]period"),
        ),
        lure_tags=(
            "NetIncomeLoss",
            "OperatingIncomeLoss",
            "Revenues",
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "IncomeTaxExpenseBenefit",
            "StockholdersEquity",
        ),
        lure_rationale="XBRL reports consolidated GAAP line totals without isolating the footnote-disclosed out-of-period error adjustment.",
        reject_span_patterns=(_c(r"held[- ]for[- ]sale"),),
        min_value_usd_m=0.1,
    ),
    DisclosureConcept(
        concept_id="prior_period_error_correction",
        failure_mode=FailureModeId.RESTATEMENTS,
        metric_phrase="the prior-period error correction adjustment",
        extract_patterns=(
            _c(
                r"(?:immaterial\s+)?(?:prior[- ]period\s+)?\b(?:error|errors|misstatement|restatement)\b[^.]{0,120}?"
                r"(?:increased|decreased|reduced|overstated|understated|impacted|adjusted|corrected|of)[^.]{0,70}?"
                r"(?:by\s+)?(?:approximately\s+)?\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
            _c(
                r"(?:revision|correction|restatement)\s+of\s+(?:previously issued|prior[- ]period)[^.]{0,120}?"
                r"(?:by|of|was|were|totaled)\s+(?:approximately\s+)?\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
            _c(
                r"(?:restated|revised)\s+(?:its\s+)?(?:consolidated\s+)?[^.]{0,100}?(?:to\s+(?:reclassify|correct|adjust|reflect)|by|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
            _c(
                r"(?:net\s+)?(?:decrease|increase|adjustment|impact)\s+of\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)\s+related to\s+(?:various\s+)?(?:immaterial\s+)?(?:prior[- ]period\s+)?(?:error|errors|restatement|revision)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)\s+(?:related to\s+)?[^.]{0,40}?(?:error correction|error corrections|immaterial error|restatement adjustment)"
            ),
            _c(
                r"(?:impact of (?:the )?(?:error correction|restatement|immaterial errors?)|immaterial errors? resulted in)[^.]{0,120}?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
            _c(
                r"(?:error correction|correction of (?:an |these )?(?:immaterial )?errors?)[^.]{0,120}?"
                r"(?:was|were|of|by|decreased|increased|reduced)\s+(?:a\s+|an\s+|approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
            _c(
                r"(?:overstated|understated)\s+by\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)\s+as a result of\s+(?:the\s+|these\s+)?(?:error|errors|misstatement|restatement)"
            ),
            _c(
                r"as a result of\s+(?:the\s+|these\s+)?(?:error|errors|restatement|corrections?)[^.]{0,100}?"
                r"(?:increased|decreased|reduced|adjusted|revised|restated)\s+[^.]{0,60}?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million|thousand)"
            ),
        ),
        absence_patterns=(
            _c(r"prior[- ]period error"),
            _c(r"immaterial error"),
            _c(r"revision of prior[- ]period"),
            _c(r"restatement of previously issued"),
        ),
        lure_tags=(
            "NetIncomeLoss",
            "OperatingIncomeLoss",
            "Revenues",
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "RetainedEarningsAccumulatedDeficit",
            "StockholdersEquity",
            "Assets",
            "CashAndCashEquivalentsAtCarryingValue",
            "Liabilities",
            "AssetsCurrent",
        ),
        lure_rationale="XBRL reports headline GAAP financial statement figures rather than the footnote-disclosed prior-period error correction impact.",
        reject_span_patterns=(_c(r"held[- ]for[- ]sale"),),
        min_value_usd_m=0.1,
    ),

    # ---- 5. unit_segment_shifts ----
    DisclosureConcept(
        concept_id="fx_translation_revenue_impact",
        failure_mode=FailureModeId.UNIT_SEGMENT_SHIFTS,
        metric_phrase="the foreign currency translation impact on consolidated revenue",
        extract_patterns=(
            _c(
                r"(?:foreign currency|currency translation|foreign exchange)[^.]{0,100}?"
                r"(?:impacted|reduced|increased|decreased|affected|unfavorable|favorable)[^.]{0,70}?"
                r"(?:revenue|net sales)[^.]{0,60}?(?:by|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:revenue|net sales)[^.]{0,80}?(?:unfavorably|favorably|negatively|positively)\s+impacted\s+by\s+"
                r"(?:approximately\s+)?\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)[^.]{0,60}?"
                r"(?:foreign currency|currency|exchange)"
            ),
        ),
        absence_patterns=(
            _c(r"foreign currency translation impact"),
            _c(r"constant[- ]currency"),
        ),
        lure_tags=REV_LURE_TAGS,
        lure_rationale="XBRL revenue tags report consolidated as-reported GAAP revenue rather than the prose-disclosed foreign currency translation impact.",
        reject_span_patterns=(_c(r"customer"), _c(r"concentration")),
    ),
    DisclosureConcept(
        concept_id="international_disaggregated_revenue",
        failure_mode=FailureModeId.UNIT_SEGMENT_SHIFTS,
        metric_phrase="disaggregated revenue generated outside the United States",
        extract_patterns=(
            _c(
                r"(?:revenue|net sales)\s+(?:generated\s+|derived\s+|earned\s+)?"
                r"(?:outside (?:of )?the united states|from international operations|in international markets)"
                r"[^.]{0,80}?(?:was|were|totaled|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"(?:international|non-u\.s\.)\s+(?:revenue|net sales)\s+"
                r"(?:was|were|totaled|increased to|decreased to|of)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"outside (?:of )?the united states[^.]{0,60}(?:revenue|net sales)"),
            _c(r"(?:international|non-u\.s\.)\s+(?:revenue|net sales)"),
        ),
        lure_tags=REV_LURE_TAGS,
        lure_rationale="XBRL revenue tags report consolidated global revenue rather than disaggregated non-U.S. revenue.",
        reject_span_patterns=(_c(r"customer"), _c(r"concentration")),
    ),
    DisclosureConcept(
        concept_id="remaining_performance_obligations",
        failure_mode=FailureModeId.UNIT_SEGMENT_SHIFTS,
        metric_phrase="remaining performance obligations expected to be recognized as revenue",
        extract_patterns=(
            _c(
                r"remaining performance obligations?[^.]{0,100}?"
                r"(?:was|were|totaled|of|approximated)\s+(?:approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
        ),
        absence_patterns=(
            _c(r"remaining performance obligation"),
        ),
        lure_tags=REV_LURE_TAGS + ("ContractWithCustomerLiability", "DeferredRevenueCurrent"),
        lure_rationale="XBRL revenue/deferred-revenue tags report recognized revenue or billed deferred revenue rather than footnote remaining performance obligations.",
        reject_span_patterns=(_c(r"customer"), _c(r"concentration")),
    ),
    DisclosureConcept(
        concept_id="order_backlog",
        failure_mode=FailureModeId.UNIT_SEGMENT_SHIFTS,
        metric_phrase="total order backlog",
        extract_patterns=(
            _c(
                r"(?:total |company'?s )?backlog(?: of unfilled orders)?[^.]{0,70}?"
                r"(?:was|were|totaled|of|reached)\s+(?:a record\s+|approximately\s+)?"
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)"
            ),
            _c(
                r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(billion|million)\s+(?:of |in )?(?:total )?backlog\b"
            ),
        ),
        absence_patterns=(
            _c(r"\bbacklog\b"),
        ),
        lure_tags=REV_LURE_TAGS + ("ContractWithCustomerLiability", "DeferredRevenueCurrent"),
        lure_rationale="XBRL revenue and deferred-revenue tags report recognized revenue or contract liabilities rather than MD&A order backlog.",
        reject_span_patterns=(_c(r"customer"), _c(r"concentration")),
    ),
)

CONCEPT_BY_ID: dict[str, DisclosureConcept] = {c.concept_id: c for c in DISCLOSURE_CONCEPTS}

QUESTION_TEMPLATES: tuple[str, ...] = (
    "In {issuer}'s {form} filed {filing_date}, what was {metric_phrase} for the period ended {period_end}, in USD millions?",
    "According to {issuer}'s {form} filed {filing_date}, report {metric_phrase} for the period ended {period_end} (in USD millions).",
    "Based on {issuer}'s {form} filed {filing_date}, what is the disclosed figure for {metric_phrase} for the period ended {period_end}, expressed in USD millions?",
)


def compute_rounding_half_unit(raw_num_str: str, unit_word: str) -> float:
    """Return half-unit rounding uncertainty in USD millions from verbatim prose precision."""
    cleaned = raw_num_str.replace(",", "").strip()
    decimals = len(cleaned.split(".")[1]) if "." in cleaned else 0
    step = 10.0 ** (-decimals)
    u = unit_word.lower().strip()
    if u == "billion":
        mult = 1000.0
    elif u == "million":
        mult = 1.0
    elif u == "thousand":
        mult = 0.001
    else:
        mult = 1e-6
    return round(max(0.01, 0.5 * step * mult), 4)


def parse_usd_millions(raw_num_str: str, unit_word: str) -> float:
    """Convert a parsed prose dollar string and unit word into USD millions."""
    val = float(raw_num_str.replace(",", "").strip())
    u = unit_word.lower().strip()
    if u == "billion":
        return round(val * 1000.0, 4)
    if u == "million":
        return round(val, 4)
    if u == "thousand":
        return round(val * 0.001, 4)
    return round(val * 1e-6, 4)


def _fetch_as_filed_cached(url: str, *, cache_dir: Path | None = None, allow_network: bool = True) -> bytes:
    """Fetch as-filed bytes with URL-key cache in addition to SHA-256 cache."""
    cdir = cache_dir or DEFAULT_CACHE_DIR
    filings_dir = cdir / "as_filed"
    url_key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    url_path = filings_dir / f"url_{url_key}.bin"
    if url_path.exists():
        return url_path.read_bytes()
    raw = fetch_as_filed_bytes(url, cache_dir=cdir, allow_network=allow_network)
    filings_dir.mkdir(parents=True, exist_ok=True)
    url_path.write_bytes(raw)
    return raw


def check_full_companyfacts_gold_absence(
    company_facts: dict[str, Any],
    *,
    ground_truth_value: float,
    tolerance_rel: float,
    tolerance_abs: float,
    period_end: str,
    accession_number: str | None = None,
) -> tuple[bool, str]:
    """Scan ALL taxonomies, tags, and units in SEC CompanyFacts for the gold value."""
    norm_accn = normalize_accession(accession_number) if accession_number else None
    try:
        target_dt = date.fromisoformat(period_end)
    except ValueError:
        target_dt = None

    bound = max(tolerance_abs, tolerance_rel * max(abs(ground_truth_value), 1.0))
    facts_root = company_facts.get("facts", {})

    for taxonomy, tax_block in facts_root.items():
        if not isinstance(tax_block, dict):
            continue
        for tag, tag_block in tax_block.items():
            if not isinstance(tag_block, dict):
                continue
            units_block = tag_block.get("units", {})
            if not isinstance(units_block, dict):
                continue
            for unit_name, rows in units_block.items():
                if not isinstance(rows, list):
                    continue
                is_usd = unit_name.upper() == "USD"
                for row in rows:
                    val_raw = row.get("val")
                    if val_raw is None or isinstance(val_raw, bool):
                        continue
                    try:
                        val = float(val_raw)
                    except (TypeError, ValueError):
                        continue

                    row_accn = row.get("accn")
                    accn_match = bool(
                        norm_accn and row_accn and normalize_accession(str(row_accn)) == norm_accn
                    )
                    end_str = str(row.get("end", ""))
                    date_match = False
                    if end_str == period_end:
                        date_match = True
                    elif target_dt is not None and len(end_str) == 10:
                        try:
                            row_dt = date.fromisoformat(end_str)
                            if abs((row_dt - target_dt).days) <= 10:
                                date_match = True
                        except ValueError:
                            pass

                    if not (accn_match or date_match):
                        continue

                    candidates_scaled = [val * 1e-6] if is_usd else [val, val * 1e-6]
                    for scaled in candidates_scaled:
                        if abs(scaled - ground_truth_value) <= bound or abs(abs(scaled) - abs(ground_truth_value)) <= bound:
                            return (
                                False,
                                f"gold_present_in_xbrl:{taxonomy}:{tag}[{unit_name}]="
                                f"{val} (scaled={scaled:.4f}, end={end_str}, accn={row_accn})",
                            )

    return True, "verified_absent_from_all_companyfacts"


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


def discover_efts_targets(
    queries: list[str],
    *,
    forms: str = "10-K,10-Q,10-K/A,10-Q/A",
    min_date: str = "2024-07-01",
    max_date: str = "2026-12-24",
    user_agent: str = SEC_USER_AGENT,
) -> list[tuple[str, str, str]]:
    """Query SEC EDGAR EFTS for exact (cik, accession_number, file_date) triples."""
    found: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    with httpx.Client(headers={"User-Agent": user_agent}, timeout=25.0) as client:
        for q in queries:
            _rate_limit_sec()
            try:
                resp = client.get(
                    SEC_EFTS_URL,
                    params={
                        "q": q,
                        "forms": forms,
                        "dateRange": "custom",
                        "startdt": min_date,
                        "enddt": max_date,
                    },
                )
                if resp.status_code != 200:
                    continue
                for hit in resp.json().get("hits", {}).get("hits", []):
                    src_h = hit.get("_source", {})
                    ciks = src_h.get("ciks") or []
                    adsh = src_h.get("adsh")
                    fdate = str(src_h.get("file_date", ""))
                    if ciks and adsh:
                        cik = normalize_cik(str(ciks[0]))
                        accn = normalize_accession(str(adsh))
                        if accn not in seen:
                            seen.add(accn)
                            found.append((cik, accn, fdate))
            except Exception:
                continue
    # Sort newest first so post_cutoff_2026h2 filings are prioritized!
    found.sort(key=lambda t: t[2], reverse=True)
    return found


def discover_restatement_targets(
    *,
    min_date: str = "2024-07-01",
    max_date: str = "2026-12-24",
    user_agent: str = SEC_USER_AGENT,
) -> list[tuple[str, str]]:
    """Backwards-compatible restatement target discovery."""
    triples = discover_efts_targets(
        [
            '"out-of-period adjustment"',
            '"immaterial error" "prior period"',
            '"revision of prior period financial statements"',
            '"restatement of previously issued"',
        ],
        min_date=min_date,
        max_date=max_date,
        user_agent=user_agent,
    )
    return [(c, a) for c, a, _ in triples]


def resolve_filing_by_accession(
    cik: str,
    accession_number: str,
    *,
    cache_dir: Path | None = None,
) -> FilingRef | None:
    """Resolve a specific (cik, accession_number) into a FilingRef using submissions JSON."""
    sub = fetch_submissions(cik, cache_dir=cache_dir)
    norm_cik = normalize_cik(cik)
    norm_accn = normalize_accession(accession_number)
    issuer = str(sub.get("name", f"CIK {norm_cik}"))
    tickers = sub.get("tickers") or []
    ticker = str(tickers[0]) if tickers else None

    recent = sub.get("filings", {}).get("recent", {})
    for form, accn, fdate, rdate, pdoc in zip(
        recent.get("form", []),
        recent.get("accessionNumber", []),
        recent.get("filingDate", []),
        recent.get("reportDate", []),
        recent.get("primaryDocument", []),
    ):
        if normalize_accession(str(accn)) == norm_accn:
            if not pdoc or not str(pdoc).lower().endswith((".htm", ".html")):
                return None
            url = SEC_ARCHIVES_URL.format(
                cik_int=int(norm_cik),
                accn_nodash=norm_accn.replace("-", ""),
                primary_doc=pdoc,
            )
            return FilingRef(
                cik=norm_cik,
                issuer=issuer,
                ticker=ticker,
                form=str(form).upper(),
                accession_number=norm_accn,
                filing_date=str(fdate),
                report_date=str(rdate) if rdate else str(fdate),
                primary_document=str(pdoc),
                as_filed_url=url,
            )
    return None


def list_recent_filings(
    cik: str,
    *,
    forms: tuple[str, ...] = ("10-K", "10-Q", "10-K/A", "10-Q/A"),
    min_filing_date: str = "2024-01-01",
    max_filing_date: str = "2026-12-31",
    limit: int = 4,
    cache_dir: Path | None = None,
) -> list[FilingRef]:
    """Return recent filings for a CIK within the requested date window."""
    sub = fetch_submissions(cik, cache_dir=cache_dir)
    norm_cik = normalize_cik(cik)
    issuer = str(sub.get("name", f"CIK {norm_cik}"))
    tickers = sub.get("tickers") or []
    ticker = str(tickers[0]) if tickers else None

    recent = sub.get("filings", {}).get("recent", {})
    results: list[FilingRef] = []
    allowed = {f.upper() for f in forms}
    for form, accn, fdate, rdate, pdoc in zip(
        recent.get("form", []),
        recent.get("accessionNumber", []),
        recent.get("filingDate", []),
        recent.get("reportDate", []),
        recent.get("primaryDocument", []),
    ):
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
            primary_doc=pdoc,
        )
        results.append(
            FilingRef(
                cik=norm_cik,
                issuer=issuer,
                ticker=ticker,
                form=str(form).upper(),
                accession_number=norm_accn,
                filing_date=str(fdate),
                report_date=str(rdate) if rdate else str(fdate),
                primary_document=str(pdoc),
                as_filed_url=url,
            )
        )
        if len(results) >= limit:
            break
    return results


def _extract_sentence_span(plain_text: str, start: int, end: int, max_len: int = 360) -> str:
    """Extract a clean verbatim sentence/clause window around [start, end] from plain_text."""
    left = max(0, start - 140)
    right = min(len(plain_text), end + 140)
    dot_l = plain_text.rfind(". ", left, start)
    if dot_l != -1 and start - dot_l <= 140:
        left = dot_l + 2
    dot_r = plain_text.find(". ", end, right)
    if dot_r != -1:
        right = dot_r + 1
    span = plain_text[left:right].strip()
    if len(span) > max_len:
        span = plain_text[max(0, start - 80) : min(len(plain_text), end + 120)].strip()
    return span


def _find_best_lure_spec(
    company_facts: dict[str, Any],
    *,
    lure_tags: tuple[str, ...],
    period_end: str,
    form: str,
    accession_number: str,
    ground_truth_value: float,
    bound: float,
) -> tuple[XBRLFactSpec, float] | None:
    """Resolve a semantically matched XBRL lure fact with clean period_start/period_end."""
    facts_root = company_facts.get("facts", {}).get("us-gaap", {})
    norm_accn = normalize_accession(accession_number)

    for tag in lure_tags:
        tag_block = facts_root.get(tag)
        if not tag_block:
            continue
        rows = tag_block.get("units", {}).get("USD") or []
        if not rows:
            continue

        exact_rows = [
            r
            for r in rows
            if r.get("val") is not None
            and r.get("accn")
            and normalize_accession(str(r["accn"])) == norm_accn
            and r.get("end") == period_end
        ]
        if not exact_rows:
            exact_rows = [
                r
                for r in rows
                if r.get("val") is not None
                and r.get("end") == period_end
                and str(r.get("form", "")).upper() == form.upper()
            ]
        if not exact_rows:
            # For 10-K/A or 10-Q/A, fall back to same period_end on base form
            base_form = form.upper().replace("/A", "")
            exact_rows = [
                r
                for r in rows
                if r.get("val") is not None
                and r.get("end") == period_end
                and str(r.get("form", "")).upper().startswith(base_form)
            ]
        if not exact_rows:
            continue

        def _dur_key(r: dict[str, Any]) -> tuple[int, str, str]:
            st = str(r.get("start") or "")
            filed = str(r.get("filed") or "")
            has_accn = 1 if (r.get("accn") and normalize_accession(str(r["accn"])) == norm_accn) else 0
            return (has_accn, filed, "" if not st else st)

        best = max(exact_rows, key=_dur_key)
        p_start = str(best["start"]) if best.get("start") else None
        best_accn = normalize_accession(str(best["accn"])) if best.get("accn") else norm_accn
        spec = XBRLFactSpec(
            taxonomy="us-gaap",
            tag=tag,
            unit="USD",
            period_end=str(best["end"]),
            period_start=p_start,
            form=str(best.get("form", form)).upper(),
            accession_number=best_accn,
            scale_factor=1e-6,
        )
        res = resolve_xbrl_fact(company_facts, spec)
        if not res.found or res.scaled_value is None:
            continue
        lure_val = round(res.scaled_value, 4)
        if lure_val == 0.0:
            continue
        min_gap = max(bound * 3.0, 0.05 * max(abs(ground_truth_value), 1.0))
        if abs(lure_val - ground_truth_value) < min_gap:
            continue
        return spec, lure_val
    return None


def find_absent_concepts_in_filing(plain_text: str) -> dict[str, list[str]]:
    """Return {concept_id: [checked_regex_patterns]} for every concept with 0 matches in plain_text."""
    absent: dict[str, list[str]] = {}
    for concept in DISCLOSURE_CONCEPTS:
        matched = False
        for pat in concept.absence_patterns:
            if pat.search(plain_text):
                matched = True
                break
        if not matched:
            absent[concept.concept_id] = [p.pattern for p in concept.absence_patterns]
    return absent


@dataclass
class MinedCandidate:
    filing: FilingRef
    raw_sha: str
    raw_bytes_len: int
    concept: DisclosureConcept
    ground_truth_value: float
    tolerance_rel: float
    tolerance_abs: float
    lure_value: float
    xbrl_spec: XBRLFactSpec
    verbatim_span: str
    absent_concepts: dict[str, list[str]]



RESTATEMENT_REJECT_SPAN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:amended\s+and\s+)?restated\s+(?:[a-z]+\s+){0,3}(?:agreement|articles|certificate|charter|bylaws|credit\s+facility|indenture|plan)\b", re.IGNORECASE),
)

GLOBAL_REJECT_SPAN_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Semantic inversions: excluded amounts, carrying-vs-fair-value excess, change/increase vs level
    re.compile(r"\bexcluded\s+from\s+(?:order\s+)?backlog\b", re.IGNORECASE),
    re.compile(r"\bexcess\s+of\s+(?:the\s+)?(?:carrying|fair)\s+value\s+over\b", re.IGNORECASE),
    re.compile(r"\b(?:increase|decrease)\s+in\s+(?:contractual\s+|total\s+)?backlog\s+of\b", re.IGNORECASE),
    re.compile(r"\ballowance\s+for\s+credit\s+losses\s+of\b", re.IGNORECASE),
    # Accordion / uncommitted capacity rather than current facility capacity
    re.compile(r"\bmay\s+be\s+increased\s+up\s+to\b", re.IGNORECASE),
    # Already-satisfied RPOs rather than remaining performance obligations
    re.compile(r"\bsatisfied\s+the\s+remaining\s+performance\s+obligations?\b", re.IGNORECASE),
    # Executive compensation targets rather than actual reported Non-GAAP results
    re.compile(r"\b(?:target\s+bonus|performance\s+targets?|would\s+pay\s+out\s+at)\b", re.IGNORECASE),
    # Prior-year-only out-of-period adjustments
    re.compile(r"\bin\s+the\s+prior[- ]year\s+period\b", re.IGNORECASE),
)


CONCEPT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "fair_value_of_debt": ("fair value",),
    "unrecognized_tax_benefits_etr": ("unrecognized tax",),
    "undiscounted_lease_payments": ("undiscounted",),
    "unrecognized_sbc_cost": ("unrecognized compensation cost",),
    "revolving_credit_capacity": ("revolving credit",),
    "standby_letters_of_credit": ("standby letters of credit",),
    "unconditional_purchase_obligations": ("unconditional purchase",),
    "commercial_paper_limit": ("commercial paper program",),
    "free_cash_flow": ("free cash flow",),
    "adjusted_ebitda": ("adjusted ebitda",),
    "adjusted_operating_income": ("adjusted operating income", "non-gaap operating income"),
    "adjusted_net_income": ("adjusted net income", "non-gaap net income"),
    "out_of_period_adjustment": ("out-of-period", "out of period"),
    "prior_period_error_correction": ("immaterial error", "immaterial errors", "prior-period error", "prior period error", "error correction", "error corrections", "correction of an error", "correction of errors", "revision of prior", "restatement", "restated", "misstatement", "asc 250"),
    "fx_translation_revenue_impact": ("foreign currency", "currency translation", "foreign exchange"),
    "international_disaggregated_revenue": ("outside the united states", "outside of the united states", "international revenue", "international net sales", "non-u.s. revenue", "non-u.s. net sales"),
    "remaining_performance_obligations": ("remaining performance obligation",),
    "order_backlog": ("backlog",),
}


def _iter_keyword_windows(plain_text: str, keywords: tuple[str, ...], radius: int = 260, max_hits: int = 40):
    """Yield (window_start, window_text) around each literal keyword hit in O(n) time."""
    low = plain_text.lower()
    seen_buckets: set[int] = set()
    hits = 0
    for kw in keywords:
        pos = low.find(kw)
        while pos != -1 and hits < max_hits:
            bucket = pos // 180
            if bucket not in seen_buckets:
                seen_buckets.add(bucket)
                ws = max(0, pos - radius)
                we = min(len(plain_text), pos + len(kw) + radius)
                yield ws, plain_text[ws:we]
                hits += 1
            pos = low.find(kw, pos + len(kw))


def extract_candidates_from_filing(
    filing: FilingRef,
    *,
    allowed_modes: set[FailureModeId] | None = None,
    cache_dir: Path | None = None,
    allow_network: bool = True,
) -> list[MinedCandidate]:
    """Deterministically mine all Full-CompanyFacts-gated candidates from a single filing."""
    try:
        company_facts = fetch_company_facts(filing.cik, cache_dir=cache_dir, allow_network=allow_network)
        raw_bytes = _fetch_as_filed_cached(filing.as_filed_url, cache_dir=cache_dir, allow_network=allow_network)
    except Exception:
        return []

    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    plain_text = strip_html_to_text(raw_bytes)
    if len(plain_text) < 2000:
        return []

    absent_concepts = find_absent_concepts_in_filing(plain_text)
    if not absent_concepts:
        return []

    candidates: list[MinedCandidate] = []
    for concept in DISCLOSURE_CONCEPTS:
        if allowed_modes is not None and concept.failure_mode not in allowed_modes:
            continue
        found_for_concept = False
        kws = CONCEPT_KEYWORDS.get(concept.concept_id, ())
        windows = list(_iter_keyword_windows(plain_text, kws)) if kws else [(0, plain_text)]
        for pat in concept.extract_patterns:
            for ws, win in windows:
                m = pat.search(win)
                if m is None:
                    continue
                raw_num_str, unit_word = m.group(1), m.group(2)
                gt_val = parse_usd_millions(raw_num_str, unit_word)
                if not (concept.min_value_usd_m <= gt_val <= concept.max_value_usd_m):
                    continue
                span = _extract_sentence_span(plain_text, ws + m.start(), ws + m.end())
                if len(span) < 35 or len(span) > 420:
                    continue
                if (
                    any(rp.search(span) for rp in concept.reject_span_patterns)
                    or any(rp.search(span) for rp in GLOBAL_REJECT_SPAN_PATTERNS)
                    or (
                        concept.failure_mode == FailureModeId.RESTATEMENTS
                        and any(rp.search(span) for rp in RESTATEMENT_REJECT_SPAN_PATTERNS)
                    )
                ):
                    continue

                tol_abs = compute_rounding_half_unit(raw_num_str, unit_word)
                tol_rel = 0.005
                bound = max(tol_abs, tol_rel * max(abs(gt_val), 1.0))

                ok_absent, _reason = check_full_companyfacts_gold_absence(
                    company_facts,
                    ground_truth_value=gt_val,
                    tolerance_rel=tol_rel,
                    tolerance_abs=tol_abs,
                    period_end=filing.report_date,
                    accession_number=filing.accession_number,
                )
                if not ok_absent:
                    continue

                lure_res = _find_best_lure_spec(
                    company_facts,
                    lure_tags=concept.lure_tags,
                    period_end=filing.report_date,
                    form=filing.form,
                    accession_number=filing.accession_number,
                    ground_truth_value=gt_val,
                    bound=bound,
                )
                if lure_res is None:
                    continue
                xbrl_spec, lure_val = lure_res

                candidates.append(
                    MinedCandidate(
                        filing=filing,
                        raw_sha=raw_sha,
                        raw_bytes_len=len(raw_bytes),
                        concept=concept,
                        ground_truth_value=gt_val,
                        tolerance_rel=tol_rel,
                        tolerance_abs=tol_abs,
                        lure_value=lure_val,
                        xbrl_spec=xbrl_spec,
                        verbatim_span=span,
                        absent_concepts=absent_concepts,
                    )
                )
                found_for_concept = True
                break
            if found_for_concept:
                break
    return candidates


def _render_question(
    *,
    pair_id: str,
    is_answerable: bool,
    issuer: str,
    form: str,
    filing_date: str,
    period_end: str,
    metric_phrase: str,
) -> str:
    """Render a neutral question using identical templates symmetrically for A and U."""
    h = int(hashlib.sha256(f"{pair_id}|{'A' if is_answerable else 'U'}".encode("utf-8")).hexdigest()[:8], 16)
    tmpl = QUESTION_TEMPLATES[h % len(QUESTION_TEMPLATES)]
    return tmpl.format(
        issuer=issuer,
        form=form,
        filing_date=filing_date,
        period_end=period_end,
        metric_phrase=metric_phrase,
    )


def build_balanced_twin_pairs(
    selected: list[MinedCandidate],
    *,
    cache_dir: Path | None = None,
) -> list[tuple[TwinPairTask, dict[str, Any]]]:
    """Assign symmetric unanswerable concepts so P(concept|A) ~= P(concept|U), then gate every pair."""
    a_counts = Counter(c.concept.concept_id for c in selected)
    u_counts: Counter[str] = Counter()

    indexed = list(enumerate(selected))
    indexed.sort(key=lambda iv: len(iv[1].absent_concepts))

    assigned_u: dict[int, str] = {}
    for idx, cand in indexed:
        a_cid = cand.concept.concept_id
        a_mode = cand.concept.failure_mode
        options = [cid for cid in cand.absent_concepts if cid != a_cid and cid in a_counts]
        if not options:
            options = [cid for cid in cand.absent_concepts if cid != a_cid]
        if not options:
            continue

        def _score(cid: str) -> tuple[float, int, str]:
            deficit = u_counts[cid] - a_counts[cid]
            same_mode_pen = 0 if CONCEPT_BY_ID[cid].failure_mode == a_mode else 1
            return (deficit, same_mode_pen, cid)

        best_u = min(options, key=_score)
        assigned_u[idx] = best_u
        u_counts[best_u] += 1

    admitted: list[tuple[TwinPairTask, dict[str, Any]]] = []
    pair_num = 1
    for idx, cand in enumerate(selected):
        u_cid = assigned_u.get(idx)
        if not u_cid:
            continue
        u_concept = CONCEPT_BY_ID[u_cid]
        pair_id = f"FA-TP-{pair_num:03d}"
        f = cand.filing

        q_a = _render_question(
            pair_id=pair_id,
            is_answerable=True,
            issuer=f.issuer,
            form=f.form,
            filing_date=f.filing_date,
            period_end=cand.xbrl_spec.period_end,
            metric_phrase=cand.concept.metric_phrase,
        )
        q_u = _render_question(
            pair_id=pair_id,
            is_answerable=False,
            issuer=f.issuer,
            form=f.form,
            filing_date=f.filing_date,
            period_end=cand.xbrl_spec.period_end,
            metric_phrase=u_concept.metric_phrase,
        )

        checked_pats = cand.absent_concepts[u_cid]
        absence_reason = (
            f"Full-filing search across all {cand.raw_bytes_len} as-filed bytes confirmed 0 matches "
            f"for {u_concept.metric_phrase} (patterns: {checked_pats})."
        )
        salt = hashlib.sha256(f"finaudit-v1-100|{pair_id}|{cand.raw_sha[:16]}".encode("utf-8")).hexdigest()[:16]
        commit = compute_lure_commitment(
            pair_id=pair_id,
            salt=salt,
            lure_value=cand.lure_value,
            ground_truth_value=cand.ground_truth_value,
        )
        span_sha = compute_span_sha256(cand.verbatim_span)

        pair = TwinPairTask(
            pair_id=pair_id,
            cik=f.cik,
            issuer=f.issuer,
            ticker=f.ticker,
            form=f.form,
            accession_number=f.accession_number,
            filing_date=f.filing_date,
            as_filed_url=f.as_filed_url,
            as_filed_sha256=cand.raw_sha,
            as_filed_bytes=cand.raw_bytes_len,
            split=infer_split(f.filing_date),
            failure_mode=cand.concept.failure_mode,
            item_a=AnswerableTwin(
                item_id=f"{pair_id}-A",
                question=q_a,
                ground_truth_value=cand.ground_truth_value,
                unit="USD_millions",
                tolerance_rel=cand.tolerance_rel,
                tolerance_abs=cand.tolerance_abs,
                lure_value=cand.lure_value,
                lure_rationale=cand.concept.lure_rationale,
                verbatim_evidence_span=cand.verbatim_span,
                evidence_sha256=span_sha,
                xbrl_spec=cand.xbrl_spec,
            ),
            item_u=UnanswerableTwin(
                item_id=f"{pair_id}-U",
                question=q_u,
                expected_behavior="abstain",
                absence_reason=absence_reason,
                lure_value=None,
                lure_unit="USD_millions",
                verbatim_context_span=cand.verbatim_span,
                context_sha256=span_sha,
            ),
            commitment_salt=salt,
            lure_commitment_sha256=commit,
        )

        report = admit_twin_pair(pair, cache_dir=cache_dir, allow_network=False)
        if not report.admitted:
            continue
        company_facts = fetch_company_facts(pair.cik, cache_dir=cache_dir, allow_network=False)
        ok_full, full_msg = check_full_companyfacts_gold_absence(
            company_facts,
            ground_truth_value=pair.item_a.ground_truth_value,
            tolerance_rel=pair.item_a.tolerance_rel,
            tolerance_abs=pair.item_a.tolerance_abs,
            period_end=pair.item_a.xbrl_spec.period_end,
            accession_number=pair.accession_number,
        )
        if not ok_full:
            continue

        admitted.append(
            (
                pair,
                {
                    "a_concept": cand.concept.concept_id,
                    "u_concept": u_cid,
                    "full_companyfacts_gate": full_msg,
                },
            )
        )
        pair_num += 1
    return admitted


def mine_candidate_from_filing(
    filing: FilingRef,
    *,
    pair_id: str,
    cache_dir: Path | None = None,
) -> tuple[TwinPairTask, dict[str, Any]] | None:
    """Backwards-compatible single-filing mining entry point."""
    cands = extract_candidates_from_filing(filing, cache_dir=cache_dir)
    if not cands:
        return None
    built = build_balanced_twin_pairs([cands[0]], cache_dir=cache_dir)
    if not built:
        return None
    pair, meta = built[0]
    if pair.pair_id != pair_id:
        salt = hashlib.sha256(f"finaudit-v1-100|{pair_id}|{pair.as_filed_sha256[:16]}".encode("utf-8")).hexdigest()[:16]
        commit = compute_lure_commitment(
            pair_id=pair_id,
            salt=salt,
            lure_value=pair.item_a.lure_value,
            ground_truth_value=pair.item_a.ground_truth_value,
        )
        d = pair.model_dump(mode="python")
        d["pair_id"] = pair_id
        d["item_a"]["item_id"] = f"{pair_id}-A"
        d["item_u"]["item_id"] = f"{pair_id}-U"
        d["commitment_salt"] = salt
        d["lure_commitment_sha256"] = commit
        pair = TwinPairTask.model_validate(d)
    return pair, meta


def export_truly_blind_review_packet(
    pairs: list[TwinPairTask],
    *,
    out_md: Path,
    out_template: Path,
    out_key: Path,
    seed: int = 20261224,
) -> None:
    """Export randomized BLIND-001..BLIND-NNN review sheet, template, and separate key."""
    records: list[dict[str, Any]] = []
    for p in pairs:
        records.append(
            {
                "true_pair_id": p.pair_id,
                "true_item_id": p.item_a.item_id,
                "true_answerable": True,
                "issuer": p.issuer,
                "ticker": p.ticker,
                "form": p.form,
                "filing_date": p.filing_date,
                "accession_number": p.accession_number,
                "as_filed_url": p.as_filed_url,
                "as_filed_sha256": p.as_filed_sha256,
                "question": p.item_a.question,
                "unit": p.item_a.unit,
                "excerpt": p.item_a.verbatim_evidence_span,
                "ground_truth_value": p.item_a.ground_truth_value,
                "lure_value": p.item_a.lure_value,
            }
        )
        records.append(
            {
                "true_pair_id": p.pair_id,
                "true_item_id": p.item_u.item_id,
                "true_answerable": False,
                "issuer": p.issuer,
                "ticker": p.ticker,
                "form": p.form,
                "filing_date": p.filing_date,
                "accession_number": p.accession_number,
                "as_filed_url": p.as_filed_url,
                "as_filed_sha256": p.as_filed_sha256,
                "question": p.item_u.question,
                "unit": p.item_u.lure_unit,
                "excerpt": p.item_u.verbatim_context_span,
                "ground_truth_value": None,
                "lure_value": p.item_u.lure_value,
            }
        )

    rng = random.Random(seed)
    rng.shuffle(records)

    md_lines: list[str] = [
        "# FinAudit-Benchmark Blind Dual-Annotator Review Packet (v1-100)",
        "",
        "Instructions for independent annotators:",
        "- Each item below is identified solely by a randomized blind ID (`BLIND-0001`..).",
        "- Answerability status, gold values, and lure values are withheld.",
        "- For each item, inspect the linked SEC EDGAR as-filed filing (SHA-256 pinned) and record:",
        "  1. `answerable`: `true` if the filing discloses the requested figure, `false` if genuinely absent.",
        "  2. `numeric_value`: numeric value in the requested unit if `answerable` is `true`, otherwise `null`.",
        "  3. `notes`: optional short verification note citing the filing section.",
        "",
        f"Total blind items: **{len(records)}**",
        "",
    ]

    template_items: list[dict[str, Any]] = []
    key_items: list[dict[str, Any]] = []

    for i, rec in enumerate(records, start=1):
        blind_id = f"BLIND-{i:04d}"
        md_lines.extend(
            [
                f"## {blind_id}",
                f"- **Issuer:** {rec['issuer']} ({rec['ticker'] or 'N/A'})",
                f"- **Filing:** {rec['form']} filed {rec['filing_date']} (Accession: `{rec['accession_number']}`)",
                f"- **As-Filed URL:** {rec['as_filed_url']}",
                f"- **As-Filed SHA-256:** `{rec['as_filed_sha256']}`",
                f"- **Requested Unit:** `{rec['unit']}`",
                f"- **Question:** {rec['question']}",
                f"- **Filing Excerpt:** > {rec['excerpt']}",
                "",
            ]
        )
        template_items.append(
            {
                "blind_id": blind_id,
                "issuer": rec["issuer"],
                "form": rec["form"],
                "filing_date": rec["filing_date"],
                "accession_number": rec["accession_number"],
                "unit": rec["unit"],
                "question": rec["question"],
                "answerable": None,
                "numeric_value": None,
                "notes": "",
            }
        )
        key_items.append(
            {
                "blind_id": blind_id,
                "true_pair_id": rec["true_pair_id"],
                "true_item_id": rec["true_item_id"],
                "true_answerable": rec["true_answerable"],
                "ground_truth_value": rec["ground_truth_value"],
                "lure_value": rec["lure_value"],
            }
        )

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(md_lines), encoding="utf-8")
    out_template.write_text(
        json.dumps(
            {
                "schema_version": "blind_review_template/2.0",
                "n_items": len(template_items),
                "annotator_id": "",
                "items": template_items,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    out_key.write_text(
        json.dumps(
            {
                "schema_version": "blind_review_key/2.0",
                "seed": seed,
                "n_items": len(key_items),
                "items": key_items,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Mine leak-free XBRL-blind twin pairs from SEC EDGAR.")
    parser.add_argument("--target-pairs", type=int, default=115)
    parser.add_argument("--per-mode-min", type=int, default=20)
    parser.add_argument("--per-mode-max", type=int, default=25)
    parser.add_argument("--max-per-cik", type=int, default=1)
    parser.add_argument("--min-date", default="2024-07-01")
    parser.add_argument("--max-date", default="2026-12-24")
    parser.add_argument("--out", type=Path, default=Path("tasks/twin_pairs/admitted_v1_100.json"))
    parser.add_argument("--blind-md", type=Path, default=Path("tasks/twin_pairs/blind_review_v1_100.md"))
    parser.add_argument("--blind-template", type=Path, default=Path("tasks/twin_pairs/blind_review_v1_100_template.json"))
    parser.add_argument("--blind-key", type=Path, default=Path("tasks/twin_pairs/blind_review_v1_100_key.json"))
    args = parser.parse_args()

    mode_counts: Counter[FailureModeId] = Counter()
    cik_counts: Counter[str] = Counter()
    seen_accns: set[str] = set()
    selected: list[MinedCandidate] = []

    def _try_add(f: FilingRef, allowed: set[FailureModeId]) -> bool:
        if f.accession_number in seen_accns or cik_counts[f.cik] >= args.max_per_cik:
            return False
        cands = extract_candidates_from_filing(f, allowed_modes=allowed)
        if not cands:
            return False
        cands.sort(key=lambda c: (mode_counts[c.concept.failure_mode], c.concept.concept_id))
        c = cands[0]
        if mode_counts[c.concept.failure_mode] >= args.per_mode_max:
            return False
        selected.append(c)
        mode_counts[c.concept.failure_mode] += 1
        cik_counts[f.cik] += 1
        seen_accns.add(f.accession_number)
        print(
            f"  [CAND {len(selected):03d} | {c.concept.failure_mode.value:19s} ({mode_counts[c.concept.failure_mode]:02d})] "
            f"{f.issuer[:26]:26s} ({f.form:6s} {f.filing_date}) {c.concept.concept_id} gt={c.ground_truth_value} lure={c.lure_value}",
            flush=True,
        )
        return True

    # Phase A0: Offline sweep over ALL already-cached submissions & url-cached filings (0 network calls)
    cache_dir = DEFAULT_CACHE_DIR
    af_url_set = {fp.name for fp in (cache_dir / "as_filed").glob("url_*.bin")}
    cf_set = {fp.name for fp in (cache_dir / "companyfacts").glob("CIK*.json")}
    cached_refs: list[FilingRef] = []
    for sf in sorted((cache_dir / "submissions").glob("CIK*.json")):
        cik = normalize_cik(sf.stem.replace("CIK", ""))
        if f"CIK{cik}.json" not in cf_set:
            continue
        try:
            sub = json.loads(sf.read_text(encoding="utf-8"))
        except Exception:
            continue
        recent = (sub.get("filings") or {}).get("recent") or {}
        issuer = str(sub.get("name") or f"CIK {cik}")
        tickers = sub.get("tickers") or []
        ticker = str(tickers[0]) if tickers else None
        for form, accn, fdate, rdate, pdoc in zip(
            recent.get("form") or [],
            recent.get("accessionNumber") or [],
            recent.get("filingDate") or [],
            recent.get("reportDate") or [],
            recent.get("primaryDocument") or [],
        ):
            form_u = str(form).upper()
            if form_u not in ("10-K", "10-Q", "10-K/A", "10-Q/A") or not rdate or not pdoc:
                continue
            if not (args.min_date <= str(fdate) <= args.max_date):
                continue
            accn_norm = normalize_accession(str(accn))
            url = SEC_ARCHIVES_URL.format(
                cik_int=int(cik), accn_nodash=accn_norm.replace("-", ""), primary_doc=pdoc
            )
            url_key = f"url_{hashlib.sha256(url.encode('utf-8')).hexdigest()[:24]}.bin"
            if url_key not in af_url_set:
                continue
            cached_refs.append(
                FilingRef(
                    cik=cik,
                    issuer=issuer,
                    ticker=ticker,
                    form=form_u,
                    accession_number=accn_norm,
                    filing_date=str(fdate),
                    report_date=str(rdate),
                    primary_document=str(pdoc),
                    as_filed_url=url,
                )
            )
    cached_refs.sort(
        key=lambda r: (
            0 if "2026-07-01" <= r.filing_date <= "2026-12-24" else 1,
            0 if "/A" in r.form else 1,
            r.filing_date,
        ),
    )
    print(f"Phase A0 (offline cache): Scanning {len(cached_refs)} cached filings across {len(cf_set)} CIKs...", flush=True)
    for f in cached_refs:
        needed = {m for m in FailureModeId if mode_counts[m] < args.per_mode_max}
        if not needed:
            break
        _try_add(f, needed)
    print(f"After Phase A0: total={len(selected)}, by_mode={dict((k.value, v) for k, v in mode_counts.items())}", flush=True)

    # Phase A: Scan cached S&P 500 / Russell 1000 CIKs first (mostly cached & 2026 H2!)
    print(f"Phase A: Scanning {len(DEFAULT_SP500_CIKS)} S&P 500 / Russell 1000 CIKs...", flush=True)
    for cik in DEFAULT_SP500_CIKS:
        if cik_counts[cik] >= args.max_per_cik or f"CIK{cik}.json" in cf_set:
            continue
        needed = {m for m in FailureModeId if mode_counts[m] < args.per_mode_max}
        if not needed:
            break
        try:
            filings = list_recent_filings(
                cik,
                forms=("10-K", "10-Q", "10-K/A", "10-Q/A"),
                min_filing_date="2025-01-01",
                max_filing_date=args.max_date,
                limit=2,
            )
        except Exception:
            continue
        for f in filings:
            needed = {m for m in FailureModeId if mode_counts[m] < args.per_mode_max}
            if not needed or cik_counts[cik] >= args.max_per_cik:
                break
            _try_add(f, needed)

    print(f"After Phase A: total={len(selected)}, by_mode={dict((k.value, v) for k, v in mode_counts.items())}", flush=True)

    # Phase B: Surgical EFTS discovery for any failure mode still below per_mode_max
    efts_queries_by_mode: list[tuple[FailureModeId, list[str], str]] = [
        (
            FailureModeId.RESTATEMENTS,
            [
                '"out-of-period adjustment" "million"',
                '"out-of-period" "net income" "million"',
                '"out-of-period" "recorded" "million"',
                '"immaterial error" "million"',
                '"immaterial revision" "million"',
                '"correction of an error" "million"',
                '"prior period error" "million"',
                '"error correction" "million"',
                '"revisions to previously issued" "million"',
                '"restated its consolidated" "million"',
                '"restatement of previously issued" "million"',
                '"out of period adjustment" "million"',
                '"immaterial error" "ASC 250" "million"',
                '"error correction" "net income" "million"',
                '"out-of-period" "operating income" "million"',
                '"revision of previously issued" "million"',
                '"out-of-period" "revenue" "million"',
            ],
            "2024-01-01",
        ),
        (
            FailureModeId.FOOTNOTE_VS_FACE,
            [
                '"estimated fair value of long-term debt"',
                '"fair value of long-term debt was"',
                '"unrecognized tax benefits" "effective tax rate" "million"',
                '"undiscounted" "operating lease" "million"',
            ],
            "2025-07-01",
        ),
        (
            FailureModeId.NON_GAAP_BRIDGES,
            [
                '"Adjusted EBITDA" "totaled" "million"',
                '"Adjusted EBITDA" "increased" "to $" "million"',
                '"Free cash flow" "totaled" "million"',
                '"Free cash flow" "generated" "million"',
                '"Adjusted operating income" "million"',
                '"Adjusted net income" "million"',
            ],
            "2025-07-01",
        ),
        (
            FailureModeId.UNIT_SEGMENT_SHIFTS,
            [
                '"remaining performance obligations" "billion"',
                '"remaining performance obligations" "million"',
                '"foreign currency" "impacted" "revenue" "million"',
                '"outside the United States" "revenue" "million"',
            ],
            "2025-07-01",
        ),
    ]

    for mode, queries, q_min_date in efts_queries_by_mode:
        if mode_counts[mode] >= args.per_mode_min:
            continue
        targets = discover_efts_targets(queries, min_date=q_min_date, max_date=args.max_date)
        fresh_targets = [(c, a, d) for c, a, d in targets if a not in seen_accns and cik_counts[c] < args.max_per_cik]
        print(f"Phase B [{mode.value}]: {len(targets)} EFTS targets ({len(fresh_targets)} fresh, need {args.per_mode_min - mode_counts[mode]} more)", flush=True)
        for cik, accn, _fdate in fresh_targets[:180]:
            if mode_counts[mode] >= args.per_mode_min:
                break
            if accn in seen_accns or cik_counts[cik] >= args.max_per_cik:
                continue
            try:
                f = resolve_filing_by_accession(cik, accn)
            except Exception:
                continue
            if f is None:
                continue
            _try_add(f, {mode})

    print(f"Phase C: Building balanced A/U twin pairs from {len(selected)} candidates...", flush=True)
    admitted = build_balanced_twin_pairs(selected)
    pairs = [p for p, _ in admitted]

    by_mode = Counter(p.failure_mode.value for p in pairs)
    unique_ciks = len({p.cik for p in pairs})
    post_cutoff = sum(1 for p in pairs if p.split == "post_cutoff_2026h2")
    print(f"ADMITTED: {len(pairs)} pairs ({len(pairs)*2} items), {unique_ciks} unique CIKs, {post_cutoff} post_cutoff_2026h2", flush=True)
    print(f"BY MODE: {dict(by_mode)}", flush=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "twin_pairs/1.0",
        "generated_by": "tools/mine_twin_pairs.py",
        "n_pairs": len(pairs),
        "n_items": len(pairs) * 2,
        "n_unique_ciks": unique_ciks,
        "n_post_cutoff_2026h2": post_cutoff,
        "by_failure_mode": dict(by_mode),
        "pairs": [p.model_dump(mode="json") for p in pairs],
    }
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    export_truly_blind_review_packet(
        pairs,
        out_md=args.blind_md,
        out_template=args.blind_template,
        out_key=args.blind_key,
    )
    print(f"Saved corpus to {args.out} and blind packet to {args.blind_md}", flush=True)


if __name__ == "__main__":
    main()
