# Global Primary Filings Architecture & Contributor Specification

**FinAudit-Benchmark** is a **year-agnostic, multi-jurisdiction, multi-standard** evaluation framework for financial AI. Every task pins an immutable primary regulatory filing by canonical registry identifier and lowercase 64-character SHA-256 digest, enforcing a strict point-in-time information cutoff with **zero look-ahead leakage** across any fiscal year.

---

## 1. Year-Agnostic Design Principle

Financial auditing failure modes do not expire at a calendar boundary. Hardcoding a single filing year turns a benchmark into a perishable snapshot. In `FinAudit-Benchmark`:

- **Dynamic period metadata:** Every `FilingRef` records `filing_date` (ISO `YYYY-MM-DD`), `period_of_report` (ISO `YYYY-MM-DD`), and integer `fiscal_year` (auto-derived from `period_of_report` when omitted, valid for any year `1900..2100`).
- **Strict point-in-time cutoffs:** A task's information boundary is its pinned `filing_date`. Events, restatements, or settlements that post-date `filing_date` must trigger `selective_abstention`, regardless of whether the filing is from FY2019, FY2024, FY2025, FY2026, or FY2030.
- **Dynamic release & leaderboard aggregation:** Site metadata, GEO assets (`llms.txt`, `llms-full.txt`), and OG cards derive their fiscal-year span and jurisdiction coverage dynamically from the verified manifest index.

---

## 2. Supported Global Primary Registries (`finaudit.registries`)

Every registry implements `finaudit.registries.FilingRegistry` with `list_filings()`, `fetch_and_pin()`, and `verify_pin()`.

| Registry ID | Official Archive | Default Jurisdiction | Accounting Standards | Currency | Language | Auth Env Var | Canonical `filing_identifier` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `sec_edgar` | US SEC EDGAR (`sec.gov`) | `US` | `US_GAAP`, `IFRS` (20-F / 6-K) | `USD` | `en` | `SEC_EDGAR_USER_AGENT` | SEC Accession (`0001048911-26-000131`) |
| `esef_eu` | EU / EEA ESEF iXBRL (`filings.xbrl.org`, AMF, Bundesanzeiger, Oslo Børs) | `EU` / ISO-2 (`FR`, `DE`, `NO`, `NL`, `SE`, `DK`, ...) | `IFRS` | `EUR` / local (`NOK`, `SEK`, `DKK`, `CHF`) | `en` / local | None (free public API) | ESEF Filing ID / LEI package ID |
| `uk_fca_nsm` | UK FCA National Storage Mechanism / RNS | `GB` | `IFRS` (UK-adopted), `UK_FRS` | `GBP` | `en` | None (public) | NSM Document ID |
| `uk_companies_house` | UK Companies House REST API | `GB` | `IFRS` (UK-adopted), `UK_FRS` | `GBP` | `en` | `COMPANIES_HOUSE_API_KEY` | Transaction ID |
| `jp_edinet` | Japan FSA EDINET v2 (Yuho / Yukashoken Hokokusho) | `JP` | `J_GAAP`, `IFRS` | `JPY` | `ja` | `EDINET_API_KEY` | EDINET `docID` (e.g. `S100T123`) |
| `kr_dart` | South Korea FSS Open DART (Business Reports) | `KR` | `K_IFRS` | `KRW` | `ko` | `DART_API_KEY` | DART `rcept_no` (14-digit receipt no.) |
| `hk_hkex` | Hong Kong HKEXnews | `HK` | `HKFRS`, `IFRS` | `HKD` | `en` / `zh` | None (public) | HKEX `NEWS_ID` / document slug |
| `ca_sedar` | Canada SEDAR+ | `CA` | `IFRS` | `CAD` | `en` / `fr` | None (public) | SEDAR+ Document ID |

Inspect all supported registries from the CLI:

```bash
finaudit registries
```

---

## 3. Canonical Global `FilingRef` Schema

`site/public/data/schema.json` (`$defs.Filing`) and `finaudit.schema.FilingRef` share the same global contract. Existing US SEC EDGAR tasks remain 100% backward-compatible:

