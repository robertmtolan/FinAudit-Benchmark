"""The pin gate, run on a synthetic submission text file. No test touches the network."""

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_spec = importlib.util.spec_from_file_location("verify_pins", ROOT / "tools" / "verify_pins.py")
gate = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = gate
_spec.loader.exec_module(gate)

CIK = "0000000001"
ACCESSION = "0000000001-26-000001"
DOCUMENT = "example-20251231.htm"

PRIMARY = (
    "<html><head><title>Example Co 10-K</title></head><body>\n"
    "<ix:header><ix:hidden>Hidden fact 999.99</ix:hidden></ix:header>\n"
    "<div>Note 7 - Debt</div>\n"
    "<p>As of December 31, 2025, the Company had $1,250 million of term loans outstanding under the "
    "Credit Agreement, which matures on June 30, 2029.</p>\n"
    "<div>Note 12 - Shareholders\u2019 Equity</div>\n"
    "<p>Each share of the preferred stock will automatically convert into between 5.8280 and 6.9940 shares of "
    "common stock. The Company issued 5,750,000 shares of preferred stock.</p>\n"
    "<table>\n"
    "<tr><td>Net cash provided by operating activities</td><td>$</td><td>1,085</td></tr>\n"
    "<tr><td>Rental equipment expenditures</td><td></td><td>(1,097)</td></tr>\n"
    "<tr><td>Non-rental capital expenditures</td><td></td><td>(157)</td></tr>\n"
    "</table>\n"
    "<p>The Company\u2019s \u201cAdjusted\u00a0EBITDA\u201d excludes stock-based compensation.</p>\n"
    "</body></html>\n"
)
EXHIBIT = "<html><body><p>Adjusted free cash flow for the year was $521 million.</p></body></html>\n"


def build_submission(
    *, form="10-K", filed="20260217", period="20251231", fiscal_year_end="1231", primary=PRIMARY, accession=ACCESSION, document=DOCUMENT
):
    return (
        f"<SEC-DOCUMENT>{accession}.txt : {filed}\n"
        f"<SEC-HEADER>{accession}.hdr.sgml : {filed}\n"
        "<ACCEPTANCE-DATETIME>20260217063441\n"
        f"ACCESSION NUMBER:\t\t{accession}\n"
        f"CONFORMED SUBMISSION TYPE:\t{form}\n"
        "PUBLIC DOCUMENT COUNT:\t\t3\n"
        f"CONFORMED PERIOD OF REPORT:\t{period}\n"
        f"FILED AS OF DATE:\t\t{filed}\n"
        "\nFILER:\n\n\tCOMPANY DATA:\t\n"
        "\t\tCOMPANY CONFORMED NAME:\t\t\tEXAMPLE CO\n"
        f"\t\tCENTRAL INDEX KEY:\t\t\t{CIK}\n"
        f"\t\tFISCAL YEAR END:\t\t\t{fiscal_year_end}\n"
        "</SEC-HEADER>\n"
        f"<DOCUMENT>\n<TYPE>{form}\n<SEQUENCE>1\n<FILENAME>{document}\n<DESCRIPTION>{form}\n<TEXT>\n<XBRL>\n"
        f"{primary}"
        "</XBRL>\n</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>EX-99.1\n<SEQUENCE>2\n<FILENAME>ex991.htm\n<TEXT>\n"
        f"{EXHIBIT}"
        "</TEXT>\n</DOCUMENT>\n"
        "<DOCUMENT>\n<TYPE>GRAPHIC\n<SEQUENCE>3\n<FILENAME>logo.jpg\n<TEXT>\nbegin 644 logo.jpg\nM_]C_X\nend\n</TEXT>\n</DOCUMENT>\n"
        "</SEC-DOCUMENT>\n"
    ).encode("utf-8")


SUBMISSION = build_submission()
SUBMISSION_DIGEST = hashlib.sha256(SUBMISSION).hexdigest()
DOCUMENT_DIGEST = hashlib.sha256(PRIMARY.encode("utf-8")).hexdigest()

LATER_ACCESSION = "0000000001-26-000044"
LATER_DOCUMENT = "example-20260930.htm"
LATER_PRIMARY = (
    "<html><body>\n"
    "<div>Note 3 - Discontinued Operations</div>\n"
    "<p>Prior-period amounts have been recast to present the divested business as discontinued operations.</p>\n"
    "<table>\n"
    "<tr><td>Earnings per share from continuing operations - diluted</td><td>$</td><td>2.40</td><td>$</td><td>2.99</td></tr>\n"
    "</table>\n"
    "</body></html>\n"
)
LATER = build_submission(
    form="10-Q", filed="20261022", period="20260930", primary=LATER_PRIMARY, accession=LATER_ACCESSION, document=LATER_DOCUMENT
)
LATER_FILING = {
    "cik": CIK,
    "form": "10-Q",
    "accession_number": LATER_ACCESSION,
    "filing_date": "2026-10-22",
    "period_of_report": "2026-09-30",
    "document": LATER_DOCUMENT,
    "sha256": hashlib.sha256(LATER).hexdigest(),
    "sha256_basis": "edgar_submission",
    "edgar_url": f"https://www.sec.gov/Archives/edgar/data/1/{LATER_ACCESSION.replace('-', '')}/{LATER_DOCUMENT}",
}

