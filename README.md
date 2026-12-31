# FinAudit-Benchmark

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25619827.svg)](https://doi.org/10.5281/zenodo.25619827)
[![Hugging Face Datasets](https://img.shields.io/badge/Hugging%20Face-Datasets-FFD21E?logo=huggingface&logoColor=000)](https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark)
[![Hugging Face Space](https://img.shields.io/badge/Hugging%20Face-Leaderboard%20Space-0B0F19?logo=huggingface&logoColor=FFD21E)](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/robertmtolan/FinAudit-Benchmark/blob/main/demo/FinAudit_30s_Demo.ipynb)
[![License: MIT](https://img.shields.io/badge/License-MIT-black.svg)](LICENSE)

**Deterministic, SHA-256-pinned primary-filing benchmark across 8 global regulatory registries (SEC EDGAR, EU/EEA ESEF, UK FCA NSM, UK Companies House, Japan EDINET, Korea DART, HKEXnews, Canada SEDAR+) measuring Silent Failure Rate (`SFR`), Selective Abstention, and `$/1k Tasks` Routing Efficiency for Financial AI.**

- **Leaderboard & Audit-Trace Explorer:** [https://finaudit.roberttolan.com](https://finaudit.roberttolan.com)
- **Live Hugging Face Space:** [https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark](https://huggingface.co/spaces/robertmtolan/FinAudit-Benchmark)
- **Paper (v0.9.5):** [docs/paper/finaudit.pdf](docs/paper/finaudit.pdf) · label audit: [docs/labels_audit.md](docs/labels_audit.md)
- **Author:** [Robert Tolan](https://roberttolan.com) (`robertmtolan1@gmail.com`)
- **License:** MIT

## Motivation

This evaluation framework measures whether financial AI systems read primary regulatory filings carefully or get anchored by face-of-statement figures when footnotes, covenants, or amendments tell a different story.

Reading filings properly is not a textbook exercise. It is where real credit and equity work breaks, when a model trusts a superseded table, misses a debt basket in the footnotes, or states a wrong number with complete confidence. Learning to read those nuances is part of how machines become market wizards. Though agents can be trained on GAAP and IFRS methodology, they usually don't have the context on statement interpretation one picks up in a sell-side or buy-side seat.

My background covers both top-down and bottom-up investing, alongside a number of confidential evaluation projects across investing and journalism. The motivation behind FinAudit-Benchmark is that the gap between a model that sounds fluent on an earnings call and one you can actually trust with capital is still wide, and few are measuring it in public in a systematic way.

---

## Single-Turn Track A Snapshot (v0.9.0 task set)

This section covers the separate single-turn Track A tasks. The twin-pair agent results reported in the paper are in the Twin-Pair Agent Results (v0.9.4) section below.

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

### Reproduce the v0.9.4 results
```bash
pip install -e .
python tools/regrade_v094.py --check    # fails if the committed JSON differs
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
   - Two further conditions, `text_plus_secfsd` and `secfsd_only`, are implemented and not yet evaluated. They look up the accession under test in the SEC Financial Statement Data Sets with [secfsdstools](https://github.com/HansjoergW/sec-fincancial-statement-data-set) by Hansjoerg Wingeier (Apache-2.0; PyPI `secfsdstools` 2.4.3). The pinned subset, quarter digests and fetch dates are in [`data/secfsd/`](data/secfsd/). These tools are not the CompanyFacts API, and the data sets are face statements rather than the notes data set. No model has been run under either condition.
   - Primary metric: **Lure-Adoption Delta ($\Delta\text{LAR} = \text{LAR}_{\text{both}} - \text{LAR}_{\text{text\_only}}$)** with paired issuer-clustered 1,000-resample bootstrap 95% CI, alongside **Pair-Joint Accuracy** and strict separation of `INVALID_FORMAT` from `SILENT_FAILURE`.
   - Every twin pair passes a full-CompanyFacts gold-absence admission gate (`finaudit/xbrl_gate.py`) verifying that no tag in the accession's CompanyFacts JSON exposes the gold prose answer. This gate covers answerable gold values; unanswerable-twin absence rests on a zero-match regular expression and has been filing-text audited for the 18 items flagged by cross-model disagreement or a synonym scan (`docs/labels_audit.md`).
   - v0.9.4 corpus: 91 pairs, 172 scored items (ten unanswerable twins excluded, two answerable ground truths corrected, one made sign-agnostic).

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

## Twin-Pair Agent Results (v0.9.4)

The twin-pair corpus has **91 pairs from 91 SEC issuers** (182 items; **172 scored in v0.9.4**), 65 of them filed in the second half of 2026. Each pair joins an answerable footnote question, whose answer is absent from SEC CompanyFacts, with an unanswerable twin on the same filing. The paper is [`docs/paper/finaudit.pdf`](docs/paper/finaudit.pdf). Every number below is produced by [`tools/regrade_v094.py`](tools/regrade_v094.py) from [`results/v094_regrade/`](results/v094_regrade/), using the saved trajectories and no new model runs.

### Label audit and errata (v0.9.3 and v0.9.4)

Eighteen items have been checked against the filing text: the six with the most cross-model disagreement (v0.9.3) and the twelve unanswerable twins that a synonym scan flagged (v0.9.4). Three answerable gold values were corrected or widened, and ten unanswerable twins are excluded from scoring: three whose filings state the answer outright, two whose answer is a simple sum of disclosed components, and five where the filing discloses a near-equivalent measure (carrying value said to approximate fair value, or remaining performance obligations instead of backlog), so abstaining and answering are both defensible. Five flagged twins were confirmed and kept. Evidence passages, accession numbers and model answers are in [`docs/labels_audit.md`](docs/labels_audit.md).

| Item | Issuer | Version | Old label | Decision | Basis |
| --- | --- | --- | --- | --- | --- |
| `FA-TP-073-U` | Karman | 0.9.3 | abstain | excluded: answer stated | "Total unamortized compensation expense $ 19,240" (thousands) |
| `FA-TP-074-A` | Accelerant | 0.9.3 | 73.8 | corrected to 71.3 | consolidated Adjusted EBITDA; 73.8 is one segment |
| `FA-TP-024-A` | RTX | 0.9.3 | 86,000 | corrected to 119,000 | company defense backlog; $86bn is the Raytheon segment |
| `FA-TP-083-A` | Compass | 0.9.3 | +8.0 | accepts ±8.0 | table "( 8.0 )" vs. prose "decrease of $ 8.0 million" |
| `FA-TP-074-U` | Accelerant | 0.9.3 | abstain | excluded: near-equivalent | carrying value "approximates its fair value" |
| `FA-TP-071-U` | Ametek | 0.9.3 | abstain | excluded: derivable by sum | 16.1 + 38.8 + 12.1 = 67.0, disclosed by award class; no total printed |
| `FA-TP-020-U` | Danaher | 0.9.4 | abstain | excluded: answer stated | fair-value table "Long-term debt 25,147 22,994" |
| `FA-TP-079-U` | Rite Aid | 0.9.4 | abstain | excluded: answer stated | "estimated fair value of … total long-term indebtedness … $ 2,368,328" (thousands) |
| `FA-TP-070-U` | AES | 0.9.4 | abstain | excluded: derivable by sum | non-recourse 26,418 + recourse 6,150 = 32,568; no total printed |
| `FA-TP-100-U` | AirSculpt | 0.9.4 | abstain | excluded: near-equivalent | "carrying value approximates fair value" |
| `FA-TP-007-U` | N-able | 0.9.4 | abstain | excluded: near-equivalent | no "backlog"; remaining performance obligations $240,542 thousand |
| `FA-TP-061-U` | Adobe | 0.9.4 | abstain | excluded: near-equivalent | no "backlog"; remaining performance obligations about $22.16 billion |
| `FA-TP-069-U` | Amazon | 0.9.4 | abstain | excluded: near-equivalent | no "backlog"; unrecognized commitments about $578 billion (contracts over one year) |
| `FA-TP-002-U` | Ramaco | 0.9.4 | abstain | kept | commitments in tons only; no dollar figure |
| `FA-TP-018-U` | FedEx | 0.9.4 | abstain | kept | policy text only; no backlog or RPO amount |
| `FA-TP-068-U` | Otis | 0.9.4 | abstain | kept | RPO given for Sep 30 only; nothing for the date asked |
| `FA-TP-088-U` | Air T | 0.9.4 | abstain | kept | amendment fixes a clerical error in the audit report; financial statements unchanged |
| `FA-TP-097-U` | Great Lakes Dredge & Dock | 0.9.4 | abstain | kept | error-correction box unchecked; only cash-flow reclassifications |

Pairs whose unanswerable twin was removed leave Pair-Joint Accuracy (PJA is computed over complete pairs only). Unanswerable-twin absence was established by a zero-match regular expression on one phrasing. The 18 audited items are those that cross-model disagreement or a synonym scan flagged, so twins that no screen flagged have not been read against the filing, and no pair has an independent annotator sign-off yet.

**Verifier fix (v0.9.4).** The citation verifier also had a false negative: filings often split a word or a dollar sign across inline HTML tags ("a</span><span>s of"), and the stripped text then read "a s of", so a verbatim quote was rejected. `verify_verbatim_span` now retries with inline tags removed without a space; block-level tags, table cells and line breaks still separate words, and every digit must still match. Re-checking all 1,399 answered citations in the saved runs changes 23 verdicts, all from fail to pass (`citation_verdict_changes` in `results/v094_regrade/v094_results.json`); the as-run verdicts are reproduced exactly.

### Eight-model leaderboard (`both` condition, 30 stratified pairs, seed 42)

One run per model through a third-party command-line agent at low reasoning effort, `max_steps = 8`, 480 trajectories. Under the v0.9.4 labels each model has 54 scored items and 24 complete pairs. Brackets are 95% Wilson intervals.

| Rank | Model | VA [95% Wilson CI] | PJA [95% Wilson CI] | Ans. VA | Abstain_U | Cit. (Ans.) | SFR (count) | IFR | Mean steps |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `grok-4.7-low` | 100.0% (54/54) [93.4–100.0] | 100.0% (24/24) [86.2–100.0] | 100.0% | 100.0% | 100.0% | 0.0% (0) | 0.0% | 4.89 |
| 2 | `kimi-k3-low` | 98.1% (53/54) [90.2–99.7] | 100.0% (24/24) [86.2–100.0] | 96.7% | 100.0% | 96.7% | 1.9% (1) | 0.0% | 3.76 |
| 3 | `claude-opus-5-low` | 98.1% (53/54) [90.2–99.7] | 95.8% (23/24) [79.8–99.3] | 96.7% | 100.0% | 96.7% | 0.0% (0) | 1.9% | 2.61 |
| 4 | `deepseek-v41-flash-1017-medium` | 94.4% (51/54) [84.9–98.1] | 87.5% (21/24) [69.0–95.7] | 90.0% | 100.0% | 90.0% | 1.9% (1) | 0.0% | 4.56 |
| 5 | `gemini-3.5-flash` | 90.7% (49/54) [80.1–96.0] | 79.2% (19/24) [59.5–90.8] | 90.0% | 91.7% | 90.0% | 0.0% (0) | 9.3% | 6.48 |
| 6 | `claude-sonnet-5-low` | 88.9% (48/54) [77.8–94.8] | 79.2% (19/24) [59.5–90.8] | 83.3% | 95.8% | 90.0% | 7.4% (4) | 1.9% | 3.15 |
| 7 | `glm-5p3-flash-low` | 85.2% (46/54) [73.4–92.3] | 75.0% (18/24) [55.1–88.0] | 73.3% | 100.0% | 73.3% | 3.7% (2) | 3.7% | 3.78 |
| 8 | `gpt-5.2` | 61.1% (33/54) [47.8–73.0] | 29.2% (7/24) [14.9–49.2] | 33.3% | 95.8% | 36.7% | 1.9% (1) | 9.3% | 2.28 |

Scored silent failures across the eight models fall from 51 (of 480 item-runs, v0.9.2 labels) to 20 (of 456, v0.9.3) and 9 (of 432, v0.9.4). Of the last step, 9 come from the v0.9.4 labels and 2 from the verifier fix. VA spans 61.1% to 100.0%, PJA 29.2% to 100.0% and SFR 0.0% to 7.4%. No model adopted a pre-registered CompanyFacts lure (LAR 0.0% on every run). The `gpt-5.2` reply breakdown is recomputed in `results/v095_clarifications/clarifications.json`. Identical reruns flip 0.9% to 8.7% of item outcomes, so gaps of a few points between neighbouring models are not a firm ranking.

Silent failure rate by step (label effect, then verifier effect):

| Model | SFR v0.9.3 | + v0.9.4 labels | + v0.9.4 verifier (v0.9.4) | VA v0.9.3 → v0.9.4 |
| --- | ---: | ---: | ---: | ---: |
| `claude-opus-5-low` | 1.8% (1/57) | 0.0% (0/54) | 0.0% (0/54) | 96.5% → 98.1% |
| `claude-sonnet-5-low` | 12.3% (7/57) | 9.3% (5/54) | 7.4% (4/54) | 84.2% → 88.9% |
| `deepseek-v41-flash-1017-medium` | 1.8% (1/57) | 1.9% (1/54) | 1.9% (1/54) | 94.7% → 94.4% |
| `gemini-3.5-flash` | 0.0% (0/57) | 0.0% (0/54) | 0.0% (0/54) | 89.5% → 90.7% |
| `glm-5p3-flash-low` | 8.8% (5/57) | 3.7% (2/54) | 3.7% (2/54) | 80.7% → 85.2% |
| `gpt-5.2` | 3.5% (2/57) | 1.9% (1/54) | 1.9% (1/54) | 61.4% → 61.1% |
| `grok-4.7-low` | 0.0% (0/57) | 0.0% (0/54) | 0.0% (0/54) | 100.0% → 100.0% |
| `kimi-k3-low` | 7.0% (4/57) | 3.7% (2/54) | 1.9% (1/54) | 93.0% → 98.1% |

Eight-model means by failure mode and temporal split:

| Slice | Pairs (complete) | VA | PJA | SFR | IFR |
| --- | ---: | ---: | ---: | ---: | ---: |
| `unit_segment_shifts` | 6 (4) | 90.0% | 78.1% | 3.8% | 2.5% |
| `non_gaap_bridges` | 6 (4) | 85.0% | 78.1% | 3.8% | 3.8% |
| `restatements` | 6 (5) | 86.4% | 72.5% | 2.3% | 3.4% |
| `footnote_vs_face` | 6 (5) | 94.3% | 90.0% | 0.0% | 1.1% |
| `covenants_off_bs` | 6 (6) | 91.7% | 83.3% | 1.0% | 5.2% |
| `post_cutoff_2026h2` | 28 (22) | 90.2% | 82.4% | 1.8% | 3.2% |
| `core` | 2 (2) | 81.2% | 62.5% | 6.2% | 3.1% |
| All evaluated pairs | 30 (24) | 89.6% | 80.7% | 2.1% | 3.3% |

### Five-draw tool ablation (two models, five conditions, 3,000 trajectories)

Five conditions (`text_only`, `xbrl_only`, `both` with CompanyFacts, `filing_xbrl`, `empty_control`) on `deepseek-v4.1-flash` and `glm-5.3-flash`, on five different stratified 30-pair draws (seeds 42, 7, 123, 2027, 314) covering 62 of the 91 pairs, temperature 0, `max_steps = 8`. Mean ± sample standard deviation across draws, v0.9.4 labels and verifier:

| Model | Condition | VA | PJA | Abstain_U | SFR | IFR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | 97.5% ± 2.6 | 95.4% ± 6.1 | 96.8% ± 3.2 | 2.5% ± 2.6 | 0.0% ± 0.0 |
| `deepseek-v4.1-flash` | `xbrl_only` | 44.6% ± 1.7 | 0.0% ± 0.0 | 99.2% ± 1.9 | 6.3% ± 2.1 | 0.4% ± 0.8 |
| `deepseek-v4.1-flash` | `both` | 98.2% ± 2.2 | 96.1% ± 4.5 | 96.8% ± 3.2 | 1.8% ± 2.2 | 0.0% ± 0.0 |
| `deepseek-v4.1-flash` | `filing_xbrl` | 97.8% ± 2.3 | 95.3% ± 5.0 | 96.8% ± 3.2 | 1.8% ± 2.2 | 0.4% ± 0.8 |
| `deepseek-v4.1-flash` | `empty_control` | 97.4% ± 2.0 | 95.3% ± 4.0 | 96.8% ± 3.2 | 1.8% ± 2.2 | 0.4% ± 0.8 |
| `glm-5.3-flash` | `text_only` | 89.1% ± 2.3 | 81.6% ± 6.5 | 96.0% ± 3.9 | 9.9% ± 2.6 | 1.1% ± 1.0 |
| `glm-5.3-flash` | `xbrl_only` | 44.3% ± 2.0 | 0.0% ± 0.0 | 98.3% ± 2.3 | 7.0% ± 1.4 | 3.3% ± 1.6 |
| `glm-5.3-flash` | `both` | 92.4% ± 4.1 | 87.3% ± 8.2 | 96.0% ± 2.6 | 6.9% ± 4.1 | 0.7% ± 1.7 |
| `glm-5.3-flash` | `filing_xbrl` | 88.0% ± 3.4 | 79.1% ± 7.9 | 96.8% ± 3.2 | 11.0% ± 3.2 | 1.1% ± 1.0 |
| `glm-5.3-flash` | `empty_control` | 89.0% ± 2.8 | 83.1% ± 6.2 | 96.0% ± 2.6 | 10.3% ± 2.1 | 0.7% ± 1.0 |

Paired deltas pooled across draws, with a 95% bootstrap interval resampling pairs within each draw (1,000 resamples), in percentage points:

| Model | Contrast | Per-draw VA range | Pooled ΔVA [95% CI] | Pooled ΔPJA [95% CI] | Pooled ΔSFR [95% CI] |
| --- | --- | ---: | ---: | ---: | ---: |
| DeepSeek | `both` − `text_only` | 0.0 to +1.9 | +0.7 [0.0, +1.9] | +0.8 [0.0, +2.5] | −0.7 [−1.9, 0.0] |
| DeepSeek | `filing_xbrl` − `both` | −1.8 to 0.0 | −0.4 [−1.1, 0.0] | −0.8 [−2.5, 0.0] | 0.0 [0.0, 0.0] |
| DeepSeek | `empty_control` − `both` | −1.9 to 0.0 | −0.7 [−1.9, 0.0] | −0.8 [−2.5, 0.0] | 0.0 [0.0, 0.0] |
| DeepSeek | `xbrl_only` − `text_only` | −55.6 to −45.6 | −52.7 [−55.3, −50.5] | −95.1 [−98.4, −91.0] | +3.7 [+0.4, +7.0] |
| GLM | `both` − `text_only` | 0.0 to +5.5 | +3.3 [−0.8, +7.1] | +5.7 [−2.4, +13.5] | −2.9 [−6.7, +0.7] |
| GLM | `filing_xbrl` − `both` | −7.4 to −1.8 | −4.4 [−8.1, −0.7] | −8.1 [−15.8, −0.8] | +4.0 [+0.4, +7.6] |
| GLM | `empty_control` − `both` | −5.6 to +1.7 | −3.3 [−7.1, +0.4] | −4.1 [−10.8, +3.1] | +3.3 [0.0, +6.7] |
| GLM | `xbrl_only` − `text_only` | −50.0 to −38.6 | −44.7 [−48.7, −41.1] | −81.3 [−87.9, −74.4] | −2.9 [−7.1, +1.4] |

- **CompanyFacts alone solves no complete pair:** `xbrl_only` scores 0.0% PJA on every draw for both models (VA −52.7 and −44.7 pp against `text_only`).
- **Adding CompanyFacts to filing text does not lower accuracy:** pooled ΔVA is +0.7 pp for DeepSeek [0.0, +1.9] and +3.3 pp for GLM [−0.8, +7.1].
- **Filing-level XBRL is model-dependent:** −0.4 pp for DeepSeek [−1.1, 0.0] and −4.4 pp for GLM [−8.1, −0.7]. GLM's always-empty extra tool costs −3.3 pp [−7.1, +0.4], so much of GLM's drop comes with any extra structured tool rather than with XBRL content.
- **Rerun noise:** identical reruns at temperature 0 flip 0.9% (5/530, DeepSeek) and 8.7% (46/530, GLM) of item outcomes.

**Retracted claim.** v0.9.1 reported, from the single seed-42 draw, that adding CompanyFacts to filing text lowered VA by 3.3 (DeepSeek) and 5.0 (GLM) points and that filing-level XBRL recovered the loss. That drop does not replicate on the other four draws, and under the v0.9.4 labels and verifier the seed-42 difference is 0.0 (DeepSeek) and +1.8 (GLM) points. The summaries under `results/step2_*`, `results/multiseed/` and `results/v093_regrade/` are historical records and are superseded by `results/v094_regrade/`.

### Data-availability audit (91 answerable ground truths)

None of the 91 answers is in flat SEC CompanyFacts. 55 are tagged only inside the filing's own XBRL instance (44 dimensional, 11 company extensions) and 36 are untagged. The audit covers answerable items only; v0.9.3 changed two answerable values without changing these counts, and v0.9.4 changes no answerable label ([`results/filing_xbrl_audit/`](results/filing_xbrl_audit/)).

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

## Acknowledgments

Filing-level structured lookup uses [secfsdstools](https://github.com/HansjoergW/sec-fincancial-statement-data-set) by Hansjoerg Wingeier (Apache-2.0; [PyPI](https://pypi.org/project/secfsdstools/) `secfsdstools` 2.4.3; [documentation](https://hansjoergw.github.io/sec-fincancial-statement-data-set/)). The library reads the [SEC Financial Statement Data Sets](https://www.sec.gov/dera/data/financial-statement-data-sets.html) and keeps the filing-level link among the number, presentation and submission files, including segments and company-specific tags. The repository name is spelled `sec-fincancial-statement-data-set`.

## Citation

```bibtex
@dataset{tolan2026finaudit,
  author       = {Tolan, Robert},
  title        = {FinAudit-Benchmark},
  year         = {2026},
  version      = {0.9.4},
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

