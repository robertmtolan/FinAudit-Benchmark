"""Unit tests for v1.2.0 Full-Filing Stress Mode harness fixes."""

from __future__ import annotations

from pathlib import Path

from finaudit.stress import (
    canonicalize_filing,
    decode_filing_bytes,
    pack_top_k_spans,
    verify_scanner_quote,
    verify_scanner_spans,
)


class TestEncodingAutoDetection:
    def test_utf16le_with_bom_edinet_csv(self, tmp_path: Path) -> None:
        csv_text = "要素ID,項目名,当期\njpcrp_cor:Daikin,ダイキン工業 営業外費用,6744000000\n"
        p = tmp_path / "S100W3XO_edinet.csv"
        p.write_bytes(b"\xff\xfe" + csv_text.encode("utf-16-le"))

        decoded, enc = decode_filing_bytes(p.read_bytes())
        assert enc == "utf-16-le"
        assert "6744000000" in decoded
        assert "ダイキン工業" in decoded
        assert "\x00" not in decoded

        canon = canonicalize_filing(p)
        assert "6744000000" in canon
        assert "6 7 4 4" not in canon

    def test_utf16le_without_bom(self, tmp_path: Path) -> None:
        csv_text = "Account,Amount_JPY\nOperatingIncome,66331000000\nForeignExchangeLoss,6744000000\n"
        p = tmp_path / "bomless_le.csv"
        p.write_bytes(csv_text.encode("utf-16-le"))

        decoded, enc = decode_filing_bytes(p.read_bytes())
        assert enc == "utf-16-le"
        assert "66331000000" in decoded
        assert "6744000000" in decoded

    def test_utf16be_with_and_without_bom(self, tmp_path: Path) -> None:
        text = "Filing,Metric,Value\nEDINET,NetIncome,59587\n"
        p_bom = tmp_path / "be_bom.csv"
        p_bom.write_bytes(b"\xfe\xff" + text.encode("utf-16-be"))
        decoded_bom, enc_bom = decode_filing_bytes(p_bom.read_bytes())
        assert enc_bom == "utf-16-be"
        assert "59587" in decoded_bom

        p_raw = tmp_path / "be_raw.csv"
        p_raw.write_bytes(text.encode("utf-16-be"))
        decoded_raw, enc_raw = decode_filing_bytes(p_raw.read_bytes())
        assert enc_raw == "utf-16-be"
        assert "59587" in decoded_raw

    def test_utf8_sig_with_bom(self, tmp_path: Path) -> None:
        text = "Ticker,Revenue\nNVDA,130497\n"
        p = tmp_path / "utf8sig.csv"
        p.write_bytes(b"\xef\xbb\xbf" + text.encode("utf-8"))

        decoded, enc = decode_filing_bytes(p.read_bytes())
        assert enc == "utf-8-sig"
        assert not decoded.startswith("\ufeff")
        assert canonicalize_filing(p) == "Ticker,Revenue\nNVDA,130497"

    def test_cp932_shift_jis_fallback(self, tmp_path: Path) -> None:
        text = "会社名,営業利益\nダイキン工業株式会社,59587\n"
        p = tmp_path / "legacy_sjis.csv"
        p.write_bytes(text.encode("cp932"))

        decoded, enc = decode_filing_bytes(p.read_bytes())
        assert enc in ("cp932", "shift_jis")
        assert "ダイキン工業株式会社" in decoded
        assert "59587" in decoded
        assert "59587" in canonicalize_filing(p)

    def test_utf8_html_canonicalization(self, tmp_path: Path) -> None:
        html = "<html><head><style>.x{color:red}</style></head><body><table><tr><td>Revenue</td><td>1,234</td></tr></table></body></html>"
        p = tmp_path / "filing.htm"
        p.write_text(html, encoding="utf-8")
        canon = canonicalize_filing(p)
        assert "Revenue | 1,234 |" in canon
        assert "color:red" not in canon


