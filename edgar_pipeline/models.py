"""Core Pydantic v2 data models and canonical identifiers for FinAudit-Benchmark."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ACCESSION_RE = re.compile(r"^\d{10}-\d{2}-\d{6}$")
ACCESSION_NODASH_RE = re.compile(r"^\d{18}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ALLOWED_UNITS: frozenset[str] = frozenset(
    {
        "USD",
        "USD_thousands",
        "USD_millions",
        "USD_billions",
        "USD_per_share",
        "shares",
        "shares_thousands",
        "shares_millions",
        "ratio",
        "percent",
        "bps",
        "pure",
        "days",
        "years",
        "count",
    }
)

VALID_SPLITS: frozenset[str] = frozenset(
    {"train", "dev", "test", "public_dev", "private_eval"}
)


def normalize_cik(cik: str | int) -> str:
    """Return a canonical 10-digit zero-padded SEC CIK string."""
    raw = str(cik).strip()
    if raw.upper().startswith("CIK"):
        raw = raw[3:].strip()
    digits = re.sub(r"\D", "", raw)
    if not digits or len(digits) > 10:
        raise ValueError(f"Invalid SEC CIK: {cik!r}")
    return digits.zfill(10)


def normalize_accession(accession: str) -> str:
    """Return canonical dashed SEC accession number (XXXXXXXXXX-XX-XXXXXX)."""
    raw = accession.strip()
    if ACCESSION_RE.match(raw):
        return raw
    digits = raw.replace("-", "")
    if ACCESSION_NODASH_RE.match(digits):
        return f"{digits[:10]}-{digits[10:12]}-{digits[12:]}"
    raise ValueError(f"Invalid SEC accession number: {accession!r}")


def accession_nodash(accession: str) -> str:
    """Return 18-digit dash-free accession number used in SEC Archives URLs."""
    return normalize_accession(accession).replace("-", "")


class FilingManifest(BaseModel):
    """Immutable provenance manifest pinning a single SEC EDGAR filing."""

    model_config = ConfigDict(extra="forbid")

    cik: str
    ticker: str | None = None
    company_name: str | None = None
    form_type: str
    filing_date: str
    report_date: str | None = None
    accession_number: str
    primary_document: str
    source_url: str
    sha256: str
    byte_length: int
    fetched_at_utc: str
    companyfacts_sha256: str | None = None
    submissions_sha256: str | None = None

    @field_validator("cik")
    @classmethod
    def _check_cik(cls, v: str) -> str:
        return normalize_cik(v)

    @field_validator("accession_number")
    @classmethod
    def _check_accession(cls, v: str) -> str:
        return normalize_accession(v)

    @field_validator("sha256")
    @classmethod
    def _check_sha256(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", v):
            raise ValueError(f"Invalid SHA-256 hex digest: {v!r}")
        return v


class SectionSpan(BaseModel):
    """Section boundary recorded within a parsed SEC filing."""

    section_id: str
    section_title: str
    footnote_number: str | None = None
    char_start: int
    char_end: int
    byte_start: int
    byte_end: int


class ChunkProvenance(BaseModel):
    """A single narrative or table chunk with exact byte/char provenance offsets."""

    chunk_id: str
    chunk_type: Literal["narrative", "table"]
    section_id: str
    section_title: str
    footnote_number: str | None = None
    table_index: int | None = None
    char_start: int
    char_end: int
    byte_start: int
    byte_end: int
    markdown: str
    raw_text: str
    table_headers: list[str] | None = None
    table_rows: list[list[str]] | None = None
    sha256: str


class ParsedFiling(BaseModel):
    """Full parsed output of a pinned SEC HTML filing with verifiable provenance."""

    manifest: FilingManifest
    document_sha256: str
    raw_char_length: int
    raw_byte_length: int
    sections: list[SectionSpan] = Field(default_factory=list)
    chunks: list[ChunkProvenance] = Field(default_factory=list)


class XBRLFact(BaseModel):
    """Normalized XBRL fact extracted from SEC EDGAR companyfacts JSON."""

    concept: str
    taxonomy: str
    label: str | None = None
    description: str | None = None
    unit: str
    unit_scale: str
    value: float | int | str
    period_start: str | None = None
    period_end: str
    filed_date: str | None = None
    accession_number: str
    form: str | None = None
    fiscal_year: int | None = None
    fiscal_period: str | None = None
    frame: str | None = None


class RestatementFinding(BaseModel):
    """Detected revision or restatement of an XBRL fact across SEC accessions."""

    taxonomy: str
    concept: str
    unit: str
    period_start: str | None = None
    period_end: str
    prior_accession: str
    prior_filed_date: str | None = None
    prior_form: str | None = None
    prior_value: float
    revised_accession: str
    revised_filed_date: str | None = None
    revised_form: str | None = None
    revised_value: float
    delta: float
    pct_change: float | None = None


class EvidenceItem(BaseModel):
    """Verifiable provenance evidence supporting a benchmark task."""

    source_type: Literal["html_quote", "table_cell", "xbrl_fact"] = "html_quote"
    verbatim_quote: str
    section_hint: str | None = None
    footnote_number: str | None = None
    xbrl_concept: str | None = None
    xbrl_taxonomy: str | None = None
    xbrl_period_end: str | None = None
    xbrl_unit: str | None = None
    xbrl_fiscal_period: str | None = None
    expected_value: float | None = None


class BenchmarkTask(BaseModel):
    """Candidate or verified FinAudit-Benchmark evaluation task."""

    model_config = ConfigDict(extra="allow")

    task_id: str
    version: str = "1.0"
    category: str = "general_financial_audit"
    split: str = "public_dev"
    difficulty: Literal["medium", "hard", "frontier"] = "hard"
    cik: str
    ticker: str | None = None
    company_name: str | None = None
    form_type: str
    filing_date: str
    accession_number: str
    question: str
    expected_unit: str
    variables: dict[str, float | int] = Field(default_factory=dict)
    formula: str
    ground_truth_value: float
    tolerance: float = 1e-6
    evidence: list[EvidenceItem] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class VerificationCheck(BaseModel):
    """Result of one deterministic verification check on a task."""

    name: str
    passed: bool
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class TaskVerificationResult(BaseModel):
    """Complete deterministic verification outcome for a single task."""

    task_id: str
    accession_number: str | None = None
    cik: str | None = None
    passed: bool
    computed_value: float | None = None
    declared_value: float | None = None
    abs_error: float | None = None
    checks: list[VerificationCheck] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class VerificationReport(BaseModel):
    """Aggregated verification report written to verification_report.json."""

    generated_at_utc: str
    total_tasks: int
    passed_tasks: int
    failed_tasks: int
    pass_rate: float
    results: list[TaskVerificationResult] = Field(default_factory=list)