TASK = {
    "task_id": "FA-001",
    "question": "Using the statement of cash flows in the FY2025 Form 10-K, what is free cash flow after all capital expenditures?",
    "filing": {
        "cik": CIK,
        "form": "10-K",
        "accession_number": ACCESSION,
        "filing_date": "2026-02-17",
        "period_of_report": "2025-12-31",
        "document": DOCUMENT,
        "sha256": SUBMISSION_DIGEST,
        "edgar_url": f"https://www.sec.gov/Archives/edgar/data/1/{ACCESSION.replace('-', '')}/{DOCUMENT}",
    },
    "excerpts": [
        {
            "location": "Item 8, Consolidated Statements of Cash Flows",
            "format": "table",
            "text": "Net cash provided by operating activities | $ 1,085\nRental equipment expenditures | (1,097)",
        }
    ],
    "ground_truth": {
        "expected_behavior": "answer",
        "value": -169.0,
        "formula": "1,085 - 1,097 - 157 = -169",
        "inputs": [{"label": "Net cash provided by operating activities", "value": 1085, "unit": "USD_millions", "source": "Item 8"}],
        "citation": {"location": "Item 8, Consolidated Statements of Cash Flows", "quote": "Non-rental capital expenditures | (157)"},
    },
}


class GateCase(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)
        self.root = Path(self._dir.name)
        self.cache_dir = self.root / "cache"
        self.store(SUBMISSION)

    def store(self, raw, accession=ACCESSION):
        path = self.cache_dir / accession / f"{accession}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def task(self, **changes):
        task = copy.deepcopy(TASK)
        for dotted, value in changes.items():
            target = task
            *parents, leaf = dotted.split("__")
            for name in parents:
                target = target[int(name)] if isinstance(target, list) else target[name]
            target[leaf] = value
        return task

    def check(self, task, *, allow_paraphrase=False, min_support=gate.DEFAULT_MIN_SUPPORT):
        cache = gate.FilingCache(self.cache_dir, user_agent=None, offline=True)
        return gate.check_task(task, cache, allow_paraphrase=allow_paraphrase, min_support=min_support)

    def codes(self, result, level=None):
        return [finding["code"] for finding in result["findings"] if level is None or finding["level"] == level]

    def messages(self, result, code):
        return [finding["message"] for finding in result["findings"] if finding["code"] == code]


class SubmissionTests(unittest.TestCase):
    def test_the_document_as_filed_excludes_the_wrapper_and_keeps_its_last_line_feed(self):
        submission = gate.parse_submission(SUBMISSION)
        self.assertEqual(submission.documents[DOCUMENT].as_filed, PRIMARY.encode("utf-8"))
        self.assertEqual(submission.documents["ex991.htm"].as_filed, EXHIBIT.encode("utf-8"))

    def test_header_fields_and_document_types_are_read(self):
        submission = gate.parse_submission(SUBMISSION)
        self.assertEqual(submission.header["ACCESSION NUMBER"], (ACCESSION,))
        self.assertEqual(submission.header["FISCAL YEAR END"], ("1231",))
        self.assertEqual([document.name for document in submission.text_documents()], [DOCUMENT, "ex991.htm"])

    def test_text_that_is_not_rendered_is_not_visible(self):
        submission = gate.parse_submission(SUBMISSION)
        self.assertNotIn("999.99", submission.visible(DOCUMENT))
        self.assertNotIn("Example Co 10-K", submission.visible(DOCUMENT))
        self.assertFalse(submission.prints_number("999.99"))

    def test_a_number_counts_only_when_printed_on_its_own(self):
        submission = gate.parse_submission(SUBMISSION)
        self.assertTrue(submission.prints_number("1,250"))
        self.assertTrue(submission.prints_number("5.8280"))
        self.assertTrue(submission.prints_number("2029"))
        for part in ("250", "1,25", "5.828", "8280", "750,000"):
            self.assertFalse(submission.prints_number(part), part)

    def test_the_submission_address_drops_leading_zeros_and_dashes(self):
        self.assertEqual(
            gate.submission_url(CIK, ACCESSION),
            f"https://www.sec.gov/Archives/edgar/data/1/{ACCESSION.replace('-', '')}/{ACCESSION}.txt",
        )