class TestScannerQuoteVerification:
    def test_verbatim_quote_passes(self) -> None:
        source = "Consolidated Statements of Income\nOperating profit: 66,331 million JPY\nAdjustment: 6,744 million JPY"
        quote = "Operating profit: 66,331 million JPY"
        res = verify_scanner_quote(quote, source)
        assert res.verified is True
        assert res.excerpt_found is True
        assert res.missing_numbers == []
        assert res.checked_numbers == ["66,331"]

    def test_whitespace_wrapped_verbatim_quote_passes(self) -> None:
        source = "Note 12. Foreign exchange\nLoss recognized\n   6,744   million JPY"
        quote = "Loss recognized 6,744 million JPY"
        res = verify_scanner_quote(quote, source)
        assert res.verified is True
        assert res.excerpt_found is True

    def test_daikin_fa026_10x_digit_mutation_regression(self, tmp_path: Path) -> None:
        """Regression test for FA-026 (Daikin S100W3XO#c007): 6744000000 mutated to 67440000000."""
        edinet_csv = (
            "要素ID,項目名,コンテキストID,値\n"
            "jpcrp030000-asr_E01532-000:OperatingProfit,営業利益,CurrentYearDuration,66331000000\n"
            "jpcrp030000-asr_E01532-000:AdjustmentItem,調整項目,CurrentYearDuration,6744000000\n"
        )
        p = tmp_path / "S100W3XO.csv"
        p.write_bytes(b"\xff\xfe" + edinet_csv.encode("utf-16-le"))
        canon = canonicalize_filing(p)

        mutated_quote = "jpcrp030000-asr_E01532-000:AdjustmentItem,調整項目,CurrentYearDuration,67440000000"
        res_bad = verify_scanner_quote(mutated_quote, canon)
        assert res_bad.verified is False
        assert "67440000000" in res_bad.missing_numbers
        assert res_bad.reason is not None and "numeric_mismatch" in res_bad.reason

        good_quote = "jpcrp030000-asr_E01532-000:AdjustmentItem,調整項目,CurrentYearDuration,6744000000"
        res_good = verify_scanner_quote(good_quote, canon)
        assert res_good.verified is True
        assert res_good.missing_numbers == []

    def test_reverse_digit_boundary_truncation_rejected(self) -> None:
        """Ensure 6744000000 does not falsely match as a substring of 67440000000."""
        source = "AdjustmentItem,CurrentYearDuration,67440000000"
        truncated_quote = "AdjustmentItem,CurrentYearDuration,6744000000"
        res = verify_scanner_quote(truncated_quote, source)
        assert res.verified is False
        assert "6744000000" in res.missing_numbers

    def test_paraphrased_excerpt_with_real_number_rejected(self) -> None:
        source = "Total segment revenue was 18,617,263 thousand USD in FY2026."
        paraphrased = "Segment sales equaled 18,617,263 thousand USD."
        res = verify_scanner_quote(paraphrased, source)
        assert res.verified is False
        assert res.excerpt_found is False
        assert res.missing_numbers == []
        assert res.reason == "excerpt_not_verbatim"

    def test_pack_top_k_spans_rejects_mutated_quotes(self) -> None:
        chunk_texts = {
            "S100W3XO#c007": "OperatingProfit 66331000000\nAdjustmentItem 6744000000\n",
        }
        spans = [
            {
                "chunk_id": "S100W3XO#c007",
                "doc_header": "=== DOCUMENT: Daikin ===",
                "score": 0.99,
                "quote": "AdjustmentItem 67440000000",
            },
            {
                "chunk_id": "S100W3XO#c007",
                "doc_header": "=== DOCUMENT: Daikin ===",
                "score": 0.85,
                "quote": "AdjustmentItem 6744000000",
            },
        ]
        kept, rejected = verify_scanner_spans(spans, chunk_texts=chunk_texts, reject_unverified=True)
        assert len(kept) == 1
        assert len(rejected) == 1
        assert kept[0]["quote"] == "AdjustmentItem 6744000000"
        assert rejected[0]["verification_missing_numbers"] == ["67440000000"]

        packed_text, selected, _ = pack_top_k_spans(spans, budget_tokens=2000, chunk_texts=chunk_texts)
        assert len(selected) == 1
        assert "6744000000" in packed_text
        assert "67440000000" not in packed_text
