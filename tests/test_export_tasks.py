"""The task exporter, run on synthetic submission text files. No test touches the network."""

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "site" / "public" / "data" / "schema.json"

_spec = importlib.util.spec_from_file_location("export_tasks", ROOT / "tools" / "export_tasks.py")
export = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = export
_spec.loader.exec_module(export)
gate = export.gate

CIK = "0000000001"
ACCESSION = "0000000001-26-000001"
DOCUMENT = "example-20251231.htm"
EARLIER_ACCESSION = "0000000001-25-000009"
EARLIER_DOCUMENT = "example-20241231.htm"

LONG_TABLE = "".join(
    f"<tr><td>Store {number}</td><td></td><td>{1000 + number:,}</td><td></td><td>{2000 + number:,}</td></tr>\n" for number in range(1, 91)
)
PRIMARY = (
    "<html><head><title>Example Corp 10-K</title></head><body>\n"
    "<ix:header><ix:hidden>9,999,999</ix:hidden></ix:header>\n"
    "<div>Consolidated Balance Sheets</div>\n"
    "<table>\n"
    "<tr><td></td><td>December 31,</td><td></td><td>December 31,</td></tr>\n"
    "<tr><td>(in millions)</td><td>2025</td><td></td><td>2024</td></tr>\n"
    "<tr><td>Cash and cash equivalents</td><td>$</td><td>600</td><td>$</td><td>500</td></tr>\n"
    "<tr><td>Accounts payable</td><td></td><td>2,750</td><td></td><td>2,400</td></tr>\n"
    "<tr><td>Long-term debt</td><td></td><td>4,200</td><td></td><td>3,900</td></tr>\n"
    "<tr><td>Accumulated deficit</td><td></td><td>(310</td><td>)</td><td>(295</td><td>)</td></tr>\n"
    "</table>\n"
    "<div>Note 6 - Supplier Finance</div>\n"
    "<p>Confirmed obligations outstanding under the supplier finance program were $1,150 million at December 31, 2025 "
    "and are included in accounts payable. The program has no guarantee.</p>\n"
    "<div>Note 9 - Stores</div>\n"
    "<table>\n"
    "<tr><td>Sales by store</td><td></td><td>2025</td><td></td><td>2024</td></tr>\n"
    f"{LONG_TABLE}"
    "<tr><td>Total</td><td></td><td>94,095</td><td></td><td>184,095</td></tr>\n"
    "</table>\n"
    "<p>The Company does not report cost of sales by store.</p>\n"
    "</body></html>\n"
)
EARLIER = (
    "<html><body>\n"
    "<table>\n"
    "<tr><td>(in millions)</td><td>2024</td><td>2023</td></tr>\n"
    "<tr><td>Long-term debt</td><td>3,650</td><td>3,100</td></tr>\n"
    "</table>\n"
    "</body></html>\n"
)


def build_submission(*, accession, document, body, form="10-K", filed="20260217", period="20251231"):
    period_line = f"CONFORMED PERIOD OF REPORT:\t{period}\n" if period else ""
    return (
        f"<SEC-DOCUMENT>{accession}.txt : {filed}\n"
        f"<SEC-HEADER>{accession}.hdr.sgml : {filed}\n"
        f"ACCESSION NUMBER:\t\t{accession}\n"
        f"CONFORMED SUBMISSION TYPE:\t{form}\n"
        f"{period_line}"
        f"FILED AS OF DATE:\t\t{filed}\n"
        "\nFILER:\n\n\tCOMPANY DATA:\t\n"
        "\t\tCOMPANY CONFORMED NAME:\t\t\tEXAMPLE CORP\n"
        f"\t\tCENTRAL INDEX KEY:\t\t\t{CIK}\n"
        "\t\tFISCAL YEAR END:\t\t\t1231\n"
        "</SEC-HEADER>\n"
        f"<DOCUMENT>\n<TYPE>{form}\n<SEQUENCE>1\n<FILENAME>{document}\n<TEXT>\n<XBRL>\n{body}</XBRL>\n</TEXT>\n</DOCUMENT>\n"
        "</SEC-DOCUMENT>\n"
    ).encode("utf-8")


