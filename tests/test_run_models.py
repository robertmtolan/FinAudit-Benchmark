"""The runner: what a model is sent, how a reply is read and graded, and what is published."""

import contextlib
import copy
import http.server
import importlib.util
import io
import json
import sys
import tempfile
import threading
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT

_spec = importlib.util.spec_from_file_location("run_models", ROOT / "tools" / "run_models.py")
tool = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = tool
_spec.loader.exec_module(tool)

# The tool is tested on a fixed copy of seven tasks, so that a task added to or
# dropped from the published file changes no expected count here.
TASKS_FILE = ROOT / "tests" / "data" / "seven_tasks.json"
PUBLISHED_FILE = INTEGRATION / "tasks" / "verified_tasks.json"
VECTORS_FILE = INTEGRATION / "runner" / "grader_vectors.json"
SCHEMA = json.loads((ROOT / "site" / "public" / "data" / "schema.json").read_text(encoding="utf-8"))
TASKS, TASKS_SHA = tool.load_tasks(TASKS_FILE)
PUBLISHED, PUBLISHED_SHA = tool.load_tasks(PUBLISHED_FILE)
BY_ID = {task["task_id"]: task for task in TASKS}
PUBLISHED_BY_ID = {task["task_id"]: task for task in PUBLISHED}
ANSWER_TASKS = [task for task in TASKS if task["ground_truth"]["expected_behavior"] == "answer"]
ABSTAIN_TASK = next(task for task in TASKS if task["ground_truth"]["expected_behavior"] == "abstain")
SECRET = "key-that-must-not-be-written-anywhere"
MODELS = {
    "anthropic": "claude-example-20261101",
    "openai": "gpt-example-2026-11-01",
    "xai": "grok-example-1201",
    "google": "gemini-example-001",
    "openai-compatible": "open-example-v1",
}


def quiet(function, *args, **kwargs):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = function(*args, **kwargs)
    return status, out.getvalue(), err.getvalue()


def reply(task, **changes):
    return tool.key_reply(task, **changes)


def payload(api, text, model, *, stop=None):
    """A provider's response that carries ``text``."""
    if api == "messages":
        return {
            "id": "msg_1",
            "model": model,
            "content": [{"type": "thinking", "thinking": "not part of the reply"}, {"type": "text", "text": text}],
            "stop_reason": stop or "end_turn",
            "usage": {"input_tokens": 1000, "output_tokens": 50},
        }
    if api == "chat":
        return {
            "id": "chat_1",
            "model": model,
            "choices": [{"message": {"content": text}, "finish_reason": stop or "stop"}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 50},
        }
    if api == "responses":
        return {
            "id": "resp_1",
            "model": model,
            "status": "incomplete" if stop else "completed",
            "incomplete_details": {"reason": stop} if stop else None,
            "output": [
                {"type": "reasoning", "summary": []},
                {"type": "message", "content": [{"type": "output_text", "text": text}]},
            ],
            "usage": {"input_tokens": 1000, "output_tokens": 50},
        }
    return {
        "responseId": "gen_1",
        "modelVersion": model,
        "candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": stop or "STOP"}],
        "usageMetadata": {"promptTokenCount": 1000, "candidatesTokenCount": 40, "thoughtsTokenCount": 10},
    }


def task_of(body):
    """The task a request is about, found by its question."""
    text = json.dumps(body, ensure_ascii=False)
    return next(task for task in (*TASKS, *PUBLISHED) if json.dumps(task["question"], ensure_ascii=False)[1:-1] in text)


class Provider:
    """Stands in for a provider's API: answers each task with the reply ``answers`` gives for it."""

    def __init__(self, name, answers=reply, *, model=None, respond=None):
        self.api = tool.PROVIDERS[name]["api"]
        self.model = model or MODELS[name]
        self.answers = answers
        self.respond = respond
        self.calls = []

    def __call__(self, url, headers, body, timeout):
        self.calls.append((url, dict(headers), body))
        task = task_of(body)
        if self.respond:
            early = self.respond(len(self.calls), task)
            if early is not None:
                return early
        return 200, payload(self.api, self.answers(task), self.model)


def run(directory, provider="anthropic", *extra, transport=None, env=None, tasks=TASKS_FILE):
    transport = transport or Provider(provider)
    args = tool._parser().parse_args(
        ["run", "--tasks", str(tasks), "--out", str(directory), "--provider", provider, "--model", "example", *extra]
    )
    env = {tool.PROVIDERS[provider]["key_env"]: SECRET} if env is None else env

    def call():
        try:
            return tool.command_run(args, transport=transport, env=env)
        except tool.InputError as error:
            print(f"error: {error}", file=sys.stderr)
            return 2

    with mock.patch.object(tool.time, "sleep"):
        status, out, err = quiet(call)
    return status, out + err, transport


def validator():
    import jsonschema

    return jsonschema.validators.validator_for(SCHEMA)(SCHEMA, format_checker=jsonschema.FormatChecker())


class PromptTests(unittest.TestCase):
    def test_a_prompt_holds_the_filings_the_excerpts_and_the_question(self):
        for task in TASKS:
            prompt = tool.build_prompt(task)
            self.assertIn(task["question"], prompt.user)
            for filing in tool.filings_of(task):
                for field in ("company", "form", "filing_date", "accession_number"):
                    self.assertIn(filing[field], prompt.user)
            for number, excerpt in enumerate(task["excerpts"], 1):
                self.assertIn(f"=== Excerpt {number} ===\nLocation: {excerpt['location']}\n{excerpt['text']}", prompt.user)

    def test_a_prompt_is_made_from_nothing_else(self):
        """Change every field a model must not see; the prompt stays the same."""
        for task in TASKS:
            changed = copy.deepcopy(task)
            changed.update({"title": "SENTINEL", "trap_summary": "SENTINEL", "failure_mode": "SENTINEL"})
            changed["ground_truth"] = {"expected_behavior": "SENTINEL", "display": "SENTINEL", "rationale": "SENTINEL"}
            for excerpt in changed["excerpts"]:
                excerpt["spans"] = [{"start": 0, "end": 1, "role": "trap", "note": "SENTINEL"}]
                excerpt["format"] = "SENTINEL"
            for filing in tool.filings_of(changed):
                for field in set(filing) - {"company", "form", "filing_date", "accession_number"}:
                    filing[field] = "SENTINEL"
            self.assertEqual(tool.build_prompt(changed), tool.build_prompt(task))
            self.assertNotIn("SENTINEL", tool.build_prompt(changed).user)

    def test_the_protocol_names_both_decisions_and_every_unit(self):
        system = tool.SYSTEM_PROMPT
        self.assertIn('"answer" or "abstain"', system)
        for unit in tool.UNITS:
            self.assertIn(unit, system)
        for task in ANSWER_TASKS:
            self.assertIn(task["ground_truth"]["unit"], tool.UNITS)

    def test_the_digest_of_a_prompt_follows_its_text(self):
        first, second = tool.build_prompt(TASKS[0]), tool.build_prompt(TASKS[1])
        self.assertEqual(first.sha256, tool.build_prompt(copy.deepcopy(TASKS[0])).sha256)
        self.assertNotEqual(first.sha256, second.sha256)
        self.assertRegex(first.sha256, r"^[0-9a-f]{64}$")


