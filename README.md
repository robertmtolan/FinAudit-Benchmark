# FinAudit-Benchmark

**Deterministic, SHA-256-pinned SEC EDGAR benchmark measuring Silent Failure Rate (`SFR`), Selective Abstention, and `$/1k Tasks` Routing Efficiency for Financial AI.**

- **Leaderboard & Audit-Trace Explorer:** [https://finaudit.roberttolan.com](https://finaudit.roberttolan.com)
- **Author:** [Robert Tolan](https://roberttolan.com) (`robertmtolan1@gmail.com`)
- **License:** MIT

## Motivation

This evaluation framework measures whether financial AI systems read primary regulatory filings carefully or get anchored by face-of-statement figures when footnotes, covenants, or amendments tell a different story.

Reading filings properly is not a textbook exercise. It is where real credit and equity work breaks, when a model trusts a superseded table, misses a debt basket in the footnotes, or states a wrong number with complete confidence. Learning to read those nuances is part of how machines become market wizards. Though agents can be trained on GAAP and IFRS methodology, they usually don't have the context on statement interpretation one picks up in a sell-side or buy-side seat.

My background covers both top-down and bottom-up investing, alongside a number of confidential evaluation projects across investing and journalism. The motivation behind FinAudit-Benchmark is that the gap between a model that sounds fluent on an earnings call and one you can actually trust with capital is still wide, and few are measuring it in public in a systematic way.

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
inspect eval finaudit --model anthropic/claude-sonnet-4-5
```

### 2. Run with `lm-evaluation-harness`
```bash
pip install -e ".[lmeval]"
lm_eval --include_path finaudit/adapters/lm_eval --tasks finaudit --model hf --model_args pretrained=<model>
```

### 3. Run or Score via Native CLI
```bash
# Live API evaluation (uses OPENAI_API_KEY, ANTHROPIC_API_KEY, or XAI_API_KEY)
finaudit run --provider openai --model gpt-5 --routing-mode full_context --out-dir logs/full
finaudit run --provider openai --model gpt-5 --routing-mode tiered_routed --extractor-model gpt-4.1-mini --out-dir logs/tiered

# Score a predictions JSON/JSONL file deterministically
finaudit score predictions.json

# Pin fresh SEC EDGAR filings with SHA-256 manifests
edgar-pipeline fetch --cik 0000012927 --form 10-K --user-agent "Your Name you@example.com"
```

The native CLI sends all task excerpts to the auditor in `full_context`. In `tiered_routed`, a cheaper model from the same provider selects evidence before the auditor answers. Invalid selections revert to the complete excerpts. Both calls count toward cost. `routing.json` records the stage models, token totals, standard USD rates and costs. `finaudit/routing.py` lists supported prices and provider defaults. The Inspect adapter's routing metadata alone does not invoke an extractor.

For `finaudit export`, provide measured `cost_usd` on every prediction, or a `usage` object per prediction with `audit` and, for tiered runs, `extraction` entries. Each entry needs `input_tokens` (including cache hits), `output_tokens` (including reasoning) and optionally `cached_input_tokens`. Without complete costs the export omits the cost metric. Run each configuration in a separate output directory.

`SecEdgarClient(cache_dir=..., cache_ttl_seconds=86400)` stores mutable indexes under the normalized CIK. The default cache root is `data_dir`. Use `None` for unlimited TTL, `0` for immediate expiry or `use_cache=False` for one refresh. Pinned filings remain under `data_dir` and are checked against their manifests on reuse.

---

## Shipped Evaluation Tracks

1. **Single-Turn Filing QA (Shipped v0.9.0):**
   - **12-task US EDGAR Pin-Gated Verified Core** (`tasks/verified_tasks.json`, 156 published traces across 13 models; independent second-annotator sign-off currently 0/12, pending blind review).
   - **93-task Global Expansion Preview** (`finaudit/tasks/live_tasks.json`, 9 jurisdictions, ungated preview after purging 6 withdrawn pilot tasks logged in `withdrawal.json`).
2. **Three-Condition Tool-Using Agent Protocol (New in `finaudit/agent_harness.py`):**
   - Evaluates tool-using agents over SHA-256-pinned SEC filings and SEC EDGAR CompanyFacts JSON across three isolated conditions (`text_only`, `xbrl_only`, `both`) using `FilingSearchTool` and `XBRLFactsTool`.
   - Primary metric: **Lure-Adoption Delta ($\Delta\text{LAR} = \text{LAR}_{\text{both}} - \text{LAR}_{\text{text\_only}}$)** with paired issuer-clustered 1,000-resample bootstrap 95% CI, alongside **Pair-Joint Accuracy** and strict separation of `INVALID_FORMAT` from `SILENT_FAILURE`.
   - Every twin pair passes a full-CompanyFacts gold-absence admission gate (`finaudit/xbrl_gate.py`) verifying that no tag in the accession's CompanyFacts JSON exposes the gold prose answer.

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
4. **Production guard:** Test data lives only in `site/tests/fixtures/`. The public bundle carries the real task taxonomy without any model rows until measured runs are available. `site/scripts/check-no-fixtures.mjs` blocks deployment of empty or example results.

---

## Repository Layout

```text
FinAudit-Benchmark/
├── finaudit/                # Core harness, deterministic verifier, 6-category grader, CLI
│   ├── tasks/               # Live SHA-256-pinned primary-filing tasks (year-agnostic, global schema; initial pilot FA-001..FA-006)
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
  title        = {FinAudit-Benchmark: Measuring Silent Failure Rate, Selective Abstention, and Routing Efficiency on Pinned Global Primary Filings},
  year         = {2026},
  version      = {1.0.0},
  url          = {https://finaudit.roberttolan.com},
  repository   = {https://github.com/robertmtolan/FinAudit-Benchmark},
  license      = {MIT}
}
```


## Deterministic Baselines ($0 LLM Spend)

Reproduce all three zero-LLM baselines on the 12-task US EDGAR pin-gated verified core (`tasks/verified_tasks.json`) under the unified strict `finaudit-reply/1` grader:

```bash
python tools/run_baselines.py --tasks tasks/verified_tasks.json --out site/public/data/baselines.json
```

| Baseline | Verified Acc. | SFR | Coverage | Lure Adoption |
|---|---:|---:|---:|---:|
| `always_abstain` | 16.7% (2/12) | 0.0% (0/12) | 0.0% (0/12) | 0.0% (0/12) |
| `always_face_value` | 0.0% (0/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) |
| `xbrl_facts_only` (SEC CompanyFacts) | 8.3% (1/12) | 66.7% (8/12) | 66.7% (8/12) | 16.7% (2/12) |

