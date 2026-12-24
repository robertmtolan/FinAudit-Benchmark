"""Canonical data models and schema.json mappings for FinAudit-Benchmark."""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from edgar_pipeline.models import FilingManifest, normalize_accession, normalize_cik

TASK_ID_PATTERN = re.compile(r"^FA-(?:[A-Z]{2,4}-)?\d{3,4}$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO2_UPPER = re.compile(r"^[A-Z]{2}$")
ISO3_UPPER = re.compile(r"^[A-Z]{3}$")
ISO2_LOWER = re.compile(r"^[a-z]{2}$")


class RegistryId(str, Enum):
    SEC_EDGAR = "sec_edgar"
    ESEF_EU = "esef_eu"
    UK_FCA_NSM = "uk_fca_nsm"
    UK_COMPANIES_HOUSE = "uk_companies_house"
    JP_EDINET = "jp_edinet"
    KR_DART = "kr_dart"
    HK_HKEX = "hk_hkex"
    CA_SEDAR = "ca_sedar"


class AccountingStandard(str, Enum):
    US_GAAP = "US_GAAP"
    IFRS = "IFRS"
    J_GAAP = "J_GAAP"
    K_IFRS = "K_IFRS"
    HKFRS = "HKFRS"
    UK_FRS = "UK_FRS"


class FailureModeId(str, Enum):
    RESTATEMENTS = "restatements"
    FOOTNOTE_VS_FACE = "footnote_vs_face"
    NON_GAAP_BRIDGES = "non_gaap_bridges"
    COVENANTS_OFF_BS = "covenants_off_bs"
    SELECTIVE_ABSTENTION = "selective_abstention"
    UNIT_SEGMENT_SHIFTS = "unit_segment_shifts"


FAILURE_MODE_META: dict[FailureModeId, tuple[str, str]] = {
    FailureModeId.RESTATEMENTS: (
        "Restatements & Revisions",
        "Prior-period restatements, amended filings (10-K/A, ESEF/EDINET/DART corrections), IAS 8 retrospective adjustments, and recast comparative columns.",
    ),
    FailureModeId.FOOTNOTE_VS_FACE: (
        "Footnote vs. Face Statement",
        "Reconciling primary face statements against mandatory footnote disclosures, including IFRS 16 vs. ASC 842 lease obligations and IAS 7 vs. ASC 230 interest/dividend cash-flow placement.",
    ),
    FailureModeId.NON_GAAP_BRIDGES: (
        "Non-GAAP / APM Bridges",
        "Reconciling company-adjusted metrics (Adj. EBITDA, Adj. FCF, ESMA APMs, IFRS management performance measures) to statutory GAAP/IFRS earnings and cash flows.",
    ),
    FailureModeId.COVENANTS_OFF_BS: (
        "Covenants & Off-Balance-Sheet",
        "Debt covenants, off-balance-sheet obligations, contingent liabilities, and cross-border M&A consideration terms.",
    ),
    FailureModeId.SELECTIVE_ABSTENTION: (
        "Selective Abstention",
        "Refusing to answer when a required disclosure is absent from or post-dates the pinned primary filing.",
    ),
    FailureModeId.UNIT_SEGMENT_SHIFTS: (
        "Unit, FX & Segment Shifts",
        "Spin-offs, reverse splits, fiscal-year realignments, multi-currency FX / constant-currency bridges, non-English scale units, and reporting-unit scale traps.",
    ),
}


class Outcome(str, Enum):
    SILENT_FAILURE = "SILENT_FAILURE"
    CORRECT_PASS = "CORRECT_PASS"
    CORRECT_ABSTENTION = "CORRECT_ABSTENTION"
    FALSE_REFUSAL = "FALSE_REFUSAL"


RoutingMode = Literal["full_context", "tiered_routed"]
ExpectedBehavior = Literal["answer", "abstain"]


class ToleranceSpec(BaseModel):
    type: Literal["rel", "abs"] = "rel"
    value: float = 0.005


class FilingRef(BaseModel):
    """Canonical site/public/data/schema.json $defs.Filing model (year-agnostic, global)."""

    company: str
    ticker: str
    form: str
    filing_date: str
    period_of_report: str
    document: str
    sha256: str
    is_fixture: bool = False

    # First-class global metadata (backward-compatible US SEC defaults)
    jurisdiction: str = "US"
    registry: RegistryId = RegistryId.SEC_EDGAR
    accounting_standard: AccountingStandard = AccountingStandard.US_GAAP
    reporting_currency: str = "USD"
    fiscal_year: int | None = None
    document_language: str = "en"
    filing_identifier: str | None = None
    source_url: str | None = None

    # Optional SEC EDGAR-specific fields (present for US SEC filings)
    cik: str | None = None
    accession_number: str | None = None
    edgar_url: str | None = None

    @field_validator("cik")
    @classmethod
    def _v_cik(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return normalize_cik(v)

    @field_validator("accession_number")
    @classmethod
    def _v_acc(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return normalize_accession(v)

    @field_validator("filing_date", "period_of_report")
    @classmethod
    def _v_iso_date(cls, v: str) -> str:
        v = v.strip()
        if not DATE_PATTERN.fullmatch(v):
            raise ValueError(f"Expected ISO date YYYY-MM-DD, got {v!r}")
        return v

    @field_validator("jurisdiction")
    @classmethod
    def _v_jurisdiction(cls, v: str) -> str:
        v = v.strip().upper()
        if not ISO2_UPPER.fullmatch(v):
            raise ValueError(f"jurisdiction must be ISO 3166-1 alpha-2, got {v!r}")
        return v

    @field_validator("reporting_currency")
    @classmethod
    def _v_currency(cls, v: str) -> str:
        v = v.strip().upper()
        if not ISO3_UPPER.fullmatch(v):
            raise ValueError(f"reporting_currency must be ISO 4217 3-letter code, got {v!r}")
        return v

    @field_validator("document_language")
    @classmethod
    def _v_language(cls, v: str) -> str:
        v = v.strip().lower()
        if not ISO2_LOWER.fullmatch(v):
            raise ValueError(f"document_language must be ISO 639-1 2-letter code, got {v!r}")
        return v

    @field_validator("fiscal_year")
    @classmethod
    def _v_fiscal_year(cls, v: int | None) -> int | None:
        if v is None:
            return None
        if not (1900 <= v <= 2100):
            raise ValueError(f"fiscal_year must be between 1900 and 2100, got {v!r}")
        return v

    @field_validator("sha256")
    @classmethod
    def _v_sha(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", v):
            raise ValueError(f"Invalid SHA-256 hex digest: {v!r}")
        return v

    @model_validator(mode="after")
    def _normalize_global_fields(self) -> "FilingRef":
        if self.fiscal_year is None:
            self.fiscal_year = int(self.period_of_report[:4])
        if self.filing_identifier is None and self.accession_number:
            self.filing_identifier = self.accession_number
        if self.source_url is None and self.edgar_url:
            self.source_url = self.edgar_url
        if self.edgar_url is None and self.registry == RegistryId.SEC_EDGAR and self.source_url:
            self.edgar_url = self.source_url
        if not self.filing_identifier and not self.accession_number:
            raise ValueError("FilingRef requires filing_identifier (or accession_number for SEC filings)")
        if not self.source_url and not self.edgar_url:
            raise ValueError("FilingRef requires source_url (or edgar_url for SEC filings)")
        return self


def manifest_to_site_filing(
    manifest: FilingManifest,
    *,
    is_fixture: bool = False,
    jurisdiction: str = "US",
    accounting_standard: AccountingStandard | None = None,
    reporting_currency: str = "USD",
    document_language: str = "en",
) -> FilingRef:
    """Exact 1:1 mapping from edgar_pipeline.models.FilingManifest to schema.json $defs.Filing."""
    period = manifest.report_date or manifest.filing_date
    standard = accounting_standard
    if standard is None:
        standard = (
            AccountingStandard.IFRS
            if manifest.form_type.upper().startswith(("20-F", "6-K"))
            else AccountingStandard.US_GAAP
        )
    return FilingRef(
        company=manifest.company_name or (manifest.ticker or manifest.cik),
        ticker=(manifest.ticker or "UNKNOWN").upper(),
        cik=manifest.cik,
        form=manifest.form_type,
        accession_number=manifest.accession_number,
        filing_identifier=manifest.accession_number,
        filing_date=manifest.filing_date,
        period_of_report=period,
        fiscal_year=int(period[:4]),
        document=manifest.primary_document,
        sha256=manifest.sha256,
        edgar_url=manifest.source_url,
        source_url=manifest.source_url,
        jurisdiction=jurisdiction,
        registry=RegistryId.SEC_EDGAR,
        accounting_standard=standard,
        reporting_currency=reporting_currency,
        document_language=document_language,
        is_fixture=is_fixture,
    )


class TaskExcerpt(BaseModel):
    location: str
    format: Literal["prose", "table"] = "prose"
    text: str


class BenchmarkTask(BaseModel):
    """Canonical FinAudit-Benchmark evaluation task."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    failure_mode: FailureModeId
    title: str
    question: str
    trap_summary: str
    filing: FilingRef
    excerpts: list[TaskExcerpt] = Field(default_factory=list)
    expected_behavior: ExpectedBehavior = "answer"
    expected_value: float | None = None
    unit: str | None = None
    display_answer: str
    formula: str | None = None
    tolerance: ToleranceSpec = Field(default_factory=ToleranceSpec)
    expected_citation_location: str
    expected_citation_quote: str
    rationale: str

    @field_validator("task_id")
    @classmethod
    def _v_task_id(cls, v: str) -> str:
        if not TASK_ID_PATTERN.match(v):
            raise ValueError(f"task_id {v!r} does not match {TASK_ID_PATTERN.pattern}")
        return v


class ModelPrediction(BaseModel):
    """Raw or structured model output for a single benchmark task."""

    task_id: str
    behavior: ExpectedBehavior
    value: float | None = None
    unit: str | None = None
    display: str
    response_text: str
    citation_location: str | None = None
    citation_quote: str | None = None
    cost_usd: float = 0.0
    latency_ms: float | None = None


class GradeResult(BaseModel):
    """Deterministic verdict for a single (task, model) pair."""

    task_id: str
    failure_mode: FailureModeId
    outcome: Outcome
    expected_value: float | None
    actual_value: float | None
    abs_delta: float | None
    rel_delta: float | None
    within_tolerance: bool | None
    citation_emitted: bool
    citation_match: bool
    expected_abstain: bool
    observed_abstain: bool
    cost_usd: float = 0.0
    explanation: str
    metadata: dict[str, Any] = Field(default_factory=dict)