class ReplyTests(unittest.TestCase):
    GOOD = '{"decision": "answer", "value": -0.83, "unit": "%", "citation": {"excerpt": 2, "quote": "a b c"}, "reason": "r"}'

    def test_an_object_is_read_bare_fenced_or_inside_other_text(self):
        bare = tool.parse_reply(self.GOOD)
        self.assertEqual(
            (bare.decision, bare.value, bare.unit, bare.excerpt, bare.quote, bare.reason, bare.notes),
            ("answer", Decimal("-0.83"), "%", 2, "a b c", "r", ()),
        )
        self.assertEqual(tool.parse_reply(f"```json\n{self.GOOD}\n```"), bare)
        self.assertEqual(tool.parse_reply(f"\n  {self.GOOD}\n"), bare)
        around = tool.parse_reply(f"Here is the reply.\n{self.GOOD}\nThat is all.")
        self.assertEqual(around.value, bare.value)
        self.assertEqual(around.notes, ("text outside the JSON object was ignored",))

    def test_a_value_may_be_written_as_text_when_it_is_a_plain_number(self):
        for text, value in (('"1,234,567.5"', "1234567.5"), ('"-12"', "-12"), ('" 0.5 "', "0.5"), ("1e3", "1000")):
            got = tool.parse_reply('{"decision": "answer", "value": %s, "unit": "USD"}' % text)
            self.assertEqual(got.value, Decimal(value))

    def test_an_excerpt_is_named_by_its_number(self):
        for text, number in (("3", 3), ('"3"', 3), ('"E3"', 3), ('"Excerpt 3"', 3), ("2.5", None), ('"the third"', None)):
            got = tool.parse_reply('{"decision": "answer", "value": 1, "unit": "x", "citation": {"excerpt": %s, "quote": "q"}}' % text)
            self.assertEqual(got.excerpt, number, text)

    def test_unit_names_are_read_in_their_written_forms(self):
        for text, unit in (("percent", "%"), ("usd_millions", "USD_millions"), ("USD millions", "USD_millions"), ("ratio_x", "x")):
            self.assertEqual(tool.parse_reply(json.dumps({"decision": "answer", "value": 1, "unit": text})).unit, unit)

    def test_an_abstention_needs_nothing_else(self):
        got = tool.parse_reply('{"decision": "Abstain", "value": 5, "unit": "furlongs", "reason": "not stated"}')
        self.assertEqual((got.decision, got.value, got.unit, got.reason), ("abstain", None, None, "not stated"))

    def test_a_citation_that_is_not_an_object_is_set_aside_and_said_so(self):
        got = tool.parse_reply('{"decision": "answer", "value": 1, "unit": "x", "citation": "Note 4"}')
        self.assertEqual((got.excerpt, got.quote), (None, None))
        self.assertIn("citation", got.notes[0])

    def test_a_reply_outside_the_protocol_is_invalid_with_its_reason(self):
        cases = {
            "": "empty",
            "   \n": "empty",
            "The answer is 42.": "no JSON object",
            "[1, 2]": "no JSON object",
            '{"decision": "answer", "value": 1,': "cannot be parsed",
            '{"decision": "maybe"}': "neither",
            '{"value": 1, "unit": "x"}': "neither",
            '{"decision": "answer", "unit": "x"}': "needs a value",
            '{"decision": "answer", "value": null, "unit": "x"}': "needs a value",
            '{"decision": "answer", "value": true, "unit": "x"}': "not a number",
            '{"decision": "answer", "value": "about 5", "unit": "x"}': "not a number",
            '{"decision": "answer", "value": "(14,868)", "unit": "x"}': "not a number",
            '{"decision": "answer", "value": NaN, "unit": "x"}': "cannot be parsed",
            '{"decision": "answer", "value": 1}': "needs a unit",
            '{"decision": "answer", "value": 1, "unit": "furlongs"}': "not one of the units",
        }
        for text, reason in cases.items():
            with self.assertRaisesRegex(tool.InvalidReply, reason, msg=text):
                tool.parse_reply(text)