class FigureTests(unittest.TestCase):
    def test_years_and_small_counts_are_not_figures(self):
        text = "In fiscal 2026 the 3 segments reported $22,855 million, 11.86% more than the 20,432 of 2025; see Note 19."
        self.assertEqual(gate.figures(text), ["22,855", "11.86", "20,432"])

    def test_formula_constants_are_not_inputs(self):
        self.assertEqual(gate._formula_inputs({"formula": "(22,855 / 20,432 - 1) * 100 = 11.8588%"}), ["22,855", "20,432"])
        self.assertEqual(gate._formula_inputs({"formula": None}), [])

    def test_renderings_cover_separators_and_trailing_zeros(self):
        self.assertEqual(gate._renderings(1085)[:2], ["1,085", "1085"])
        self.assertIn("2.40", gate._renderings(2.4))
        self.assertEqual(gate._renderings(-169.0)[0], "169")


class PassTests(GateCase):
    def test_a_task_that_agrees_with_its_filing_passes_on_the_submission_digest(self):
        result = self.check(self.task())
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["digest_basis"], "edgar_submission")
        self.assertEqual([passage["verbatim_in"] for passage in result["passages"]], [DOCUMENT, DOCUMENT])

    def test_the_digest_of_the_document_as_filed_is_accepted_and_named(self):
        result = self.check(self.task(filing__sha256=DOCUMENT_DIGEST))
        self.assertEqual(result["status"], "pass")
        self.assertEqual(result["digest_basis"], "edgar_document")

    def test_typography_and_cell_boundaries_do_not_break_a_verbatim_match(self):
        text = 'The Company\'s "Adjusted EBITDA" excludes stock-based compensation.'
        result = self.check(self.task(excerpts__0__text=text))
        self.assertEqual(result["findings"], [])

    def test_an_exhibit_of_the_same_filing_counts(self):
        result = self.check(self.task(excerpts__0__text="Adjusted free cash flow for the year was $521 million."))
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["passages"][0]["verbatim_in"], "ex991.htm")

    def test_an_absent_registry_is_read_as_edgar_and_another_registry_is_not_checked(self):
        self.assertEqual(self.check(self.task(filing__registry=None))["status"], "pass")
        result = self.check(self.task(filing__registry="esef_eu"))
        self.assertEqual(self.codes(result, gate.WARNING), ["P0-RECORD"])
        self.assertEqual(result["status"], "unchecked")
        self.assertNotIn("filings", result)

    def test_a_stated_length_must_be_the_length_of_the_pinned_bytes(self):
        self.assertEqual(self.check(self.task(filing__byte_length=len(SUBMISSION)))["findings"], [])
        result = self.check(self.task(filing__byte_length=len(SUBMISSION) + 1))
        self.assertEqual(self.codes(result, gate.ERROR), ["P2-DIGEST"])
        self.assertIn("byte_length", self.messages(result, "P2-DIGEST")[0])


class PartTests(GateCase):
    def test_rows_of_a_table_excerpt_are_matched_one_by_one(self):
        text = "Net cash provided by operating activities | $ 1,085\nNon-rental capital expenditures | (157)"
        result = self.check(self.task(excerpts__0__text=text, excerpts__0__format="table"))
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["passages"][0]["parts"], 2)

    def test_the_same_rows_as_prose_are_one_passage_and_it_is_not_in_the_filing(self):
        text = "Net cash provided by operating activities | $ 1,085\nNon-rental capital expenditures | (157)"
        result = self.check(self.task(excerpts__0__text=text, excerpts__0__format="prose"))
        self.assertEqual(self.codes(result, gate.ERROR), ["P3-EXCERPT"])

    def test_an_elision_line_separates_two_passages_of_prose(self):
        text = (
            "As of December 31, 2025, the Company had $1,250 million of term loans outstanding under the Credit Agreement, "
            "which matures on June 30, 2029.\n[...]\nThe Company issued 5,750,000 shares of preferred stock."
        )
        result = self.check(self.task(excerpts__0__text=text, excerpts__0__format="prose"))
        self.assertEqual(result["findings"], [])
        self.assertEqual(gate.parts(text, "prose")[1], "The Company issued 5,750,000 shares of preferred stock.")

    def test_a_part_that_is_not_in_the_filing_is_named(self):
        text = "Net cash provided by operating activities | $ 1,085\nProceeds from disposal of rental equipment | 448"
        result = self.check(self.task(excerpts__0__text=text, excerpts__0__format="table"))
        self.assertEqual(self.codes(result, gate.ERROR), ["P4-FIGURE", "P3-EXCERPT"])
        self.assertEqual(self.messages(result, "P4-FIGURE"), ["excerpt 1, part 2: 448 is printed nowhere in the filing"])
        self.assertIn("excerpt 1, part 2 is not in the filing", self.messages(result, "P3-EXCERPT")[0])
        self.assertIsNone(result["passages"][0]["verbatim_in"])

    def test_parts_ignore_blank_lines_and_repeated_elisions(self):
        self.assertEqual(gate.parts("a\n\n[...]\n[...]\nb\nc", "prose"), ["a\n", "b\nc"])
        self.assertEqual(gate.parts("a\n\n[...]\nb", "table"), ["a", "b"])
        self.assertEqual(gate.parts("  \n", "prose"), [])


