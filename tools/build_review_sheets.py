#!/usr/bin/env python3
"""Write the tasks of a task file as sheets a person can read against the filings and sign.

    python tools/build_review_sheets.py --tasks tasks.json --out review_sheets.md
    python tools/build_review_sheets.py --tasks tasks.json --out review_sheets.md --check

A task is scored only after a person has opened the filing and agreed with the
key. A sheet puts what that person needs in one place: the question, the key
and its computation, where each figure is printed, the wrong answer the task
is built around, and what the model is shown. Every line comes from the task
file; nothing is added.

Exit status: 0 done, 1 the sheets are out of date, 2 usage or input error.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import run_models  # noqa: E402


def _filing(filing: Mapping[str, Any]) -> str:
    text = f"{filing['company']}, Form {filing['form']}, filed {filing['filing_date']}, accession number {filing['accession_number']}"
    url = filing.get("edgar_url") or filing.get("source_url")
    return f"{text} ([document]({url}))" if url else text


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _printed(task: Mapping[str, Any], value: Any) -> str:
    """The numbers of the excerpts that print a figure."""
    found = [
        str(number)
        for number, excerpt in enumerate(task["excerpts"], 1)
        if run_models.printed_in(value, run_models.canonical(excerpt["text"]))
    ]
    return ", ".join(found) or "none"


def _recomputed(truth: Mapping[str, Any]) -> str:
    value = run_models.recompute(truth)
    if value is None:
        return "**Recomputed.** Not by the tool: the formula is not plain arithmetic. Redo it by hand."
    return f"**Recomputed.** The arithmetic gives {float(value):.6f}, which rounds to the key."


def _sheet(task: Mapping[str, Any], tasks_name: str) -> list[str]:
    truth = task["ground_truth"]
    lines = [f"## {task['task_id']}: {task['title']}", "", f"Failure mode: `{task['failure_mode']}`", ""]
    lines += ["**Filings.**", ""]
    lines += [f"- {_filing(filing)}" for filing in run_models.filings_of(task)]
    lines += ["", "**Question.** " + task["question"], ""]
    if truth["expected_behavior"] == "abstain":
        lines += [f"**Key.** Abstain. {truth['display']}", ""]
    else:
        tolerance = truth["tolerance"]
        lines += [
            f"**Key.** {truth['display']} (`{truth['value']}` in `{truth['unit']}`; tolerance: {tolerance['type']} {tolerance['value']})",
            "",
            f"**Computation.** `{truth['formula']}`",
            "",
            _recomputed(truth),
            "",
            "| Input | Value | Unit | Read from | Printed in excerpt |",
            "|---|---|---|---|---|",
        ]
        lines += [
            f"| {_cell(item['label'])} | {item['value']} | `{item['unit']}` | {_cell(item['source'])} | {_printed(task, item['value'])} |"
            for item in truth["inputs"]
        ]
        lines.append("")
    citation = truth["citation"]
    lines += [f'**Citation.** {citation["location"]}: "{_cell(citation["quote"])}"', ""]
    lines += ["**The wrong answer the task is built around.** " + task["trap_summary"], ""]
    lines += ["**Why the key is right.** " + truth["rationale"], ""]
    rests_on = run_models.key_excerpts(task)
    lines += [f"**What the model is shown.** {len(task['excerpts'])} excerpts and the question:", ""]
    lines += [
        f"{number}. {excerpt['location']} ({excerpt['format']}, {len(excerpt['text'])} characters)"
        + (". The key rests on this section" if number - 1 in rests_on else "")
        for number, excerpt in enumerate(task["excerpts"], 1)
    ]
    lines += [
        "",
        f"The whole prompt: `python tools/run_models.py prompt --tasks {tasks_name} --task {task['task_id']}`",
        "",
        "- [ ] Each input is in the filing at the place named, with the value shown",
        "- [ ] The computation gives the key, and the question fixes the unit and the rounding",
        "- [ ] The question can be answered from the excerpts alone, or cannot, as the key says",
        "- [ ] The wrong answer described is one a careful reader could give",
        "- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut",
        "",
        "Read and agreed (name, date): ____________________",
        "",
    ]
    return lines


def render(path: Path) -> str:
    tasks, digest = run_models.load_tasks(path)
    abstain = sum(1 for task in tasks if task["ground_truth"]["expected_behavior"] == "abstain")
    lines = [
        "# Review sheets",
        "",
        f"{len(tasks)} tasks of FinAudit-Benchmark, {abstain} of them with an abstention as the key. "
        "Generated from the task file; not edited by hand.",
        "",
        f"Task file: `{path.name}`, SHA-256 `{digest}`",
        "",
        "For each task, open the filing at the section named, find each input, redo the computation, "
        "and tick the five boxes or drop the task. "
        "The gates check figures and quotations against the filings. They do not check a citation of an "
        "accounting standard or a rule against its text; the fifth box is for that. "
        "A signature is for the task file with the SHA-256 above; a change to the file needs a new reading.",
        "",
        f"**Sign-off status:** Pending human review (0/{len(tasks)} signed; ready for independent human sign-off).",
        "",
    ]
    for task in tasks:
        lines += _sheet(task, path.name)
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="compare with the file instead of writing it")
    args = parser.parse_args(argv)
    try:
        text = render(args.tasks)
    except run_models.InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.check:
        if not args.out.exists() or args.out.read_text(encoding="utf-8") != text:
            print(f"{args.out} is out of date; run without --check")
            return 1
        print(f"{args.out} is up to date")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