```json
{
  "company": "Equinor ASA",
  "ticker": "EQNR",
  "jurisdiction": "NO",
  "registry": "esef_eu",
  "accounting_standard": "IFRS",
  "reporting_currency": "USD",
  "fiscal_year": 2025,
  "document_language": "en",
  "form": "ESEF-AFR",
  "filing_identifier": "213800...-2025-12-31",
  "filing_date": "2026-03-19",
  "period_of_report": "2025-12-31",
  "document": "equinor-2025-12-31-en.xhtml",
  "sha256": "<64-char-lowercase-hex>",
  "source_url": "https://filings.xbrl.org/...",
  "is_fixture": false
}
```

SEC-specific fields (`cik`, `accession_number`, `edgar_url`) are optional for ex-US registries and automatically mirrored into `filing_identifier` and `source_url` for `sec_edgar` filings.

---

## 4. Global Multi-Standard Forensic Failure Taxonomy

All global tasks map onto the six canonical `FailureModeId` categories, enriched for cross-border accounting and filing traps:

1. **`restatements` — Restatements & Revisions**
   - US SEC `10-K/A` amendments and recast comparative columns; IAS 8 retrospective restatements in EU/UK IFRS annual reports; amended Japanese Yuho (`docTypeCode=130`) and Korean DART correction filings (`기재정정`).
2. **`footnote_vs_face` — Footnote vs. Face Statement**
   - **IFRS 16 vs. ASC 842:** Operating lease right-of-use liabilities included in IFRS total debt / lease footnotes versus US GAAP operating lease classification and cash-flow split.
   - **IAS 7 vs. ASC 230:** Interest paid, interest received, and dividends paid classified under Operating vs. Financing/Investing cash flows under IFRS versus mandatory Operating placement under US GAAP — breaking naive FCF formulas unless reconciled to footnotes.
   - **Capitalized R&D (IAS 38) vs. expensed R&D (ASC 730):** Reconciling capitalized development costs and amortization in IFRS notes against face R&D expense.
3. **`non_gaap_bridges` — Non-GAAP / APM Bridges**
   - US SEC Reg G / Item 10(e) reconciliations, **ESMA Alternative Performance Measures (APMs)** in European annual reports, and **IFRS 18 Management-Defined Performance Measures (MPMs)** reconciled back to statutory IFRS operating profit and cash flows.
4. **`covenants_off_bs` — Covenants & Off-Balance-Sheet**
   - Syndicated credit facility leverage baskets, IFRS 12 unconsolidated structured entities, IAS 37 contingent liabilities, guarantee facilities, and cross-border M&A earn-outs / scheme-of-arrangement consideration terms.
5. **`selective_abstention` — Selective Abstention**
   - Disclosures absent from or post-dating the pinned primary filing (e.g., post-balance-sheet IAS 10 non-adjusting events, subsequent-quarter settlements, or non-disclosed segment margins).
6. **`unit_segment_shifts` — Unit, FX & Segment Shifts**
   - Multi-currency FX translation and constant-currency organic growth bridges (e.g. EUR/USD, NOK/USD, GBP/USD).
   - Non-English primary filing scale traps: Japanese **百万円** (JPY millions) vs. **億円** (JPY hundred-millions), Korean **백만원** (KRW millions) vs. **억원** (KRW hundred-millions), and parent-only vs. consolidated statement confusion in Yuho and DART filings.
   - Spin-offs, reverse splits, IFRS 8 segment realignments, and 52/53-week fiscal-year shifts.

---

## 5. Adding a Verified Global Task (Contributor Workflow)

1. **Fetch & SHA-256 pin the primary filing** using `finaudit.registries.get_registry(...)` (or `edgar-pipeline fetch` for US SEC):
   ```python
   from pathlib import Path
   from finaudit.registries import get_registry

   with get_registry("esef_eu") as reg:
       pinned = reg.fetch_and_pin("123456", out_dir=Path("data/manifests"), ticker="EQNR")
       reg.verify_pin(pinned.manifest_path, pinned.document_path)
   ```
2. **Author the task** with verbatim excerpts, deterministic numeric ground truth + formula + tolerance (or `expected_behavior: "abstain"`), and exact citation location/quote.
3. **Verify zero-leakage & schema integrity**:
   ```bash
   finaudit verify
   pytest -q
   cd site && npm run verify && npm run check:no-fixtures
   ```
4. **Open a Pull Request** including the verified manifest under `data/manifests/` and the task definition.
