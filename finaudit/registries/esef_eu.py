"""European Union & EEA ESEF iXBRL registry adapter via filings.xbrl.org (free, no API key)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from finaudit.registries.base import FilingRegistry, PinnedFiling, RegistryNotFoundError
from finaudit.schema import AccountingStandard, RegistryId

ESEF_API_BASE = "https://filings.xbrl.org/api"
ESEF_PUBLIC_BASE = "https://filings.xbrl.org"

_COUNTRY_CURRENCY: dict[str, str] = {
    "NO": "NOK",
    "SE": "SEK",
    "DK": "DKK",
    "CH": "CHF",
    "GB": "GBP",
    "PL": "PLN",
    "CZ": "CZK",
    "HU": "HUF",
    "IS": "ISK",
}


class EsefEuRegistry(FilingRegistry):
    """Official ESEF iXBRL public archive (EU/EEA IFRS annual reports, AMF/Bundesanzeiger/Oslo Børs)."""

    registry_id = RegistryId.ESEF_EU
    display_name = "EU / EEA ESEF iXBRL (filings.xbrl.org)"
    default_jurisdiction = "EU"
    default_standard = AccountingStandard.IFRS
    default_currency = "EUR"
    default_language = "en"
    auth_env_var = None
    official_base_url = ESEF_PUBLIC_BASE

    def list_filings(
        self,
        entity_id: str,
        *,
        form_type: str | None = None,
        fiscal_year_min: int | None = None,
        fiscal_year_max: int | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """List ESEF filings by 20-char LEI (or 2-letter ISO country code)."""
        params: dict[str, Any] = {"page[size]": max(1, min(limit, 100)), "include": "entity"}
        cleaned = entity_id.strip().upper()
        if len(cleaned) == 2:
            params["filter[country]"] = cleaned
        else:
            params["filter[entity.identifier]"] = cleaned

        resp = self._client.get(f"{ESEF_API_BASE}/filings", params=params)
        resp.raise_for_status()
        payload = resp.json()

        entities: dict[str, dict[str, Any]] = {}
        for inc in payload.get("included", []):
            if inc.get("type") == "entity":
                entities[str(inc.get("id"))] = inc.get("attributes", {})

        out: list[dict[str, Any]] = []
        for item in payload.get("data", []):
            attrs = item.get("attributes", {})
            period_end = str(attrs.get("period_end") or "")[:10]
            date_added = str(attrs.get("date_added") or period_end)[:10]
            fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else None
            if not self._within_year_bounds(fy, fiscal_year_min, fiscal_year_max):
                continue
            ent_rel = item.get("relationships", {}).get("entity", {}).get("data") or {}
            ent_attrs = entities.get(str(ent_rel.get("id", "")), {})
            country = str(attrs.get("country") or self.default_jurisdiction).upper()
            report_url = attrs.get("report_url") or attrs.get("package_url") or ""
            if report_url.startswith("/"):
                report_url = f"{ESEF_PUBLIC_BASE}{report_url}"
            out.append(
                {
                    "registry": self.registry_id.value,
                    "filing_identifier": str(item.get("id")),
                    "entity_identifier": str(ent_attrs.get("identifier") or cleaned),
                    "company_name": str(ent_attrs.get("name") or cleaned),
                    "jurisdiction": country if len(country) == 2 else "EU",
                    "form_type": form_type or "ESEF-AFR",
                    "filing_date": date_added or period_end,
                    "period_of_report": period_end or date_added,
                    "fiscal_year": fy,
                    "reporting_currency": _COUNTRY_CURRENCY.get(country, "EUR"),
                    "source_url": report_url,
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
        ticker: str = "UNKNOWN",
        reporting_currency: str | None = None,
        document_language: str = "en",
        prefer_package: bool = False,
        **kwargs: Any,
    ) -> PinnedFiling:
        meta_resp = self._client.get(
            f"{ESEF_API_BASE}/filings/{filing_identifier}",
            params={"include": "entity"},
        )
        if meta_resp.status_code == 404:
            raise RegistryNotFoundError(f"ESEF filing {filing_identifier!r} not found")
        meta_resp.raise_for_status()
        payload = meta_resp.json()
        data = payload.get("data") or {}
        attrs = data.get("attributes") or {}

        ent_attrs: dict[str, Any] = {}
        for inc in payload.get("included", []):
            if inc.get("type") == "entity":
                ent_attrs = inc.get("attributes") or {}
                break

        rel_url = (
            attrs.get("package_url") if prefer_package else (attrs.get("report_url") or attrs.get("package_url"))
        )
        if not rel_url:
            raise RegistryNotFoundError(f"ESEF filing {filing_identifier!r} has no downloadable report_url/package_url")
        source_url = f"{ESEF_PUBLIC_BASE}{rel_url}" if str(rel_url).startswith("/") else str(rel_url)

        doc_resp = self._client.get(source_url)
        doc_resp.raise_for_status()
        raw_bytes = doc_resp.content

        country = str(attrs.get("country") or "EU").upper()
        jurisdiction = country if len(country) == 2 else "EU"
        period_end = str(attrs.get("period_end") or "")[:10]
        filing_date = str(attrs.get("date_added") or period_end)[:10]
        fy = int(period_end[:4]) if len(period_end) >= 4 and period_end[:4].isdigit() else int(filing_date[:4])
        primary_doc = source_url.rstrip("/").split("/")[-1] or f"esef-{filing_identifier}.xhtml"

        return self.write_pin(
            out_dir=out_dir,
            raw_bytes=raw_bytes,
            manifest_fields={
                "jurisdiction": jurisdiction,
                "accounting_standard": AccountingStandard.IFRS,
                "reporting_currency": (reporting_currency or _COUNTRY_CURRENCY.get(jurisdiction, "EUR")).upper(),
                "document_language": document_language.lower(),
                "fiscal_year": fy,
                "company_name": str(ent_attrs.get("name") or ticker),
                "ticker": ticker.upper(),
                "entity_identifier": str(ent_attrs.get("identifier") or filing_identifier),
                "filing_identifier": str(filing_identifier),
                "form_type": "ESEF-AFR",
                "filing_date": filing_date,
                "period_of_report": period_end or filing_date,
                "primary_document": primary_doc,
                "source_url": source_url,
                "extra": {"fxo_id": attrs.get("fxo_id"), "country": jurisdiction},
            },
        )
