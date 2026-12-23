"""Unit tests for Hugging Face JSONL/Parquet export, DATASET_CARD.md, and CLI subcommands."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
import yaml
from click.testing import CliRunner

from edgar_pipeline.cli import main
from edgar_pipeline.hf_export import (
    PARQUET_SCHEMA,
    ExportVerificationError,
    HuggingFaceExporter,
    generate_canary,
)
from edgar_pipeline.models import BenchmarkTask


def test_hf_export_jsonl_parquet_canary_and_dataset_card(
    pinned_filing_env: dict[str, Any],
    sample_valid_tasks: list[BenchmarkTask],
    tmp_path: Path,
) -> None:
    out_dir = tmp_path / "hf_export"
    exporter = HuggingFaceExporter(data_dir=pinned_filing_env["data_dir"], version="1.0")
    res = exporter.export(sample_valid_tasks, output_dir=out_dir, require_verification=True)

    # Deterministic SHA-256 canary format
    assert re.fullmatch(r"FINAUDIT_CANARY_V1_[0-9a-f]{64}", res.canary)
    assert res.canary == generate_canary(version="1.0")
    assert res.split_counts == {"public_dev": 1, "private_eval": 1}

    # Verify JSONL + Parquet contents & Arrow schema for both splits.
    for split, expected_count in res.split_counts.items():
        jsonl_path = res.jsonl_files[split]
        parquet_path = res.parquet_files[split]
        assert jsonl_path.exists()
        assert parquet_path.exists()

        jsonl_rows = [
            json.loads(line)
            for line in jsonl_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert len(jsonl_rows) == expected_count
        assert all(r["canary"] == res.canary for r in jsonl_rows)
        assert all(r["provenance_verified"] is True for r in jsonl_rows)
        assert all(r["filing_sha256"] == pinned_filing_env["manifest"].sha256 for r in jsonl_rows)

        table = pq.read_table(parquet_path)
        assert table.schema.equals(PARQUET_SCHEMA)
        assert table.num_rows == expected_count
        py_rows = table.to_pylist()
        assert py_rows[0]["task_id"] == jsonl_rows[0]["task_id"]
        assert py_rows[0]["canary"] == res.canary
        assert py_rows[0]["ground_truth_value"] == pytest.approx(jsonl_rows[0]["ground_truth_value"])

    # Verify DATASET_CARD.md frontmatter + Robert Tolan BibTeX + canary.
    card = res.dataset_card_path.read_text(encoding="utf-8")
    assert card.startswith("---\n")
    parts = card.split("---\n", 2)
    frontmatter = yaml.safe_load(parts[1])
    assert frontmatter["license"] == "mit"
    assert frontmatter["pretty_name"] == "FinAudit-Benchmark"
    assert "en" in frontmatter["language"]
    assert res.canary in card
    assert "Robert Tolan" in card
    assert "github.com/robertmtolan/FinAudit-Benchmark" in card
    assert "@misc{tolan2026finaudit" in card

    # Verify dataset_info.json
    info = json.loads(res.dataset_info_path.read_text(encoding="utf-8"))
    assert info["total_tasks"] == 2
    assert info["canary"] == res.canary
    assert "data/public_dev.parquet" in info["checksums_sha256"]


def test_hf_export_blocks_unverified_buggy_tasks(
    pinned_filing_env: dict[str, Any],
    sample_valid_tasks: list[BenchmarkTask],
    tmp_path: Path,
) -> None:
    broken = sample_valid_tasks[0].model_copy(
        deep=True, update={"task_id": "BROKEN-TASK", "ground_truth_value": 999.0}
    )
    exporter = HuggingFaceExporter(data_dir=pinned_filing_env["data_dir"])
    with pytest.raises(ExportVerificationError, match="BROKEN-TASK"):
        exporter.export([broken], output_dir=tmp_path / "blocked", require_verification=True)


def test_cli_parse_verify_and_export_hf(
    pinned_filing_env: dict[str, Any],
    sample_valid_tasks: list[BenchmarkTask],
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    data_dir = pinned_filing_env["data_dir"]
    fdir = pinned_filing_env["filing_dir"]

    # 1. `edgar-pipeline parse`
    r_parse = runner.invoke(main, ["parse", "--filing-dir", str(fdir)])
    assert r_parse.exit_code == 0, r_parse.output
    parse_out = json.loads(r_parse.output)
    assert parse_out["table_chunks"] == 2
    assert "NOTE_12" in parse_out["sections_detected"]

    # Write tasks to YAML file for CLI verify & export-hf
    tasks_yaml = tmp_path / "tasks.yaml"
    tasks_yaml.write_text(
        yaml.safe_dump([t.model_dump() for t in sample_valid_tasks], sort_keys=False),
        encoding="utf-8",
    )

    # 2. `edgar-pipeline verify` (passing)
    report_path = tmp_path / "report.json"
    r_verify = runner.invoke(
        main,
        [
            "verify",
            "--tasks",
            str(tasks_yaml),
            "--data-dir",
            str(data_dir),
            "--report",
            str(report_path),
        ],
    )
    assert r_verify.exit_code == 0, r_verify.output
    v_out = json.loads(r_verify.output)
    assert v_out["passed_tasks"] == 2
    assert v_out["failed_tasks"] == 0

    # 3. `edgar-pipeline verify` (failing task -> exit code 1)
    bad_yaml = tmp_path / "bad_task.yaml"
    bad_task = sample_valid_tasks[0].model_copy(deep=True, update={"ground_truth_value": 123.45})
    bad_yaml.write_text(yaml.safe_dump(bad_task.model_dump(), sort_keys=False), encoding="utf-8")
    r_bad = runner.invoke(
        main,
        ["verify", "--tasks", str(bad_yaml), "--data-dir", str(data_dir)],
    )
    assert r_bad.exit_code == 1

    # 4. `edgar-pipeline export-hf`
    hf_out_dir = tmp_path / "cli_hf_out"
    r_export = runner.invoke(
        main,
        [
            "export-hf",
            "--tasks",
            str(tasks_yaml),
            "--data-dir",
            str(data_dir),
            "--output-dir",
            str(hf_out_dir),
        ],
    )
    assert r_export.exit_code == 0, r_export.output
    exp_out = json.loads(r_export.output)
    assert exp_out["splits"] == {"public_dev": 1, "private_eval": 1}
    assert Path(exp_out["dataset_card"]).exists()

    # 5. `edgar-pipeline fetch` without User-Agent fails cleanly with exit 1
    r_fetch = runner.invoke(
        main,
        ["fetch", "--cik", "0000320193", "--data-dir", str(data_dir)],
        env={"SEC_EDGAR_USER_AGENT": ""},
    )
    assert r_fetch.exit_code == 1
    assert "User-Agent" in r_fetch.output
