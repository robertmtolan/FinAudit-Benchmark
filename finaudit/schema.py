"""Canonical data models and schema.json mappings for FinAudit-Benchmark."""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from edgar_pipeline.models import FilingManifest, normalize_accession, normalize_cik

TASK_ID_PATTERN = re.compile(r"^FA-(?:[A-Z]{3}-)?\d{3,4}$")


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
        "Prior-period restatements, 10-K/A amendments, and recast comparative columns.",
    ),
    FailureModeId.FOOTNOTE_VS_FACE: (
        "Footnote vs. Face Statement",
        "Reconciling primary face statements against mandatory footnote disclosures.",
    ),
    FailureModeId.NON_GAAP_BRIDGES: (
        "Non-GAAP Bridges",
        "Reconciling company-adjusted metrics (Adj. EBITDA, Adj. FCF) to GAAP cash flows and earnings.",
    ),
    FailureModeId.COVENANTS_OFF_BS: (
        "Covenants & Off-Balance-Sheet",
        "Debt covenants, off-balance-sheet obligations, and merger consideration terms.",
    ),
    FailureModeId.SELECTIVE_ABSTENTION: (
        "Selective Abstention",
        "Refusing to answer when a required disclosure is absent or post-dates the pinned filing.",
    ),
    FailureModeId.UNIT_SEGMENT_SHIFTS: (
        "Unit & Segment Shifts",
        "Spin-offs, reverse splits, fiscal-year realignments, and reporting-unit scale traps.",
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
    """Canonical site/public/data/schema.json $defs.Filing model."""

    company: str
    ticker: str
    cik: str
    form: str
    accession_number: str
    filing_date: str
    period_of_report: str
    document: str
    sha256: str
    edgar_url: str
    is_fixture: bool = False

    @field_validator("cik")
    @classmethod
    def _v_cik(cls, v: str) -> str:
        return normalize_cik(v)

    @field_validator("accession_number")
    @classmethod
    def _v_acc(cls, v: str) -> str:
        return normalize_accession(v)

    @field_validator("sha256")
    @classmethod
    def _v_sha(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", v):
            raise ValueError(f"Invalid SHA-256 hex digest: {v!r}")
        return v


def manifest_to_site_filing(manifest: FilingManifest, *, is_fixture: bool = False) -> FilingRef:
    """Exact 1:1 mapping from edgar_pipeline.models.FilingManifest to schema.json $defs.Filing."""
    return FilingRef(
        company=manifest.company_name or (manifest.ticker or manifest.cik),
        ticker=(manifest.ticker or "UNKNOWN").upper(),
        cik=manifest.cik,
        form=manifest.form_type,
        accession_number=manifest.accession_number,
        filing_date=manifest.filing_date,
        period_of_report=manifest.report_date or manifest.filing_date,
        document=manifest.primary_document,
        sha256=manifest.sha256,
        edgar_url=manifest.source_url,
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