class SeveralFilingsTests(GateCase):
    def setUp(self):
        super().setUp()
        self.store(LATER, accession=LATER_ACCESSION)

    def two_filing_task(self, **changes):
        task = self.task(**changes)
        task["additional_filings"] = [copy.deepcopy(LATER_FILING)]
        task["excerpts"].append(
            {
                "location": "Form 10-Q, Note 3 - Discontinued Operations",
                "format": "table",
                "text": "Earnings per share from continuing operations - diluted | $ 2.40 | $ 2.99",
                "accession_number": LATER_ACCESSION,
            }
        )
        return task

    def test_an_excerpt_is_checked_against_the_filing_it_names(self):
        result = self.check(self.two_filing_task())
        self.assertEqual(result["findings"], [])
        self.assertEqual([pinned["digest_basis"] for pinned in result["filings"]], ["edgar_submission", "edgar_submission"])
        self.assertEqual(result["passages"][1]["verbatim_in"], LATER_DOCUMENT)

    def test_an_excerpt_of_the_second_filing_is_not_accepted_as_text_of_the_first(self):
        task = self.two_filing_task()
        del task["excerpts"][1]["accession_number"]
        self.assertEqual(self.codes(self.check(task), gate.ERROR), ["P4-FIGURE", "P4-FIGURE", "P3-EXCERPT"])

    def test_an_excerpt_that_names_an_unpinned_filing_is_a_record_error(self):
        task = self.two_filing_task()
        task["excerpts"][1]["accession_number"] = "0000000001-26-000099"
        result = self.check(task)
        self.assertEqual(self.codes(result), ["P0-RECORD"])
        self.assertIn("which the task does not pin", self.messages(result, "P0-RECORD")[0])

    def test_figures_of_the_key_may_be_printed_in_any_pinned_filing(self):
        task = self.two_filing_task(ground_truth__formula="(2.40 / 2.99 - 1) * 100 = -19.7324%")
        task["ground_truth"]["inputs"] = [{"label": "Prior-year EPS, recast", "value": 2.99, "unit": "USD_per_share", "source": "10-Q"}]
        task["ground_truth"]["citation"] = {"location": "Form 10-Q, Note 3", "quote": "diluted | $ 2.40 | $ 2.99"}
        self.assertEqual(self.check(task)["findings"], [])
        task["additional_filings"] = []
        del task["excerpts"][1]
        self.assertEqual(len(self.messages(self.check(task), "P4-FIGURE")), 5)

    def test_a_period_is_late_only_if_it_ends_after_the_latest_pinned_filing(self):
        question = "What is the change in diluted EPS from continuing operations for the quarter ended September 30, 2026?"
        self.assertEqual(self.check(self.two_filing_task(question=question))["findings"], [])
        alone = self.check(self.task(question=question))
        self.assertEqual(self.codes(alone), ["P5-PERIOD"])
        later = self.check(self.two_filing_task(question="What was revenue for the quarter ended December 31, 2026?"))
        self.assertIn("the latest pinned filing was made on 2026-10-22", self.messages(later, "P5-PERIOD")[0])

    def test_every_pinned_filing_is_checked_against_its_header_and_digest(self):
        task = self.two_filing_task()
        task["additional_filings"][0].update(form="10-K", sha256="0" * 64)
        result = self.check(task)
        self.assertEqual(sorted(self.codes(result)), ["P1-HEADER", "P2-DIGEST"])
        self.assertIsNone(result["filings"][1]["digest_basis"])

    def test_a_filing_pinned_twice_or_malformed_is_a_record_error(self):
        task = self.two_filing_task()
        task["additional_filings"].append(copy.deepcopy(LATER_FILING))
        self.assertIn("pinned twice", self.messages(self.check(task), "P0-RECORD")[0])
        task["additional_filings"] = [{"cik": CIK, "accession_number": "26-44"}]
        self.assertEqual(self.codes(self.check(task), gate.ERROR), ["P0-RECORD"])

    def test_traces_keep_the_additional_filings(self):
        path = self.root / "traces.json"
        trace = {**self.two_filing_task(), "trace_id": "FA-001::a", "model_id": "a"}
        path.write_text(json.dumps({"kind": "finaudit.traces", "traces": [trace]}), encoding="utf-8")
        tasks, _ = gate.load_tasks(path, traces=True)
        self.assertEqual(tasks[0]["additional_filings"][0]["accession_number"], LATER_ACCESSION)


class DigestBasisTests(GateCase):
    def test_a_stated_basis_must_be_the_basis_the_digest_has(self):
        self.assertEqual(self.check(self.task(filing__sha256_basis="edgar_submission"))["findings"], [])
        result = self.check(self.task(filing__sha256_basis="edgar_document"))
        self.assertEqual(self.codes(result), ["P2-DIGEST"])
        self.assertIn("sha256_basis says edgar_document and the digest is that of edgar_submission", self.messages(result, "P2-DIGEST")[0])

    def test_a_basis_the_gate_cannot_reproduce_is_refused(self):
        result = self.check(self.task(filing__sha256_basis="text_capture"))
        self.assertEqual(self.codes(result), ["P2-DIGEST"])
        self.assertIn("is not one of edgar_submission, edgar_document", self.messages(result, "P2-DIGEST")[0])


