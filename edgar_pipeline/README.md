# FinAudit-Benchmark (`edgar_pipeline`)

Production **SEC EDGAR Ingestion, Filing-Pinning, Ground-Truth Verification & Hugging Face Export Pipeline** for **FinAudit-Benchmark**.

- **Author:** Robert Tolan (`github.com/robertmtolan/FinAudit-Benchmark`)
- **License:** MIT

## Architecture

| Module | Responsibility |
| --- | --- |
| `edgar_pipeline/sec_client.py` | Compliant `data.sec.gov` HTTP client (`SEC_EDGAR_USER_AGENT`), strict `<= 8 req/sec` token-bucket rate limiter + exponential backoff, immutable cache under `data/filings/<cik>/<accession>/`, SHA-256 `manifest.json` pinner |
| `edgar_pipeline/parser.py` | SEC HTML (`10-K`/`10-Q`/`8-K`/`DEF 14A`) parser into clean Markdown tables and narrative chunks preserving exact byte/char offsets, section headers (`Item 1A`, `Item 7`, `Item 8`), and footnote numbers |
| `edgar_pipeline/xbrl.py` | XBRL `companyfacts.json` lookup by concept + period end + accession number, unit scale normalization (`USD`, `shares`, `pure`, `USD_per_share`), and comparative-period restatement detector |
| `edgar_pipeline/verifier.py` | Deterministic task validator: `manifest.json` SHA-256 integrity, verbatim citation matching, XBRL cross-checking, safe AST-restricted `eval_formula` (`1e-6` epsilon), unambiguous unit enforcement, `verification_report.json` |
| `edgar_pipeline/hf_export.py` | Hugging Face `datasets`-ready JSONL & Parquet exporter (`train`/`dev`/`test` or `public_dev`/`private_eval`), SHA-256 contamination canary (`FINAUDIT_CANARY_V1_...`), and `DATASET_CARD.md` generator |
| `edgar_pipeline/cli.py` | `edgar-pipeline` CLI with `fetch`, `parse`, `verify`, and `export-hf` subcommands |

## Installation

```bash
pip install -e ".[dev]"
```

## CLI Quickstart

```bash
export SEC_EDGAR_USER_AGENT="FinAudit-Benchmark your@email.com"

# 1. Fetch & immutably pin any SEC filing (year-agnostic) with SHA-256 manifest.json
edgar-pipeline fetch --cik 0000320193 --form 10-K --year-min 2022 --year-max 2026

# 2. Parse pinned HTML filing into Markdown + provenance offsets
edgar-pipeline parse --cik 0000320193 --accession <ACCESSION>

# 3. Deterministically verify candidate benchmark tasks
edgar-pipeline verify --tasks tasks/ --data-dir data/filings --report verification_report.json

# 4. Export verified tasks to Hugging Face JSONL + Parquet + DATASET_CARD.md
edgar-pipeline export-hf --tasks tasks/ --data-dir data/filings --output-dir exports/hf_dataset
```

## Testing

```bash
pytest -v
```