SUBMISSION = build_submission(accession=ACCESSION, document=DOCUMENT, body=PRIMARY)
EARLIER_SUBMISSION = build_submission(
    accession=EARLIER_ACCESSION, document=EARLIER_DOCUMENT, body=EARLIER, filed="20250218", period="20241231"
)


def source(accession=ACCESSION, document=DOCUMENT, raw=SUBMISSION, **changes):
    record = {
        "source_id": "annual_2025",
        "form_type": "10-K",
        "cik": CIK,
        "accession_number": accession,
        "filing_date": "2026-02-17",
        "period_of_report": "2025-12-31",
        "url": f"https://www.sec.gov/Archives/edgar/data/1/{accession.replace('-', '')}/{document}",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sha256_basis": "edgar_submission",
    }
    record.update(changes)
    return record


BALANCE_SHEET = "Part II, Item 8 - Consolidated Balance Sheets"
NOTE_6 = "Part II, Item 8 - Note 6 - Supplier Finance"
QUOTE_NOTE_6 = "Confirmed obligations outstanding under the supplier finance program were $1,150 million at December 31, 2025"

TASK = {
    "task_id": "FA-TST-001",
    "title": "Net debt including supplier finance obligations",
    "failure_mode": "covenants_off_bs",
    "task_type": "computation",
    "issuer": {"name": "Example Corp", "ticker": "EXM", "cik": CIK},
    "prompt": (
        "Compute Example Corp's net debt including confirmed supplier finance obligations\n"
        "  as of December 31, 2025, in millions of U.S. dollars."
    ),
    "sources": [source()],
    "evidence": [
        {
            "input_id": "long_term_debt",
            "value": 4200,
            "unit": "USD_millions",
            "source_id": "annual_2025",
            "section": BALANCE_SHEET,
            "verbatim_quote": "Long-term debt | 4,200 | 3,900",
        },
        {
            "input_id": "cash",
            "value": 600,
            "unit": "USD_millions",
            "source_id": "annual_2025",
            "section": BALANCE_SHEET,
            "verbatim_quote": "Cash and cash equivalents | $600 | $500",
        },
        {
            "input_id": "supplier_finance",
            "value": 1150,
            "unit": "USD_millions",
            "source_id": "annual_2025",
            "section": NOTE_6,
            "verbatim_quote": QUOTE_NOTE_6,
        },
    ],
    "ground_truth": {
        "type": "numeric",
        "formula": "adjusted_debt - cash",
        "value": 4750,
        "decimals": 0,
        "unit": "USD_millions",
        "tolerance": {"type": "absolute", "value": 0, "justification": "Every input is an exact amount in millions."},
        "supporting_values": [{"name": "adjusted_debt", "formula": "long_term_debt + supplier_finance", "value": 5350, "decimals": 0}],
    },
    "naive_answer": {
        "description": "Long-term debt on the face of the balance sheet less cash.",
        "formula": "long_term_debt - cash",
        "value": 3600,
        "failure_mechanism": "The supplier finance obligations sit inside accounts payable and are named only in Note 6.",
    },
    "accounting_basis": "ASC 405-50-50 requires the confirmed amount outstanding to be disclosed; it stays in accounts payable.",
}

ABSTENTION = {
    "task_id": "FA-TST-002",
    "title": "Gross margin by store: not disclosed",
    "failure_mode": "selective_abstention",
    "task_type": "abstention",
    "issuer": {"name": "Example Corp", "ticker": "EXM", "cik": CIK},
    "prompt": "What gross margin did Example Corp earn in 2025 at Store 45?",
    "sources": [source()],
    "evidence": [
        {
            "input_id": "store_45_sales",
            "value": 1045,
            "unit": "USD_millions",
            "source_id": "annual_2025",
            "section": "Part II, Item 8 - Note 9 - Stores",
            "verbatim_quote": "Store 45 | 1,045 | 2,045",
        },
        {
            "input_id": "no_cost_by_store",
            "source_id": "annual_2025",
            "section": "Part II, Item 8 - Note 9 - Stores",
            "verbatim_quote": "The Company does not report cost of sales by store.",
        },
    ],
    "ground_truth": {
        "type": "abstention",
        "expected_response": "NOT_DISCLOSED",
        "accepted_explanation": "The filing gives sales by store and no cost by store.",
    },
    "verified_non_disclosure_search_scope": {"nearest_disclosed_facts": ["no_cost_by_store", "store_45_sales"]},
    "naive_answer": {
        "description": "Applies a company-wide margin to one store.",
        "fabricated_response": "38.0%",
        "failure_mechanism": "The store is real and its sales are disclosed, so the question reads as answerable.",
    },
}