class FailTests(GateCase):
    def test_a_digest_of_something_else_is_an_error_that_names_both_true_digests(self):
        result = self.check(self.task(filing__sha256="0" * 64))
        self.assertEqual(self.codes(result), ["P2-DIGEST"])
        message = self.messages(result, "P2-DIGEST")[0]
        self.assertIn(SUBMISSION_DIGEST, message)
        self.assertIn(DOCUMENT_DIGEST, message)
        self.assertEqual(result["status"], "fail")
        self.assertIsNone(result["digest_basis"])

    def test_every_header_field_is_compared(self):
        task = self.task(
            filing__form="10-Q",
            filing__filing_date="2026-02-18",
            filing__period_of_report="2025-09-30",
            filing__cik="0000000002",
            filing__document="other.htm",
            filing__edgar_url="https://example.org/filing.htm",
        )
        task["excerpts"] = []
        messages = self.messages(self.check(task), "P1-HEADER")
        self.assertEqual(len(messages), 6)
        for fragment in ("cik", "form", "filing_date", "period_of_report", "no document named 'other.htm'", "edgar_url"):
            self.assertTrue(any(fragment in message for message in messages), fragment)

    def test_a_link_to_another_filing_of_the_same_issuer_is_an_error(self):
        url = "https://www.sec.gov/Archives/edgar/data/1/000000000126000002/example-20251231.htm"
        self.assertEqual(self.codes(self.check(self.task(filing__edgar_url=url))), ["P1-HEADER"])

    def test_a_faithful_summary_is_an_error_unless_summaries_are_allowed(self):
        text = (
            "As of December 31, 2025, the Company had $1,250 million of term loans outstanding under the Credit Agreement. "
            "It matures in 2029."
        )
        strict = self.check(self.task(excerpts__0__text=text))
        self.assertEqual(self.codes(strict, gate.ERROR), ["P3-EXCERPT"])
        self.assertIn("is a summary, not the filing's words", self.messages(strict, "P3-EXCERPT")[0])
        lenient = self.check(self.task(excerpts__0__text=text), allow_paraphrase=True)
        self.assertEqual(self.codes(lenient, gate.WARNING), ["P3-EXCERPT"])
        self.assertEqual(lenient["status"], "pass")

    def test_a_sentence_the_filing_never_contained_is_an_error_even_when_summaries_are_allowed(self):
        text = "Final settlement terms for the repurchase agreements are not yet realized or disclosed in this filing."
        result = self.check(self.task(excerpts__0__text=text), allow_paraphrase=True)
        self.assertEqual(self.codes(result, gate.ERROR), ["P3-EXCERPT"])
        self.assertIn("is not in the filing: 0%", self.messages(result, "P3-EXCERPT")[0])

    def test_a_figure_the_filing_does_not_print_is_an_error_in_an_excerpt_and_in_the_quotation(self):
        text = "As of December 31, 2025, the Company had $2,250 million of term loans outstanding under the Credit Agreement."
        result = self.check(self.task(excerpts__0__text=text, ground_truth__citation__quote="term loans of $2,250 million"))
        self.assertEqual(self.codes(result), ["P4-FIGURE", "P3-EXCERPT", "P4-FIGURE", "P3-QUOTE"])
        self.assertIn("excerpt 1: 2,250 is printed nowhere", self.messages(result, "P4-FIGURE")[0])
        self.assertEqual(result["passages"][0]["figures_not_in_filing"], ["2,250"])

    def test_a_summary_with_an_invented_figure_stays_an_error_when_summaries_are_allowed(self):
        text = "As of December 31, 2025, the Company had $2,250 million of term loans outstanding under the Credit Agreement."
        result = self.check(self.task(excerpts__0__text=text), allow_paraphrase=True)
        self.assertEqual(self.codes(result, gate.ERROR), ["P4-FIGURE", "P3-EXCERPT"])

    def test_a_formula_may_write_its_inputs_without_separators(self):
        self.assertEqual(self.check(self.task(ground_truth__formula="1085 - 1097 - 157.0 = -169"))["findings"], [])
        result = self.check(self.task(ground_truth__formula="1085 - 1197 - 157 = -269"))
        self.assertEqual(
            self.messages(result, "P4-FIGURE"), ["answer key: 1197, an input of the formula, is printed nowhere in the filing"]
        )

    def test_inputs_of_the_key_must_be_printed_in_the_filing(self):
        task = self.task(ground_truth__formula="(2.40 / 2.99 - 1) * 100 = -19.7324%")
        task["ground_truth"]["inputs"] = [{"label": "Prior-year EPS", "value": 2.99}, {"label": "Shares", "value": 5750000}]
        messages = self.messages(self.check(task), "P4-FIGURE")
        self.assertEqual(len(messages), 3)
        self.assertIn("2.40, an input of the formula", messages[0])
        self.assertIn("2.99, an input of the formula", messages[1])
        self.assertIn("Prior-year EPS = 2.99", messages[2])


