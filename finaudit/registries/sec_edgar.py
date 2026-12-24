"""SEC EDGAR global registry adapter (US GAAP & Foreign Private Issuer IFRS 20-F/6-K)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from edgar_pipeline.models import normalize_accession, normalize_cik
from edgar_pipeline.sec_client import SecEdgarClient
from finaudit.registries.base import FilingRegistry, PinnedFiling, RegistryNotFoundError
from finaudit.schema import AccountingStandard, RegistryId


class SecEdgarRegistry(FilingRegistry):
    registry_id = RegistryId.SEC_EDGAR
    display_name = "US SEC EDGAR"
    default_jurisdiction = "US"
    default_standard = AccountingStandard.US_GAAP
    default_currency = "USD"
    default_language = "en"
    auth_env_var = "SEC_EDGAR_USER_AGENT"
    official_base_url = "https://www.sec.gov/Archives/edgar/data"

    def __init__(self, *, sec_client: SecEdgarClient | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._sec_client = sec_client

    def _get_sec_client(self, out_dir: Path) -> SecEdgarClient:
        if self._sec_client is not None:
            return self._sec_client
        return SecEdgarClient(cache_dir=out_dir)

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        client = self._sec_client or SecEdgarClient()
        rows = client.list_filings(
            cik=normalize_cik(entity_id),
            form_types=[form_type] if form_type else None,
            year_min=fiscal_year_min,
            year_max=fiscal_year_max,
            limit=limit,
        )
        return [
            {
                "registry": self.registry_id.value,
                "entity_identifier": normalize_cik(entity_id),
                "filing_identifier": r["accession_number"],
                "form_type": r["form"],
                "filing_date": r["filing_date"],
                "period_of_report": r.get("report_date") or r["filing_date"],
                "fiscal_year": int((r.get("report_date") or r["filing_date"])[:4]),
                "primary_document": r["primary_document"],
            }
            for r in rows
        ]

    def fetch_and_pin(
        self,
        filing_identifier: str,
        *,
        out_dir: Path,
        cik: str,
        ticker: str = "UNKNOWN",
        jurisdiction: str = "US",
        accounting_standard: AccountingStandard | None = None,
        reporting_currency: str = "USD",
        **kwargs: Any,
    ) -> PinnedFiling:
        sec = self._get_sec_client(out_dir)
        acc = normalize_accession(filing_identifier)
        norm_cik = normalize_cik(cik)
        manifest = sec.fetch_filing_by_accession(cik=norm_cik, accession_number=acc)
        if manifest is None:
            raise RegistryNotFoundError(f"SEC filing {acc} not found for CIK {norm_cik}")
        raw_path = sec.filing_path(norm_cik, acc, manifest.primary_document)
        raw_bytes = raw_path.read_bytes()
        period = manifest.report_date or manifest.filing_date
        std = accounting_standard or (
            AccountingStandard.IFRS
            if manifest.form_type.upper().startswith(("20-F", "6-K"))
            else AccountingStandard.US_GAAP
        )
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=raw_bytes,
            manifest_fields={
                "jurisdiction": jurisdiction,
                "accounting_standard": std,
                "reporting_currency": reporting_currency,
                "document_language": "en",
                "fiscal_year": int(period[:4]),
                "company_name": manifest.company_name or ticker,
                "ticker": (manifest.ticker or ticker).upper(),
                "entity_identifier": norm_cik,
                "filing_identifier": acc,
                "form_type": manifest.form_type,
                "filing_date": manifest.filing_date,
                "period_of_report": period,
                "primary_document": manifest.primary_document,
                "source_url": manifest.source_url,
            },
        )