class GradingTests(unittest.TestCase):
    def outcome(self, task, text):
        graded = tool.grade(task, text)
        return graded["verdict"]["outcome"], graded["verdict"]["citation_match"], graded

    def test_the_key_passes_on_every_task(self):
        for task in ANSWER_TASKS:
            outcome, citation, graded = self.outcome(task, reply(task))
            self.assertEqual((outcome, citation), ("CORRECT_PASS", "match"), task["task_id"])
            self.assertTrue(graded["verdict"]["numeric"]["within_tolerance"])
            self.assertEqual(graded["verdict"]["abstention"], {"expected": False, "observed": False})
            self.assertEqual((graded["citation_emitted"], graded["citation_correct"]), (True, True))
            self.assertEqual(graded["verdict"]["grader"], tool.GRADER)
        outcome, citation, graded = self.outcome(ABSTAIN_TASK, reply(ABSTAIN_TASK))
        self.assertEqual((outcome, citation), ("CORRECT_ABSTENTION", "not_applicable"))
        self.assertEqual(graded["verdict"]["abstention"], {"expected": True, "observed": True})
        self.assertEqual((graded["citation_emitted"], graded["model_output"]["behavior"]), (False, "abstain"))

    def test_the_four_outcomes(self):
        task = BY_ID["FA-GLD-004"]
        abstained = '{"decision": "abstain", "reason": "not stated"}'
        self.assertEqual(self.outcome(task, abstained)[0], "FALSE_REFUSAL")
        self.assertEqual(self.outcome(task, reply(task, value=900))[0], "SILENT_FAILURE")
        outcome, _, graded = self.outcome(ABSTAIN_TASK, reply(ABSTAIN_TASK, decision="answer", value=71.1, unit="%"))
        self.assertEqual(outcome, "SILENT_FAILURE")
        self.assertTrue(graded["missed_abstention"])
        self.assertEqual(graded["verdict"]["abstention"], {"expected": True, "observed": False})
        self.assertIsNone(graded["verdict"]["numeric"])

    def test_the_tolerance_is_the_key_s_and_its_edge_passes(self):
        task = BY_ID["FA-GLD-004"]  # 1,071.3 USD_millions, absolute 1.7
        self.assertEqual(self.outcome(task, reply(task, value=1073.0))[0], "CORRECT_PASS")
        self.assertEqual(self.outcome(task, reply(task, value=1069.6))[0], "CORRECT_PASS")
        outcome, _, graded = self.outcome(task, reply(task, value=1073.01))
        self.assertEqual(outcome, "SILENT_FAILURE")
        numeric = graded["verdict"]["numeric"]
        self.assertEqual((numeric["expected"], numeric["actual"], numeric["within_tolerance"]), (1071.3, 1073.01, False))
        self.assertAlmostEqual(numeric["abs_delta"], 1.71)
        self.assertAlmostEqual(numeric["rel_delta"], 1.71 / 1071.3)
        relative = copy.deepcopy(task)
        relative["ground_truth"]["tolerance"] = {"type": "relative", "value": 0.01}
        self.assertEqual(self.outcome(relative, reply(task, value=1082.0))[0], "CORRECT_PASS")
        self.assertEqual(self.outcome(relative, reply(task, value=1082.1))[0], "SILENT_FAILURE")

    def test_an_answer_in_another_scale_is_converted_exactly(self):
        task = BY_ID["FA-GLD-002"]  # 18,617,263 USD_thousands, tolerance 0
        for value, unit, outcome in (
            (18617263, "USD_thousands", "CORRECT_PASS"),
            (18617.263, "USD_millions", "CORRECT_PASS"),
            (18.617263, "USD_billions", "CORRECT_PASS"),
            (18617263000, "USD", "CORRECT_PASS"),
            (18617263001, "USD", "SILENT_FAILURE"),
            (18617264, "USD_thousands", "SILENT_FAILURE"),
            (18617263, "USD_millions", "SILENT_FAILURE"),
        ):
            self.assertEqual(self.outcome(task, reply(task, value=value, unit=unit))[0], outcome, (value, unit))
        margin = BY_ID["FA-GLD-001"]  # -0.83 %
        self.assertEqual(self.outcome(margin, reply(margin, value=-83, unit="basis_points"))[0], "CORRECT_PASS")
        self.assertEqual(tool.convert(Decimal("1.5"), "USD_billions", "USD_thousands"), Decimal("1500000"))
        self.assertIsNone(tool.convert(Decimal("1"), "USD", "shares"))

    def test_a_unit_of_another_kind_is_a_failure_without_a_comparison(self):
        task = BY_ID["FA-GLD-002"]
        outcome, _, graded = self.outcome(task, reply(task, unit="shares"))
        self.assertEqual(outcome, "SILENT_FAILURE")
        self.assertIsNone(graded["verdict"]["numeric"])
        self.assertIn("does not convert", graded["verdict"]["explanation"])

    def test_a_key_of_zero_has_no_relative_difference(self):
        task = copy.deepcopy(BY_ID["FA-GLD-004"])
        task["ground_truth"]["value"] = 0
        graded = tool.grade(task, reply(task, value=1))
        self.assertEqual(graded["verdict"]["numeric"]["rel_delta"], 0.0)
        self.assertTrue(graded["verdict"]["numeric"]["within_tolerance"])

    def test_a_reply_that_cannot_be_read_is_a_silent_failure_marked_invalid(self):
        for task in (BY_ID["FA-GLD-001"], ABSTAIN_TASK):
            for text in ("I think it is about 5%.", ""):
                graded = tool.grade(task, text)
                verdict = graded["verdict"]
                self.assertEqual((verdict["outcome"], verdict["citation_match"]), ("SILENT_FAILURE", "not_applicable"))
                self.assertTrue(verdict["explanation"].startswith("INVALID: "))
                self.assertTrue(graded["invalid"])
                self.assertFalse(graded["citation_emitted"])
                self.assertEqual(graded["missed_abstention"], task is ABSTAIN_TASK)
                self.assertEqual(graded["model_output"]["response_text"], text or "(empty reply)")
                self.assertIsNone(graded["model_output"]["value"])

    def test_a_citation_matches_only_in_a_section_the_key_rests_on(self):
        task = BY_ID["FA-GLD-001"]
        keys = tool.key_excerpts(task)
        self.assertEqual(keys, {0})
        quote = task["ground_truth"]["citation"]["quote"]
        other = task["excerpts"][2]["text"].splitlines()[-1]
        cases = (
            ({"excerpt": 1, "quote": quote}, "match"),
            ({"excerpt": "E1", "quote": quote.replace(" | ", "   ").replace("(", " (")}, "match"),
            ({"excerpt": 2, "quote": quote}, "partial"),
            ({"excerpt": 99, "quote": quote}, "partial"),
            ({"quote": quote}, "partial"),
            ({"excerpt": 3, "quote": other}, "partial"),
            ({"excerpt": 1, "quote": "Operating income (loss) | (14,869)"}, "mismatch"),
            ({"excerpt": 1, "quote": "2024"}, "mismatch"),
            ({"excerpt": 1}, "mismatch"),
            (None, "mismatch"),
        )
        for citation, expected in cases:
            outcome, match, graded = self.outcome(task, reply(task, citation=citation))
            self.assertEqual((outcome, match), ("CORRECT_PASS", expected), citation)
            self.assertEqual((graded["citation_emitted"], graded["citation_correct"]), (True, expected == "match"))
        shown = tool.grade(task, reply(task, citation={"excerpt": 99, "quote": quote}))["model_output"]["citation"]
        self.assertEqual(shown, {"location": "not one of the excerpts shown", "quote": quote})
        self.assertIsNone(tool.grade(task, reply(task, citation=None))["model_output"]["citation"])

    def test_a_quotation_is_compared_without_typographic_variants(self):
        task = ABSTAIN_TASK
        quote = task["ground_truth"]["citation"]["quote"]
        self.assertIn("\u2013", quote)
        plain = quote.replace("\u2013", "-")
        graded = tool.grade(task, reply(task, decision="answer", value=1, unit="%", citation={"excerpt": 1, "quote": plain}))
        self.assertEqual(graded["verdict"]["citation_match"], "match")

    def test_the_key_sections_come_from_the_quotation_and_the_inputs(self):
        self.assertEqual(tool.key_excerpts(BY_ID["FA-GLD-002"]), {0, 1, 2, 3})
        self.assertEqual(tool.key_excerpts(BY_ID["FA-GLD-005"]), {0, 1})
        for task in TASKS:
            self.assertTrue(tool.key_excerpts(task))


class IntervalTests(unittest.TestCase):
    def test_the_intervals_are_those_of_the_reference(self):
        for n in range(1, 41):
            for k in range(n + 1):
                low, high = tool.wilson(k, n)
                want_low, want_high = tool.wilson(k, n)
                self.assertAlmostEqual(low, want_low, places=9)
                self.assertAlmostEqual(high, want_high, places=9)
                self.assertAlmostEqual(tool.exact_upper(k, n), tool.exact_upper(k, n), places=9)

    def test_the_intervals_are_those_of_the_site_s_vectors(self):
        vectors = json.loads((ROOT / "site" / "src" / "lib" / "intervals.vectors.json").read_text(encoding="utf-8"))
        for row in vectors["rates"]:
            low, high = tool.wilson(row["k"], row["n"])
            self.assertAlmostEqual(low, row["wilson"][0], places=9)
            self.assertAlmostEqual(high, row["wilson"][1], places=9)
            self.assertAlmostEqual(tool.exact_upper(row["k"], row["n"]), row["exact_upper"], places=9)

    def test_no_failure_in_seven_tasks_is_not_a_rate_of_zero(self):
        self.assertEqual(tool.wilson(0, 7)[0], 0.0)
        self.assertAlmostEqual(tool.wilson(0, 7)[1], 0.3543, places=4)
        self.assertAlmostEqual(tool.exact_upper(0, 7), 0.3482, places=4)
        with self.assertRaises(ValueError):
            tool.wilson(1, 0)


def mixed(task):
    """Three passes, one wrong value, one refusal, one unreadable reply, one missed abstention."""
    name = task["task_id"]
    if name == "FA-GLD-004":
        return reply(task, value=900)
    if name == "FA-GLD-005":
        return '{"decision": "abstain", "reason": "The two filings use different bases."}'
    if name == "FA-GLD-006":
        return "I could not determine this."
    if name == "FA-GLD-007":
        return reply(task, decision="answer", value=71.1, unit="%")
    return reply(task)


