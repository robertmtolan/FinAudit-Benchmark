# Hub release: robertmtolan/FinAudit-Benchmark

Target: [dataset repository](https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark).
Owner: Robert Tolan. This is a **public numeric subset**, not a leaderboard.
Model results: `[PENDING_VERIFIED_RUN]`.

## Before transfer

- [ ] From the FinAudit-Benchmark root, install `python -m pip install -e ".[hf]" huggingface_hub`.
  Create or confirm the dataset repository and its default branch. Check visibility
  and permission to open a PR. Authenticate locally with `hf auth login` (older CLI:
  `huggingface-cli login`); never include credentials in files or command arguments.
- [ ] Prepare a reviewed `public_dev.jsonl` in the `edgar_pipeline.models.BenchmarkTask`
  schema, version `1.0`, split `public_dev`. This is an input path, **not** a supplied
  dataset. Include unique task IDs, filing identifiers, units, formula, variables,
  numeric `ground_truth_value`, tolerance and verifiable evidence. Review all fields
  including metadata for private content, copyright, identifying data and split leaks.
- [ ] Do not pass `finaudit/tasks/live_tasks.json`: it uses nested filings and includes
  required abstentions. The exporter requires a non-null numeric target. Do not encode
  absence as zero, silently drop records, or label a subset as the complete benchmark.
  A full release needs a separate schema supporting abstention and a parity test.
- [ ] Cache original bytes and `manifest.json` in `data/filings/<CIK>/<accession>/`.
  If needed, set `SEC_EDGAR_USER_AGENT` to an identifying contact, then run
  `edgar-pipeline fetch --cik <CIK> --accession <accession>` for each approved filing.
  Verify the matching committed digest and any required company facts.
- [ ] Run `python distribution/huggingface/upload.py public_dev.jsonl` without the
  upload flag for a local preflight. Inspect the printed card, splits, checksums and
  canary. Block on any failure or inconsistent provenance. Review the exact input
  revision again if it changes.

## One-command upload after human approval

```sh
python distribution/huggingface/upload.py public_dev.jsonl --upload
```

`upload.py` runs `edgar_pipeline/hf_export.py` with verification enabled in a fresh
temporary directory, reconciles the exported SHA-256 values to verified pilot pins,
then uses `huggingface_hub.HfApi.upload_folder(create_pr=True)`. It transfers data
to the Hub for review, **not** directly to the default branch. A PR on a public
dataset is public. Only `README.md`, `dataset_info.json`, `data/public_dev.jsonl`
and `data/public_dev.parquet` are allowed. Never upload raw caches, local reports,
evaluation logs, held-out splits or the project directory.

## Dataset Card and review

The script converts `DATASET_CARD.md` to root `README.md` with a subset-specific
scope statement. Check this metadata against the generated header; `size_categories`
is calculated from the actual row count by the exporter, not copied from a template.

```yaml
---
license: mit
language: [en]
pretty_name: FinAudit-Benchmark
task_categories: [question-answering, table-question-answering]
tags: [finance, sec-edgar, xbrl, financial-audit, benchmark, deterministic-verification, llm-evaluation]
configs:
  - config_name: default
    data_files:
      - split: public_dev
        path: data/public_dev.parquet
---
```

- [ ] Check viewer rendering, split counts, SHA-256 file checksums, provenance flags,
  citation, author attribution, limitations and filtering canary. Verify no obsolete
  files from a prior revision are exposed. JSONL mirrors Parquet; do not count both.
- [ ] Load the PR revision with `datasets.load_dataset("robertmtolan/FinAudit-Benchmark",
  revision="<reviewed Hub SHA>", split="public_dev")`. Compare every ID, digest,
  formula and unit with the approved input and manifest. Merge only after human sign-off.
  Record the immutable Hub revision and source revision in the release ledger.
