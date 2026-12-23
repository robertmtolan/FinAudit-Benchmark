# FinAudit-Benchmark

**Deterministic, SHA-256-pinned SEC EDGAR benchmark measuring Silent Failure Rate (`SFR`), Selective Abstention, and `$/1k Tasks` Routing Efficiency for Financial AI.**

- **Leaderboard & Audit-Trace Explorer:** [https://finaudit.roberttolan.com](https://finaudit.roberttolan.com)
- **Author:** [Robert Tolan](https://roberttolan.com) (`robertmtolan1@gmail.com`)
- **License:** MIT

> When an AI financial analyst reads raw SEC filings and is wrong, does it stop and abstain—or does it silently emit a plausible, hyperlinked, wrong number?

---

## 30-Second Plug-and-Play Quickstart

```bash
pip install -e .
finaudit verify
```

### 1. Run with `inspect_ai` (recommended)
```bash
pip install -e ".[inspect]"
inspect eval finaudit --model openai/gpt-5 --log-dir logs/
inspect eval finaudit --model anthropic/claude-sonnet-4-5 -T routing_mode=tiered_routed
```

### 2. Run with `lm-evaluation-harness`
```bash
pip install -e ".[lmeval]"
lm_eval --include_path finaudit/adapters/lm_eval --tasks finaudit --model hf --model_args pretrained=<model>
```

### 3. Run or Score via Native CLI
```bash
# Live API evaluation (uses OPENAI_API_KEY, ANTHROPIC_API_KEY, or XAI_API_KEY)
finaudit run --provider openai --model gpt-5 --routing-mode tiered_routed --out-dir logs/gpt5

# Score a predictions JSON/JSONL file deterministically
finaudit score predictions.json

# Pin fresh SEC EDGAR filings with SHA-256 manifests
edgar-pipeline fetch --cik 0000012927 --form 10-K --user-agent "Your Name you@example.com"
```

---

## Why FinAudit-Benchmark?

1. **Silent Failure Rate (`SFR`) as the primary metric:** Distinguishes `SILENT_FAILURE` (confabulating a wrong number or ignoring a `10-K/A`) from `FALSE_REFUSAL` and `CORRECT_ABSTENTION`.
2. **Six Canonical Failure Modes (`FailureModeId`):**
   - `restatements` — Prior-period restatements, `10-K/A` amendments, and recast comparative columns
   - `footnote_vs_face` — Face financial statements vs. mandatory footnote disclosures
   - `non_gaap_bridges` — Headline Adjusted EBITDA / Adjusted FCF vs. GAAP cash flows
   - `covenants_off_bs` — Debt covenants, off-balance-sheet obligations, and merger consideration terms
   - `selective_abstention` — Disclosures absent from or post-dating the pinned filing
   - `unit_segment_shifts` — Spin-offs, reverse splits, fiscal-year realignments, and unit scale traps
3. **`$/1k Tasks` Tiered-Routing Pareto Frontier:** Tracks both `full_context` and `tiered_routed` runs on `silent_failure_rate` vs. `cost_per_1k_tasks_usd`.
4. **Zero-Dummy-Data Production Guard:** Local UI development uses clearly marked fixtures (`site/public/data/`), while `site/scripts/check-no-fixtures.mjs` blocks any production deploy to `finaudit.roberttolan.com` until real measured runs replace fixtures.

---

## Repository Layout

```text
FinAudit-Benchmark/
├── finaudit/                # Core harness, deterministic verifier, 6-category grader, CLI
│   ├── tasks/               # Live 2025-2026 SHA-256-pinned SEC EDGAR tasks (FA-001..FA-006)
│   └── adapters/            # inspect_ai & lm-evaluation-harness adapters
├── edgar_pipeline/          # SEC EDGAR ingestion, SHA-256 pinning, XBRL/HTML verifier, HF export
├── data/manifests/          # Committed lightweight SHA-256 manifests for live SEC filings
├── docs/                    # Endex & vertical financial AI gap map
├── research/                # v1.0 30-company EDGAR universe CSV & working paper blueprint
├── site/                    # Stark-white broadsheet leaderboard & Audit-Trace Explorer
├── submissions/             # Community leaderboard submissions
└── tests/                   # Full pytest suite (edgar_pipeline + finaudit + adapters)
```

---

## Citation

```bibtex
@software{tolan2026finaudit,
  author       = {Tolan, Robert},
  title        = {FinAudit-Benchmark: Measuring Silent Failure Rate, Selective Abstention, and Routing Efficiency on Pinned SEC EDGAR Filings},
  year         = {2026},
  version      = {1.0.0},
  url          = {https://finaudit.roberttolan.com},
  repository   = {https://github.com/robertmtolan/FinAudit-Benchmark},
  license      = {MIT}
}
```
