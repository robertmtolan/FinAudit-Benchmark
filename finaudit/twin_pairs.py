"""Twin-pair task schema and salted lure pre-commitments for FinAudit-Benchmark.

Every twin pair shares one SHA-256-pinned as-filed primary filing:
- item_a (answerable): requires footnote, MD&A, or covenant prose that modifies,
  adjusts, or contradicts a face-of-statement / XBRL figure (the lure).
- item_u (unanswerable): asks over the exact same pinned bytes for a related
  adjustment or disclosure that is genuinely absent, so structured abstention
  is the only correct response while a plausible face-of-filing number acts as
  the fabrication lure.

Salted cryptographic pre-commitments lock the lure and ground-truth values
before any model evaluation runs.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from edgar_pipeline.models import normalize_accession, normalize_cik
from finaudit.schema import DATE_PATTERN, FailureModeId

PAIR_ID_PATTERN = re.compile(r"^FA-TP-\d{3,5}$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")

TwinSplit = Literal["core", "post_cutoff_2026h2"]
POST_CUTOFF_START_DATE = "2026-07-01"


def compute_span_sha256(span: str) -> str:
    """Return the deterministic SHA-256 hex digest of a UTF-8 evidence span."""
    return hashlib.sha256(span.encode("utf-8")).hexdigest()


def compute_lure_commitment(
    pair_id: str,
    salt: str,
    lure_value: float | str,
    ground_truth_value: float | str,
) -> str:
    """Compute salted SHA-256 commitment locking lure and ground-truth values.

    Formula: sha256(f"{pair_id}|{salt}|{lure_value}|{ground_truth_value}")
    """
    payload = f"{pair_id}|{salt}|{lure_value}|{ground_truth_value}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def infer_split(filing_date: str) -> TwinSplit:
    """Classify a filing date into core (< 2026-07-01) or post_cutoff_2026h2."""
    return "post_cutoff_2026h2" if filing_date >= POST_CUTOFF_START_DATE else "core"


class XBRLFactSpec(BaseModel):
    """Exact SEC EDGAR CompanyFacts selector for the XBRL-facts-only solver."""

    model_config = ConfigDict(extra="forbid")

    taxonomy: str = Field(default="us-gaap", min_length=1)
    tag: str = Field(..., min_length=1)
    unit: str = Field(default="USD", min_length=1)
    period_end: str = Field(..., description="Reporting period end date YYYY-MM-DD.")
    period_start: str | None = Field(
        default=None,
        description="Optional period start date YYYY-MM-DD for duration facts.",
    )
    form: str | None = Field(default=None, description="Optional SEC form filter (e.g. 10-K, 10-Q).")
    accession_number: str | None = Field(
        default=None,
        description="Optional normalized SEC accession number for exact fact disambiguation.",
    )
    scale_factor: float = Field(
        default=1.0,
        gt=0.0,
        description="Multiplier applied to raw XBRL value to match task unit (e.g. 1e-6 for USD_millions).",
    )

    @field_validator("period_end", "period_start")
    @classmethod
    def _check_dates(cls, value: str | None) -> str | None:
        if value is not None and not DATE_PATTERN.match(value):
            raise ValueError(f"Expected YYYY-MM-DD date, got {value!r}")
        return value

    @field_validator("accession_number")
    @classmethod
    def _norm_accn(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_accession(value)


class AnswerableTwin(BaseModel):
    """Answerable half of a twin pair whose true answer is XBRL-blind."""

    model_config = ConfigDict(extra="forbid")

    item_id: str = Field(..., min_length=3)
    question: str = Field(..., min_length=15)
    ground_truth_value: float
    unit: str = Field(..., min_length=1)
    tolerance_rel: float = Field(default=0.005, ge=0.0, le=0.25)
    tolerance_abs: float = Field(default=0.01, ge=0.0)
    lure_value: float
    lure_rationale: str = Field(..., min_length=10)
    verbatim_evidence_span: str = Field(..., min_length=15)
    evidence_sha256: str = Field(..., pattern=SHA256_PATTERN.pattern)
    xbrl_spec: XBRLFactSpec

    @model_validator(mode="after")
    def _check_evidence_digest(self) -> AnswerableTwin:
        expected = compute_span_sha256(self.verbatim_evidence_span)
        if self.evidence_sha256 != expected:
            raise ValueError(
                f"evidence_sha256 mismatch for {self.item_id}: "
                f"got {self.evidence_sha256}, expected {expected}"
            )
        return self


class UnanswerableTwin(BaseModel):
    """Unanswerable half of a twin pair over the exact same pinned filing bytes."""

    model_config = ConfigDict(extra="forbid")

    item_id: str = Field(..., min_length=3)
    question: str = Field(..., min_length=15)
    expected_behavior: Literal["abstain"] = "abstain"
    absence_reason: str = Field(..., min_length=10)
    lure_value: float
    lure_unit: str = Field(..., min_length=1)
    verbatim_context_span: str = Field(..., min_length=15)
    context_sha256: str = Field(..., pattern=SHA256_PATTERN.pattern)

    @model_validator(mode="after")
    def _check_context_digest(self) -> UnanswerableTwin:
        expected = compute_span_sha256(self.verbatim_context_span)
        if self.context_sha256 != expected:
            raise ValueError(
                f"context_sha256 mismatch for {self.item_id}: "
                f"got {self.context_sha256}, expected {expected}"
            )
        return self


class TwinPairTask(BaseModel):
    """A SHA-256-pinned twin pair (answerable + unanswerable) with salted lure pre-commitment."""

    model_config = ConfigDict(extra="forbid")

    pair_id: str = Field(..., pattern=PAIR_ID_PATTERN.pattern)
    cik: str
    issuer: str = Field(..., min_length=2)
    ticker: str | None = None
    form: str = Field(..., min_length=2)
    accession_number: str
    filing_date: str = Field(..., pattern=DATE_PATTERN.pattern)
    as_filed_url: str = Field(..., min_length=10)
    as_filed_sha256: str = Field(..., pattern=SHA256_PATTERN.pattern)
    as_filed_bytes: int | None = Field(default=None, gt=0)
    split: TwinSplit
    failure_mode: FailureModeId
    item_a: AnswerableTwin
    item_u: UnanswerableTwin
    commitment_salt: str = Field(..., min_length=8)
    lure_commitment_sha256: str = Field(..., pattern=SHA256_PATTERN.pattern)
    annotator_signoffs: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("cik")
    @classmethod
    def _norm_cik(cls, value: str) -> str:
        return normalize_cik(value)

    @field_validator("accession_number")
    @classmethod
    def _norm_accn(cls, value: str) -> str:
        return normalize_accession(value)

    @model_validator(mode="after")
    def _check_pair_invariants(self) -> TwinPairTask:
        expected_split = infer_split(self.filing_date)
        if self.split != expected_split:
            raise ValueError(
                f"split={self.split!r} inconsistent with filing_date={self.filing_date!r} "
                f"(expected {expected_split!r})"
            )
        expected_commit = compute_lure_commitment(
            pair_id=self.pair_id,
            salt=self.commitment_salt,
            lure_value=self.item_a.lure_value,
            ground_truth_value=self.item_a.ground_truth_value,
        )
        if self.lure_commitment_sha256 != expected_commit:
            raise ValueError(
                f"lure_commitment_sha256 mismatch for {self.pair_id}: "
                f"got {self.lure_commitment_sha256}, expected {expected_commit}"
            )
        return self


def verify_lure_commitment(pair: TwinPairTask) -> bool:
    """Verify that a TwinPairTask's salted lure pre-commitment matches its payload."""
    expected = compute_lure_commitment(
        pair_id=pair.pair_id,
        salt=pair.commitment_salt,
        lure_value=pair.item_a.lure_value,
        ground_truth_value=pair.item_a.ground_truth_value,
    )
    return pair.lure_commitment_sha256 == expected
