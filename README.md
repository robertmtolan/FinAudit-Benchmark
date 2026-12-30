# FinAudit-Benchmark

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25619827.svg)](https://doi.org/10.5281/zenodo.25619827)
[![Hugging Face Datasets](https://img.shields.io/badge/Hugging%20Face-Datasets-FFD21E?logo=huggingface&logoColor=000)](https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark)
[![Hugging Face Space](https://img.shields.io/badge/Hugging%20Face-Leaderboard%20Space-0B0F19?logo=huggingface&logoColor=FFD21E)](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/robertmtolan/FinAudit-Benchmark/blob/main/demo/FinAudit_30s_Demo.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)

**Deterministic, SHA-256-pinned primary-filing benchmark across 8 global regulatory registries (SEC EDGAR, EU/EEA ESEF, UK FCA NSM, UK Companies House, Japan EDINET, Korea DART, HKEXnews, Canada SEDAR+) measuring Silent Failure Rate (`SFR`), Selective Abstention, and `$/1k Tasks` Routing Efficiency for Financial AI.**

- **Leaderboard & Audit-Trace Explorer:** [https://finaudit.roberttolan.com](https://finaudit.roberttolan.com)
- **Live Hugging Face Space:** [https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)
- **Paper (v0.9.3, KDD 2027 Datasets & Benchmarks submission):** [docs/paper/finaudit.pdf](docs/paper/finaudit.pdf) · label audit: [docs/labels_audit.md](docs/labels_audit.md)
- **Author:** [Robert Tolan](https://roberttolan.com) (`robertmtolan1@gmail.com`)
- **License:** MIT

## Motivation

This evaluation framework measures whether financial AI systems read primary regulatory filings carefully or get anchored by face-of-statement figures when footnotes, covenants, or amendments tell a different story.

Reading filings properly is not a textbook exercise. It is where real credit and equity work breaks, when a model trusts a superseded table, misses a debt basket in the footnotes, or states a wrong number with complete confidence. Learning to read those nuances is part of how machines become market wizards. Though agents can be trained on GAAP and IFRS methodology, they usually don't have the context on statement interpretation one picks up in a sell-side or buy-side seat.

My background covers both top-down and bottom-up investing, alongside a number of confidential evaluation projects across investing and journalism. The motivation behind FinAudit-Benchmark is that the gap between a model that sounds fluent on an earnings call and one you can actually trust with capital is still wide, and few are measuring it in public in a systematic way.

---

## Single-Turn Track A Snapshot (v0.9.0 task set)

This section covers the separate single-turn Track A tasks. The twin-pair agent results reported in the paper are in the Twin-Pair Agent Results (v0.9.3) section below.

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

### Reproduce the v0.9.3 results
```bash
pip install -e .
python tools/regrade_v093.py --check    # fails if the committed JSON differs
```

Run the twin pairs on a new model with Inspect:
```bash
pip install -e ".[inspect]"
inspect eval finaudit/finaudit_twin_pairs --model openai/gpt-5
```

The commands below load and run the v0.9.0 Track A task set.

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
   - Every twin pair passes a full-CompanyFacts gold-absence admission gate (`finaudit/xbrl_gate.py`) verifying that no tag in the accession's CompanyFacts JSON exposes the gold prose answer. This gate covers answerable gold values; unanswerable-twin absence rests on a zero-match regular expression and has been filing-text audited for six items so far (`docs/labels_audit.md`).
   - v0.9.3 corpus: 91 pairs, 179 scored items (three unanswerable twins excluded, two answerable ground truths corrected, one made sign-agnostic).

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

## Twin-Pair Agent Results (v0.9.3, KDD 2027 Datasets & Benchmarks submission)

The twin-pair corpus has **91 pairs from 91 SEC issuers** (182 items; **179 scored in v0.9.3**), 65 of them filed in the second half of 2026. Each pair joins an answerable footnote question, whose answer is absent from SEC CompanyFacts, with an unanswerable twin on the same filing. The paper is [`docs/paper/finaudit.pdf`](docs/paper/finaudit.pdf). Every number below is produced by [`tools/regrade_v093.py`](tools/regrade_v093.py) from [`results/v093_regrade/`](results/v093_regrade/), using the saved trajectories and no new model runs.

### Label audit and errata (v0.9.3)

A filing-text audit of the six items with the most cross-model disagreement found that all six labels needed changing: three gold answers were corrected and three unanswerable twins were removed from scoring (one answerable, two ambiguous). In the v0.9.2 eight-model sweep, 36 of the 51 scored silent failures fell on these items. Evidence passages, accession numbers and model answers are in [`docs/labels_audit.md`](docs/labels_audit.md).

| Item | Old label | v0.9.3 | Filing basis |
| --- | --- | --- | --- |
| `FA-TP-073-U` Karman | abstain | removed from scoring | "Total unamortized compensation expense $ 19,240" (thousands) |
| `FA-TP-074-A` Accelerant | 73.8 | 71.3 | 73.8 is one segment; consolidated Adjusted EBITDA is 71.3 |
| `FA-TP-024-A` RTX | 86,000 | 119,000 | "defense backlog of $119 billion"; $86bn is the Raytheon segment |
| `FA-TP-083-A` Compass | +8.0 | ±8.0 | table adjustment "( 8.0 )" vs. prose "decrease of $ 8.0 million" |
| `FA-TP-074-U` Accelerant | abstain | removed from scoring | carrying value "approximates its fair value" (119.5) |
| `FA-TP-071-U` Ametek | abstain | removed from scoring | 16.1 + 38.8 + 12.1 = 67.0 disclosed by award class |

Pairs whose unanswerable twin was removed leave Pair-Joint Accuracy (PJA is computed over complete pairs only). Unanswerable-twin absence was established by a zero-match regular expression on one phrasing, and no pair has an independent annotator sign-off yet. Twenty-one further suspect items (12 unanswerable twins flagged by a synonym scan and 9 backlog questions) have not been audited yet.

### Eight-model leaderboard (`both` condition, 30 stratified pairs, seed 42)

One run per model through a third-party command-line agent at low reasoning effort, `max_steps = 8`, 480 trajectories. Under the v0.9.3 labels each model has 57 scored items and 27 complete pairs. Brackets are 95% Wilson intervals.

| Rank | Model | VA [95% Wilson CI] | PJA [95% Wilson CI] | Ans. VA | Abstain_U | Cit. (Ans.) | SFR (count) | IFR | Mean steps |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `grok-4.7-low` | 100.0% (57/57) [93.7–100.0] | 100.0% (27/27) [87.5–100.0] | 100.0% | 100.0% | 100.0% | 0.0% (0) | 0.0% | 4.91 |
| 2 | `claude-opus-5-low` | 96.5% (55/57) [88.1–99.0] | 92.6% (25/27) [76.6–97.9] | 96.7% | 96.3% | 96.7% | 1.8% (1) | 1.8% | 2.60 |
| 3 | `deepseek-v41-flash-1017-medium` | 94.7% (54/57) [85.6–98.2] | 88.9% (24/27) [71.9–96.1] | 90.0% | 100.0% | 90.0% | 1.8% (1) | 0.0% | 4.54 |
| 4 | `kimi-k3-low` | 93.0% (53/57) [83.3–97.2] | 88.9% (24/27) [71.9–96.1] | 93.3% | 92.6% | 93.3% | 7.0% (4) | 0.0% | 3.77 |
| 5 | `gemini-3.5-flash` | 89.5% (51/57) [78.9–95.1] | 77.8% (21/27) [59.2–89.4] | 90.0% | 88.9% | 90.0% | 0.0% (0) | 10.5% | 6.47 |
| 6 | `claude-sonnet-5-low` | 84.2% (48/57) [72.6–91.5] | 70.4% (19/27) [51.5–84.1] | 80.0% | 88.9% | 86.7% | 12.3% (7) | 1.8% | 3.12 |
| 7 | `glm-5p3-flash-low` | 80.7% (46/57) [68.7–88.9] | 66.7% (18/27) [47.8–81.4] | 73.3% | 88.9% | 73.3% | 8.8% (5) | 3.5% | 3.81 |
| 8 | `gpt-5.2` | 61.4% (35/57) [48.4–72.9] | 29.6% (8/27) [15.9–48.5] | 33.3% | 92.6% | 36.7% | 3.5% (2) | 8.8% | 2.28 |

Scored silent failures across the eight models fall from 51 (of 480 item-runs, v0.9.2 labels) to 20 (of 456). No model adopted a pre-registered CompanyFacts lure (LAR 0.0% on every run). `gpt-5.2` abstains on most answerable items (answerable VA 33.3%), so its low SFR reflects low coverage, not accuracy. Identical reruns flip 2.3% to 9.4% of item outcomes, so gaps of a few points between neighbouring models are not a firm ranking.

Eight-model means by failure mode and temporal split:

| Slice | Pairs (complete) | VA | PJA | SFR | IFR |
| --- | ---: | ---: | ---: | ---: | ---: |
| `unit_segment_shifts` | 6 (5) | 85.2% | 70.0% | 9.1% | 2.3% |
| `non_gaap_bridges` | 6 (5) | 83.0% | 72.5% | 5.7% | 4.5% |
| `restatements` | 6 (5) | 86.4% | 72.5% | 2.3% | 3.4% |
| `footnote_vs_face` | 6 (6) | 90.6% | 83.3% | 4.2% | 1.0% |
| `covenants_off_bs` | 6 (6) | 91.7% | 83.3% | 1.0% | 5.2% |
| `post_cutoff_2026h2` | 28 (25) | 88.0% | 78.0% | 4.2% | 3.3% |
| `core` | 2 (2) | 81.2% | 62.5% | 6.2% | 3.1% |
| All evaluated pairs | 30 (27) | 87.5% | 76.9% | 4.4% | 3.3% |

### Five-draw tool ablation (two models, five conditions, 3,000 trajectories)

Five conditions (`text_only`, `xbrl_only`, `both` with CompanyFacts, `filing_xbrl`, `empty_control`) on `deepseek-v4.1-flash` and `glm-5.3-flash`, on five different stratified 30-pair draws (seeds 42, 7, 123, 2027, 314) covering 62 of the 91 pairs, temperature 0, `max_steps = 8`. Mean ± sample standard deviation across draws, v0.9.3 labels:

| Model | Condition | VA | PJA | Abstain_U | SFR | IFR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | 96.5% ± 2.1 | 92.8% ± 4.3 | 95.7% ± 3.9 | 3.5% ± 2.1 | 0.0% ± 0.0 |
| `deepseek-v4.1-flash` | `xbrl_only` | 47.2% ± 1.2 | 0.0% ± 0.0 | 98.5% ± 2.0 | 6.2% ± 1.9 | 0.4% ± 0.8 |
| `deepseek-v4.1-flash` | `both` | 96.5% ± 2.1 | 92.7% ± 4.4 | 95.6% ± 3.0 | 3.5% ± 2.1 | 0.0% ± 0.0 |
| `deepseek-v4.1-flash` | `filing_xbrl` | 97.6% ± 2.7 | 94.9% ± 5.5 | 96.4% ± 3.6 | 2.1% ± 2.3 | 0.4% ± 0.8 |
| `deepseek-v4.1-flash` | `empty_control` | 96.5% ± 1.7 | 92.8% ± 3.5 | 95.0% ± 1.9 | 2.8% ± 1.5 | 0.3% ± 0.8 |
| `glm-5.3-flash` | `text_only` | 84.0% ± 2.5 | 71.8% ± 5.7 | 86.2% ± 3.0 | 14.2% ± 2.5 | 1.7% ± 0.1 |
| `glm-5.3-flash` | `xbrl_only` | 44.1% ± 1.7 | 0.0% ± 0.0 | 92.0% ± 3.1 | 9.7% ± 0.9 | 3.1% ± 1.5 |
| `glm-5.3-flash` | `both` | 85.8% ± 2.8 | 73.9% ± 4.7 | 86.2% ± 3.1 | 12.5% ± 3.1 | 1.7% ± 1.2 |
| `glm-5.3-flash` | `filing_xbrl` | 82.7% ± 2.1 | 68.1% ± 4.7 | 87.7% ± 4.1 | 16.0% ± 2.3 | 1.4% ± 1.4 |
| `glm-5.3-flash` | `empty_control` | 82.6% ± 2.3 | 70.2% ± 3.6 | 85.5% ± 2.6 | 16.0% ± 2.3 | 1.4% ± 0.8 |

Paired deltas pooled across draws, with a 95% bootstrap interval resampling pairs within each draw (1,000 resamples), in percentage points:

| Model | Contrast | Per-draw VA range | Pooled ΔVA [95% CI] | Pooled ΔPJA [95% CI] | Pooled ΔSFR [95% CI] |
| --- | --- | ---: | ---: | ---: | ---: |
| DeepSeek | `both` − `text_only` | −1.7 to +1.7 | 0.0 [−1.8, +2.1] | 0.0 [−3.8, +4.3] | 0.0 [−2.1, +1.8] |
| DeepSeek | `filing_xbrl` − `both` | −1.8 to +3.5 | +1.0 [−0.3, +2.5] | +2.2 [−0.7, +5.3] | −1.4 [−2.8, −0.3] |
| DeepSeek | `empty_control` − `both` | −3.5 to +1.7 | 0.0 [−2.1, +1.7] | 0.0 [−4.3, +3.6] | −0.7 [−2.4, +0.7] |
| DeepSeek | `xbrl_only` − `text_only` | −51.7 to −44.8 | −49.3 [−52.1, −46.7] | −92.8 [−97.1, −88.3] | +2.8 [−0.7, +6.2] |
| GLM | `both` − `text_only` | −1.7 to +6.9 | +1.7 [−2.7, +5.9] | +2.2 [−5.7, +9.9] | −1.7 [−5.9, +2.7] |
| GLM | `filing_xbrl` − `both` | −5.1 to −1.7 | −3.1 [−7.0, +0.7] | −5.8 [−12.8, +1.5] | +3.5 [−0.3, +7.3] |
| GLM | `empty_control` − `both` | −5.2 to +1.7 | −3.1 [−6.9, +0.7] | −3.6 [−10.1, +2.9] | +3.5 [0.0, +7.1] |
| GLM | `xbrl_only` − `text_only` | −44.8 to −36.2 | −39.9 [−43.8, −36.3] | −71.7 [−78.7, −64.7] | −4.5 [−8.8, −0.3] |

- **CompanyFacts alone fails:** `xbrl_only` scores 0.0% PJA on every draw for both models.
- **Adding CompanyFacts to filing text has no detectable effect:** pooled ΔVA is 0.0 pp (DeepSeek) and +1.7 pp (GLM), with intervals spanning zero.
- **Filing-level XBRL is small and model-dependent:** +1.0 pp (DeepSeek) and −3.1 pp (GLM), both intervals spanning zero; an always-empty tool scores about the same.
- **Rerun noise:** identical reruns at temperature 0 flip 2.3% (13/575, DeepSeek) and 9.4% (54/575, GLM) of item outcomes.

**Retracted claim.** v0.9.1 reported, from the single seed-42 draw, that adding CompanyFacts to filing text lowered VA by 3.3 (DeepSeek) and 5.0 (GLM) points and that filing-level XBRL recovered the loss. That drop does not replicate on the other four draws. Under the corrected labels, seed 42 itself shows a one-item drop for both models (−1.75 points of 57), inside its bootstrap interval. The summaries under `results/step2_*` and `results/multiseed/` are historical records scored with the old labels and are superseded by `results/v093_regrade/`.

### Data-availability audit (91 answerable ground truths)

None of the 91 answers is in flat SEC CompanyFacts. 55 are tagged only inside the filing's own XBRL instance (44 dimensional, 11 company extensions) and 36 are untagged. The v0.9.3 corrections do not change these counts ([`results/filing_xbrl_audit/`](results/filing_xbrl_audit/)).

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
  version      = {0.9.3},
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

