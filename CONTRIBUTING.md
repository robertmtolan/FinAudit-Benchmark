# Contributing to FinAudit-Benchmark

We welcome leaderboard submissions, new 2025–2026 SEC EDGAR trap tasks, and harness adapter improvements.

## Submitting a Model Run to the Leaderboard

1. Run the official harness (`inspect eval finaudit --model ...`, `lm_eval --tasks finaudit ...`, or `finaudit run --provider ... --model ...`).
2. Export your scored run to `results.json` and `traces.json` with `is_fixture: false` and `dataset_status: "live"`.
3. Validate locally against the canonical JSON Schema and zero-dummy-data guard:
   ```bash
   node site/scripts/validate-data.mjs path/to/your/export
   node site/scripts/check-no-fixtures.mjs path/to/your/export
   ```
4. Open a Pull Request adding your run under `submissions/<model_id>/` (see `submissions/README.md`). GitHub Actions automatically verifies schema conformance, deterministic scoring, and zero-fixture integrity.

## Adding a New SEC EDGAR Task

- Must use a public 2025–2026 SEC EDGAR filing pinned via `edgar-pipeline fetch` with a verified SHA-256 manifest in `data/manifests/`.
- Must declare one of the 6 canonical `FailureModeId` values and a deterministic numeric tolerance or `expected_behavior: "abstain"`.
- Must pass `finaudit verify` and `pytest -q`.
