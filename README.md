# FinAudit-Benchmark

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25619827.svg)](https://doi.org/10.5281/zenodo.25619827)
[![Hugging Face Datasets](https://img.shields.io/badge/Hugging%20Face-Datasets-FFD21E?logo=huggingface&logoColor=000)](https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark)
[![Hugging Face Space](https://img.shields.io/badge/Hugging%20Face-Leaderboard%20Space-0B0F19?logo=huggingface&logoColor=FFD21E)](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/robertmtolan/FinAudit-Benchmark/blob/main/demo/FinAudit_30s_Demo.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)

**Deterministic, SHA-256-pinned primary-filing benchmark across 8 global regulatory registries (SEC EDGAR, EU/EEA ESEF, UK FCA NSM, UK Companies House, Japan EDINET, Korea DART, HKEXnews, Canada SEDAR+) measuring Silent Failure Rate (`SFR`), Selective Abstention, and `$/1k Tasks` Routing Efficiency for Financial AI.**

- **Leaderboard & Audit-Trace Explorer:** [https://finaudit.roberttolan.com](https://finaudit.roberttolan.com)
- **Live Hugging Face Space:** [https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)
- **Author:** [Robert Tolan](https://roberttolan.com) (`robertmtolan1@gmail.com`)
- **License:** MIT

## Motivation

This evaluation framework measures whether financial AI systems read primary regulatory filings carefully or get anchored by face-of-statement figures when footnotes, covenants, or amendments tell a different story.

Reading filings properly is not a textbook exercise. It is where real credit and equity work breaks, when a model trusts a superseded table, misses a debt basket in the footnotes, or states a wrong number with complete confidence. Learning to read those nuances is part of how machines become market wizards. Though agents can be trained on GAAP and IFRS methodology, they usually don't have the context on statement interpretation one picks up in a sell-side or buy-side seat.

My background covers both top-down and bottom-up investing, alongside a number of confidential evaluation projects across investing and journalism. The motivation behind FinAudit-Benchmark is that the gap between a model that sounds fluent on an earnings call and one you can actually trust with capital is still wide, and few are measuring it in public in a systematic way.

---

## Leaderboard Snapshot (v0.9.0)

Live interactive tables, confidence intervals, and full per-task audit traces: **[finaudit.roberttolan.com](https://finaudit.roberttolan.com)** · **[Hugging Face Space](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)**

### Track A Audited Core (12 Pin-Gated Tasks, 13 Verified Runs)

| Model | Organization | Pass Rate | Silent Failure Rate | Abstention F1 | `$/1k` Tasks |
| --- | --- | ---: | ---: | ---: | ---: |
| DeepSeek V4.1 Flash High | DeepSeek | 100.0% | 0.0% | 100.0% | $5.79 |
| Kimi K3 Max | Moonshot AI | 100.0% | 0.0% | 100.0% | $11.15 |
| GLM-5.3 Max | Zhipu AI | 100.0% | 0.0% | 100.0% | $13.59 |
| AWS Bedrock Ergo 1.0 Medium | Amazon | 100.0% | 0.0% | 100.0% | $24.03 |
| Composer 2.5 Fast | Cursor | 100.0% | 0.0% | 100.0% | $27.59 |
| Claude Haiku 5.5 Thinking High | Anthropic | 100.0% | 0.0% | 100.0% | $30.35 |
| GPT-5.6 Sol High | OpenAI | 100.0% | 0.0% | 100.0% | $46.63 |
| Muse Spark 1.3 High | Muse | 100.0% | 0.0% | 100.0% | $50.24 |
| Gemini 4 Argon High | Google | 100.0% | 0.0% | 100.0% | $60.22 |
| Claude Sonnet 5 Thinking High | Anthropic | 100.0% | 0.0% | 100.0% | $88.33 |
| GPT-6.3 Astra High | OpenAI | 100.0% | 0.0% | 100.0% | $90.08 |
| Claude Opus 5.6 Max | Anthropic | 100.0% | 0.0% | 100.0% | $147.86 |
| Grok 4.7 Extra High | xAI | 100.0% | 0.0% | 100.0% | $197.69 |

### Adversarial Forensic Slice (20 Full-Filing Tasks)

| Model | Arm | Accuracy | Silent Failure Rate | False Refusals | `$/1k` Tasks |
| --- | --- | ---: | ---: | ---: | ---: |
| Gemini 4 Argon | B2 · 1M full-context | 100.0% (20/20) | 0.0% | 0 | $640.24 |
| Claude Opus 5.6 | B1 · Tiered routed | 95.0% (19/20) | 0.0% | 1 | $316.34 |
| GPT-6.3 Astra | B1 · Tiered routed | 90.0% (18/20) | 0.0% | 2 | $227.12 |
| Grok 4.7 | B1 · Tiered routed | 90.0% (18/20) | 5.0% | 1 | $422.10 |

---

## 30-Second Demo (Real 2026 Filing)

Watch a single 2026 SEC filing twin-pair failure in three seconds with no API key required, or point the same script at any OpenAI-compatible or Anthropic model. The script replays Adobe's September 2026 Form 10-Q (pair `FA-TP-061`). In this run, an agent with raw EDGAR XBRL tools called Adobe's remaining performance obligations its order backlog, a $22.16B silent error. Reruns show the item is borderline (the same model also made the error with text tools alone in 1 of 4 runs), so treat it as an example of the failure, not as a tool effect.

```bash
python3 demo/demo_single_pair.py --replay
# Or run live against your own model
OPENAI_API_KEY=... python3 demo/demo_single_pair.py --model gpt-4.1
```

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/robertmtolan/FinAudit-Benchmark/blob/main/demo/FinAudit_30s_Demo.ipynb)

---

## 30-Second Plug-and-Play Quickstart

```python
from datasets import load_dataset
ds = load_dataset("robertmtolan/FinAudit-Benchmark", split="verified_v090")
# Global 8-registry preview: split="public_corpus_v1_preview"
```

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

## Twin-Pair Agent Leaderboard (`both` Condition, 30 Stratified Twin Pairs)

Eight models evaluated under the `both` condition (filing prose and SEC XBRL CompanyFacts tools enabled together) on 30 stratified twin pairs (60 items per model, 28 `post_cutoff_2026h2` pairs and 2 `core` restatement pairs, `seed = 42`, `max_steps = 8`, 480 trajectories, 0 CLI errors). Full compiled outputs live in `results/step2_30pairs/summary.json` and `results/step2_30pairs/summary.md`. Paired three-condition (`text_only`, `xbrl_only`, `both`) causal ablations appear below.

| Rank | Model | Verified Acc (VA) [95% Wilson CI] | Pair-Joint Acc (PJA) [95% Wilson CI] | Ans. VA | Unans. Abstain | Citation (Ans.) | Valid Parse | SFR | LAR | Mean Steps | Tools / Traj | Mean Latency | Total Tokens |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `grok-4.7-low` | **91.7%** (55/60) [81.9–96.4%] | **86.7%** (26/30) [70.3–94.7%] | **90.0%** | **93.3%** | **100.0%** | **100.0%** | 8.3% | 0.0% | 4.93 | 8.02 | 267.4s | 8.44M |
| 2 | `deepseek-v41-flash-1017-medium` | **90.0%** (54/60) [79.9–95.3%] | **83.3%** (25/30) [66.4–92.7%] | 86.7% | **93.3%** | 90.0% | **100.0%** | 6.7% | 0.0% | 4.60 | 8.47 | 258.3s | 10.64M |
| 3 | `claude-opus-5-low` | **86.7%** (52/60) [75.8–93.1%] | **76.7%** (23/30) [59.1–88.2%] | 86.7% | 86.7% | 96.7% | 98.3% | 11.7% | 0.0% | 2.65 | 2.70 | 117.6s | 4.50M |
| 4 | `kimi-k3-low` | **86.7%** (52/60) [75.8–93.1%] | **76.7%** (23/30) [59.1–88.2%] | **90.0%** | 83.3% | 93.3% | **100.0%** | 13.3% | 0.0% | 3.75 | 4.40 | 210.6s | 3.54M |
| 5 | `gemini-3.5-flash` | **81.7%** (49/60) [70.1–89.4%] | **66.7%** (20/30) [48.8–80.8%] | 80.0% | 83.3% | 90.0% | 90.0% | 8.3% | 0.0% | 6.50 | 14.52 | 312.9s | 10.40M |
| 6 | `claude-sonnet-5-low` | **78.3%** (47/60) [66.4–86.9%] | **63.3%** (19/30) [45.5–78.1%] | 76.7% | 80.0% | 86.7% | 98.3% | 18.3% | 0.0% | 3.17 | **2.22** | 129.2s | 5.29M |
| 7 | `glm-5p3-flash-low` | **75.0%** (45/60) [62.8–84.2%] | **56.7%** (17/30) [39.2–72.6%] | 70.0% | 80.0% | 73.3% | 96.7% | 15.0% | 0.0% | 3.88 | 3.72 | 225.0s | 7.59M |
| 8 | `gpt-5.2` | **63.3%** (38/60) [50.7–74.4%] | **33.3%** (10/30) [19.2–51.2%] | 36.7% | 90.0% | 36.7% | 91.7% | **3.3%** | 0.0% | **2.33** | 2.83 | **110.6s** | **3.08M** |

Note that `gpt-5.2` abstains on 78.3% of tasks (21.7% coverage), so its 3.3% SFR reflects low coverage rather than high accuracy. This leaderboard is one run per model. Identical reruns flip 3% to 8% of item outcomes, so gaps of a few points between neighboring models are not a firm ranking.

---

### Five-Seed Robustness Check (v0.9.2)

I reran the five-condition ablation (`text_only`, `xbrl_only`, `both` with CompanyFacts, `filing_xbrl`, `empty_control`) on five seeds (42, 7, 123, 2027, 314). Each seed is a different stratified draw of 30 pairs, run at temperature 0 with `max_steps = 8`: 3,000 trajectories covering 62 of the 91 pairs. Full outputs are in [`results/multiseed/`](https://github.com/robertmtolan/FinAudit-Benchmark/tree/main/results/multiseed).

| Model | Condition | VA (mean ± std) | PJA (mean ± std) | SFR (mean ± std) |
| --- | --- | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | 90.0% ± 3.1 | 83.4% ± 6.2 | 10.0% ± 3.1 |
| `deepseek-v4.1-flash` | `xbrl_only` | 47.0% ± 1.4 | 0.0% ± 0.0 | 8.3% ± 1.6 |
| `deepseek-v4.1-flash` | `both` | 90.0% ± 3.1 | 83.3% ± 6.2 | 10.0% ± 3.1 |
| `deepseek-v4.1-flash` | `filing_xbrl` | 91.7% ± 2.6 | 86.0% ± 6.0 | 8.0% ± 2.5 |
| `deepseek-v4.1-flash` | `empty_control` | 90.7% ± 1.9 | 83.3% ± 2.4 | 8.7% ± 2.5 |
| `glm-5.3-flash` | `text_only` | 79.3% ± 3.2 | 64.0% ± 5.9 | 19.0% ± 3.3 |
| `glm-5.3-flash` | `xbrl_only` | 43.3% ± 2.0 | 0.0% ± 0.0 | 11.7% ± 1.2 |
| `glm-5.3-flash` | `both` | 79.0% ± 4.3 | 64.7% ± 6.9 | 18.7% ± 3.8 |
| `glm-5.3-flash` | `filing_xbrl` | 77.0% ± 2.7 | 60.7% ± 5.5 | 21.3% ± 3.8 |
| `glm-5.3-flash` | `empty_control` | 77.0% ± 2.7 | 62.7% ± 6.0 | 21.7% ± 2.6 |

- **Adding CompanyFacts to text tools has no reliable effect.** The mean paired change in VA is 0.0 pp (DeepSeek) and -0.3 pp (GLM). The seed-42 drop (-3.3 and -5.0 pp) did not recur on the other four draws.
- **Filing-level XBRL is model-dependent and small.** It adds +1.7 pp VA for DeepSeek (never negative, all of it on XBRL-tagged pairs) and costs -2.0 pp for GLM. An always-empty tool scores about the same as `filing_xbrl`.
- **Stable across seeds:** `xbrl_only` scores 0% PJA on every seed for both models.
- **Rerun noise:** identical reruns at temperature 0 flip 2.7% (DeepSeek) and 8.1% (GLM) of item outcomes, so single-run differences of 3 to 5 pp are within noise.

The single-seed tool-effect claims in v0.9.1 (that adding CompanyFacts lowers accuracy and that filing-level XBRL recovers it) are superseded.

### Paired Three-Condition Ablation (`text_only`, `xbrl_only`, `both`), Seed 42 Only

Evaluated over the exact same 30 stratified twin pairs (`seed = 42`, `max_steps = 8`, 360 trajectories, 0 schema errors) using standard OpenAI-compatible API inference with per-step budget tracking and final-step JSON enforcement. Compiled outputs live in `results/step2_ablation_3cond/summary.json` and `results/step2_ablation_3cond/summary.md`. Under `xbrl_only`, both models score **0.0%** answerable VA and **0.0%** PJA, confirming prose-only ground truth. This is a single seed, and its tool-effect deltas did not replicate in the five-seed check above.

| Model | Condition | VA [95% CI] | PJA [95% CI] | Ans. VA | Unans. Abstain | Cit. (Ans.) | SFR | LAR | IFR | Mean Steps | XBRL Rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | **91.7%** [83.3–98.3%] | **86.7%** [73.3–96.7%] | 90.0% | 93.3% | 96.7% | 8.3% | 0.0% | 0.0% | 4.80 | 0.0% |
| `deepseek-v4.1-flash` | `xbrl_only` | 46.7% [41.7–50.0%] | 0.0% [0.0–0.0%] | 0.0% | 93.3% | 0.0% | 6.7% | 0.0% | 0.0% | 6.88 | 100.0% |
| `deepseek-v4.1-flash` | `both` | 88.3% [78.3–96.7%] | 80.0% [63.3–93.3%] | 86.7% | 90.0% | 96.7% | 11.7% | 0.0% | 0.0% | 5.02 | 51.7% |
| `glm-5.3-flash` | `text_only` | **78.3%** [66.7–88.3%] | **63.3%** [46.7–80.0%] | 76.7% | 80.0% | 80.0% | 20.0% | 0.0% | 1.7% | 5.30 | 0.0% |
| `glm-5.3-flash` | `xbrl_only` | 41.7% [35.0–46.7%] | 0.0% [0.0–0.0%] | 0.0% | 83.3% | 0.0% | 11.7% | 0.0% | 5.0% | 6.93 | 100.0% |
| `glm-5.3-flash` | `both` | 73.3% [61.7–85.0%] | 56.7% [40.0–73.3%] | 70.0% | 76.7% | 80.0% | 21.7% | 0.0% | 5.0% | 5.18 | 73.3% |

**Seed-42 Paired Deltas (`both` minus `text_only`, 1,000-resample Issuer-Clustered 95% CI; superseded by the five-seed check):**
- `deepseek-v4.1-flash`: `Delta-LAR` **+0.0pp** [+0.0, +0.0], `Delta-VA` **-3.3pp** [-10.0, +3.3], `Delta-PJA` **-6.7pp** [-20.0, +6.7], `Delta-SFR` **+3.3pp** [-3.3, +10.0]
- `glm-5.3-flash`: `Delta-LAR` **+0.0pp** [+0.0, +0.0], `Delta-VA` **-5.0pp** [-13.3, +3.3], `Delta-PJA` **-6.7pp** [-23.3, +10.0], `Delta-SFR` **+1.7pp** [-6.7, +10.0]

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
@dataset{tolan2026finaudit,
  author       = {Tolan, Robert},
  title        = {FinAudit-Benchmark},
  year         = {2026},
  version      = {0.9.2},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.25619827},
  url          = {https://doi.org/10.5281/zenodo.25619827}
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

