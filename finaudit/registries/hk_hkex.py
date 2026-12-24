"""Hong Kong HKEXnews primary filing registry adapter (HKFRS / IFRS)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from finaudit.registries.base import FilingRegistry, PinnedFiling, RegistryNotFoundError
from finaudit.schema import AccountingStandard, RegistryId

HKEX_BASE = "https://www1.hkexnews.hk"


class HkHkexRegistry(FilingRegistry):
    """Hong Kong HKEXnews primary regulatory archive adapter (Annual & Interim Reports)."""

    registry_id = RegistryId.HK_HKEX
    display_name = "Hong Kong HKEXnews"
    default_jurisdiction = "HK"
    default_standard = AccountingStandard.HKFRS
    default_currency = "HKD"
    default_language = "en"
    auth_env_var = None
    official_base_url = HKEX_BASE

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Query HKEXnews title search JSON endpoint for a stockId or 5-digit stock code."""
        resp = self._client.get(
            f"{HKEX_BASE}/search/titleSearchServlet.do",
            params={
                "sortDir": 0,
                "sortByOptions": "DateTime",
                "category": 0,
                "market": "SEHK",
                "stockId": entity_id.strip(),
                "rowRange": max(1, min(limit, 100)),
                "lang": "E",
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        rows = payload.get("result", [])
        if isinstance(rows, str):
            import json
            rows = json.loads(rows)
        out: list[dict[str, Any]] = []
        for row in rows:
            raw_dt = str(row.get("DATE_TIME") or "")
            # Format: DD/MM/YYYY HH:MM
            parts = raw_dt.split(" ")[0].split("/")
            filing_date = (
                f"{parts[2]}-{parts[1].zfill(2)}-{parts[0].zfill(2)}"
                if len(parts) == 3
                else raw_dt[:10]
            )
            fy = int(filing_date[:4]) if len(filing_date) >= 4 and filing_date[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            title = str(row.get("TITLE") or "")
            if form_type and form_type.lower() not in title.lower():
                continue
            link = str(row.get("FILE_LINK") or "")
            if link.startswith("/"):
                link = f"{HKEX_BASE}{link}"
            out.append(
                {
                    "registry": self.registry_id.value,
                    "entity_identifier": str(row.get("STOCK_CODE") or entity_id.strip()),
                    "filing_identifier": str(row.get("NEWS_ID") or link.rstrip("/").split("/")[-1]),
                    "company_name": str(row.get("STOCK_NAME") or entity_id),
                    "form_type": title or "Annual Report",
                    "filing_date": filing_date,
                    "period_of_report": filing_date,
                    "fiscal_year": fy,
                    "source_url": link,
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
        form_type: str = "Annual Report",
        accounting_standard: AccountingStandard = AccountingStandard.HKFRS,
        reporting_currency: str = "HKD",
        document_language: str = "en",
        **kwargs: Any,
    ) -> PinnedFiling:
        doc_resp = self._client.get(source_url)
        if doc_resp.status_code == 404:
            raise RegistryNotFoundError(f"HKEXnews document not found at {source_url}")
        doc_resp.raise_for_status()
        doc_name = source_url.rstrip("/").split("/")[-1] or f"hkex-{filing_identifier}.pdf"
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=doc_resp.content,
            manifest_fields={
                "jurisdiction": "HK",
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
