"""v0.9.4 citation-verifier fix: words split across inline HTML tags (Quanex FA-TP-076-A)."""
from finaudit.agent_harness import _verify_citation_against_filing
from finaudit.xbrl_gate import strip_html_to_text, verify_verbatim_span

# Structure of the Quanex 10-K (FA-TP-076): the sentence is split inside "as" and after "$".
QUANEX = (
    b'<p><span style="font-family:\'Times New Roman\',serif">Given the short lead times involved in our business, '
    b'we have a backlog of approximately $</span><span style="font-weight:400">63.4 million a</span>'
    b'<span style="background-color:#ffffff;font-size:10pt">s of October&#160;31, 2026. </span>'
    b'<span>As the criteria for recognizing revenue</span></p>'
)
QUOTE = "Given the short lead times involved in our business, we have a backlog of approximately $63.4 million as of October 31, 2026."


def test_quanex_verbatim_quote_now_verifies():
    ok, how = verify_verbatim_span(QUANEX, QUOTE)
    assert ok and how == "normalized_html_inline_join_match"
    assert _verify_citation_against_filing(QUANEX, QUOTE, predicted_value=63.4, unit="USD_millions", rel_tol=0.005, abs_tol=0.05)


def test_quote_matching_the_spaced_text_still_uses_the_original_path():
    ok, how = verify_verbatim_span(QUANEX, "approximately $ 63.4 million a s of October 31, 2026")
    assert ok and how == "normalized_html_match"


def test_wrong_number_still_fails():
    assert not _verify_citation_against_filing(QUANEX, QUOTE, predicted_value=64.3, unit="USD_millions", rel_tol=0.005, abs_tol=0.05)
    ok, _ = verify_verbatim_span(QUANEX, QUOTE.replace("63.4", "68.4"))
    assert not ok


def test_block_level_and_table_boundaries_still_separate_words():
    table = b"<table><tr><td>Total debt</td><td>1,234</td></tr><tr><td>5</td><td>678</td></tr></table>"
    assert not verify_verbatim_span(table, "Total debt1,234")[0]
    assert not verify_verbatim_span(table, "5678")[0]
    assert verify_verbatim_span(table, "Total debt 1,234")[0]
    assert not verify_verbatim_span(b"<p>a<br>s of</p>", "as of")[0]
    assert not verify_verbatim_span(b"<div>back</div><div>log of 12</div>", "backlog of 12")[0]
    assert not verify_verbatim_span(b"<section>back</section><section>log of 12</section>", "backlog of 12")[0]
    assert not verify_verbatim_span(b"<b>back</b><br/><i>log of 12</i>", "backlog of 12")[0]


def test_inline_join_only_drops_inline_tags():
    raw = b'<p><b>Net</b><i> sales</i> were <ix:nonFraction name="x">1,2</ix:nonFraction><span>34</span></p><p>Next</p>'
    assert strip_html_to_text(raw) == "Net sales were 1,2 34 Next"
    assert strip_html_to_text(raw, join_inline_tags=True) == "Net sales were 1,234 Next"
    # Digit tokens must still match exactly: "1,2 34" in the spaced text is not "1,234".
    assert verify_verbatim_span(raw, "Net sales were 1,234")[1] == "normalized_html_inline_join_match"
