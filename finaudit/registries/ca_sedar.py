"""Canada SEDAR+ primary filing registry adapter (IFRS)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from finaudit.registries.base import FilingRegistry, PinnedFiling, RegistryNotFoundError
from finaudit.schema import AccountingStandard, RegistryId

SEDAR_BASE = "https://www.sedarplus.ca"


class CaSedarRegistry(FilingRegistry):
    """Canada SEDAR+ primary regulatory filing adapter (Annual Financial Statements, MD&A, AIF)."""

    registry_id = RegistryId.CA_SEDAR
    display_name = "Canada SEDAR+"
    default_jurisdiction = "CA"
    default_standard = AccountingStandard.IFRS
    default_currency = "CAD"
    default_language = "en"
    auth_env_var = None
    official_base_url = SEDAR_BASE

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Query a SEDAR+ index endpoint or public profile feed by issuer profile number."""
        resp = self._client.get(
            f"{SEDAR_BASE}/csa-party/records/documents",
            params={"profileNumber": entity_id.strip(), "limit": max(1, min(limit, 100))},
        )
        resp.raise_for_status()
        rows = resp.json().get("results", resp.json().get("documents", []))
        out: list[dict[str, Any]] = []
        for row in rows:
            filing_date = str(row.get("filing_date") or row.get("submissionDate") or "")[:10]
            period_end = str(row.get("period_end") or filing_date)[:10]
            fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            doc_type = str(row.get("document_type") or row.get("form_type") or "Annual Financial Statements")
            if form_type and form_type.lower() not in doc_type.lower():
                continue
            out.append(
                {
                    "registry": self.registry_id.value,
                    "entity_identifier": str(row.get("profile_number") or entity_id.strip()),
                    "filing_identifier": str(row.get("document_id") or row.get("id")),
                    "company_name": str(row.get("issuer_name") or entity_id),
                    "form_type": doc_type,
                    "filing_date": filing_date,
                    "period_of_report": period_end,
                    "fiscal_year": fy,
                    "source_url": str(row.get("download_url") or row.get("url") or ""),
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
        form_type: str = "Annual Financial Statements",
        accounting_standard: AccountingStandard = AccountingStandard.IFRS,
        reporting_currency: str = "CAD",
        document_language: str = "en",
        **kwargs: Any,
    ) -> PinnedFiling:
        doc_resp = self._client.get(source_url)
        if doc_resp.status_code == 404:
            raise RegistryNotFoundError(f"SEDAR+ document not found at {source_url}")
        doc_resp.raise_for_status()
        doc_name = source_url.rstrip("/").split("/")[-1] or f"sedar-{filing_identifier}.pdf"
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=doc_resp.content,
            manifest_fields={
                "jurisdiction": "CA",
                "accounting_standard": accounting_standard,
                "reporting_currency": reporting_currency.upper(),
                "document_language": document_language.lower(),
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
