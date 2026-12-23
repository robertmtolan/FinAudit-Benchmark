"""Shared realistic SEC EDGAR HTML, XBRL, and manifest fixtures for tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from edgar_pipeline.models import BenchmarkTask, EvidenceItem, FilingManifest
from edgar_pipeline.sec_client import sha256_bytes

SAMPLE_CIK = "0001999999"
SAMPLE_ACCESSION = "0001999999-26-000010"
PRIOR_ACCESSION = "0001999999-25-000008"
SAMPLE_PRIMARY_DOC = "acme-20251231.htm"
SAMPLE_FILING_DATE = "2026-02-18"
SAMPLE_REPORT_DATE = "2025-12-31"

SAMPLE_10K_HTML = """<!DOCTYPE html>
<html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL">
<head>
  <title>ACME Industrial Holdings Inc. - Form 10-K</title>
  <style>.num { text-align: right; }</style>
  <script>console.log("should never appear in parsed text");</script>
</head>
<body>
  <ix:header>
    <ix:hidden>
      <ix:nonNumeric name="dei:EntityCentralIndexKey">0001999999</ix:nonNumeric>
      SECRET_HIDDEN_IXBRL_TOKEN_SHOULD_NOT_LEAK
    </ix:hidden>
  </ix:header>

  <div style="display: none;">HIDDEN_DIV_SHOULD_NOT_LEAK</div>

  <h1>ACME INDUSTRIAL HOLDINGS, INC.</h1>
  <p>FORM 10-K For the Fiscal Year Ended December 31, 2025</p>

  <div>Item 1A. Risk Factors .... 12</div>
  <div>Item 7. MD&amp;A .... 34</div>
  <div>Item 8. Financial Statements .... 58</div>

  <h2>Item 1A. Risk Factors</h2>
  <p>Our senior secured credit facility subjects us to a maximum consolidated net leverage covenant of 4.50x trailing twelve-month Adjusted EBITDA, tested quarterly.</p>

  <h2>Item 7. Management&#8217;s Discussion and Analysis of Financial Condition and Results of Operations</h2>
  <p>Consolidated revenue increased to $4,250.0 million in fiscal 2025, compared to $3,910.0 million in fiscal 2024. Management evaluates operating performance using Adjusted EBITDA, a non-GAAP financial measure.</p>

  <table>
    <thead>
      <tr>
        <th>Reconciliation of GAAP Net Income to Adjusted EBITDA ($ in millions)</th>
        <th colspan="3">FY 2025</th>
        <th colspan="3">FY 2024</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>GAAP Net Income</td>
        <td>$</td><td>412.5</td><td></td>
        <td>$</td><td>355.0</td><td></td>
      </tr>
      <tr>
        <td>Interest expense, net</td>
        <td></td><td>118.5</td><td></td>
        <td></td><td>122.0</td><td></td>
      </tr>
      <tr>
        <td>Income tax provision</td>
        <td></td><td>104.0</td><td></td>
        <td></td><td>89.0</td><td></td>
      </tr>
      <tr>
        <td>Depreciation and amortization</td>
        <td></td><td>165.0</td><td></td>
        <td></td><td>154.0</td><td></td>
      </tr>
      <tr>
        <td>Stock-based compensation expense</td>
        <td></td><td>50.0</td><td></td>
        <td></td><td>40.0</td><td></td>
      </tr>
      <tr>
        <td>Restructuring &amp; severance charges</td>
        <td></td><td>(10.0</td><td>)</td>
        <td></td><td>15.0</td><td></td>
      </tr>
      <tr>
        <td>Adjusted EBITDA</td>
        <td>$</td><td><ix:nonFraction name="acme:AdjustedEBITDA" scale="6">840.0</ix:nonFraction></td><td></td>
        <td>$</td><td>775.0</td><td></td>
      </tr>
    </tbody>
  </table>

  <h2>Item 8. Financial Statements and Supplementary Data</h2>
  <p>Consolidated Balance Sheets as of December 31, 2025 and December 31, 2024 (in millions, except share and per-share data).</p>

  <table>
    <thead>
      <tr>
        <th>Balance Sheet Line Item</th>
        <th>Dec 31, 2025</th>
        <th>Dec 31, 2024</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Cash and cash equivalents (unrestricted)</td>
        <td>$620.0</td>
        <td>$510.0</td>
      </tr>
      <tr>
        <td>Long-term debt, net</td>
        <td>$2,480.0</td>
        <td>$2,610.0</td>
      </tr>
      <tr>
        <td>Operating lease liabilities, noncurrent</td>
        <td>$240.0</td>
        <td>$225.0</td>
      </tr>
    </tbody>
  </table>

  <h3>Note 12 &#8212; Long-Term Debt and Credit Facilities</h3>
  <p>As of December 31, 2025, total principal long-term debt was $2,480.0 million, operating lease liabilities included in Consolidated Debt totaled $240.0 million, and unrestricted cash and cash equivalents were $620.0 million. Under Section 7.11 of the 2024 Credit Agreement, the maximum permitted Consolidated Net Leverage Ratio is 4.50x.</p>
  <p>In fiscal 2025, the Company revised previously reported fiscal 2024 diluted earnings per share from $2.85 to $2.73 to reflect the retrospective adoption of the updated segment allocation standard.</p>
