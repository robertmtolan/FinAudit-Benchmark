"""Hugging Face datasets-ready JSONL/Parquet exporter and DATASET_CARD.md generator."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from edgar_pipeline.models import (
    VALID_SPLITS,
    BenchmarkTask,
    FilingManifest,
    VerificationReport,
    normalize_accession,
    normalize_cik,
)
from edgar_pipeline.sec_client import SecEdgarClient, sha256_file
from edgar_pipeline.verifier import DEFAULT_EPSILON, TaskVerifier

PARQUET_SCHEMA = pa.schema(
    [
        pa.field("task_id", pa.string(), nullable=False),
        pa.field("version", pa.string(), nullable=False),
        pa.field("category", pa.string(), nullable=False),
        pa.field("split", pa.string(), nullable=False),
        pa.field("difficulty", pa.string(), nullable=False),
        pa.field("cik", pa.string(), nullable=False),
        pa.field("ticker", pa.string(), nullable=True),
        pa.field("company_name", pa.string(), nullable=True),
        pa.field("form_type", pa.string(), nullable=False),
        pa.field("filing_date", pa.string(), nullable=False),
        pa.field("accession_number", pa.string(), nullable=False),
        pa.field("primary_document", pa.string(), nullable=False),
        pa.field("source_url", pa.string(), nullable=False),
        pa.field("filing_sha256", pa.string(), nullable=False),
        pa.field("question", pa.string(), nullable=False),
        pa.field("expected_unit", pa.string(), nullable=False),
        pa.field("formula", pa.string(), nullable=False),
        pa.field("variables_json", pa.string(), nullable=False),
        pa.field("ground_truth_value", pa.float64(), nullable=False),
        pa.field("tolerance", pa.float64(), nullable=False),
        pa.field("evidence_json", pa.string(), nullable=False),
        pa.field("metadata_json", pa.string(), nullable=False),
        pa.field("provenance_verified", pa.bool_(), nullable=False),
        pa.field("canary", pa.string(), nullable=False),
    ]
)


class ExportVerificationError(RuntimeError):
    """Raised when unverified or failing tasks are blocked from Hugging Face export."""


@dataclass
class ExportResult:
    output_dir: Path
    canary: str
    split_counts: dict[str, int]
    jsonl_files: dict[str, Path]
    parquet_files: dict[str, Path]
    dataset_card_path: Path
    dataset_info_path: Path
    verification_report_path: Path | None = None


def generate_canary(
    version: str = "1.0",
    salt: str = "FinAudit-Benchmark|github.com/robertmtolan/FinAudit-Benchmark",
) -> str:
    """Generate a deterministic SHA-256 contamination canary string (`FINAUDIT_CANARY_V1_...`)."""
    payload = f"FinAudit-Benchmark|v{version}|{salt}".encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    return f"FINAUDIT_CANARY_V1_{digest}"


def _size_category(total_rows: int) -> str:
    if total_rows < 1_000:
        return "n<1K"
    if total_rows < 10_000:
        return "1K<n<10K"
    if total_rows < 100_000:
        return "10K<n<100K"
    return "100K<n<1M"


def render_dataset_card(
    version: str,
    canary: str,
    split_counts: dict[str, int],
    category_counts: dict[str, int],
    file_checksums: dict[str, str],
) -> str:
    """Render a publication-grade Hugging Face DATASET_CARD.md with YAML frontmatter."""
    total_tasks = sum(split_counts.values())
    size_cat = _size_category(total_tasks)

    data_files_yaml = "\n".join(
        f"      - split: {split}\n        path: data/{split}.parquet"
        for split in sorted(split_counts.keys())
    )
    split_table_rows = "\n".join(
        f"| `{split}` | {count} | `data/{split}.jsonl` | `data/{split}.parquet` |"
        for split, count in sorted(split_counts.items())
    )
    category_table_rows = "\n".join(
        f"| `{cat}` | {count} |"
        for cat, count in sorted(category_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    )
    checksum_rows = "\n".join(
        f"| `{rel_path}` | `{digest}` |"
        for rel_path, digest in sorted(file_checksums.items())
    )

    return f"""---
