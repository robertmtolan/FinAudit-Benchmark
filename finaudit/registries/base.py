"""Abstract global primary-filing registry interface and universal SHA-256 manifest."""

from __future__ import annotations

import hashlib
import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, Field, field_validator

from finaudit.schema import AccountingStandard, FilingRef, RegistryId

DEFAULT_USER_AGENT = "FinAudit-Benchmark/1.0 (+https://finaudit.roberttolan.com)"
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class RegistryError(RuntimeError):
    """Base error for global primary-filing registry operations."""


class RegistryAuthError(RegistryError):
    """Raised when a registry requires an API key that is not configured."""


class RegistryNotFoundError(RegistryError):
    """Raised when an issuer or filing identifier cannot be found in a registry."""


class RegistryIntegrityError(RegistryError):
    """Raised when pinned bytes do not match their recorded SHA-256 digest."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def safe_filename(value: str) -> str:
    cleaned = _SAFE_FILENAME_RE.sub("_", value.strip()).strip("._")
    return cleaned or "filing"


class GlobalFilingManifest(BaseModel):
    """Year-agnostic, jurisdiction-agnostic immutable primary filing manifest."""

    registry: RegistryId
    jurisdiction: str
    accounting_standard: AccountingStandard
    reporting_currency: str
    document_language: str
    fiscal_year: int
    company_name: str
    ticker: str
    entity_identifier: str
    filing_identifier: str
    form_type: str
    filing_date: str
    period_of_report: str
    primary_document: str
    source_url: str
    fetched_at_utc: str
    byte_length: int
    sha256: str
    extra: dict[str, Any] = Field(default_factory=dict)

    @field_validator("sha256")
    @classmethod
    def _v_sha256(cls, v: str) -> str:
        v = v.strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", v):
            raise ValueError(f"Invalid SHA-256 digest: {v!r}")
        return v

    @field_validator("fiscal_year")
    @classmethod
    def _v_fy(cls, v: int) -> int:
        if not (1900 <= v <= 2100):
            raise ValueError(f"fiscal_year out of range: {v}")
        return v

    def to_filing_ref(self, *, is_fixture: bool = False) -> FilingRef:
        kwargs: dict[str, Any] = {
            "company": self.company_name,
            "ticker": self.ticker.upper(),
            "form": self.form_type,
            "filing_date": self.filing_date,
            "period_of_report": self.period_of_report,
            "document": self.primary_document,
            "sha256": self.sha256,
            "jurisdiction": self.jurisdiction,
            "registry": self.registry,
            "accounting_standard": self.accounting_standard,
            "reporting_currency": self.reporting_currency,
            "fiscal_year": self.fiscal_year,
            "document_language": self.document_language,
            "filing_identifier": self.filing_identifier,
            "source_url": self.source_url,
            "is_fixture": is_fixture,
        }
        if self.registry == RegistryId.SEC_EDGAR:
            kwargs["cik"] = self.entity_identifier
            kwargs["accession_number"] = self.filing_identifier
            kwargs["edgar_url"] = self.source_url
        return FilingRef(**kwargs)


@dataclass(frozen=True)
class PinnedFiling:
    manifest: GlobalFilingManifest
    document_path: Path
    manifest_path: Path


class FilingRegistry(ABC):
    """Uniform interface for fetching, SHA-256 pinning, and verifying global primary filings."""

    registry_id: RegistryId
    display_name: str
    default_jurisdiction: str
    default_standard: AccountingStandard
    default_currency: str
    default_language: str
    auth_env_var: str | None = None
    official_base_url: str = ""

    def __init__(
        self,
        *,
        client: httpx.Client | None = None,
        timeout_s: float = 30.0,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(
            timeout=timeout_s,
            follow_redirects=True,
            headers={"User-Agent": user_agent},
        )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "FilingRegistry":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    @abstractmethod
    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """List primary filings for an entity across any fiscal-year span."""

    @abstractmethod
    def fetch_and_pin(
        self,
        filing_identifier: str,
        *,
        out_dir: Path,
        **kwargs: Any,
    ) -> PinnedFiling:
        """Fetch raw filing bytes from the official registry and write a SHA-256 manifest."""

    def write_pin(
        self,
        *,
        out_dir: Path,
        raw_bytes: bytes,
        manifest_fields: dict[str, Any],
    ) -> PinnedFiling:
        out_dir.mkdir(parents=True, exist_ok=True)
        digest = sha256_bytes(raw_bytes)
        fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest = GlobalFilingManifest(
            registry=self.registry_id,
            byte_length=len(raw_bytes),
            sha256=digest,
            fetched_at_utc=fetched_at,
            **manifest_fields,
        )
        stem = safe_filename(f"{manifest.registry.value}_{manifest.ticker}_{manifest.filing_identifier}")
        doc_name = safe_filename(manifest.primary_document)
        doc_path = out_dir / f"{stem}__{doc_name}"
        manifest_path = out_dir / f"{stem}.manifest.json"
        doc_path.write_bytes(raw_bytes)
        manifest_path.write_text(
            json.dumps(manifest.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return PinnedFiling(manifest=manifest, document_path=doc_path, manifest_path=manifest_path)

    @staticmethod
    def verify_pin(manifest_path: Path, document_path: Path | None = None) -> GlobalFilingManifest:
        """Re-hash pinned bytes on disk and verify exact byte_length and SHA-256 match."""
        manifest = GlobalFilingManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        if document_path is None:
            stem = manifest_path.name.removesuffix(".manifest.json")
            candidate = manifest_path.parent / f"{stem}__{safe_filename(manifest.primary_document)}"
            if candidate.exists():
                document_path = candidate
            else:
                document_path = manifest_path.parent / manifest.primary_document
        if not document_path.exists():
            raise RegistryIntegrityError(f"Pinned document missing: {document_path}")
        actual_bytes = document_path.stat().st_size
        if actual_bytes != manifest.byte_length:
            raise RegistryIntegrityError(
                f"Byte length mismatch for {document_path}: expected {manifest.byte_length}, got {actual_bytes}"
            )
        actual_sha = sha256_file(document_path)
        if actual_sha != manifest.sha256:
            raise RegistryIntegrityError(
                f"SHA-256 mismatch for {document_path}: expected {manifest.sha256}, got {actual_sha}"
            )
        return manifest

    @staticmethod
    def _within_year_bounds(
        year: int | None,
        fiscal_year_min: int | None,
        fiscal_year_max: int | None,
    ) -> bool:
        if year is None:
            return True
        if fiscal_year_min is not None and year < fiscal_year_min:
            return False
        if fiscal_year_max is not None and year > fiscal_year_max:
            return False
        return True
