"""United Kingdom primary filing registry adapters (Companies House & FCA NSM)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from finaudit.registries.base import (
    FilingRegistry,
    PinnedFiling,
    RegistryAuthError,
    RegistryNotFoundError,
)
from finaudit.schema import AccountingStandard, RegistryId

CH_API_BASE = "https://api.company-information.service.gov.uk"
FCA_NSM_BASE = "https://data.fca.org.uk"


class UkCompaniesHouseRegistry(FilingRegistry):
    """UK Companies House REST API adapter (UK-adopted IFRS & FRS 102 accounts)."""

    registry_id = RegistryId.UK_COMPANIES_HOUSE
    display_name = "UK Companies House"
    default_jurisdiction = "GB"
    default_standard = AccountingStandard.IFRS
    default_currency = "GBP"
    default_language = "en"
    auth_env_var = "COMPANIES_HOUSE_API_KEY"
    official_base_url = CH_API_BASE

    def __init__(self, *, api_key: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._api_key = api_key if api_key is not None else os.environ.get("COMPANIES_HOUSE_API_KEY")

    def _auth(self) -> tuple[str, str]:
        if not self._api_key:
            raise RegistryAuthError(
                "UK Companies House API requires COMPANIES_HOUSE_API_KEY (free key from developer.company-information.service.gov.uk)."
            )
        return (self._api_key, "")

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        company_number = entity_id.strip().zfill(8)
        resp = self._client.get(
            f"{CH_API_BASE}/company/{company_number}/filing-history",
            params={"category": "accounts", "items_per_page": max(1, min(limit, 100))},
            auth=self._auth(),
        )
        if resp.status_code == 404:
            raise RegistryNotFoundError(f"UK company {company_number!r} not found")
        resp.raise_for_status()
        out: list[dict[str, Any]] = []
        for item in resp.json().get("items", []):
            filing_date = str(item.get("date") or "")[:10]
            period_end = str(
                (item.get("description_values") or {}).get("made_up_date") or filing_date
            )[:10]
            fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            item_type = str(item.get("type") or "AA")
            if form_type and item_type.upper() != form_type.upper():
                continue
            out.append(
                {
                    "registry": self.registry_id.value,
                    "entity_identifier": company_number,
                    "filing_identifier": str(item.get("transaction_id")),
                    "form_type": item_type,
                    "filing_date": filing_date,
                    "period_of_report": period_end,
                    "fiscal_year": fy,
                    "description": item.get("description"),
                    "document_metadata_url": (item.get("links") or {}).get("document_metadata"),
                }
            )
            if len(out) >= limit:
                break
        return out

    def fetch_and_pin(
        self,
        filing_identifier: str,
        *,
        out_dir: Path,
        company_number: str,
        company_name: str = "UNKNOWN",
        ticker: str = "UNKNOWN",
        accounting_standard: AccountingStandard = AccountingStandard.IFRS,
        reporting_currency: str = "GBP",
        prefer_xhtml: bool = True,
        **kwargs: Any,
    ) -> PinnedFiling:
        norm_num = company_number.strip().zfill(8)
        item_resp = self._client.get(
            f"{CH_API_BASE}/company/{norm_num}/filing-history/{filing_identifier}",
            auth=self._auth(),
        )
        if item_resp.status_code == 404:
            raise RegistryNotFoundError(
                f"Companies House transaction {filing_identifier!r} not found for {norm_num}"
            )
        item_resp.raise_for_status()
        item = item_resp.json()
        meta_url = (item.get("links") or {}).get("document_metadata")
        if not meta_url:
            raise RegistryNotFoundError(f"No document_metadata link for transaction {filing_identifier!r}")

        meta_resp = self._client.get(meta_url, auth=self._auth())
        meta_resp.raise_for_status()
        meta = meta_resp.json()
        resources = meta.get("resources") or {}
        if prefer_xhtml and "application/xhtml+xml" in resources:
            accept = "application/xhtml+xml"
            ext = "xhtml"
        else:
            accept = "application/pdf"
            ext = "pdf"

        content_url = f"{meta_url.rstrip('/')}/content"
        doc_resp = self._client.get(content_url, auth=self._auth(), headers={"Accept": accept})
        doc_resp.raise_for_status()

        filing_date = str(item.get("date") or "")[:10]
        period_end = str((item.get("description_values") or {}).get("made_up_date") or filing_date)[:10]
        fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else int(filing_date[:4])
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=doc_resp.content,
            manifest_fields={
                "jurisdiction": "GB",
                "accounting_standard": accounting_standard,
                "reporting_currency": reporting_currency.upper(),
                "document_language": "en",
                "fiscal_year": fy,
                "company_name": company_name,
                "ticker": ticker.upper(),
                "entity_identifier": norm_num,
                "filing_identifier": filing_identifier,
                "form_type": str(item.get("type") or "AA"),
                "filing_date": filing_date,
                "period_of_report": period_end,
                "primary_document": f"{norm_num}_{filing_identifier}.{ext}",
                "source_url": content_url,
            },
        )


class UkFcaNsmRegistry(FilingRegistry):
    """UK FCA National Storage Mechanism / RNS primary regulatory filing adapter."""

    registry_id = RegistryId.UK_FCA_NSM
    display_name = "UK FCA National Storage Mechanism (NSM)"
    default_jurisdiction = "GB"
    default_standard = AccountingStandard.IFRS
    default_currency = "GBP"
    default_language = "en"
    auth_env_var = None
    official_base_url = FCA_NSM_BASE

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Query FCA NSM public search endpoint by LEI or issuer name."""
        resp = self._client.get(
            f"{FCA_NSM_BASE}/artefacts/NSM",
            params={"q": entity_id.strip(), "size": max(1, min(limit, 100))},
        )
        resp.raise_for_status()
        items = resp.json().get("results", resp.json().get("items", []))
        out: list[dict[str, Any]] = []
        for item in items:
            filing_date = str(item.get("published_date") or item.get("date") or "")[:10]
            period_end = str(item.get("period_end") or filing_date)[:10]
            fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            doc_type = str(item.get("type") or "AFR")
            if form_type and doc_type.upper() != form_type.upper():
                continue
            out.append(
                {
                    "registry": self.registry_id.value,
                    "entity_identifier": str(item.get("lei") or entity_id.strip()),
                    "filing_identifier": str(item.get("id") or item.get("document_id")),
                    "form_type": doc_type,
                    "filing_date": filing_date,
                    "period_of_report": period_end,
                    "fiscal_year": fy,
                    "source_url": str(item.get("download_url") or item.get("url") or ""),
                }
            )
            if len(out) >= limit:
                break
        return out

    def fetch_and_pin(
        self,
        filing_identifier: str,
        *,
        out_dir: Path,
        source_url: str,
        company_name: str,
        ticker: str,
        entity_identifier: str,
        filing_date: str,
        period_of_report: str,
        form_type: str = "AFR",
        primary_document: str | None = None,
        accounting_standard: AccountingStandard = AccountingStandard.IFRS,
        reporting_currency: str = "GBP",
        **kwargs: Any,
    ) -> PinnedFiling:
        doc_resp = self._client.get(source_url)
        if doc_resp.status_code == 404:
            raise RegistryNotFoundError(f"UK FCA NSM filing not found at {source_url}")
        doc_resp.raise_for_status()
        doc_name = primary_document or source_url.rstrip("/").split("/")[-1] or f"nsm-{filing_identifier}.xhtml"
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=doc_resp.content,
            manifest_fields={
                "jurisdiction": "GB",
                "accounting_standard": accounting_standard,
                "reporting_currency": reporting_currency.upper(),
                "document_language": "en",
                "fiscal_year": int(period_of_report[:4]),
                "company_name": company_name,
                "ticker": ticker.upper(),
                "entity_identifier": entity_identifier,
                "filing_identifier": filing_identifier,
                "form_type": form_type,
                "filing_date": filing_date,
                "period_of_report": period_of_report,
                "primary_document": doc_name,
                "source_url": source_url,
            },
        )
