#!/usr/bin/env python3
"""Data schema 1.1.0, derived from the published 1.0.0 by additions only.

The site reads any 1.x file, and the validator in the trunk refuses a field the
schema does not name. So a new field needs a new schema, and an old file must
stay valid under it. This tool applies the additions to the published 1.0.0
schema and writes 1.1.0; nothing is removed and nothing required is added, so
every 1.0.0 file is a valid 1.1.0 file.

What 1.1.0 adds, and why:

* ``Filing.sha256_basis``: which bytes the digest covers. Without it a reader
  cannot reproduce the digest, because "the document" is not one byte sequence.
* ``Trace.additional_filings`` and ``Excerpt.accession_number``: a task that
  turns on two filings (a restatement and what it replaced) pins both.
* ``ModelResult.confidence_intervals``: the interval that belongs next to every
  rate, under the name the page deployed on 24 December 2026 already reads.
* ``ResultsFile.evidence_class``: ``existence`` below thirty tasks.
* ``ResultsFile.withdrawals``: what was published and later withdrawn.

    python tools/build_data_schema.py            # write 1.1.0
    python tools/build_data_schema.py --check    # fail if the file is out of date

Exit status: 0 written or up to date, 1 out of date with ``--check``.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any, Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
BASE = REPO_ROOT / "schemas" / "finaudit-data-1.0.0.schema.json"
DEFAULT_OUT = REPO_ROOT / "site" / "public" / "data" / "schema.json"

DIGEST_BASES = ("edgar_submission", "edgar_document")
ACCESSION_PATTERN = r"^\d{10}-\d{2}-\d{6}$"
DIGEST_PATTERN = "^[a-f0-9]{64}$"


def _add(properties: dict[str, Any], name: str, definition: dict[str, Any]) -> None:
    if name in properties:
        raise ValueError(f"the base schema already defines {name}")
    properties[name] = definition


def build(base: dict[str, Any]) -> dict[str, Any]:
    schema = copy.deepcopy(base)
    defs = schema["$defs"]

    filing = defs["Filing"]["properties"]
    filing["sha256"]["description"] = "SHA-256 of the pinned bytes, lowercase hex. `sha256_basis` says which bytes."
    _add(
        filing,
        "sha256_basis",
        {
            "description": (
                "The bytes `sha256` covers. edgar_submission: the filing's complete submission text file. "
                "edgar_document: `document` as filed, taken out of that file. A file written before 1.1.0 does not say."
            ),
            "type": "string",
            "enum": list(DIGEST_BASES),
        },
    )

    _add(
        defs["Excerpt"]["properties"],
        "accession_number",
        {
            "description": "The filing the excerpt is taken from, when it is one of `additional_filings` and not `filing`.",
            "type": "string",
            "pattern": ACCESSION_PATTERN,
        },
    )
    _add(
        defs["Trace"]["properties"],
        "additional_filings",
        {
            "description": "Other filings the task draws on, each pinned like `filing`. An excerpt names its filing by `accession_number`.",
            "type": "array",
            "items": {"$ref": "#/$defs/Filing"},
        },
    )

    defs["Interval"] = {
        "description": "A two-sided interval on a proportion.",
        "type": "object",
        "additionalProperties": False,
        "required": ["low", "high"],
        "properties": {"low": {"$ref": "#/$defs/Rate"}, "high": {"$ref": "#/$defs/Rate"}},
    }
    defs["RateIntervals"] = {
        "description": "Intervals on the rates of one run. A rate of zero on few tasks is a count, not a rate.",
        "type": "object",
        "additionalProperties": False,
        "required": ["confidence", "method", "silent_failure_rate", "silent_failure_upper_bound"],
        "properties": {
            "confidence": {"type": "number", "exclusiveMinimum": 0, "exclusiveMaximum": 1},
            "method": {"description": "Two-sided intervals are Wilson score intervals.", "const": "wilson"},
            "silent_failure_rate": {"$ref": "#/$defs/Interval"},
            "pass_rate": {"$ref": "#/$defs/Interval"},
            "false_refusal_rate": {"$ref": "#/$defs/Interval"},
            "silent_failure_upper_bound": {
                "description": "One-sided exact (Clopper-Pearson) upper bound on the silent failure rate at `confidence`.",
                "$ref": "#/$defs/Rate",
            },
        },
    }
    _add(defs["ModelResult"]["properties"], "confidence_intervals", {"$ref": "#/$defs/RateIntervals"})

    defs["Withdrawal"] = {
        "description": "Runs that were published and later withdrawn. The record stays when the rows go.",
        "type": "object",
        "additionalProperties": False,
        "required": ["withdrawn_at", "reason", "runs"],
        "properties": {
            "withdrawn_at": {"type": "string", "format": "date-time"},
            "reason": {"type": "string", "minLength": 1},
            "results_sha256": {
                "description": "SHA-256 of the results file as it was published.",
                "type": "string",
                "pattern": DIGEST_PATTERN,
            },
            "traces_sha256": {
                "description": "SHA-256 of the traces file as it was published.",
                "type": "string",
                "pattern": DIGEST_PATTERN,
            },
            "runs": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["run_id", "model_id"],
                    "properties": {
                        "run_id": {"type": "string", "minLength": 1},
                        "model_id": {"type": "string", "minLength": 1},
                        "display_name": {"type": "string", "minLength": 1},
                    },
                },
            },
            "tasks": {"type": "array", "items": {"type": "string", "minLength": 1}},
        },
    }
    results = defs["ResultsFile"]["properties"]
    _add(
        results,
        "evidence_class",
        {
            "description": (
                "existence: fewer than 30 tasks were graded; the table shows that a failure can happen and does not rank models. "
                "comparative: 30 tasks or more."
            ),
            "type": "string",
            "enum": ["existence", "comparative"],
        },
    )
    _add(results, "withdrawals", {"type": "array", "items": {"$ref": "#/$defs/Withdrawal"}})
    return schema


def render(base_path: Path = BASE) -> str:
    base = json.loads(base_path.read_text(encoding="utf-8"))
    return json.dumps(build(base), indent=2, ensure_ascii=False) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write data schema 1.1.0 from the published 1.0.0.")
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--check", action="store_true", help="compare instead of writing")
    args = parser.parse_args(argv)
    text = render(args.base)
    if args.check:
        current = args.out.read_text(encoding="utf-8") if args.out.is_file() else None
        if current != text:
            print(f"{args.out} is out of date; run tools/build_data_schema.py", file=sys.stderr)
            return 1
        print(f"{args.out} is up to date")
        return 0
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
