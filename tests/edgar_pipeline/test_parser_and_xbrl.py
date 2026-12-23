"""Unit tests for SEC HTML provenance parser and XBRL companyfacts helper."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import pytest

from edgar_pipeline.models import FilingManifest
from edgar_pipeline.parser import FilingParser, extract_visible_text
from edgar_pipeline.sec_client import sha256_bytes
from edgar_pipeline.xbrl import XBRLAmbiguityError, XBRLHelper, XBRLNotFoundError
from conftest import (
    PRIOR_ACCESSION,
    SAMPLE_10K_HTML,
    SAMPLE_ACCESSION,
    SAMPLE_CIK,
    build_sample_companyfacts,
)


def test_parser_strips_hidden_ixbrl_and_preserves_exact_offsets(
    pinned_filing_env: dict[str, Any],
) -> None:
    parser = FilingParser()
    parsed = parser.parse_pinned_filing(pinned_filing_env["filing_dir"], write_outputs=True)

    # Hidden tokens and scripts must never leak into chunks or visible text.
    all_text = "\n".join(c.raw_text for c in parsed.chunks)
    assert "SECRET_HIDDEN_IXBRL_TOKEN_SHOULD_NOT_LEAK" not in all_text
    assert "HIDDEN_DIV_SHOULD_NOT_LEAK" not in all_text
    assert "should never appear in parsed text" not in all_text
    assert "SECRET_HIDDEN_IXBRL_TOKEN_SHOULD_NOT_LEAK" not in extract_visible_text(SAMPLE_10K_HTML)

    # Exact byte and char offset provenance check on EVERY single chunk.
    raw_bytes: bytes = pinned_filing_env["html_bytes"]
    raw_html = raw_bytes.decode("utf-8")
    assert len(parsed.chunks) > 0
    for chunk in parsed.chunks:
        sliced_bytes = raw_bytes[chunk.byte_start : chunk.byte_end]
        sliced_chars = raw_html[chunk.char_start : chunk.char_end]
        assert sliced_bytes.decode("utf-8") == sliced_chars
        assert hashlib.sha256(sliced_bytes).hexdigest() == chunk.sha256

    # Output artifacts written cleanly.
    assert (pinned_filing_env["filing_dir"] / "parsed_filing.json").exists()
    md_path = pinned_filing_env["filing_dir"] / "filing.md"
    assert md_path.exists()
    md_content = md_path.read_text(encoding="utf-8")
    assert SAMPLE_ACCESSION in md_content
    assert "bytes=" in md_content


def test_parser_detects_sections_footnotes_and_markdown_tables(
    pinned_filing_env: dict[str, Any],
) -> None:
    parsed = FilingParser().parse_pinned_filing(
        pinned_filing_env["filing_dir"], write_outputs=False
    )

    section_ids = [s.section_id for s in parsed.sections]
    assert "ITEM_1A" in section_ids
    assert "ITEM_7" in section_ids
    assert "ITEM_8" in section_ids
    assert "NOTE_12" in section_ids

    # Verify footnote_number propagation in Note 12.
    note12_chunks = [c for c in parsed.chunks if c.footnote_number == "12"]
    assert len(note12_chunks) >= 2
    assert any("Section 7.11 of the 2024 Credit Agreement" in c.raw_text for c in note12_chunks)

    # Verify tables extracted as clean Markdown with merged $ / ) financial columns.
    tables = [c for c in parsed.chunks if c.chunk_type == "table"]
    assert len(tables) == 2

    ebitda_table = tables[0]
    assert ebitda_table.section_id == "ITEM_7"
    assert "| GAAP Net Income | $412.5 | $355.0 |" in ebitda_table.markdown
    assert "| Restructuring & severance charges | (10.0) | 15.0 |" in ebitda_table.markdown
    assert "| Adjusted EBITDA | $840.0 | $775.0 |" in ebitda_table.markdown

    bs_table = tables[1]
    assert bs_table.section_id == "ITEM_8"
    assert bs_table.table_headers == ["Balance Sheet Line Item", "Dec 31, 2025", "Dec 31, 2024"]
    assert any("$2,480.0" in row for row in (bs_table.table_rows or []))


def test_parser_handles_8k_and_def14a_sections() -> None:
    html_8k = """<html><body>
    <h2>Item 2.02 Results of Operations and Financial Condition</h2>
    <p>On February 3, 2026, the Company issued a press release announcing Q4 results.</p>
    <h2>Item 9.01 Financial Statements and Exhibits</h2>
    <p>Exhibit 99.1 Press Release dated February 3, 2026.</p>
    </body></html>"""
    raw = html_8k.encode("utf-8")
    manifest = FilingManifest(
        cik=SAMPLE_CIK,
        form_type="8-K",
        filing_date="2026-02-03",
        accession_number=SAMPLE_ACCESSION,
        primary_document="form8k.htm",
        source_url="https://www.sec.gov/Archives/edgar/data/1999999/000199999926000010/form8k.htm",
        sha256=sha256_bytes(raw),
        byte_length=len(raw),
        fetched_at_utc="2026-02-03T12:00:00Z",
    )
    parsed = FilingParser().parse_html_bytes(raw, manifest)
    sec_ids = [s.section_id for s in parsed.sections]
    assert "ITEM_2_02" in sec_ids
    assert "ITEM_9_01" in sec_ids


def test_xbrl_helper_lookup_units_ambiguity_and_restatements() -> None:
    helper = XBRLHelper(build_sample_companyfacts())

    # Exact GAAP lookup with unit scale normalization.
    debt = helper.get_exact_fact(
        concept="us-gaap:LongTermDebtNoncurrent",
        period_end="2025-12-31",
        accession_number=SAMPLE_ACCESSION,
    )
    assert debt.value == 2480000000
    assert debt.unit == "USD"
    assert debt.unit_scale == "USD"

    # Custom company tag lookup ("pure" unit).
    cov = helper.get_exact_fact(
        concept="acme:CovenantMaxLeverageRatio",
        period_end="2025-12-31",
        accession_number=SAMPLE_ACCESSION,
    )
    assert cov.value == 4.5
    assert cov.unit_scale == "pure"

    # Shares tag lookup ("shares" unit).
    shares = helper.get_exact_fact(
        concept="EntityCommonStockSharesOutstanding",
        period_end="2026-02-10",
        accession_number=SAMPLE_ACCESSION,
    )
    assert shares.value == 125000000
    assert shares.unit_scale == "shares"

    # Ambiguity error when both FY and Q4 durations end on 2025-12-31.
    with pytest.raises(XBRLAmbiguityError):
        helper.get_exact_fact(
            concept="Revenues",
            period_end="2025-12-31",
            accession_number=SAMPLE_ACCESSION,
        )

    # Disambiguated by fiscal_period.
    rev_fy = helper.get_exact_fact(
        concept="Revenues",
        period_end="2025-12-31",
        accession_number=SAMPLE_ACCESSION,
        fiscal_period="FY",
    )
    assert rev_fy.value == 4250000000

    # Non-existent concept raises XBRLNotFoundError.
    with pytest.raises(XBRLNotFoundError):
        helper.get_exact_fact(
            concept="NonExistentConcept",
            period_end="2025-12-31",
            accession_number=SAMPLE_ACCESSION,
        )

    # Restatement detection across PRIOR_ACCESSION -> SAMPLE_ACCESSION.
    restatements = helper.detect_restatements()
    by_concept = {r.concept: r for r in restatements}
    assert "EarningsPerShareDiluted" in by_concept
    assert "Revenues" in by_concept

    eps_rev = by_concept["EarningsPerShareDiluted"]
    assert eps_rev.prior_accession == PRIOR_ACCESSION
    assert eps_rev.revised_accession == SAMPLE_ACCESSION
    assert eps_rev.prior_value == pytest.approx(2.85)
    assert eps_rev.revised_value == pytest.approx(2.73)
    assert eps_rev.delta == pytest.approx(-0.12, abs=1e-9)

    rev_rev = by_concept["Revenues"]
    assert rev_rev.prior_value == 3950000000.0
    assert rev_rev.revised_value == 3910000000.0
    assert rev_rev.delta == -40000000.0
