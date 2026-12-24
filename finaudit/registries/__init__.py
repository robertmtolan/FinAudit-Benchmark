"""Global multi-jurisdiction primary filing registry adapters for FinAudit-Benchmark."""

from __future__ import annotations

from typing import Any

from finaudit.registries.base import (
    FilingRegistry,
    GlobalFilingManifest,
    PinnedFiling,
    RegistryAuthError,
    RegistryError,
    RegistryIntegrityError,
    RegistryNotFoundError,
    sha256_bytes,
    sha256_file,
)
from finaudit.registries.ca_sedar import CaSedarRegistry
from finaudit.registries.esef_eu import EsefEuRegistry
from finaudit.registries.hk_hkex import HkHkexRegistry
from finaudit.registries.jp_edinet import JpEdinetRegistry
from finaudit.registries.kr_dart import KrDartRegistry
from finaudit.registries.sec_edgar import SecEdgarRegistry
from finaudit.registries.uk_filings import UkCompaniesHouseRegistry, UkFcaNsmRegistry
from finaudit.schema import RegistryId

SUPPORTED_REGISTRIES: dict[RegistryId, type[FilingRegistry]] = {
    RegistryId.SEC_EDGAR: SecEdgarRegistry,
    RegistryId.ESEF_EU: EsefEuRegistry,
    RegistryId.UK_FCA_NSM: UkFcaNsmRegistry,
    RegistryId.UK_COMPANIES_HOUSE: UkCompaniesHouseRegistry,
    RegistryId.JP_EDINET: JpEdinetRegistry,
    RegistryId.KR_DART: KrDartRegistry,
    RegistryId.HK_HKEX: HkHkexRegistry,
    RegistryId.CA_SEDAR: CaSedarRegistry,
}


def get_registry(registry_id: RegistryId | str, **kwargs: Any) -> FilingRegistry:
    """Instantiate a primary-filing registry adapter by canonical RegistryId."""
    key = registry_id if isinstance(registry_id, RegistryId) else RegistryId(registry_id)
    cls = SUPPORTED_REGISTRIES[key]
    return cls(**kwargs)


def list_registries() -> list[dict[str, Any]]:
    """Return metadata for every supported global primary-filing registry."""
    rows: list[dict[str, Any]] = []
    for reg_id, cls in SUPPORTED_REGISTRIES.items():
        rows.append(
            {
                "registry": reg_id.value,
                "display_name": cls.display_name,
                "default_jurisdiction": cls.default_jurisdiction,
                "default_standard": cls.default_standard.value,
                "default_currency": cls.default_currency,
                "default_language": cls.default_language,
                "auth_env_var": cls.auth_env_var,
                "official_base_url": cls.official_base_url,
            }
        )
    return rows


__all__ = [
    "CaSedarRegistry",
    "EsefEuRegistry",
    "FilingRegistry",
    "GlobalFilingManifest",
    "HkHkexRegistry",
    "JpEdinetRegistry",
    "KrDartRegistry",
    "PinnedFiling",
    "RegistryAuthError",
    "RegistryError",
    "RegistryIntegrityError",
    "RegistryNotFoundError",
    "SUPPORTED_REGISTRIES",
    "SecEdgarRegistry",
    "UkCompaniesHouseRegistry",
    "UkFcaNsmRegistry",
    "get_registry",
    "list_registries",
    "sha256_bytes",
    "sha256_file",
]
