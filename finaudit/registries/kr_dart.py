"""South Korea FSS Open DART primary filing registry adapter (Business Reports / K-IFRS)."""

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

DART_API_BASE = "https://opendart.fss.or.kr/api"


class KrDartRegistry(FilingRegistry):
    """South Korea FSS Open DART API adapter (uses DART_API_KEY env var when present)."""

    registry_id = RegistryId.KR_DART
    display_name = "South Korea FSS Open DART"
    default_jurisdiction = "KR"
    default_standard = AccountingStandard.K_IFRS
    default_currency = "KRW"
    default_language = "ko"
    auth_env_var = "DART_API_KEY"
    official_base_url = DART_API_BASE

    def __init__(self, *, api_key: str | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self._api_key = api_key if api_key is not None else os.environ.get("DART_API_KEY")

    def _require_key(self) -> str:
        if not self._api_key:
            raise RegistryAuthError(
                "Korea Open DART API requires DART_API_KEY (free key from opendart.fss.or.kr)."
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
    ) -> list[dict[str, Any]]:
        """List DART filings for an 8-digit corp_code across any year range."""
        params: dict[str, Any] = {
            "crtfc_key": self._require_key(),
            "corp_code": entity_id.strip().zfill(8),
            "pblntf_ty": form_type or "A",  # A = Periodic reports (Annual/Semi-Annual/Quarterly)
            "page_count": max(1, min(limit, 100)),
        }
        if fiscal_year_min is not None:
            params["bgn_de"] = f"{fiscal_year_min}0101"
        if fiscal_year_max is not None:
            params["end_de"] = f"{fiscal_year_max}1231"

        resp = self._client.get(f"{DART_API_BASE}/list.json", params=params)
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("status") == "013":
            return []
        out: list[dict[str, Any]] = []
        for row in payload.get("list", []):
            raw_date = str(row.get("rcept_dt") or "")
            filing_date = (
                f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
                if len(raw_date) == 8
                else raw_date
            )
            fy = int(filing_date[:4]) if len(filing_date) >= 4 and filing_date[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            out.append(
                {
                    "registry": self.registry_id.value,
                    "entity_identifier": str(row.get("corp_code") or entity_id.strip()),
                    "filing_identifier": str(row.get("rcept_no")),
                    "company_name": str(row.get("corp_name") or entity_id),
                    "ticker": str(row.get("stock_code") or "UNKNOWN"),
                    "form_type": str(row.get("report_nm") or "Business Report"),
                    "filing_date": filing_date,
                    "period_of_report": filing_date,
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
        form_type: str = "Business Report",
        accounting_standard: AccountingStandard = AccountingStandard.K_IFRS,
        reporting_currency: str = "KRW",
        document_language: str = "ko",
        **kwargs: Any,
    ) -> PinnedFiling:
        """Download DART raw disclosure ZIP (document.xml) by rcept_no and SHA-256 pin."""
        resp = self._client.get(
            f"{DART_API_BASE}/document.xml",
            params={"crtfc_key": self._require_key(), "rcept_no": filing_identifier},
        )
        if resp.status_code == 404:
            raise RegistryNotFoundError(f"DART rcept_no {filing_identifier!r} not found")
        resp.raise_for_status()
        public_url = f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={filing_identifier}"
        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=resp.content,
            manifest_fields={
                "jurisdiction": "KR",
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
                "primary_document": f"{filing_identifier}.zip",
                "source_url": public_url,
            },
        )