</body>
</html>
"""


def build_sample_submissions() -> dict[str, Any]:
    return {
        "cik": str(int(SAMPLE_CIK)),
        "entityType": "operating",
        "name": "ACME INDUSTRIAL HOLDINGS, INC.",
        "tickers": ["ACME"],
        "exchanges": ["NYSE"],
        "filings": {
            "recent": {
                "accessionNumber": [SAMPLE_ACCESSION, PRIOR_ACCESSION],
                "filingDate": [SAMPLE_FILING_DATE, "2025-02-20"],
                "reportDate": [SAMPLE_REPORT_DATE, "2024-12-31"],
                "form": ["10-K", "10-K"],
                "primaryDocument": [SAMPLE_PRIMARY_DOC, "acme-20241231.htm"],
            },
            "files": [],
        },
    }


def build_sample_companyfacts() -> dict[str, Any]:
    return {
        "cik": int(SAMPLE_CIK),
        "entityName": "ACME INDUSTRIAL HOLDINGS, INC.",
        "facts": {
            "us-gaap": {
                "LongTermDebtNoncurrent": {
                    "label": "Long-Term Debt, Noncurrent",
                    "description": "Carrying value of long-term debt excluding current portion.",
                    "units": {
                        "USD": [
                            {
                                "end": "2025-12-31",
                                "val": 2480000000,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                                "frame": "CY2025Q4I",
                            },
                            {
                                "end": "2024-12-31",
                                "val": 2610000000,
                                "accn": PRIOR_ACCESSION,
                                "fy": 2024,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-02-20",
                                "frame": "CY2024Q4I",
                            },
                        ]
                    },
                },
                "EarningsPerShareDiluted": {
                    "label": "Earnings Per Share, Diluted",
                    "description": "Diluted EPS for the reporting period.",
                    "units": {
                        "USD/shares": [
                            {
                                "start": "2024-01-01",
                                "end": "2024-12-31",
                                "val": 2.85,
                                "accn": PRIOR_ACCESSION,
                                "fy": 2024,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-02-20",
                                "frame": "CY2024",
                            },
                            {
                                "start": "2024-01-01",
                                "end": "2024-12-31",
                                "val": 2.73,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                            },
                            {
                                "start": "2025-01-01",
                                "end": "2025-12-31",
                                "val": 3.28,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                                "frame": "CY2025",
                            },
                        ]
                    },
                },
                "Revenues": {
                    "label": "Revenues",
                    "description": "Total consolidated revenues.",
                    "units": {
                        "USD": [
                            {
                                "start": "2024-01-01",
                                "end": "2024-12-31",
                                "val": 3950000000,
                                "accn": PRIOR_ACCESSION,
                                "fy": 2024,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2025-02-20",
                            },
                            {
                                "start": "2024-01-01",
                                "end": "2024-12-31",
                                "val": 3910000000,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                            },
                            {
                                "start": "2025-01-01",
                                "end": "2025-12-31",
                                "val": 4250000000,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                            },
                            # Also include Q4-only duration ending same date to test ambiguity detection.
                            {
                                "start": "2025-10-01",
                                "end": "2025-12-31",
                                "val": 1120000000,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "Q4",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                            },
                        ]
                    },
                },
            },
            "dei": {
                "EntityCommonStockSharesOutstanding": {
                    "label": "Entity Common Stock, Shares Outstanding",
                    "units": {
                        "shares": [
                            {
                                "end": "2026-02-10",
                                "val": 125000000,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                            }
                        ]
                    },
                }
            },
            "acme": {
                "CovenantMaxLeverageRatio": {
                    "label": "Maximum Consolidated Net Leverage Ratio",
                    "units": {
                        "pure": [
                            {
                                "end": "2025-12-31",
                                "val": 4.5,
                                "accn": SAMPLE_ACCESSION,
                                "fy": 2025,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": SAMPLE_FILING_DATE,
                            }
                        ]
                    },
                }
            },
        },
    }


@pytest.fixture()
def pinned_filing_env(tmp_path: Path) -> dict[str, Any]:
    """Create a complete pinned filing directory under tmp_path/data/filings/<cik>/<acc>/."""
    data_dir = tmp_path / "data" / "filings"
    fdir = data_dir / SAMPLE_CIK / SAMPLE_ACCESSION
    fdir.mkdir(parents=True, exist_ok=True)

    html_bytes = SAMPLE_10K_HTML.encode("utf-8")
    doc_path = fdir / SAMPLE_PRIMARY_DOC
    doc_path.write_bytes(html_bytes)

    cf_bytes = json.dumps(build_sample_companyfacts(), indent=2, sort_keys=True).encode("utf-8")
    cf_path = fdir / "companyfacts.json"
    cf_path.write_bytes(cf_bytes)

    manifest = FilingManifest(
        cik=SAMPLE_CIK,
        ticker="ACME",
        company_name="ACME INDUSTRIAL HOLDINGS, INC.",
        form_type="10-K",
        filing_date=SAMPLE_FILING_DATE,
        report_date=SAMPLE_REPORT_DATE,
        accession_number=SAMPLE_ACCESSION,
        primary_document=SAMPLE_PRIMARY_DOC,
        source_url=(
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{int(SAMPLE_CIK)}/{SAMPLE_ACCESSION.replace('-', '')}/{SAMPLE_PRIMARY_DOC}"
        ),
        sha256=sha256_bytes(html_bytes),
        byte_length=len(html_bytes),
        fetched_at_utc="2026-02-19T00:00:00Z",
        companyfacts_sha256=sha256_bytes(cf_bytes),
    )
    (fdir / "manifest.json").write_text(
        json.dumps(manifest.model_dump(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    return {
        "data_dir": data_dir,
        "filing_dir": fdir,
        "doc_path": doc_path,
        "companyfacts_path": cf_path,
        "manifest": manifest,
        "html_bytes": html_bytes,
    }


@pytest.fixture()
def sample_valid_tasks() -> list[BenchmarkTask]:
    """Return two verified multi-step financial audit tasks anchored to the pinned fixture."""
    # Task 1: Adjusted Net Leverage & Covenant Headroom
    # Consolidated Net Debt = 2480.0 + 240.0 - 620.0 = 2100.0
    # Adjusted EBITDA = 840.0
    # Net Leverage = 2100.0 / 840.0 = 2.5
    # Covenant Headroom = 4.50 - 2.5 = 2.0
    t1 = BenchmarkTask(
        task_id="FINAUDIT-2026-ACME-001",
        version="1.0",
        category="covenant_headroom",
        split="public_dev",
        difficulty="hard",
        cik=SAMPLE_CIK,
        ticker="ACME",
        company_name="ACME INDUSTRIAL HOLDINGS, INC.",
        form_type="10-K",
        filing_date=SAMPLE_FILING_DATE,
        accession_number=SAMPLE_ACCESSION,
        question=(
            "Compute ACME Industrial Holdings' Consolidated Net Leverage covenant headroom (in turns) "
            "as of December 31, 2025 under Section 7.11 of the 2024 Credit Agreement."
        ),
        expected_unit="ratio",
        variables={
            "max_leverage": 4.50,
            "long_term_debt": 2480.0,
            "lease_liabilities": 240.0,
            "unrestricted_cash": 620.0,
            "adjusted_ebitda": 840.0,
        },
        formula="max_leverage - ((long_term_debt + lease_liabilities - unrestricted_cash) / adjusted_ebitda)",
        ground_truth_value=2.0,
        tolerance=1e-6,
        evidence=[
            EvidenceItem(
                source_type="html_quote",
                verbatim_quote=(
                    "As of December 31, 2025, total principal long-term debt was $2,480.0 million, "
                    "operating lease liabilities included in Consolidated Debt totaled $240.0 million, "
                    "and unrestricted cash and cash equivalents were $620.0 million."
                ),
                section_hint="NOTE_12",
                footnote_number="12",
                xbrl_concept="us-gaap:LongTermDebtNoncurrent",
                xbrl_period_end="2025-12-31",
                xbrl_unit="USD",
                expected_value=2480000000.0,
            ),
            EvidenceItem(
                source_type="html_quote",
                verbatim_quote=(
                    "Under Section 7.11 of the 2024 Credit Agreement, the maximum permitted "
                    "Consolidated Net Leverage Ratio is 4.50x."
                ),
                section_hint="NOTE_12",
                footnote_number="12",
                xbrl_concept="acme:CovenantMaxLeverageRatio",
                xbrl_period_end="2025-12-31",
                xbrl_unit="pure",
                expected_value=4.5,
            ),
        ],
    )

    # Task 2: Restated EPS Delta
    # 2.73 - 2.85 = -0.12
    t2 = BenchmarkTask(
        task_id="FINAUDIT-2026-ACME-002",
        version="1.0",
        category="restated_eps",
        split="private_eval",
        difficulty="frontier",
        cik=SAMPLE_CIK,
        ticker="ACME",
        company_name="ACME INDUSTRIAL HOLDINGS, INC.",
        form_type="10-K",
        filing_date=SAMPLE_FILING_DATE,
        accession_number=SAMPLE_ACCESSION,
        question=(
            "What is the dollar-per-share revision delta between ACME's restated FY 2024 diluted EPS "
            "and its originally reported FY 2024 diluted EPS?"
        ),
        expected_unit="USD_per_share",
        variables={"restated_eps_2024": 2.73, "original_eps_2024": 2.85},
        formula="restated_eps_2024 - original_eps_2024",
        ground_truth_value=-0.12,
        tolerance=1e-6,
        evidence=[
            EvidenceItem(
                source_type="html_quote",
                verbatim_quote=(
                    "revised previously reported fiscal 2024 diluted earnings per share "
                    "from $2.85 to $2.73"
                ),
                section_hint="NOTE_12",
                footnote_number="12",
                xbrl_concept="us-gaap:EarningsPerShareDiluted",
                xbrl_period_end="2024-12-31",
                xbrl_unit="USD/shares",
                expected_value=2.73,
            )
        ],
    )
    return [t1, t2]
