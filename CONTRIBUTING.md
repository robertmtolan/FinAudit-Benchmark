# Contributing to FinAudit-Benchmark

We welcome leaderboard submissions, new year-agnostic global primary-filing trap tasks (US GAAP, IFRS, J-GAAP, K-IFRS, HKFRS, UK FRS), and harness/registry adapter improvements.

## Submitting a Model Run to the Leaderboard

1. Run the official harness (`inspect eval finaudit --model ...`, `lm_eval --tasks finaudit ...`, or `finaudit run --provider ... --model ...`).
2. Export your scored run to `results.json` and `traces.json` with `is_fixture: false` and `dataset_status: "live"`.
3. Validate locally against the canonical JSON Schema and zero-dummy-data guard:
   ```bash
   node site/scripts/validate-data.mjs path/to/your/export
   node site/scripts/check-no-fixtures.mjs path/to/your/export
   ```
4. Open a Pull Request adding your run under `submissions/<model_id>/` (see `submissions/README.md`). GitHub Actions automatically verifies schema conformance, deterministic scoring, and zero-fixture integrity.

## Adding a New Global Primary-Filing Task

- Must use a public primary regulatory filing from any supported global registry (`sec_edgar`, `esef_eu`, `uk_fca_nsm`, `uk_companies_house`, `jp_edinet`, `kr_dart`, `hk_hkex`, `ca_sedar`) across any fiscal year, pinned with a verified SHA-256 manifest in `data/manifests/` (see `docs/GLOBAL_FILINGS.md`).
- Must declare one of the 6 canonical `FailureModeId` values and a deterministic numeric tolerance or `expected_behavior: "abstain"`.
- Must pass `finaudit verify` and `pytest -q`.