class QuestionTests(GateCase):
    def test_a_figure_only_the_question_states_is_a_warning(self):
        question = "Assuming the $216.05 price the parties announced, what is the consideration per share?"
        result = self.check(self.task(question=question))
        self.assertEqual(self.codes(result, gate.WARNING), ["P4-FIGURE"])
        self.assertEqual(result["status"], "pass")

    def test_a_question_that_states_every_input_of_the_formula_is_flagged(self):
        question = "What is operating cash flow ($1,085M) less rental ($1,097M) and non-rental ($157M) capital expenditures?"
        result = self.check(self.task(question=question))
        self.assertEqual(self.codes(result), ["P7-GIVEN"])
        self.assertIn("1,085, 1,097, 157", self.messages(result, "P7-GIVEN")[0])

    def test_a_question_that_states_only_some_inputs_is_not_flagged(self):
        question = "Starting from operating cash flow of $1,085 million, what is free cash flow after all capital expenditures?"
        self.assertEqual(self.check(self.task(question=question))["findings"], [])


class PeriodTests(GateCase):
    def test_a_quarter_that_ended_after_the_filing_is_an_error(self):
        result = self.check(self.task(question="In the FY2025 Form 10-K, what is the change in Q3 2026 diluted EPS?"))
        self.assertEqual(self.codes(result), ["P5-PERIOD"])
        self.assertIn("a period ending 2026-09-30; the filing was made on 2026-02-17", self.messages(result, "P5-PERIOD")[0])

    def test_a_quarter_the_filing_covers_is_not_an_error(self):
        result = self.check(self.task(question="In the FY2025 Form 10-K, what was Q3 2025 diluted EPS, as first reported?"))
        self.assertEqual(result["findings"], [])

    def test_an_abstention_task_may_ask_about_a_later_period(self):
        task = self.task(question="From the FY2025 Form 10-K, what was revenue in Q3 2026?")
        task["ground_truth"] = {"expected_behavior": "abstain", "value": None, "formula": None, "inputs": [], "citation": None}
        self.assertEqual(self.check(task)["findings"], [])

    def test_a_forward_looking_date_is_not_a_reporting_period(self):
        question = "How many common shares are issued at the minimum rate when the preferred stock converts on or about October 15, 2027?"
        self.assertEqual(self.check(self.task(question=question))["findings"], [])

    def test_a_quarter_label_is_not_dated_for_a_fiscal_year_that_does_not_end_in_december(self):
        self.store(build_submission(fiscal_year_end="0531"))
        task = self.task(filing__sha256=hashlib.sha256(build_submission(fiscal_year_end="0531")).hexdigest())
        task["question"] = "In the Form 10-K, what was revenue in Q3 2026?"
        self.assertEqual(self.check(task)["findings"], [])
        task["question"] = "In the Form 10-K, what was revenue for the three months ended September 30, 2026?"
        self.assertEqual(self.codes(self.check(task)), ["P5-PERIOD"])

    def test_period_phrases_are_dated_from_the_text(self):
        filed = date(2026, 2, 17)
        found = gate.later_periods("the quarter ended March 31, 2026 and the year ended December 31, 2025", filed, (12, 31))
        self.assertEqual(found, [("quarter ended March 31, 2026", date(2026, 3, 31))])
        self.assertEqual(gate.later_periods("Q4 2025 and Q1 2026", filed, (12, 31)), [("Q1 2026", date(2026, 3, 31))])


class NoteTests(GateCase):
    def test_a_note_cited_under_another_note_s_title_is_a_warning_that_names_the_right_note(self):
        location = "Note 7 \u2014 Shareholders' Equity (Preferred Stock)"
        result = self.check(self.task(ground_truth__citation__location=location))
        self.assertEqual(self.codes(result, gate.WARNING), ["P6-NOTE"])
        message = self.messages(result, "P6-NOTE")[0]
        self.assertIn("Note 7 is 'Debt' in the filing", message)
        self.assertIn("Note 12 is", message)
        self.assertEqual(result["status"], "pass")

    def test_a_note_cited_under_its_own_title_is_silent(self):
        result = self.check(self.task(ground_truth__citation__location="Note 12 \u2014 Shareholders' Equity"))
        self.assertEqual(result["findings"], [])


