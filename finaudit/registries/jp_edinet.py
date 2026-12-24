"""Japan FSA EDINET v2 primary filing registry adapter (Yuho / J-GAAP & IFRS)."""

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

EDINET_API_BASE = "https://api.edinet-fsa.go.jp/api/v2"

# Canonical EDINET docTypeCode labels
EDINET_DOC_TYPES: dict[str, str] = {
    "120": "Yuho (Annual Securities Report)",
    "130": "Amended Yuho",
    "140": "Quarterly Report",
    "160": "Semi-Annual Report",
}


class JpEdinetRegistry(FilingRegistry):
    """Japan FSA EDINET v2 API adapter (uses EDINET_API_KEY env var when present)."""

    registry_id = RegistryId.JP_EDINET
    display_name = "Japan FSA EDINET"
    default_jurisdiction = "JP"
    default_standard = AccountingStandard.J_GAAP
    default_currency = "JPY"
    default_language = "ja"
    auth_env_var = "EDINET_API_KEY"
    official_base_url = EDINET_API_BASE

    def __init__(self, *, api_key: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._api_key = api_key if api_key is not None else os.environ.get("EDINET_API_KEY")

    def _require_key(self) -> str:
        if not self._api_key:
            raise RegistryAuthError(
                "Japan EDINET v2 API requires EDINET_API_KEY (Subscription-Key from disclosure2.edinet-fsa.go.jp)."
            )
        return self._api_key

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
        filing_date: str | None = None,
    ) -> list[dict[str, Any]]:
        """List EDINET filings for an EDINET code (e.g. E02144) or 4-digit TSE secCode on a date."""
        if not filing_date:
            raise ValueError("EDINET v2 /documents.json requires filing_date='YYYY-MM-DD'")
        resp = self._client.get(
            f"{EDINET_API_BASE}/documents.json",
            params={"date": filing_date, "type": 2, "Subscription-Key": self._require_key()},
        )
        resp.raise_for_status()
        target = entity_id.strip().upper()
        out: list[dict[str, Any]] = []
        for row in resp.json().get("results", []):
            edinet_code = str(row.get("edinetCode") or "").upper()
            sec_code = str(row.get("secCode") or "").upper()
            if target and target not in {edinet_code, sec_code, sec_code[:4]}:
                continue
            doc_code = str(row.get("docTypeCode") or "")
            if form_type and doc_code != form_type:
                continue
            period_end = str(row.get("periodEnd") or filing_date)[:10]
            fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            out.append(
                {
                    "registry": self.registry_id.value,
                    "entity_identifier": edinet_code or sec_code,
                    "filing_identifier": str(row.get("docID")),
                    "company_name": str(row.get("filerName") or target),
                    "form_type": EDINET_DOC_TYPES.get(doc_code, doc_code or "Yuho"),
                    "filing_date": str(row.get("submitDateTime") or filing_date)[:10],
                    "period_of_report": period_end,
                    "fiscal_year": fy,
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
        company_name: str,
        ticker: str,
        entity_identifier: str,
        filing_date: str,
        period_of_report: str,
        form_type: str = "Yuho",
        accounting_standard: AccountingStandard = AccountingStandard.J_GAAP,
        reporting_currency: str = "JPY",
        document_language: str = "ja",
        doc_download_type: int = 1,
        **kwargs: Any,
    ) -> PinnedFiling:
        """Fetch raw EDINET document bytes (type=1 XBRL zip, type=2 PDF, type=5 CSV zip) and SHA-256 pin."""
        url = f"{EDINET_API_BASE}/documents/{filing_identifier}"
        resp = self._client.get(
            url,
            params={"type": doc_download_type, "Subscription-Key": self._require_key()},
        )
        if resp.status_code == 404:
            raise RegistryNotFoundError(f"EDINET docID {filing_identifier!r} not found")
        resp.raise_for_status()
        ext = "pdf" if doc_download_type == 2 else "zip"
        public_url = f"{EDINET_API_BASE}/documents/{filing_identifier}?type={doc_download_type}"
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=resp.content,
            manifest_fields={
                "jurisdiction": "JP",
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
                "primary_document": f"{filing_identifier}.{ext}",
                "source_url": public_url,
                "extra": {"edinet_download_type": doc_download_type},
            },
        )
