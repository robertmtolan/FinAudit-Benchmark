"""Command-line interface (`edgar-pipeline`) for FinAudit-Benchmark."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
import httpx

from edgar_pipeline import __version__
from edgar_pipeline.hf_export import ExportVerificationError, HuggingFaceExporter
from edgar_pipeline.models import normalize_accession, normalize_cik
from edgar_pipeline.parser import FilingParser
from edgar_pipeline.sec_client import (
    FilingNotFoundError,
    IntegrityError,
    SEC_MAX_ALLOWED_RPS,
    SecComplianceError,
    SecEdgarClient,
)
from edgar_pipeline.verifier import DEFAULT_EPSILON, TaskVerifier, load_tasks_from_path


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, prog_name="edgar-pipeline")
def main() -> None:
    """FinAudit-Benchmark SEC EDGAR ingestion, pinning, verification & HF export pipeline."""


@main.command("fetch")
@click.option("--cik", required=True, help="SEC CIK (e.g. 0000320193 or 320193).")
@click.option("--accession", default=None, help="Specific SEC accession number to pin.")
@click.option("--form", "form_type", default="10-K", show_default=True, help="SEC form type (10-K, 10-Q, 8-K, DEF 14A).")
@click.option("--ticker", default=None, help="Optional ticker override.")
@click.option("--year-min", type=int, default=None, help="Minimum filing year filter (e.g. 2025).")
@click.option("--year-max", type=int, default=None, help="Optional maximum filing year filter (year-agnostic).")
@click.option(
    "--data-dir",
    type=click.Path(path_type=Path),
    default=Path("data/filings"),
    show_default=True,
    help="Immutable local filings cache root.",
)
@click.option(
    "--user-agent",
    default=None,
    envvar="SEC_EDGAR_USER_AGENT",
    help="SEC-compliant User-Agent header (or set SEC_EDGAR_USER_AGENT).",
)
@click.option(
    "--rate-limit",
    type=float,
    default=SEC_MAX_ALLOWED_RPS,
    show_default=True,
    help="Max SEC requests/second (must be <= 8.0).",
)
@click.option("--no-companyfacts", is_flag=True, default=False, help="Skip fetching XBRL companyfacts.json.")
def fetch_cmd(
    cik: str,
    accession: str | None,
    form_type: str,
    ticker: str | None,
    year_min: int | None,
    year_max: int | None,
    data_dir: Path,
    user_agent: str | None,
    rate_limit: float,
    no_companyfacts: bool,
) -> None:
    """Fetch, cache immutably, SHA-256 hash, and pin an SEC EDGAR filing."""
    try:
        with SecEdgarClient(
            user_agent=user_agent,
            data_dir=data_dir,
            rate_limit_rps=rate_limit,
        ) as client:
            manifest = client.pin_filing(
                cik=cik,
                accession_number=accession,
                form_type=form_type,
                year_min=year_min,
                year_max=year_max,
                include_companyfacts=not no_companyfacts,
                ticker=ticker,
            )
    except (SecComplianceError, FilingNotFoundError, IntegrityError, ValueError) as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)
    except httpx.HTTPStatusError as exc:
        hint = ""
        if exc.response.status_code == 403:
            hint = (
                " (Hint: SEC EDGAR requires a User-Agent formatted like "
                "'OrganizationName contact@domain.com' without parentheses.)"
            )
        click.echo(f"HTTP Error {exc.response.status_code}: {exc}{hint}", err=True)
        sys.exit(1)
    except httpx.HTTPError as exc:
        click.echo(f"Network Error: {exc}", err=True)
        sys.exit(1)

    click.echo(json.dumps(manifest.model_dump(), indent=2, sort_keys=True))


@main.command("parse")
@click.option(
    "--filing-dir",
    type=click.Path(path_type=Path),
    default=None,
    help="Path to pinned filing directory containing manifest.json.",
)
@click.option("--cik", default=None, help="SEC CIK (used with --accession if --filing-dir omitted).")
@click.option("--accession", default=None, help="SEC accession number (used with --cik).")
@click.option(
    "--data-dir",
    type=click.Path(path_type=Path),
    default=Path("data/filings"),
    show_default=True,
    help="Immutable local filings cache root.",
)
@click.option("--no-write", is_flag=True, default=False, help="Parse without writing parsed_filing.json / filing.md.")
def parse_cmd(
    filing_dir: Path | None,
    cik: str | None,
    accession: str | None,
    data_dir: Path,
    no_write: bool,
) -> None:
    """Parse a pinned SEC HTML filing into Markdown tables and narrative chunks with provenance offsets."""
    if filing_dir is None:
        if not cik or not accession:
            click.echo("Error: Provide --filing-dir or both --cik and --accession.", err=True)
            sys.exit(2)
        try:
            filing_dir = data_dir / normalize_cik(cik) / normalize_accession(accession)
        except ValueError as exc:
            click.echo(f"Error: {exc}", err=True)
            sys.exit(1)

    try:
        parsed = FilingParser().parse_pinned_filing(filing_dir, write_outputs=not no_write)
    except (FileNotFoundError, IntegrityError, ValueError) as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    table_chunks = sum(1 for c in parsed.chunks if c.chunk_type == "table")
    narrative_chunks = sum(1 for c in parsed.chunks if c.chunk_type == "narrative")
    summary = {
        "accession_number": parsed.manifest.accession_number,
        "cik": parsed.manifest.cik,
        "form_type": parsed.manifest.form_type,
        "document_sha256": parsed.document_sha256,
        "raw_byte_length": parsed.raw_byte_length,
        "sections_detected": [s.section_id for s in parsed.sections],
        "total_chunks": len(parsed.chunks),
        "narrative_chunks": narrative_chunks,
        "table_chunks": table_chunks,
        "outputs_written": not no_write,
        "filing_dir": str(filing_dir),
    }
    click.echo(json.dumps(summary, indent=2, sort_keys=True))


@main.command("verify")
@click.option(
    "--tasks",
    "tasks_path",
    required=True,
    type=click.Path(exists=True, path_type=Path),
    help="Path to candidate task YAML/JSON/JSONL file or directory.",
)
@click.option(
    "--data-dir",
    type=click.Path(path_type=Path),
    default=Path("data/filings"),
    show_default=True,
    help="Immutable local filings cache root.",
)
@click.option(
    "--report",
    "report_path",
    type=click.Path(path_type=Path),
    default=Path("verification_report.json"),
    show_default=True,
    help="Output path for structured verification_report.json.",
)
@click.option(
    "--epsilon",
    type=float,
    default=DEFAULT_EPSILON,
    show_default=True,
    help="Maximum absolute floating-point error tolerance.",
)
def verify_cmd(
    tasks_path: Path,
    data_dir: Path,
    report_path: Path,
    epsilon: float,
) -> None:
    """Deterministically verify candidate tasks against pinned SEC filings and AST formulas."""
    try:
        tasks = load_tasks_from_path(tasks_path)
    except Exception as exc:
        click.echo(f"Error loading tasks from {tasks_path}: {exc}", err=True)
        sys.exit(1)

    verifier = TaskVerifier(data_dir=data_dir, epsilon=epsilon)
    report = verifier.verify_tasks(tasks, report_path=report_path)
    click.echo(json.dumps(report.model_dump(), indent=2, sort_keys=True))
    if report.failed_tasks > 0 or report.total_tasks == 0:
        sys.exit(1)


@main.command("export-hf")
@click.option(
    "--tasks",
    "tasks_path",
    required=True,
    type=click.Path(exists=True, path_type=Path),
    help="Path to task YAML/JSON/JSONL file or directory.",
)
@click.option(
    "--data-dir",
    type=click.Path(path_type=Path),
    default=Path("data/filings"),
    show_default=True,
    help="Immutable local filings cache root.",
)
@click.option(
    "--output-dir",
    type=click.Path(path_type=Path),
    default=Path("exports/hf_dataset"),
    show_default=True,
    help="Destination directory for JSONL, Parquet, dataset_info.json, and DATASET_CARD.md.",
)
@click.option("--version", "dataset_version", default="1.0", show_default=True, help="Dataset version label.")
@click.option("--canary", default=None, help="Optional explicit contamination canary override.")
@click.option(
    "--epsilon",
    type=float,
    default=DEFAULT_EPSILON,
    show_default=True,
    help="Verification floating-point epsilon.",
)
@click.option(
    "--skip-verify",
    is_flag=True,
    default=False,
    help="Skip verification gate before exporting (not recommended).",
)
def export_hf_cmd(
    tasks_path: Path,
    data_dir: Path,
    output_dir: Path,
    dataset_version: str,
    canary: str | None,
    epsilon: float,
    skip_verify: bool,
) -> None:
    """Verify and export FinAudit-Benchmark tasks to Hugging Face JSONL + Parquet + DATASET_CARD.md."""
    try:
        tasks = load_tasks_from_path(tasks_path)
        exporter = HuggingFaceExporter(
            data_dir=data_dir,
            version=dataset_version,
            canary=canary,
            epsilon=epsilon,
        )
        res = exporter.export(
            tasks=tasks,
            output_dir=output_dir,
            require_verification=not skip_verify,
        )
    except (ExportVerificationError, FileNotFoundError, IntegrityError, ValueError) as exc:
        click.echo(f"Error: {exc}", err=True)
        sys.exit(1)

    summary = {
        "output_dir": str(res.output_dir),
        "canary": res.canary,
        "splits": res.split_counts,
        "jsonl_files": {k: str(v) for k, v in res.jsonl_files.items()},
        "parquet_files": {k: str(v) for k, v in res.parquet_files.items()},
        "dataset_card": str(res.dataset_card_path),
        "dataset_info": str(res.dataset_info_path),
        "verification_report": str(res.verification_report_path) if res.verification_report_path else None,
    }
    click.echo(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