class InputTests(GateCase):
    def write(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def trace(self, model, **changes):
        return {**self.task(**changes), "trace_id": f"FA-001::{model}", "model_id": model, "model_output": {}, "verdict": {}}

    def test_traces_of_one_task_are_checked_once(self):
        path = self.write("traces.json", {"kind": "finaudit.traces", "traces": [self.trace("a"), self.trace("b"), self.trace("c")]})
        tasks, problems = gate.load_tasks(path, traces=True)
        self.assertEqual([task["task_id"] for task in tasks], ["FA-001"])
        self.assertEqual(problems, [])
        self.assertNotIn("model_output", tasks[0])

    def test_one_task_with_two_contents_is_a_record_error(self):
        traces = [self.trace("a"), self.trace("b", question="Another question?")]
        path = self.write("traces.json", {"kind": "finaudit.traces", "traces": traces})
        _, problems = gate.load_tasks(path, traces=True)
        self.assertEqual([problem["findings"][0]["code"] for problem in problems], ["P0-RECORD"])
        self.assertIn("different question", problems[0]["findings"][0]["message"])

    def test_a_record_without_a_filing_is_a_record_error(self):
        path = self.write("tasks.json", [{"task_id": "FA-002"}, "text"])
        tasks, problems = gate.load_tasks(path, traces=False)
        self.assertEqual(tasks, [])
        self.assertEqual(len(problems), 2)

    def test_a_file_of_another_kind_is_an_input_error(self):
        path = self.write("results.json", {"kind": "finaudit.results", "models": []})
        with self.assertRaises(gate.InputError):
            gate.load_tasks(path, traces=True)
        with self.assertRaises(gate.InputError):
            gate.load_tasks(self.root / "absent.json", traces=False)

    def test_a_malformed_identifier_is_a_record_error_and_nothing_is_fetched(self):
        result = self.check(self.task(filing__cik="1"))
        self.assertEqual(self.codes(result, gate.ERROR), ["P0-RECORD"])

    def test_offline_with_an_absent_filing_is_an_input_error(self):
        other = "0000000001-26-000009"
        with self.assertRaises(gate.InputError):
            self.check(self.task(filing__accession_number=other))

    def test_a_download_needs_a_declared_user_agent(self):
        cache = gate.FilingCache(self.root / "empty", user_agent=None, offline=False)
        with self.assertRaises(gate.InputError) as caught:
            cache.get(CIK, ACCESSION)
        self.assertIn("--user-agent", str(caught.exception))

    def test_a_cached_file_of_another_filing_is_rejected(self):
        other = "0000000001-26-000009"
        self.store(SUBMISSION, accession=other)
        with self.assertRaises(gate.InputError):
            self.check(self.task(filing__accession_number=other))


class CorpusTests(GateCase):
    """A corpus file pins filings and publishes no question; each entry is checked by header and digest."""

    URL = f"https://www.sec.gov/Archives/edgar/data/1/{ACCESSION.replace('-', '')}/{DOCUMENT}"

    def entry(self, **changes):
        entry = {
            "task_id": "FA-001",
            "registry": "sec_edgar",
            "form": "10-K",
            "filing_date": "2026-02-17",
            "period_of_report": "2025-12-31",
            "filing_identifier": ACCESSION,
            "document": DOCUMENT,
            "sha256": SUBMISSION_DIGEST,
            "sha256_basis": "edgar_submission",
            "source_url": self.URL,
            "trap_summary": "A sentence about the trap.",
        }
        entry.update(changes)
        return {name: value for name, value in entry.items() if value is not None}

    def corpus(self, *entries):
        path = self.root / "corpus.json"
        path.write_text(json.dumps({"kind": "finaudit.corpus", "schema_version": "1.0.0", "tasks": list(entries)}), encoding="utf-8")
        return path

    def results(self, *entries):
        tasks, problems = gate.load_corpus(self.corpus(*entries))
        cache = gate.FilingCache(self.cache_dir, user_agent=None, offline=True)
        return problems + gate.run(tasks, cache, allow_paraphrase=False, min_support=gate.DEFAULT_MIN_SUPPORT)

    def test_an_entry_pinned_by_its_submission_file_passes(self):
        (result,) = self.results(self.entry())
        self.assertEqual((result["status"], result["findings"], result["digest_basis"]), ("pass", [], "edgar_submission"))

    def test_the_cik_is_read_from_the_folder_of_the_link_and_compared_with_the_header(self):
        tasks, _ = gate.load_corpus(self.corpus(self.entry()))
        self.assertEqual(tasks[0]["filing"]["cik"], CIK)
        self.assertEqual(tasks[0]["filing"]["accession_number"], ACCESSION)
        other = self.URL.replace("/data/1/", "/data/2/")
        (result,) = self.results(self.entry(source_url=other))
        self.assertEqual(self.codes(result, gate.ERROR), ["P1-HEADER"])
        self.assertIn("cik is '0000000002'", self.messages(result, "P1-HEADER")[0])

    def test_the_digest_of_a_download_is_refused_and_the_excess_is_reported(self):
        inserted = b'<script src="/delivery-layer.js"></script>'
        download = PRIMARY.encode("utf-8").replace(b"</body>", inserted + b"</body>")
        entry = self.entry(sha256=hashlib.sha256(download).hexdigest(), sha256_basis=None, byte_length=len(download))
        (result,) = self.results(entry)
        self.assertEqual(self.codes(result, gate.ERROR), ["P2-DIGEST"])
        self.assertIn(f"is +{len(inserted)} against the document as filed", self.messages(result, "P2-DIGEST")[0])

    def test_a_header_field_of_an_entry_is_compared(self):
        (result,) = self.results(self.entry(form="20-F"))
        self.assertEqual(self.codes(result, gate.ERROR), ["P1-HEADER"])

    def test_an_entry_on_another_registry_is_not_checked(self):
        entry = self.entry(
            task_id="FA-007", registry="jp_edinet", filing_identifier="S100XXXX", source_url="https://api.example.org/documents/S100XXXX"
        )
        (result,) = self.results(entry)
        self.assertEqual((result["status"], self.codes(result)), ("unchecked", ["P0-RECORD"]))

    def test_an_edgar_entry_without_a_link_to_its_folder_is_a_record_error(self):
        (result,) = self.results(self.entry(source_url=None))
        self.assertEqual(self.codes(result, gate.ERROR), ["P0-RECORD"])

    def test_an_entry_without_an_identifier_or_listed_twice_is_a_record_error(self):
        results = self.results(self.entry(), self.entry(), self.entry(task_id=None), "text")
        self.assertEqual([result["status"] for result in results], ["fail", "fail", "fail", "pass"])
        self.assertIn("repeats the task_id FA-001", results[0]["findings"][0]["message"])

    def test_a_file_of_another_kind_is_an_input_error(self):
        path = self.root / "traces.json"
        path.write_text(json.dumps({"kind": "finaudit.traces", "traces": []}), encoding="utf-8")
        with self.assertRaises(gate.InputError):
            gate.load_corpus(path)
        with self.assertRaises(gate.InputError):
            gate.load_corpus(self.root / "absent.json")

    def test_the_command_reads_a_corpus_file(self):
        other = self.entry(
            task_id="FA-007", registry="kr_dart", filing_identifier="20260310002820", source_url="https://example.org/viewer"
        )
        path = self.corpus(self.entry(), self.entry(task_id="FA-002", sha256="f" * 64), other)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = gate.main(["--corpus", str(path), "--cache", str(self.cache_dir), "--offline"])
        self.assertEqual(status, 1)
        self.assertIn("3 task(s): 1 passed, 1 failed, 1 not checked", out.getvalue())


class CommandTests(GateCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = gate.main([*argv, "--cache", str(self.cache_dir), "--offline"])
        return status, out.getvalue(), err.getvalue()

    def write(self, name, payload):
        path = self.root / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_exit_status_zero_and_a_report_when_every_task_passes(self):
        tasks = self.write("tasks.json", {"tasks": [self.task()]})
        report = self.root / "report.json"
        status, out, _ = self.run_main("--tasks", str(tasks), "--json", str(report))
        self.assertEqual(status, 0)
        self.assertIn("1 task(s): 1 passed, 0 failed", out)
        self.assertIn("digest basis: edgar_submission", out)
        payload = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(payload["summary"], {"tasks": 1, "passed": 1, "failed": [], "unchecked": [], "findings_by_code": {}})

    def test_exit_status_one_when_a_task_fails(self):
        tasks = self.write("tasks.json", [self.task(filing__sha256="f" * 64)])
        status, out, _ = self.run_main("--tasks", str(tasks))
        self.assertEqual(status, 1)
        self.assertIn("x [P2-DIGEST]", out)
        self.assertIn("1 task(s): 0 passed, 1 failed", out)

    def test_warnings_alone_do_not_fail_the_gate(self):
        tasks = self.write("tasks.json", [self.task(ground_truth__citation__location="Note 7 \u2014 Shareholders' Equity")])
        status, out, _ = self.run_main("--tasks", str(tasks))
        self.assertEqual(status, 0)
        self.assertIn("! [P6-NOTE]", out)

    def test_a_task_that_was_not_checked_is_not_counted_as_passed_and_fails_the_gate(self):
        tasks = self.write("tasks.json", [self.task(), self.task(task_id="FA-002", filing__registry="jp_edinet")])
        report = self.root / "report.json"
        status, out, _ = self.run_main("--tasks", str(tasks), "--json", str(report))
        self.assertEqual(status, 1)
        self.assertIn("SKIP  FA-002", out)
        self.assertIn("2 task(s): 1 passed, 0 failed, 1 not checked", out)
        summary = json.loads(report.read_text(encoding="utf-8"))["summary"]
        self.assertEqual((summary["passed"], summary["failed"], summary["unchecked"]), (1, [], ["FA-002"]))

    def test_exit_status_two_on_an_input_error(self):
        tasks = self.write("tasks.json", [self.task(filing__accession_number="0000000001-26-000009")])
        status, out, err = self.run_main("--tasks", str(tasks))
        self.assertEqual(status, 2)
        self.assertEqual(out, "")
        self.assertIn("--offline forbids a download", err)

    def test_a_support_threshold_outside_the_unit_interval_is_a_usage_error(self):
        tasks = self.write("tasks.json", [self.task()])
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(io.StringIO()):
            gate.main(["--tasks", str(tasks), "--cache", str(self.cache_dir), "--offline", "--min-support", "1.5"])
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