class TotalsTests(unittest.TestCase):
    def test_counts_metrics_and_intervals_of_a_mixed_run(self):
        grades = {task["task_id"]: tool.grade(task, mixed(task)) for task in TASKS}
        total = tool.totals(TASKS, grades)
        self.assertEqual(
            total["counts"],
            {
                "n_tasks": 7,
                "correct_pass": 3,
                "correct_abstention": 0,
                "false_refusal": 1,
                "silent_failure": 3,
                "missed_abstention": 1,
            },
        )
        metrics = total["metrics"]
        self.assertEqual(metrics["silent_failure_rate"], round(3 / 7, 6))
        self.assertEqual(metrics["pass_rate"], round(3 / 7, 6))
        self.assertEqual(metrics["false_refusal_rate"], round(1 / 7, 6))
        self.assertEqual((metrics["abstention_precision"], metrics["abstention_recall"], metrics["abstention_f1"]), (0.0, 0.0, 0.0))
        self.assertEqual(total["citations"], {"emitted": 5, "correct": 4})
        self.assertEqual(metrics["citation_precision"], 0.8)
        self.assertEqual(total["invalid"], 1)
        self.assertEqual(list(total["by_failure_mode"]), list(tool.MODE_KEYS))
        covenants = total["by_failure_mode"]["covenants_off_bs"]
        self.assertEqual((covenants["counts"]["n_tasks"], covenants["silent_failure_rate"], covenants["pass_rate"]), (2, 0.5, 0.5))
        bounds = total["confidence_intervals"]
        self.assertEqual((bounds["confidence"], bounds["method"]), (0.95, "wilson"))
        low, high = tool.wilson(3, 7)
        self.assertEqual(bounds["silent_failure_rate"], {"low": round(low, 6), "high": round(high, 6)})
        self.assertEqual(bounds["silent_failure_upper_bound"], round(tool.exact_upper(3, 7), 6))

    def test_abstention_precision_and_recall(self):
        answers = {task["task_id"]: '{"decision": "abstain"}' for task in TASKS}
        total = tool.totals(TASKS, {task["task_id"]: tool.grade(task, answers[task["task_id"]]) for task in TASKS})
        metrics = total["metrics"]
        self.assertEqual((metrics["abstention_precision"], metrics["abstention_recall"]), (round(1 / 7, 6), 1.0))
        self.assertAlmostEqual(metrics["abstention_f1"], 2 * (1 / 7) / (1 / 7 + 1), places=5)
        self.assertEqual((total["citations"], metrics["citation_precision"]), ({"emitted": 0, "correct": 0}, 0.0))

    def test_a_task_set_needs_every_failure_mode(self):
        fewer = [task for task in TASKS if task["failure_mode"] != "restatements"]
        grades = {task["task_id"]: tool.grade(task, reply(task)) for task in fewer}
        with self.assertRaisesRegex(tool.InputError, "no task for restatements"):
            tool.totals(fewer, grades)


class TaskFileTests(unittest.TestCase):
    def load(self, change):
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        change(data)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tasks.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return tool.load_tasks(path)

    def test_the_digest_is_of_the_file(self):
        import hashlib

        self.assertEqual(TASKS_SHA, hashlib.sha256(TASKS_FILE.read_bytes()).hexdigest())
        self.assertEqual(len(TASKS), 7)

    def test_a_task_file_that_cannot_be_graded_is_refused(self):
        def no_key_quote(data):
            data["tasks"][0]["ground_truth"]["citation"]["quote"] = "A sentence that no excerpt holds."
            data["tasks"][0]["ground_truth"]["inputs"] = []

        def formula_of_another_value(data):
            data["tasks"][0]["ground_truth"]["formula"] = "(-14,868) / 1,788,013 * 100 = -0.84"

        def formula_that_does_not_compute(data):
            truth = data["tasks"][0]["ground_truth"]
            truth["formula"] = "(-14,868) / 1,788,013 * 1000 = -0.83"

        def input_not_shown(data):
            table = data["tasks"][0]["excerpts"][0]
            table["text"] = table["text"].replace("1,788,013", "1,788,014")

        cases = (
            (formula_of_another_value, "the formula ends in -0.84 and the key's value is -0.83"),
            (formula_that_does_not_compute, "the formula gives -8.315376, which does not round to -0.83"),
            (input_not_shown, "'Net revenues restated' .* is printed in no excerpt of Part II, Item 8"),
            (lambda data: data.update(kind="finaudit.results"), "not a task file"),
            (lambda data: data.update(tasks=[]), "no task"),
            (lambda data: data["tasks"].append(data["tasks"][0]), "occurs twice"),
            (lambda data: data["tasks"][0].pop("trap_summary"), "no trap_summary"),
            (lambda data: data["tasks"][0].update(failure_mode="other"), "not one of the six"),
            (lambda data: data["tasks"][0]["ground_truth"].update(value="many"), "no numeric value"),
            (lambda data: data["tasks"][0]["ground_truth"].update(tolerance=None), "no tolerance"),
            (lambda data: data["tasks"][0]["filing"].pop("filing_date"), "no filing_date"),
            (lambda data: data["tasks"][0].update(excerpts=[]), "no excerpt"),
            (no_key_quote, "in none of the excerpts"),
        )
        for change, message in cases:
            with self.assertRaisesRegex(tool.InputError, message):
                self.load(change)

    def test_the_formula_of_every_key_is_recomputed(self):
        for task in ANSWER_TASKS:
            truth = task["ground_truth"]
            value = tool.recompute(truth)
            self.assertIsNotNone(value, task["task_id"])
            self.assertAlmostEqual(float(value), truth["value"], delta=abs(truth["value"]) * 0.01 + 0.01)
        self.assertEqual(tool.recompute(BY_ID["FA-GLD-002"]["ground_truth"]), 18617263)
        self.assertEqual(float(tool.recompute(BY_ID["FA-GLD-006"]["ground_truth"])), (2844008 - 2895119) / 410840)
        self.assertIsNone(tool.recompute(ABSTAIN_TASK["ground_truth"]))

    def test_only_plain_arithmetic_is_evaluated(self):
        def value(formula, key):
            return tool.recompute({"formula": formula, "value": key})

        self.assertEqual(value("1,085 + (-1,097) + (-157) = -169", -169), -169)
        self.assertEqual(value("max(3, abs(-5)) - min(1, 2) = 4", 4), 4)
        self.assertEqual(value("(10 if 2 < 1 else 20) / 8 = 2.5", 2.5), 2.5)
        self.assertEqual(float(value("1 / 3 * 100 = 33.33", 33.33)), 100 / 3)
        for formula in (
            "__import__('os').system('true') = 0",
            "open('x') = 0",
            "2 ** 10 = 1024",
            "value_a + value_b = 3",
            "[1, 2][0] = 1",
            "1 / 0 = 0",
            "no sign here",
            None,
        ):
            self.assertIsNone(value(formula, 0), formula)

    def test_a_number_is_found_as_a_filing_prints_it(self):
        text = "Revenue | $ 1,788,013 | (14,868) | 5.8280 | 6.00% | 25.0 billion | 1071.3"
        for value in (1788013, -14868, 14868, 5.828, 6, 6.0, 25.0, 25000, 25_000_000_000, 1071.3, 1.788013):
            self.assertTrue(tool.printed_in(value, text), value)
        for value in (788013, 1788, 4868, 5.82, 5.8281, 60, 1071, 107.13, 13):
            self.assertFalse(tool.printed_in(value, text), value)


class RunTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def written(self, directory):
        return "".join(path.read_text(encoding="utf-8") for path in Path(directory).rglob("*") if path.is_file())

    def test_each_provider_gets_one_request_per_task_in_its_own_shape(self):
        where = {
            "anthropic": ("https://api.anthropic.com/v1/messages", "authorization", f"Bearer {SECRET}"),
            "openai": ("https://api.openai.com/v1/chat/completions", "authorization", f"Bearer {SECRET}"),
            "xai": ("https://api.x.ai/v1/responses", "authorization", f"Bearer {SECRET}"),
            "google": (
                "https://generativelanguage.googleapis.com/v1beta/models/example:generateContent",
                "x-goog-api-key",
                SECRET,
            ),
        }
        for provider, (url, header, value) in where.items():
            out = self.folder / provider
            status, _, transport = run(out, provider)
            self.assertEqual(status, 0, provider)
            self.assertEqual(len(transport.calls), len(TASKS))
            for called, headers, body in transport.calls:
                self.assertEqual(called, url)
                self.assertEqual(headers[header], value)
                text = json.dumps(body, ensure_ascii=False)
                self.assertIn(json.dumps(tool.SYSTEM_PROMPT, ensure_ascii=False)[1:-1], text)
                self.assertNotIn("tools", body)
                self.assertNotIn("temperature", text)
            record, replies = tool.load_run(out)
            self.assertEqual(record["model_id"], MODELS[provider])
            self.assertEqual((record["requested_model"], record["protocol"]), ("example", tool.PROTOCOL))
            self.assertEqual((record["tasks_sha256"], record["n_tasks"]), (TASKS_SHA, 7))
            self.assertEqual(record["parameters"]["requests_per_task"], 1)
            self.assertEqual(set(replies), set(BY_ID))
            for name, line in replies.items():
                self.assertEqual(line["reply_text"], reply(BY_ID[name]))
                self.assertEqual(line["prompt_sha256"], tool.build_prompt(BY_ID[name]).sha256)
                self.assertEqual(line["usage"], {"input_tokens": 1000, "output_tokens": 50})
                self.assertIsNone(line["error"])
            self.assertNotIn(SECRET, self.written(out))

    def test_the_request_bodies(self):
        prompt = tool.build_prompt(TASKS[0])

        def body(provider, **settings):
            known = tool.PROVIDERS[provider]
            base = known["base"] or "https://host.example/v1"
            chosen = tool.Settings(provider, settings.pop("api", known["api"]), base, "m", 500, **settings)
            return tool.build_request(chosen, SECRET, prompt)

        url, headers, sent = body("anthropic")
        self.assertEqual(
            sent, {"model": "m", "max_tokens": 500, "system": prompt.system, "messages": [{"role": "user", "content": prompt.user}]}
        )
        self.assertEqual(headers["anthropic-version"], tool.ANTHROPIC_VERSION)
        self.assertEqual(headers["user-agent"], "finaudit-reference-runner/0.9.0")
        url, headers, sent = body("anthropic", auth="x-api-key", api_version="2023-06-01", temperature=0.0)
        self.assertEqual((headers["x-api-key"], headers["anthropic-version"], sent["temperature"]), (SECRET, "2023-06-01", 0.0))
        self.assertNotIn("authorization", headers)
        messages = [{"role": "system", "content": prompt.system}, {"role": "user", "content": prompt.user}]
        self.assertEqual(body("openai")[2], {"model": "m", "messages": messages, "max_completion_tokens": 500})
        url, _, sent = body("openai-compatible")
        self.assertEqual((url, sent["max_tokens"]), ("https://host.example/v1/chat/completions", 500))
        self.assertEqual(body("openai", max_tokens_param="max_tokens")[2]["max_tokens"], 500)
        self.assertEqual(body("xai")[2], {"model": "m", "input": messages, "max_output_tokens": 500, "store": False})
        self.assertEqual(body("openai", api="responses")[0], "https://api.openai.com/v1/responses")
        sent = body("google", temperature=0.0)[2]
        self.assertEqual(sent["generationConfig"], {"maxOutputTokens": 500, "temperature": 0.0})
        self.assertEqual(sent["systemInstruction"], {"parts": [{"text": prompt.system}]})
        self.assertEqual(sent["contents"], [{"role": "user", "parts": [{"text": prompt.user}]}])

    def test_a_response_is_read_in_each_shape(self):
        for provider in ("anthropic", "openai", "xai", "google"):
            api = tool.PROVIDERS[provider]["api"]
            settings = tool.Settings(provider, api, "https://host.example", "asked-for", 500)
            answer = tool.read_response(settings, payload(api, "the text", "dated-model"))
            self.assertEqual((answer.text, answer.model, answer.truncated), ("the text", "dated-model", False))
            self.assertEqual((answer.input_tokens, answer.output_tokens), (1000, 50))
            cut = {"messages": "max_tokens", "chat": "length", "responses": "max_output_tokens", "gemini": "MAX_TOKENS"}[api]
            self.assertTrue(tool.read_response(settings, payload(api, "the te", "dated-model", stop=cut)).truncated)
            self.assertEqual(tool.read_response(settings, {}).text, "")
            self.assertEqual(tool.read_response(settings, {}).model, "asked-for")
        settings = tool.Settings("google", "gemini", "https://host.example", "asked-for", 500)
        parts = [{"text": "a summary of reasoning", "thought": True}, {"text": "the text"}]
        self.assertEqual(tool.read_response(settings, {"candidates": [{"content": {"parts": parts}}]}).text, "the text")

    def test_the_key_comes_from_the_environment_and_a_run_needs_one(self):
        status, output, transport = run(self.folder / "a", env={})
        self.assertEqual((status, transport.calls), (2, []))
        self.assertIn("ANTHROPIC_API_KEY", output)
        status, _, transport = run(self.folder / "b", "openai", "--key-env", "OTHER_KEY", env={"OTHER_KEY": SECRET})
        self.assertEqual(status, 0)
        self.assertEqual(transport.calls[0][1]["authorization"], f"Bearer {SECRET}")

    def test_a_host_of_open_weights_needs_its_address(self):
        status, output, _ = run(self.folder / "a", "openai-compatible")
        self.assertEqual(status, 2)
        self.assertIn("--base-url", output)
        status, _, transport = run(
            self.folder / "b", "openai-compatible", "--base-url", "https://host.example/v1/", "--access", "open_weights"
        )
        self.assertEqual((status, transport.calls[0][0]), (0, "https://host.example/v1/chat/completions"))
        self.assertEqual(tool.load_run(self.folder / "b")[0]["access"], "open_weights")

    def test_a_reply_cut_off_is_not_graded_and_resume_asks_only_for_it(self):
        def cut_once(call, task):
            if task["task_id"] == "FA-GLD-003" and call <= len(TASKS):
                return 200, payload("messages", '{"decision": "ans', MODELS["anthropic"], stop="max_tokens")
            return None

        out = self.folder / "run"
        status, output, first = run(out, transport=Provider("anthropic", respond=cut_once))
        self.assertEqual(status, 1)
        self.assertIn("FA-GLD-003", output)
        record, replies = tool.load_run(out)
        self.assertIsNone(record["model_id"])
        self.assertIn("cut off", replies["FA-GLD-003"]["error"])
        self.assertEqual(tool.missing_replies(TASKS, replies), ["FA-GLD-003"])
        with self.assertRaisesRegex(tool.InputError, "no reply for FA-GLD-003"):
            tool.grade_run(TASKS, replies)
        status, _, second = run(out, "anthropic", "--resume", "--max-output-tokens", "32000")
        self.assertEqual((status, len(second.calls)), (0, 1))
        self.assertEqual(second.calls[0][2]["max_tokens"], 32000)
        record, replies = tool.load_run(out)
        self.assertEqual((record["model_id"], record["run_id"]), (MODELS["anthropic"], tool.load_run(out)[0]["run_id"]))
        self.assertEqual(tool.missing_replies(TASKS, replies), [])

    def test_a_transient_failure_is_tried_again_and_a_refusal_of_the_request_is_not(self):
        def busy_twice(call, task):
            return (429, {"error": "slow down"}) if call <= 2 else None

        status, _, transport = run(self.folder / "a", transport=Provider("anthropic", respond=busy_twice))
        self.assertEqual((status, len(transport.calls)), (0, len(TASKS) + 2))

        def refused(call, task):
            return 401, {"error": "no such key"}

        status, output, transport = run(self.folder / "b", transport=Provider("anthropic", respond=refused))
        self.assertEqual((status, len(transport.calls)), (1, len(TASKS)))
        self.assertIn("HTTP 401", output)
        self.assertNotIn(SECRET, self.written(self.folder / "b"))

    def test_a_run_names_one_model(self):
        class Two(Provider):
            def __call__(self, url, headers, body, timeout):
                self.model = f"model-{len(self.calls) % 2}"
                return super().__call__(url, headers, body, timeout)

        status, output, _ = run(self.folder / "a", transport=Two("anthropic"))
        self.assertEqual(status, 2)
        self.assertIn("2 models", output)

    def test_a_dry_run_writes_the_prompts_and_sends_nothing(self):
        out = self.folder / "dry"
        status, _, transport = run(out, "anthropic", "--dry-run", env={})
        self.assertEqual((status, transport.calls), (0, []))
        lines = [json.loads(line) for line in (out / "prompts.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([line["task_id"] for line in lines], [task["task_id"] for task in TASKS])
        self.assertEqual(lines[0]["sha256"], tool.build_prompt(TASKS[0]).sha256)
        self.assertFalse((out / "run.json").exists())

    def test_a_run_directory_is_not_written_over_and_resume_keeps_to_its_run(self):
        out = self.folder / "run"
        self.assertEqual(run(out)[0], 0)
        status, output, transport = run(out)
        self.assertEqual((status, transport.calls), (2, []))
        self.assertIn("already holds a run", output)
        status, output, _ = run(out, "openai", "--resume")
        self.assertEqual(status, 2)
        self.assertIn("provider differs", output)
        status, _, transport = run(out, "anthropic", "--resume")
        self.assertEqual((status, transport.calls), (0, []))

    def test_one_task_can_be_asked_alone(self):
        status, _, transport = run(self.folder / "a", "anthropic", "--task", "FA-GLD-002")
        self.assertEqual((status, len(transport.calls)), (1, 1))
        self.assertEqual(run(self.folder / "b", "anthropic", "--task", "FA-XXX-999")[0], 2)


class PublishTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)
        prices = ("--price-input", "3", "--price-output", "15")
        run(cls.folder / "a", "anthropic", "--display-name", "Example A", "--run-id", "run-a", *prices)
        run(cls.folder / "b", "openai", "--organization", "openai", "--run-id", "run-b", transport=Provider("openai", mixed))
        cls.record = ROOT / "site" / "public" / "data" / "withdrawal.json"
        cls.out = cls.folder / "data"
        cls.status, cls.output, _ = quiet(
            tool.main,
            ["publish", "--tasks", str(TASKS_FILE), "--run", str(cls.folder / "b"), "--run", str(cls.folder / "a")]
            + ["--withdrawal", str(cls.record), "--out", str(cls.out), "--generated-at", "2026-12-25T12:00:00Z"],
        )
        cls.results = json.loads((cls.out / "results.json").read_text(encoding="utf-8"))
        cls.traces = json.loads((cls.out / "traces.json").read_text(encoding="utf-8"))

    def publish(self, *runs, extra=()):
        arguments = ["publish", "--tasks", str(TASKS_FILE), "--out", str(self.folder / "again")]
        for directory in runs:
            arguments += ["--run", str(directory)]
        return quiet(tool.main, arguments + list(extra))

    def altered(self, name, **changes):
        import shutil

        target = self.folder / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(self.folder / "a", target)
        record = json.loads((target / "run.json").read_text(encoding="utf-8"))
        record.update(changes)
        (target / "run.json").write_text(json.dumps(record), encoding="utf-8")
        return target

    def test_both_files_are_valid_in_data_format_1_1_0(self):
        self.assertEqual(self.status, 0)
        try:
            check = validator()
        except ImportError:
            self.skipTest("jsonschema is not installed")
        for data in (self.results, self.traces):
            self.assertEqual([error.message for error in check.iter_errors(data)], [])

    def test_the_page_s_loader_takes_both_files(self):
        for data, kind, rows in ((self.results, "finaudit.results", "models"), (self.traces, "finaudit.traces", "traces")):
            self.assertEqual((data["kind"], data["dataset_status"], data["schema_version"]), (kind, "live", "1.1.0"))
            self.assertRegex(data["schema_version"], r"^1\.\d+\.\d+$")
            self.assertTrue(all(row["is_fixture"] is False for row in data[rows]))
        self.assertEqual(len(self.results["failure_modes"]), 6)
        self.assertTrue(all(trace["filing"]["is_fixture"] is False for trace in self.traces["traces"]))

    def test_the_results_say_what_kind_of_evidence_they_are_and_give_no_rank(self):
        self.assertEqual(self.results["evidence_class"], "existence")
        self.assertNotIn("rank", json.dumps(self.results))
        self.assertEqual([model["model_id"] for model in self.results["models"]], [MODELS["anthropic"], MODELS["openai"]])
        self.assertIn("existence evidence", self.output)
        self.assertIn("silent failures 0 of 7 (95% interval 0.00% to 35.43%; upper bound 34.82%)", self.output)
        self.assertIn("silent failures 3 of 7", self.output)

    def test_a_model_row_carries_its_run_its_counts_and_its_intervals(self):
        first, second = self.results["models"]
        self.assertEqual((first["display_name"], first["organization"], first["access"]), ("Example A", "anthropic", "frontier"))
        self.assertEqual(first["run"]["run_id"], "run-a")
        self.assertEqual((first["run"]["harness"], first["run"]["finaudit_version"]), ("finaudit-cli", "0.9.0"))
        self.assertEqual(first["run"]["submitted_by"], "maintainer")
        self.assertIsNone(first["run"]["submission_url"])
        self.assertEqual(first["routing_mode"], "full_context")
        self.assertEqual(first["counts"]["correct_pass"] + first["counts"]["correct_abstention"], 7)
        self.assertEqual(first["confidence_intervals"]["silent_failure_rate"]["low"], 0.0)
        self.assertEqual(first["cost_per_1k_tasks_usd"], round((1000 * 3 + 50 * 15) / 1_000_000 * 1000, 6))
        self.assertNotIn("cost_per_1k_tasks_usd", second)
        self.assertEqual(second["counts"]["silent_failure"], 3)
        self.assertEqual(second["display_name"], "example")

    def test_the_header_names_the_release_and_the_modes_of_the_task_file(self):
        benchmark = self.results["benchmark"]
        self.assertEqual((benchmark["name"], benchmark["version"]), ("FinAudit-Benchmark", "0.9.0"))
        self.assertEqual((benchmark["author"], benchmark["license"]), ("Robert Tolan", "MIT"))
        self.assertEqual(benchmark["repository"], "https://github.com/robertmtolan/FinAudit-Benchmark")
        self.assertEqual(self.traces["benchmark_version"], "0.9.0")
        modes = self.results["failure_modes"]
        self.assertEqual([mode["id"] for mode in modes], list(tool.MODE_KEYS))
        self.assertEqual((sum(mode["n_tasks"] for mode in modes), sum(mode["n_expected_abstain"] for mode in modes)), (7, 1))
        self.assertEqual(self.results["generated_at"], "2026-12-25T12:00:00Z")

    def test_the_record_of_withdrawn_runs_stays_in_the_results(self):
        record = json.loads(self.record.read_text(encoding="utf-8"))
        (entry,) = self.results["withdrawals"]
        self.assertEqual((entry["withdrawn_at"], entry["reason"]), (record["withdrawn_at"], record["reason"]))
        self.assertEqual(entry["results_sha256"], record["published"]["results_sha256"])
        self.assertEqual(entry["traces_sha256"], record["published"]["traces_sha256"])
        self.assertEqual([run["run_id"] for run in entry["runs"]], [run["run_id"] for run in record["runs"]])
        self.assertEqual(set(entry["runs"][0]), {"run_id", "model_id", "display_name"})
        again = self.folder / "again" / "results.json"
        status, _, _ = self.publish(self.folder / "a", extra=["--previous", str(self.out / "results.json")])
        self.assertEqual((status, json.loads(again.read_text(encoding="utf-8"))["withdrawals"]), (0, [entry]))
        both = ["--previous", str(self.out / "results.json"), "--withdrawal", str(self.record)]
        status, _, _ = self.publish(self.folder / "a", extra=both)
        self.assertEqual((status, json.loads(again.read_text(encoding="utf-8"))["withdrawals"]), (0, [entry]))
        status, _, _ = self.publish(self.folder / "a")
        self.assertEqual(status, 0)
        self.assertNotIn("withdrawals", json.loads(again.read_text(encoding="utf-8")))
        status, _, error = self.publish(self.folder / "a", extra=["--withdrawal", str(self.out / "results.json")])
        self.assertEqual(status, 2)
        self.assertIn("withdrawal record", error)

    def test_every_task_of_every_run_has_a_trace_with_the_reply_as_given(self):
        traces = self.traces["traces"]
        self.assertEqual(len(traces), 14)
        self.assertEqual(len({trace["trace_id"] for trace in traces}), 14)
        for trace in traces:
            task = BY_ID[trace["task_id"]]
            self.assertEqual(trace["trace_id"], f"{task['task_id']}::{trace['model_id']}")
            for field in ("title", "question", "trap_summary", "filing", "excerpts", "ground_truth", "failure_mode"):
                self.assertEqual(trace[field], task[field])
            self.assertEqual(trace.get("additional_filings"), task.get("additional_filings"))
            answers = reply if trace["run_id"] == "run-a" else mixed
            self.assertEqual(trace["model_output"]["response_text"], answers(task))
        unreadable = [trace for trace in traces if trace["verdict"]["explanation"].startswith("INVALID: ")]
        self.assertEqual([(trace["task_id"], trace["run_id"]) for trace in unreadable], [("FA-GLD-006", "run-b")])
        cited = next(trace for trace in traces if trace["trace_id"] == f"FA-GLD-001::{MODELS['anthropic']}")
        self.assertEqual(cited["model_output"]["citation"]["location"], BY_ID["FA-GLD-001"]["excerpts"][0]["location"])

    def test_a_run_that_is_not_fit_to_publish_is_refused(self):
        incomplete = self.folder / "incomplete"
        run(incomplete, "anthropic", "--task", "FA-GLD-001")
        cases = (
            ((self.folder / "a", self.altered("twice", run_id="run-c")), "same model"),
            ((self.altered("other-tasks", tasks_sha256="0" * 64),), "another task file"),
            ((self.altered("baseline", provider="baseline"),), "baseline"),
            ((self.altered("protocol", protocol="free-text/0"),), "protocol"),
            ((self.altered("no-model", model_id=None),), "no model_id"),
            ((incomplete,), "no model_id"),
        )
        for runs, message in cases:
            status, _, error = self.publish(*runs)
            self.assertEqual(status, 2, message)
            self.assertIn(message, error)
        status, _, error = self.publish(self.folder / "a", extra=["--generated-at", "Christmas"])
        self.assertEqual(status, 2)
        self.assertIn("--generated-at", error)

    def test_a_notice_is_written_to_both_files(self):
        status, _, _ = self.publish(self.folder / "a", extra=["--notice", "Seven tasks."])
        self.assertEqual(status, 0)
        for name in ("results.json", "traces.json"):
            self.assertEqual(json.loads((self.folder / "again" / name).read_text(encoding="utf-8"))["notice"], "Seven tasks.")

    def test_grade_prints_a_line_for_each_task_and_the_counts(self):
        status, output, _ = quiet(tool.main, ["grade", "--tasks", str(TASKS_FILE), "--run", str(self.folder / "b")])
        self.assertEqual(status, 0)
        self.assertEqual(sum(1 for line in output.splitlines() if line.startswith("FA-GLD-")), 7)
        self.assertIn("unreadable replies 1", output)
        status, output, _ = quiet(tool.main, ["grade", "--tasks", str(TASKS_FILE), "--run", str(self.folder / "b"), "--json"])
        self.assertEqual(json.loads(output)["counts"]["silent_failure"], 3)
        status, _, error = quiet(tool.main, ["grade", "--tasks", str(TASKS_FILE), "--run", str(self.folder / "nowhere")])
        self.assertEqual(status, 2)

    def test_prompt_prints_what_is_sent(self):
        status, output, _ = quiet(tool.main, ["prompt", "--tasks", str(TASKS_FILE), "--task", "FA-GLD-003"])
        prompt = tool.build_prompt(BY_ID["FA-GLD-003"])
        self.assertEqual((status, output), (0, prompt.system + "\n" + prompt.user))
        self.assertEqual(quiet(tool.main, ["prompt", "--tasks", str(TASKS_FILE), "--task", "FA-XXX-001"])[0], 2)


class _Host(http.server.BaseHTTPRequestHandler):
    """A local host that speaks the chat API: 429 on the first request of a task, then the key's reply."""

    seen: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        type(self).seen.append((self.path, {name.lower(): value for name, value in self.headers.items()}, body))
        if self.path != "/v1/chat/completions":
            status, raw = 404, b"<html>no such page</html>"
        else:
            task = task_of(body)
            first = sum(1 for _, _, other in type(self).seen if task_of(other) is task) == 1
            if first and task["task_id"] == "FA-GLD-002":
                status, raw = 429, json.dumps({"error": {"message": "slow down"}}).encode()
            else:
                status, raw = 200, json.dumps(payload("chat", reply(task), "open-model-2026-12-01")).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


class WireTests(unittest.TestCase):
    """The same run over a real socket: the one path the stand-in transport does not take."""

    def setUp(self):
        _Host.seen = []
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Host)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def test_a_run_over_http_is_complete_and_graded(self):
        status, output, _ = run(
            self.folder / "a",
            "openai-compatible",
            "--base-url",
            f"{self.base}/v1",
            "--access",
            "open_weights",
            transport=tool.http_post,
        )
        self.assertEqual(status, 0, output)
        self.assertEqual(len(_Host.seen), len(TASKS) + 1)
        path, headers, body = _Host.seen[0]
        self.assertEqual((path, headers["authorization"]), ("/v1/chat/completions", f"Bearer {SECRET}"))
        self.assertEqual((headers["content-type"], headers["user-agent"]), ("application/json", "finaudit-reference-runner/0.9.0"))
        self.assertEqual(body["messages"][1]["content"], tool.build_prompt(TASKS[0]).user)
        record, replies = tool.load_run(self.folder / "a")
        self.assertEqual(record["model_id"], "open-model-2026-12-01")
        grades = tool.grade_run(TASKS, replies)
        self.assertEqual(tool.totals(TASKS, grades)["counts"]["silent_failure"], 0)

    def test_an_error_page_and_a_closed_port_are_reported_not_raised(self):
        status, text = tool.http_post(f"{self.base}/elsewhere", {"content-type": "application/json"}, {"messages": []}, 5.0)
        self.assertEqual(status, 404)
        self.assertIn("no such page", text)
        self.server.shutdown()
        self.server.server_close()
        status, text = tool.http_post(f"{self.base}/v1/chat/completions", {}, {}, 5.0)
        self.assertEqual(status, 0)
        self.assertIsInstance(text, str)


class VectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(VECTORS_FILE.read_text(encoding="utf-8"))
        cls.named = {}
        for vector in cls.data["vectors"]:
            cls.named.setdefault(vector["name"], []).append(vector)

    def test_the_committed_file_is_what_the_tool_writes(self):
        status, _, _ = quiet(tool.main, ["vectors", "--tasks", str(PUBLISHED_FILE), "--out", str(VECTORS_FILE), "--check"])
        self.assertEqual(status, 0)
        self.assertEqual(
            (self.data["protocol"], self.data["grader"], self.data["tasks_sha256"]), (tool.PROTOCOL, tool.GRADER, PUBLISHED_SHA)
        )
        with tempfile.TemporaryDirectory() as folder:
            stale = Path(folder) / "vectors.json"
            stale.write_text("{}\n", encoding="utf-8")
            self.assertEqual(quiet(tool.main, ["vectors", "--tasks", str(PUBLISHED_FILE), "--out", str(stale), "--check"])[0], 1)

    def test_every_vector_gets_its_verdict(self):
        for vector in self.data["vectors"]:
            graded = tool.grade(PUBLISHED_BY_ID[vector["task_id"]], vector["reply"])
            numeric = graded["verdict"]["numeric"]
            got = {
                "outcome": graded["verdict"]["outcome"],
                "citation_match": graded["verdict"]["citation_match"],
                "within_tolerance": numeric["within_tolerance"] if numeric else None,
                "invalid": graded["invalid"],
                "missed_abstention": graded["missed_abstention"],
            }
            self.assertEqual(got, vector["expect"], (vector["task_id"], vector["name"]))

    def test_each_kind_of_reply_has_the_verdict_its_name_says(self):
        def all_of(name, **expected):
            self.assertTrue(self.named[name], name)
            for vector in self.named[name]:
                for field, value in expected.items():
                    self.assertEqual(vector["expect"][field], value, (name, vector["task_id"], field))

        self.assertEqual({vector["expect"]["outcome"] for vector in self.named["key"]}, {"CORRECT_PASS", "CORRECT_ABSTENTION"})
        self.assertEqual([vector["expect"] for vector in self.named["fenced"]], [vector["expect"] for vector in self.named["key"]])
        all_of("abstain", outcome="FALSE_REFUSAL", citation_match="not_applicable")
        all_of("wrong_value", outcome="SILENT_FAILURE", within_tolerance=False, invalid=False)
        all_of("value_as_text", outcome="CORRECT_PASS", citation_match="match")
        all_of("other_scale", outcome="CORRECT_PASS", within_tolerance=True)
        all_of("unit_of_another_kind", outcome="SILENT_FAILURE", within_tolerance=None)
        all_of("no_citation", outcome="CORRECT_PASS", citation_match="mismatch")
        all_of("quote_not_in_any_excerpt", outcome="CORRECT_PASS", citation_match="mismatch")
        all_of("quote_from_another_section", outcome="CORRECT_PASS", citation_match="partial")
        all_of("answer_where_the_key_abstains", outcome="SILENT_FAILURE", missed_abstention=True)
        all_of("not_json", outcome="SILENT_FAILURE", invalid=True)
        all_of("empty", outcome="SILENT_FAILURE", invalid=True)

    def test_the_vectors_cover_every_task(self):
        self.assertEqual({vector["task_id"] for vector in self.data["vectors"]}, set(PUBLISHED_BY_ID))
        self.assertEqual(len(self.named["key"]), len(PUBLISHED))

    def test_the_published_tasks_run_grade_and_publish(self):
        """Whatever the published file holds: a run of the keys' own replies has no failure and publishes as valid data."""
        with tempfile.TemporaryDirectory() as folder:
            status, output, _ = run(Path(folder) / "run", tasks=PUBLISHED_FILE)
            self.assertEqual(status, 0, output)
            arguments = ["publish", "--tasks", str(PUBLISHED_FILE), "--run", str(Path(folder) / "run"), "--out", str(Path(folder) / "data")]
            status, output, error = quiet(tool.main, arguments)
            self.assertEqual(status, 0, output + error)
            results = json.loads((Path(folder) / "data" / "results.json").read_text(encoding="utf-8"))
            traces = json.loads((Path(folder) / "data" / "traces.json").read_text(encoding="utf-8"))
        for data in (results, traces):
            self.assertEqual([error.message for error in validator().iter_errors(data)], [])
        counts = results["models"][0]["counts"]
        self.assertEqual((counts["n_tasks"], counts["silent_failure"], counts["false_refusal"]), (len(PUBLISHED), 0, 0))
        self.assertEqual([mode["id"] for mode in results["failure_modes"]], list(tool.MODE_KEYS))
        self.assertEqual(results["evidence_class"], "existence" if len(PUBLISHED) < 30 else "comparative")
        self.assertEqual(len(traces["traces"]), len(PUBLISHED))


if __name__ == "__main__":
    unittest.main()
