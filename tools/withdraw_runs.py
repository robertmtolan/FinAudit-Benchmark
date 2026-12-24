#!/usr/bin/env python3
"""Withdraw published runs from a results file and its traces file, and keep a record of it.

A published result that proves unsound is not edited and is not deleted
silently. It is withdrawn: the rows and their traces leave the data files the
site reads, and a record states what was withdrawn, when and why. The record
carries the SHA-256 of both files as they stood, so the withdrawn publication
can still be identified by anyone who kept a copy.

    python tools/withdraw_runs.py --results results.json --traces traces.json \\
        --out withdrawn/ --reason "The six pilot tasks do not pass the pin gate."

    python tools/withdraw_runs.py ... --run-id RUN_A --run-id RUN_B   # only these runs

Without ``--run-id`` every run is withdrawn. Nothing else in either file is
changed except ``generated_at``. The output directory receives ``results.json``,
``traces.json`` and ``withdrawal.json``; the input files are never written to.

A results file with an empty ``models`` list and a traces file with an empty
``traces`` list are valid in the published data format, and the site shows
them as "no verified runs have been published yet".

Exit status: 0 done, 2 usage or input error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

RESULTS_KIND = "finaudit.results"
TRACES_KIND = "finaudit.traces"
_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


class InputError(Exception):
    """The input cannot be used (exit status 2)."""


def _load(path: Path, kind: str, list_field: str) -> tuple[dict[str, Any], str]:
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error
    if not isinstance(data, dict) or data.get("kind") != kind or not isinstance(data.get(list_field), list):
        raise InputError(f'{path}: expected a file of kind "{kind}" with a "{list_field}" list')
    return data, hashlib.sha256(raw).hexdigest()


def _run_id(model: Any) -> str | None:
    run = model.get("run") if isinstance(model, dict) else None
    run_id = run.get("run_id") if isinstance(run, dict) else None
    return run_id if isinstance(run_id, str) else None


def withdraw(
    results: dict[str, Any],
    traces: dict[str, Any],
    *,
    run_ids: Sequence[str] | None,
    reason: str,
    withdrawn_at: str,
    digests: dict[str, str],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """The two files without the named runs (all runs when ``run_ids`` is empty), and the record."""
    if not reason.strip():
        raise InputError("a withdrawal states its reason")
    if not _TIMESTAMP.match(withdrawn_at):
        raise InputError("the time of withdrawal is written in UTC as YYYY-MM-DDTHH:MM:SSZ")
    published = [run_id for run_id in map(_run_id, results["models"]) if run_id is not None]
    if len(published) != len(results["models"]):
        raise InputError("every row of the results file must carry run.run_id")
    if not published:
        raise InputError("the results file lists no runs; there is nothing to withdraw")
    chosen = list(dict.fromkeys(run_ids or published))
    unknown = [run_id for run_id in chosen if run_id not in published]
    if unknown:
        raise InputError(f"not in the results file: {', '.join(unknown)} (published: {', '.join(published)})")

    withdrawn_rows = [model for model in results["models"] if _run_id(model) in chosen]
    withdrawn_traces = [trace for trace in traces["traces"] if isinstance(trace, dict) and trace.get("run_id") in chosen]
    record = {
        "kind": "finaudit.withdrawal",
        "withdrawn_at": withdrawn_at,
        "reason": reason.strip(),
        "published": {
            "results_generated_at": results.get("generated_at"),
            "results_sha256": digests["results"],
            "traces_generated_at": traces.get("generated_at"),
            "traces_sha256": digests["traces"],
            "benchmark_version": (results.get("benchmark") or {}).get("version"),
        },
        "runs": [
            {
                "run_id": _run_id(model),
                "model_id": model.get("model_id"),
                "display_name": model.get("display_name"),
                "date": (model.get("run") or {}).get("date"),
                "counts": model.get("counts"),
                "traces": sum(1 for trace in withdrawn_traces if trace.get("run_id") == _run_id(model)),
            }
            for model in withdrawn_rows
        ],
        "tasks": sorted({trace.get("task_id") for trace in withdrawn_traces if isinstance(trace.get("task_id"), str)}),
        "runs_remaining": len(results["models"]) - len(withdrawn_rows),
        "traces_remaining": len(traces["traces"]) - len(withdrawn_traces),
    }
    new_results = {**results, "generated_at": withdrawn_at, "models": [m for m in results["models"] if _run_id(m) not in chosen]}
    new_traces = {
        **traces,
        "generated_at": withdrawn_at,
        "traces": [t for t in traces["traces"] if not (isinstance(t, dict) and t.get("run_id") in chosen)],
    }
    return new_results, new_traces, record


def _write(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Withdraw published runs and record the withdrawal.")
    parser.add_argument("--results", type=Path, required=True, help='the published file of kind "finaudit.results"')
    parser.add_argument("--traces", type=Path, required=True, help='the published file of kind "finaudit.traces"')
    parser.add_argument("--out", type=Path, required=True, help="directory for results.json, traces.json and withdrawal.json")
    parser.add_argument("--reason", required=True, help="one sentence a reader of the record can check")
    parser.add_argument("--run-id", action="append", default=[], help="withdraw only this run (repeatable); default: every run")
    parser.add_argument("--withdrawn-at", help="UTC time as YYYY-MM-DDTHH:MM:SSZ (default: now)")
    args = parser.parse_args(argv)

    withdrawn_at = args.withdrawn_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        results, results_digest = _load(args.results, RESULTS_KIND, "models")
        traces, traces_digest = _load(args.traces, TRACES_KIND, "traces")
        if args.out.resolve() in {args.results.resolve().parent, args.traces.resolve().parent}:
            raise InputError("--out must not be the directory of the published files: they are the evidence of what was published")
        new_results, new_traces, record = withdraw(
            results,
            traces,
            run_ids=args.run_id,
            reason=args.reason,
            withdrawn_at=withdrawn_at,
            digests={"results": results_digest, "traces": traces_digest},
        )
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    _write(args.out / "results.json", new_results)
    _write(args.out / "traces.json", new_traces)
    _write(args.out / "withdrawal.json", record)
    for run in record["runs"]:
        print(f"withdrawn  {run['run_id']}  ({run['display_name']}; {run['traces']} trace(s))")
    print(f"{len(record['runs'])} run(s) withdrawn; {record['runs_remaining']} run(s) and {record['traces_remaining']} trace(s) remain")
    return 0


if __name__ == "__main__":
    sys.exit(main())