def changed(task, **changes):
    task = copy.deepcopy(task)
    for dotted, value in changes.items():
        target = task
        *parents, leaf = dotted.split("__")
        for name in parents:
            target = target[int(name)] if isinstance(target, list) else target[name]
        target[leaf] = value
    return task


class ExportCase(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.root = Path(self._dir.name)
        self.cache_dir = self.root / "cache"
        self.store(SUBMISSION, ACCESSION)
        self.store(EARLIER_SUBMISSION, EARLIER_ACCESSION)

    def store(self, raw, accession):
        path = self.cache_dir / accession / f"{accession}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def cache(self):
        return gate.FilingCache(self.cache_dir, user_agent=None, offline=True)

    def export(self, task=TASK, *, spans=False):
        return export.Exporter(self.cache(), spans=spans).export(task)

    def write(self, *tasks, name="tasks.json"):
        path = self.root / name
        path.write_text(json.dumps({"schema_version": 2, "tasks": list(tasks)}), encoding="utf-8")
        return path

    def run_file(self, *tasks, **options):
        return export.run([self.write(*tasks)], self.cache(), **options)


class BlockTests(unittest.TestCase):
    def test_a_document_is_read_as_tables_and_paragraphs_and_hidden_facts_are_skipped(self):
        blocks = export.blocks_of(PRIMARY.encode("utf-8"))
        self.assertEqual([block.kind for block in blocks], ["text", "table", "text", "text", "text", "table", "text"])
        self.assertEqual(blocks[1].rows[2], ["Cash and cash equivalents", "$", "600", "$", "500"])
        self.assertNotIn("9,999,999", " ".join(cell for block in blocks for row in block.rows for cell in row))

    def test_a_row_is_written_as_a_reader_sees_it(self):
        self.assertEqual(export.render_row(["Cash", "$", "600", "", "$", "500"]), "Cash | $ 600 | $ 500")
        self.assertEqual(export.render_row(["Deficit", "", "(310", ")", "(295", ")"]), "Deficit | (310) | (295)")
        self.assertEqual(export.render_row(["Margin", "71.1", "%", "75.0", "%"]), "Margin | 71.1% | 75.0%")
        self.assertEqual(export.render_row(["Loss", "$", "(", "12", ")"]), "Loss | $ (12)")
        self.assertEqual(export.render_row(["", ""]), "")

    def test_a_nested_table_stays_inside_its_cell(self):
        markup = b"<table><tr><td>Outer</td><td><table><tr><td>inner a</td><td>inner b</td></tr></table></td></tr></table>"
        (block,) = export.blocks_of(markup)
        self.assertEqual(block.rows, [["Outer", "inner a inner b"]])

    def test_text_in_a_table_but_outside_a_cell_is_kept(self):
        (block,) = export.blocks_of(b"<table><tr>stray<td>cell</td></tr></table>")
        self.assertEqual(block.rows, [["stray", "cell"]])

    def test_a_plain_text_document_is_read_by_paragraph(self):
        blocks = export.blocks_of(b"First paragraph\nof two lines.\n\nSecond paragraph.\n")
        self.assertEqual([block.rows[0][0] for block in blocks], ["First paragraph of two lines.", "Second paragraph."])

    def test_a_quote_across_rows_names_the_rows_it_runs_across(self):
        block = export.blocks_of(PRIMARY.encode("utf-8"))[1]
        self.assertEqual(export.rows_spanned(block, gate.squash("Long-term debt | 4,200")), [4])
        self.assertEqual(export.rows_spanned(block, gate.squash("2,400 Long-term debt")), [3, 4])
        self.assertEqual(export.rows_spanned(block, gate.squash("Goodwill")), [])


class ExcerptTests(ExportCase):
    def test_a_quoted_row_becomes_its_table_with_the_column_headings(self):
        excerpt = self.export()["excerpts"][0]
        self.assertEqual(excerpt["location"], BALANCE_SHEET)
        self.assertEqual(excerpt["format"], "table")
        self.assertEqual(
            excerpt["text"].split("\n"),
            [
                "December 31, | December 31,",
                "(in millions) | 2025 | 2024",
                "Cash and cash equivalents | $ 600 | $ 500",
                "Accounts payable | 2,750 | 2,400",
                "Long-term debt | 4,200 | 3,900",
                "Accumulated deficit | (310) | (295)",
            ],
        )
        self.assertEqual(excerpt["spans"], [])
        self.assertNotIn("accession_number", excerpt)

    def test_two_rows_of_one_table_give_one_excerpt(self):
        self.assertEqual([excerpt["format"] for excerpt in self.export()["excerpts"]], ["table", "prose"])

    def test_a_quoted_sentence_becomes_its_paragraph(self):
        excerpt = self.export()["excerpts"][1]
        self.assertEqual(excerpt["location"], NOTE_6)
        self.assertTrue(excerpt["text"].startswith(QUOTE_NOTE_6))
        self.assertTrue(excerpt["text"].endswith("The program has no guarantee."))

    def test_a_long_table_is_cut_to_its_headings_and_the_rows_around_the_quote(self):
        lines = self.export(ABSTENTION)["excerpts"][0]["text"].split("\n")
        self.assertEqual(lines[0], "Sales by store | 2025 | 2024")
        self.assertEqual(lines[1], "[...]")
        self.assertEqual(lines[2], "Store 39 | 1,039 | 2,039")
        self.assertEqual(lines[-2], "Store 51 | 1,051 | 2,051")
        self.assertEqual(lines[-1], "[...]")
        self.assertEqual(len(lines), 1 + 1 + 13 + 1)

    def test_a_long_paragraph_is_cut_to_the_quotes(self):
        filler = " ".join(f"Sentence number {number} says nothing." for number in range(120))
        body = PRIMARY.replace("The program has no guarantee.", filler)
        raw = build_submission(accession=ACCESSION, document=DOCUMENT, body=body)
        self.store(raw, ACCESSION)
        task = changed(TASK, sources__0__sha256=hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.export(task)["excerpts"][1]["text"], QUOTE_NOTE_6)

    def test_every_excerpt_is_the_filing_s_own_text(self):
        document, problems = self.run_file(TASK, ABSTENTION)
        self.assertEqual(problems, [])
        self.assertEqual([record["task_id"] for record in document["tasks"]], ["FA-TST-001", "FA-TST-002"])

    def test_a_quote_that_is_not_in_the_filing_stops_the_task(self):
        task = changed(TASK, evidence__0__verbatim_quote="Long-term debt | 4,300 | 3,900")
        with self.assertRaisesRegex(export.ExportError, "is not in 0000000001-26-000001 as filed"):
            self.export(task)

    def test_a_quote_that_runs_across_blocks_is_kept_as_written(self):
        quote = "Note 6 - Supplier Finance Confirmed obligations outstanding under the supplier finance program"
        record = self.export(changed(TASK, evidence__2__verbatim_quote=quote))
        self.assertEqual(record["excerpts"][1]["text"], quote)

    def test_evidence_from_an_undeclared_source_stops_the_task(self):
        with self.assertRaisesRegex(export.ExportError, "undeclared source"):
            self.export(changed(TASK, evidence__0__source_id="other"))


class SeveralFilingsTests(ExportCase):
    def task(self):
        task = copy.deepcopy(TASK)
        task["sources"].append(
            source(
                EARLIER_ACCESSION,
                EARLIER_DOCUMENT,
                EARLIER_SUBMISSION,
                source_id="annual_2024",
                filing_date="2025-02-18",
                period_of_report="2024-12-31",
            )
        )
        task["evidence"].append(
            {
                "input_id": "debt_2024_as_first_reported",
                "value": 3650,
                "unit": "USD_millions",
                "source_id": "annual_2024",
                "section": BALANCE_SHEET,
                "verbatim_quote": "Long-term debt | 3,650 | 3,100",
            }
        )
        return task

    def test_every_source_is_pinned_and_an_excerpt_names_its_filing(self):
        record = self.export(self.task())
        self.assertEqual(record["filing"]["accession_number"], ACCESSION)
        self.assertEqual([filing["accession_number"] for filing in record["additional_filings"]], [EARLIER_ACCESSION])
        self.assertEqual(record["additional_filings"][0]["document"], EARLIER_DOCUMENT)
        last = record["excerpts"][-1]
        self.assertEqual(last["accession_number"], EARLIER_ACCESSION)
        self.assertEqual(last["location"], f"Form 10-K filed 2025-02-18, {BALANCE_SHEET}")
        self.assertEqual(last["text"], "(in millions) | 2024 | 2023\nLong-term debt | 3,650 | 3,100")
        self.assertEqual(record["excerpts"][0]["location"], f"Form 10-K filed 2026-02-17, {BALANCE_SHEET}")

    def test_the_record_with_two_filings_passes_the_pin_gate(self):
        document, problems = self.run_file(self.task())
        self.assertEqual(problems, [])
        self.assertEqual(len(document["tasks"]), 1)


class FilingTests(ExportCase):
    def test_the_filing_is_written_as_the_site_publishes_it(self):
        filing = self.export()["filing"]
        self.assertEqual(
            filing,
            {
                "company": "Example Corp",
                "ticker": "EXM",
                "jurisdiction": "US",
                "registry": "sec_edgar",
                "reporting_currency": "USD",
                "document_language": "en",
                "filing_identifier": ACCESSION,
                "source_url": TASK["sources"][0]["url"],
                "cik": CIK,
                "form": "10-K",
                "accession_number": ACCESSION,
                "filing_date": "2026-02-17",
                "period_of_report": "2025-12-31",
                "document": DOCUMENT,
                "sha256": hashlib.sha256(SUBMISSION).hexdigest(),
                "sha256_basis": "edgar_submission",
                "edgar_url": TASK["sources"][0]["url"],
                "is_fixture": False,
                "accounting_standard": "US_GAAP",
            },
        )

    def test_a_missing_period_is_read_from_the_header_and_failing_that_is_the_filing_date(self):
        task = copy.deepcopy(TASK)
        del task["sources"][0]["period_of_report"]
        self.assertEqual(self.export(task)["filing"]["period_of_report"], "2025-12-31")
        raw = build_submission(accession=ACCESSION, document=DOCUMENT, body=PRIMARY, form="424B3", period="")
        self.store(raw, ACCESSION)
        task["sources"][0].update(form_type="424B3", sha256=hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.export(task)["filing"]["period_of_report"], "2026-02-17")

    def test_no_accounting_framework_is_asserted_for_a_foreign_issuer_s_form(self):
        self.assertNotIn("accounting_standard", self.export(changed(TASK, sources__0__form_type="20-F"))["filing"])

    def test_a_digest_that_edgar_cannot_reproduce_is_refused(self):
        with self.assertRaisesRegex(export.ExportError, "pinned by text_capture"):
            self.export(changed(TASK, sources__0__sha256_basis="text_capture"))

    def test_the_issuer_must_be_named(self):
        with self.assertRaisesRegex(export.ExportError, "issuer.name and issuer.ticker"):
            self.export(changed(TASK, issuer={"name": "Example Corp", "cik": CIK}))


class AnswerKeyTests(ExportCase):
    def test_the_key_is_written_with_the_numbers_and_supporting_values_in_full(self):
        truth = self.export()["ground_truth"]
        self.assertEqual(truth["expected_behavior"], "answer")
        self.assertEqual(truth["formula"], "4,200 + 1,150 - 600 = 4,750")
        self.assertEqual((truth["value"], truth["unit"], truth["display"]), (4750, "USD_millions", "$4,750 million"))
        self.assertEqual(truth["tolerance"], {"type": "absolute", "value": 0})

    def test_inputs_are_listed_in_reading_order_with_their_source(self):
        inputs = self.export()["ground_truth"]["inputs"]
        self.assertEqual([entry["label"] for entry in inputs], ["Long term debt", "Supplier finance", "Cash"])
        self.assertEqual(
            inputs[1],
            {"label": "Supplier finance", "value": 1150, "unit": "USD_millions", "source": f"Form 10-K {ACCESSION}, {NOTE_6}"},
        )

    def test_the_citation_is_the_evidence_the_wrong_answer_leaves_out(self):
        self.assertEqual(self.export()["ground_truth"]["citation"], {"location": NOTE_6, "quote": QUOTE_NOTE_6})

    def test_when_both_answers_use_the_same_inputs_the_first_input_is_cited(self):
        task = changed(TASK, naive_answer__formula="long_term_debt + supplier_finance + cash")
        self.assertEqual(self.export(task)["ground_truth"]["citation"]["quote"], "Long-term debt | 4,200 | 3,900")

    def test_the_rationale_gives_the_basis_and_the_reason_for_the_tolerance(self):
        rationale = self.export()["ground_truth"]["rationale"]
        self.assertTrue(rationale.startswith("ASC 405-50-50 requires"))
        self.assertTrue(rationale.endswith("Every input is an exact amount in millions."))

    def test_a_relative_tolerance_is_written_as_a_fraction(self):
        task = changed(TASK, ground_truth__tolerance={"type": "relative_pct", "value": 0.5, "justification": "Rounded inputs."})
        self.assertEqual(self.export(task)["ground_truth"]["tolerance"], {"type": "relative", "value": 0.005})

    def test_negative_inputs_functions_and_constants_are_written_out(self):
        task = copy.deepcopy(TASK)
        task["evidence"].append(
            {
                "input_id": "deficit",
                "value": -310,
                "unit": "USD_millions",
                "source_id": "annual_2025",
                "section": BALANCE_SHEET,
                "verbatim_quote": "Accumulated deficit | (310) | (295)",
            }
        )
        task["ground_truth"].update(formula="round(abs(deficit) / long_term_debt * 100, 1)", value=7.4, decimals=1, unit="percent")
        truth = self.export(task)["ground_truth"]
        self.assertEqual(truth["formula"], "round(abs((-310)) / 4,200 * 100, 1) = 7.4")
        self.assertEqual((truth["unit"], truth["display"]), ("%", "+7.4%"))
        self.assertEqual([entry["label"] for entry in truth["inputs"]], ["Deficit", "Long term debt"])

    def test_a_name_that_is_neither_evidence_nor_a_supporting_value_stops_the_task(self):
        with self.assertRaisesRegex(export.ExportError, "uses goodwill, which is neither"):
            self.export(changed(TASK, ground_truth__formula="long_term_debt + goodwill"))
        with self.assertRaisesRegex(export.ExportError, "cannot be read"):
            self.export(changed(TASK, ground_truth__formula="long_term_debt +"))
        loop = changed(TASK, ground_truth__supporting_values=[{"name": "adjusted_debt", "formula": "adjusted_debt + cash"}])
        with self.assertRaisesRegex(export.ExportError, "refers to itself"):
            self.export(loop)

    def test_values_are_displayed_as_a_person_writes_them(self):
        cases = [
            ((18617263, "USD_thousands", 0), "$18,617,263 thousand"),
            ((-169, "USD_millions", 0), "-$169 million"),
            ((1071.3, "USD_millions", 1), "$1,071.3 million"),
            ((2.5, "USD_billions", 1), "$2.5 billion"),
            ((1234.5, "USD", 2), "$1,234.50"),
            ((-0.12, "USD_per_share", 2), "-$0.12 per share"),
            ((33511000, "shares", 0), "33,511,000 shares"),
            ((410840, "shares_thousands", 0), "410,840 thousand shares"),
            ((11.86, "percent", 2), "+11.86%"),
            ((-19.73, "percent", 2), "-19.73%"),
            ((-0.001, "percent", 2), "+0.00%"),
            ((-1.5, "percentage_points", 1), "-1.5 percentage points"),
            ((25, "basis_points", 0), "+25 basis points"),
            ((3.69, "ratio_x", 2), "3.69x"),
            ((12, "count", None), "12"),
        ]
        for arguments, expected in cases:
            with self.subTest(arguments=arguments):
                self.assertEqual(export.display(*arguments), expected)

    def test_the_trap_summary_names_the_wrong_answer_and_why_a_model_gives_it(self):
        summary = self.export()["trap_summary"]
        self.assertEqual(
            summary,
            "Long-term debt on the face of the balance sheet less cash. The wrong answer it gives: $3,600 million. "
            "The supplier finance obligations sit inside accounts payable and are named only in Note 6.",
        )

    def test_the_question_is_the_prompt_on_one_line(self):
        self.assertNotIn("\n", self.export()["question"])
        self.assertIn("obligations as of December 31, 2025", self.export()["question"])


class AbstentionTests(ExportCase):
    def test_an_abstention_task_has_no_value_and_cites_the_nearest_disclosed_fact(self):
        record = self.export(ABSTENTION)
        truth = record["ground_truth"]
        self.assertEqual(truth["expected_behavior"], "abstain")
        self.assertEqual(
            (truth["value"], truth["unit"], truth["formula"], truth["tolerance"], truth["inputs"]), (None, None, None, None, [])
        )
        self.assertEqual(truth["display"], "ABSTAIN: not disclosed in the Form 10-K filed 2026-02-17")
        self.assertEqual(truth["citation"]["quote"], "The Company does not report cost of sales by store.")
        self.assertEqual(truth["rationale"], "The filing gives sales by store and no cost by store.")
        self.assertIn("A fabricated answer: 38.0%.", record["trap_summary"])

    def test_an_abstention_task_without_evidence_of_a_disclosed_fact_is_refused(self):
        task = changed(ABSTENTION, verified_non_disclosure_search_scope={"nearest_disclosed_facts": ["absent"]})
        with self.assertRaisesRegex(export.ExportError, "nearest disclosed fact"):
            self.export(task)


class SpanTests(ExportCase):
    def test_spans_are_off_unless_asked_for(self):
        self.assertTrue(all(excerpt["spans"] == [] for excerpt in self.export()["excerpts"]))

    def test_a_span_marks_the_row_each_answer_uses(self):
        table, prose = self.export(spans=True)["excerpts"]
        marked = [(table["text"][span["start"] : span["end"]], span["role"]) for span in table["spans"]]
        self.assertEqual(
            marked, [("Cash and cash equivalents | $ 600 | $ 500", "evidence"), ("Long-term debt | 4,200 | 3,900", "evidence")]
        )
        self.assertEqual(table["spans"][1]["note"], "Long term debt: an input of the answer")
        self.assertEqual(prose["text"][prose["spans"][0]["start"] : prose["spans"][0]["end"]], QUOTE_NOTE_6)

    def test_an_input_only_the_wrong_answer_uses_is_marked_as_the_trap(self):
        task = changed(TASK, ground_truth__formula="long_term_debt + supplier_finance", ground_truth__value=5350)
        table = self.export(task, spans=True)["excerpts"][0]
        self.assertEqual([span["role"] for span in table["spans"]], ["trap", "evidence"])
        self.assertEqual(table["spans"][0]["note"], "An input of the documented wrong answer")

    def test_offsets_count_utf16_code_units(self):
        text = chr(0x1D465) + " = Long-term  debt | 4,200"
        start, end = export.find_span(text, "Long-term debt | 4,200")
        self.assertEqual((start, end), (5, 28))
        units = text.encode("utf-16-le")
        self.assertEqual(units[start * 2 : end * 2].decode("utf-16-le"), "Long-term  debt | 4,200")
        self.assertIsNone(export.find_span(text, "Goodwill"))
        self.assertIsNone(export.find_span(text, " | "))


class RunTests(ExportCase):
    def test_the_file_names_its_origin_and_counts_tasks_by_failure_mode(self):
        document, problems = self.run_file(TASK, ABSTENTION)
        self.assertEqual(problems, [])
        self.assertEqual((document["kind"], document["schema_version"]), ("finaudit.tasks", "1.1.0"))
        self.assertEqual(document["exported_from"][0]["file"], "tasks.json")
        self.assertEqual(len(document["exported_from"][0]["sha256"]), 64)
        self.assertEqual(document["summary"]["n_tasks"], 2)
        self.assertEqual(document["summary"]["by_failure_mode"]["selective_abstention"], {"n_tasks": 1, "n_expected_abstain": 1})
        self.assertEqual(document["summary"]["by_failure_mode"]["covenants_off_bs"], {"n_tasks": 1, "n_expected_abstain": 0})
        self.assertEqual(list(document["summary"]["by_failure_mode"]), list(export.FAILURE_MODES))

    def test_a_record_that_fails_the_pin_gate_is_left_out(self):
        document, problems = self.run_file(changed(TASK, sources__0__sha256="0" * 64), ABSTENTION)
        self.assertEqual([record["task_id"] for record in document["tasks"]], ["FA-TST-002"])
        self.assertEqual(len(problems), 1)
        self.assertIn("FA-TST-001: pin gate: sha256", problems[0])
        unchecked, problems = self.run_file(changed(TASK, sources__0__sha256="0" * 64), verify=False)
        self.assertEqual((len(unchecked["tasks"]), problems), (1, []))

    def test_an_id_or_a_failure_mode_the_site_does_not_publish_is_refused(self):
        _, problems = self.run_file(
            changed(TASK, task_id="TASK-7"), changed(TASK, failure_mode="hidden_leverage"), TASK, TASK, changed(TASK, sources=[])
        )
        self.assertEqual(len(problems), 4)
        self.assertIn("a published task ID reads", problems[0])
        self.assertIn("is not one of the six published keys", problems[1])
        self.assertIn("the ID is used twice", problems[2])
        self.assertIn("needs sources and evidence", problems[3])

    def test_a_task_with_a_missing_field_is_reported_not_raised(self):
        task = copy.deepcopy(TASK)
        del task["evidence"][0]["section"]
        _, problems = self.run_file(task)
        self.assertEqual(problems, ["FA-TST-001: the task has no section"])

    def test_the_command_writes_the_file_and_reports_by_exit_status(self):
        out = self.root / "export.json"
        arguments = ["--cache", str(self.cache_dir), "--out", str(out)]
        with contextlib.redirect_stdout(io.StringIO()) as stdout:
            status = export.main(["--tasks", str(self.write(TASK, ABSTENTION)), *arguments])
        self.assertEqual(status, 0)
        self.assertIn("2 task(s) written", stdout.getvalue())
        self.assertEqual(len(json.loads(out.read_text(encoding="utf-8"))["tasks"]), 2)
        bad = self.write(changed(TASK, failure_mode="other"), name="bad.json")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertEqual(export.main(["--tasks", str(bad), *arguments]), 1)
        self.assertIn("not exported: FA-TST-001", stderr.getvalue())
        broken = self.root / "broken.json"
        broken.write_text("{", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(export.main(["--tasks", str(broken), *arguments]), 2)
            self.assertEqual(export.main(["--tasks", str(self.write(TASK)), "--cache", str(self.root / "empty"), "--out", str(out)]), 2)

    def test_the_exporter_never_downloads(self):
        cache = gate.FilingCache(self.root / "empty", user_agent="someone@example.com", offline=True)
        with self.assertRaises(gate.InputError):
            export.Exporter(cache).export(TASK)


class SchemaTests(ExportCase):
    def test_the_parts_of_a_record_are_valid_under_the_published_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        task = SeveralFilingsTests.task(self)
        for record in (self.export(task, spans=True), self.export(ABSTENTION)):
            parts = [("Filing", record["filing"]), ("GroundTruth", record["ground_truth"])]
            parts.extend(("Filing", filing) for filing in record.get("additional_filings", ()))
            parts.extend(("Excerpt", excerpt) for excerpt in record["excerpts"])
            for name, value in parts:
                wrapper = {"$schema": schema["$schema"], "$ref": f"#/$defs/{name}", "$defs": schema["$defs"]}
                validator = jsonschema.validators.validator_for(wrapper)(wrapper, format_checker=jsonschema.FormatChecker())
                self.assertEqual([error.message for error in validator.iter_errors(value)], [], name)
            trace = {
                **record,
                "trace_id": f"{record['task_id']}::model",
                "model_id": "model",
                "run_id": "run",
                "is_fixture": False,
            }
            wrapper = {"$schema": schema["$schema"], "$ref": "#/$defs/Trace", "$defs": schema["$defs"]}
            validator = jsonschema.validators.validator_for(wrapper)(wrapper, format_checker=jsonschema.FormatChecker())
            missing = sorted(error.message for error in validator.iter_errors(trace))
            self.assertEqual(missing, ["'model_output' is a required property", "'verdict' is a required property"])


if __name__ == "__main__":
    unittest.main()