license: mit
language:
  - en
pretty_name: FinAudit-Benchmark
task_categories:
  - question-answering
  - table-question-answering
tags:
  - finance
  - sec-edgar
  - xbrl
  - financial-audit
  - benchmark
  - deterministic-verification
  - llm-evaluation
size_categories:
  - {size_cat}
configs:
  - config_name: default
    data_files:
{data_files_yaml}
---

# FinAudit-Benchmark (v{version})

**FinAudit-Benchmark** is a year-agnostic, audit-grade, deterministically verified financial reasoning benchmark built directly from **SHA-256-pinned global primary regulatory filings** (SEC EDGAR, EU/EEA ESEF, UK FCA NSM & Companies House, Japan EDINET, Korea DART, Hong Kong HKEXnews, and Canada SEDAR+).

- **Author:** Robert Tolan
- **Repository:** [github.com/robertmtolan/FinAudit-Benchmark](https://github.com/robertmtolan/FinAudit-Benchmark)
- **License:** MIT
- **Total Verified Tasks:** {total_tasks}

## Provenance & Deterministic Verification Guarantee

Existing financial LLM benchmarks frequently suffer from benchmark saturation, stale filings, and unverifiable or arithmetically broken answer keys. Every task in **FinAudit-Benchmark** passes a strict automated verification gate (`edgar-pipeline verify`) prior to export:

1. **Accession-Level Pinning & SHA-256 Integrity**: Every task is pinned to an immutable SEC EDGAR `(CIK, accession_number, primary_document)` snapshot whose raw HTML/text and XBRL `companyfacts.json` bytes are hashed with `SHA-256` in `manifest.json`.
2. **Verbatim Citation Verification**: Every evidence quote in `evidence_json` is verified to exist verbatim (exact or whitespace-normalized) inside the pinned raw filing document, and XBRL evidence items are cross-checked against pinned `companyfacts.json` tags and unit scales.
3. **Safe AST Formula Verification**: Multi-step financial calculations (adjusted leverage, non-GAAP bridge deltas, restated EPS deltas, covenant headroom, segment reconciliations) are re-executed in a sandboxed AST-restricted evaluator (`eval_formula`) and asserted to match `ground_truth_value` within `1e-6`.
4. **Unambiguous Unit Registry**: Every target answer specifies an explicit unit scale (`USD`, `USD_millions`, `USD_per_share`, `ratio`, `percent`, `bps`, `shares`, `pure`, etc.).

## Dataset Splits

| Split | Tasks | JSONL | Parquet |
| --- | ---: | --- | --- |
{split_table_rows}

## Task Categories

| Category | Tasks |
| --- | ---: |
{category_table_rows}

## Schema Documentation

| Column | Arrow Type | Description |
| --- | --- | --- |
| `task_id` | `string` | Unique deterministic benchmark task identifier |
| `version` | `string` | Benchmark release version (e.g. `{version}`) |
| `category` | `string` | Financial audit task category |
| `split` | `string` | Dataset split (`train`, `dev`, `test`, `public_dev`, or `private_eval`) |
| `difficulty` | `string` | Difficulty tier (`medium`, `hard`, `frontier`) |
| `cik` | `string` | 10-digit zero-padded SEC Central Index Key |
| `ticker` | `string` | Equity ticker symbol (if applicable) |
| `company_name` | `string` | SEC registrant legal name |
| `form_type` | `string` | SEC form type (`10-K`, `10-Q`, `8-K`, `DEF 14A`) |
| `filing_date` | `string` | SEC filing date (`YYYY-MM-DD`) |
| `accession_number` | `string` | Canonical dashed SEC accession number (`XXXXXXXXXX-XX-XXXXXX`) |
| `primary_document` | `string` | Primary filing filename pinned from SEC Archives |
| `source_url` | `string` | Canonical `sec.gov/Archives` source URL |
| `filing_sha256` | `string` | SHA-256 hex digest of raw pinned filing document |
| `question` | `string` | Audit question posed to the model |
| `expected_unit` | `string` | Canonical unit scale of the expected numerical answer |
| `formula` | `string` | Deterministic AST-verified calculation formula |
| `variables_json` | `string` | JSON object mapping formula variable names to exact numeric inputs |
| `ground_truth_value` | `float64` | Deterministically verified ground-truth numeric answer |
| `tolerance` | `float64` | Verification floating-point tolerance (default `1e-6`) |
| `evidence_json` | `string` | JSON array of verified verbatim quotes, section/footnote hints, and XBRL tags |
| `metadata_json` | `string` | Additional structured task metadata as JSON |
| `provenance_verified` | `bool` | Whether the task passed full deterministic verification |
| `canary` | `string` | Contamination-detection SHA-256 canary string |

## Contamination Canary

Benchmarks should **never** be included in LLM pretraining corpora. Every exported record and this dataset card include the following contamination canary string for corpus filtering:

```text
{canary}
```

## Artifact Checksums (SHA-256)

| File | SHA-256 |
| --- | --- |
{checksum_rows}

## Usage with Hugging Face `datasets`

```python
from datasets import load_dataset

dataset = load_dataset(
    "parquet",
    data_files={{"public_dev": "data/public_dev.parquet"}},
)
print(dataset["public_dev"][0])
```

## Citation

If you use **FinAudit-Benchmark** or `edgar_pipeline` in your research or evaluation suite, please cite:

```bibtex
@misc{{tolan2026finaudit,
  title        = {{FinAudit-Benchmark: Accession-Pinned, Deterministically Verified Financial Reasoning Evaluation on SEC EDGAR Filings}},
  author       = {{Tolan, Robert}},
  year         = {{2026}},
  publisher    = {{GitHub}},
  journal      = {{GitHub repository}},
  howpublished = {{\\url{{https://github.com/robertmtolan/FinAudit-Benchmark}}}},
  note         = {{MIT License}}
}}
```
"""


class HuggingFaceExporter:
    """Export verified FinAudit-Benchmark tasks to HF-ready JSONL, Parquet, and DATASET_CARD.md."""

    def __init__(
        self,
        data_dir: str | Path = Path("data/filings"),
        version: str = "1.0",
        canary: str | None = None,
        epsilon: float = DEFAULT_EPSILON,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.version = version
        self.canary = canary or generate_canary(version=version)
        self.epsilon = epsilon

    def _resolve_manifest(self, task: BenchmarkTask) -> FilingManifest:
        filing_dir = self.data_dir / normalize_cik(task.cik) / normalize_accession(task.accession_number)
        return SecEdgarClient.verify_manifest(filing_dir)

    def export(
        self,
        tasks: list[BenchmarkTask],
        output_dir: str | Path,
        require_verification: bool = True,
    ) -> ExportResult:
        """Verify (by default) and export tasks to JSONL, Parquet, dataset_info.json, and DATASET_CARD.md."""
        if not tasks:
            raise ValueError("Cannot export an empty task list.")

        out_dir = Path(output_dir)
        data_out_dir = out_dir / "data"
        data_out_dir.mkdir(parents=True, exist_ok=True)

        report_path: Path | None = None
        verified_map: dict[str, bool] = {}

        if require_verification:
            verifier = TaskVerifier(data_dir=self.data_dir, epsilon=self.epsilon)
            report_path = out_dir / "verification_report.json"
            report: VerificationReport = verifier.verify_tasks(tasks, report_path=report_path)
            if report.failed_tasks > 0:
                failed_ids = [r.task_id for r in report.results if not r.passed]
                raise ExportVerificationError(
                    f"Blocked Hugging Face export: {report.failed_tasks}/{report.total_tasks} "
                    f"task(s) failed deterministic verification: {failed_ids}"
                )
            for res in report.results:
                verified_map[res.task_id] = res.passed

        rows_by_split: dict[str, list[dict[str, Any]]] = defaultdict(list)
        category_counts: Counter[str] = Counter()

        for task in sorted(tasks, key=lambda t: t.task_id):
            if task.split not in VALID_SPLITS:
                raise ValueError(
                    f"Unsupported split {task.split!r} for task {task.task_id!r}. "
                    f"Allowed splits: {sorted(VALID_SPLITS)}"
                )
            manifest = self._resolve_manifest(task)
            category_counts[task.category] += 1
            row = {
                "task_id": task.task_id,
                "version": task.version or self.version,
                "category": task.category,
                "split": task.split,
                "difficulty": task.difficulty,
                "cik": manifest.cik,
                "ticker": task.ticker or manifest.ticker,
                "company_name": task.company_name or manifest.company_name,
                "form_type": manifest.form_type,
                "filing_date": manifest.filing_date,
                "accession_number": manifest.accession_number,
                "primary_document": manifest.primary_document,
                "source_url": manifest.source_url,
                "filing_sha256": manifest.sha256,
                "question": task.question,
                "expected_unit": task.expected_unit,
                "formula": task.formula,
                "variables_json": json.dumps(task.variables, sort_keys=True, ensure_ascii=False),
                "ground_truth_value": float(task.ground_truth_value),
                "tolerance": float(task.tolerance),
                "evidence_json": json.dumps(
                    [e.model_dump() for e in task.evidence], sort_keys=True, ensure_ascii=False
                ),
                "metadata_json": json.dumps(task.metadata, sort_keys=True, ensure_ascii=False),
                "provenance_verified": bool(verified_map.get(task.task_id, False)),
                "canary": self.canary,
            }
            rows_by_split[task.split].append(row)

        split_counts: dict[str, int] = {}
        jsonl_files: dict[str, Path] = {}
        parquet_files: dict[str, Path] = {}
        file_checksums: dict[str, str] = {}

        for split, rows in sorted(rows_by_split.items()):
            split_counts[split] = len(rows)

            jsonl_path = data_out_dir / f"{split}.jsonl"
            jsonl_lines = [
                json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows
            ]
            jsonl_path.write_text("\n".join(jsonl_lines) + "\n", encoding="utf-8")
            jsonl_files[split] = jsonl_path
            file_checksums[f"data/{split}.jsonl"] = sha256_file(jsonl_path)

            parquet_path = data_out_dir / f"{split}.parquet"
            table = pa.Table.from_pylist(rows, schema=PARQUET_SCHEMA)
            pq.write_table(table, parquet_path, compression="zstd")
            parquet_files[split] = parquet_path
            file_checksums[f"data/{split}.parquet"] = sha256_file(parquet_path)

        dataset_card_text = render_dataset_card(
            version=self.version,
            canary=self.canary,
            split_counts=split_counts,
            category_counts=dict(category_counts),
            file_checksums=file_checksums,
        )
        dataset_card_path = out_dir / "DATASET_CARD.md"
        dataset_card_path.write_text(dataset_card_text, encoding="utf-8")

        dataset_info = {
            "name": "FinAudit-Benchmark",
            "author": "Robert Tolan",
            "license": "MIT",
            "repository": "https://github.com/robertmtolan/FinAudit-Benchmark",
            "version": self.version,
            "exported_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "canary": self.canary,
            "total_tasks": sum(split_counts.values()),
            "splits": split_counts,
            "categories": dict(sorted(category_counts.items())),
            "checksums_sha256": dict(sorted(file_checksums.items())),
        }
        dataset_info_path = out_dir / "dataset_info.json"
        dataset_info_path.write_text(
            json.dumps(dataset_info, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        return ExportResult(
            output_dir=out_dir,
            canary=self.canary,
            split_counts=split_counts,
            jsonl_files=jsonl_files,
            parquet_files=parquet_files,
            dataset_card_path=dataset_card_path,
            dataset_info_path=dataset_info_path,
            verification_report_path=report_path,
        )
