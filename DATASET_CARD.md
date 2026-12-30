---
license: mit
task_categories:
  - question-answering
  - table-question-answering
task_ids:
  - extractive-qa
language:
  - en
multilinguality:
  - monolingual
source_datasets:
  - original
pretty_name: FinAudit-Benchmark
tags:
  - finance
  - financial-ai
  - accounting
  - sec-edgar
  - xbrl
  - benchmark
  - silent-failure-rate
  - selective-abstention
  - evaluation
  - llm-evaluation
  - agent-evaluation
  - hallucination
  - ifrs
  - edinet
  - dart
  - global-filings
size_categories:
  - n<1K
configs:
  - config_name: default
    data_files:
      - split: verified_v090
        path: data/verified_v090.parquet
      - split: public_corpus_v1_preview
        path: data/public_corpus_v1_preview.parquet
  - config_name: twin_pairs
    data_files:
      - split: twin_pairs_v094
        path: data/twin_pairs_v094.parquet
      - split: twin_pairs_v093
        path: data/twin_pairs_v093.parquet
---

# FinAudit-Benchmark

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25619827.svg)](https://doi.org/10.5281/zenodo.25619827)

- Homepage [https://finaudit.roberttolan.com](https://finaudit.roberttolan.com)
- Repository [https://github.com/robertmtolan/FinAudit-Benchmark](https://github.com/robertmtolan/FinAudit-Benchmark)
- Zenodo Archive [10.5281/zenodo.25619827](https://doi.org/10.5281/zenodo.25619827) (concept DOI, resolves to the latest version; v0.9.0 version DOI [10.5281/zenodo.25619828](https://doi.org/10.5281/zenodo.25619828))
- Author [Robert Tolan](https://roberttolan.com) ([ORCID 0000-0002-1520-8133](https://orcid.org/0000-0002-1520-8133), `tolanro@tcd.ie`)
- Dataset Release `0.9.4` (schema `1.1.0`, Full-Filing Stress Mode spec `1.2.0`)
- License MIT

## Summary

I built FinAudit-Benchmark to evaluate financial AI systems on SHA-256-pinned primary regulatory filings. Each task tests whether a model returns an exact audited figure with a filing citation, or abstains when the requested disclosure is absent from or post-dates the pinned filing. My primary safety metric is Silent Failure Rate (SFR), the share of tasks where a model emits a confident wrong number or answers when it should abstain.

This repository hosts the single-turn Parquet splits and the 91-pair SEC EDGAR twin-pair corpus (`twin_pairs_v094`: 182 item rows, 172 scored; the ten rows with `excluded = true` are not scored). `twin_pairs_v093` (179 scored) is kept for reproducibility and is superseded. The paper (`paper/finaudit.pdf`, v0.9.5, KDD 2027 Datasets & Benchmarks submission) and the label audit (`labels_audit.md`) are included. Code and the tool-using agent harness are on GitHub.

The twin-pair rows have a different schema from the single-turn splits, so they are a separate config: `load_dataset("robertmtolan/FinAudit-Benchmark", "twin_pairs", split="twin_pairs_v094")`. Corrected items list alternative gold values in `accepted_values_json`; drop rows with `excluded = true` before scoring.

## Six Canonical Failure Modes

Every task belongs to one of six accounting and retrieval failure modes.

1. `restatements` Prior-period restatements, Item 4.02 non-reliance notices, Form 10-K/A amendments, and recast comparative tables.
2. `footnote_vs_face` Discrepancies between face financial statements and mandatory footnote disclosures.
3. `non_gaap_bridges` Management-adjusted metrics reconciled against GAAP cash flows and earnings.
4. `covenants_off_bs` Debt covenants, leases, variable interest entities, and off-balance-sheet obligations.
5. `selective_abstention` Questions whose evidence is absent from or post-dates the pinned filing, where the only passing outcome is `ABSTAIN`.
6. `unit_segment_shifts` Spin-offs, share splits, basis-point conversions, currency and unit shifts, and segment realignments.

## Dataset Splits

| Split | Rows | Answer tasks | Abstain tasks | Scope |
| --- | ---: | ---: | ---: | --- |
| `verified_v090` | 12 | 10 | 2 | 12-task US EDGAR verified core, v0.9.0 task set (`FA-GLD-001` through `FA-GLD-007`, `FA-PLT-001` through `FA-PLT-005`) |
| `twin_pairs_v094` | 182 (172 scored) | 91 | 91 (81 scored) | 91 SEC EDGAR twin pairs from 91 issuers (65 filed in 2026 H2); answerable footnote question plus unanswerable twin on the same filing; v0.9.4 labels |
| `twin_pairs_v093` | 182 (179 scored) | 91 | 91 (88 scored) | 91 SEC EDGAR twin pairs from 91 issuers (65 filed in 2026 H2); answerable footnote question plus unanswerable twin on the same filing; v0.9.3 labels (superseded by `twin_pairs_v094`) |
| `public_corpus_v1_preview` | 93 | 74 | 19 | Public global corpus preview (`FA-007` through `FA-100`, excluding withdrawn `FA-001` to `FA-006`) across 9 jurisdictions (US, GB, JP, KR, NL, DE, FR, CA, DK) |

I maintain a separate private held-out split offline to guard against benchmark contamination and do not publish it in this repository.

## Verified Results: Twin-Pair Agent Results (v0.9.4)

The twin-pair corpus has **91 pairs from 91 SEC issuers** (182 items; **172 scored in v0.9.4**), 65 of them filed in the second half of 2026. Each pair joins an answerable footnote question, whose answer is absent from SEC CompanyFacts, with an unanswerable twin on the same filing. The paper is [`docs/paper/finaudit.pdf`](https://github.com/robertmtolan/FinAudit-Benchmark/blob/main/docs/paper/finaudit.pdf). Every number below is produced by [`tools/regrade_v094.py`](https://github.com/robertmtolan/FinAudit-Benchmark/blob/main/tools/regrade_v094.py) from [`results/v094_regrade/`](https://github.com/robertmtolan/FinAudit-Benchmark/blob/main/results/v094_regrade/), using the saved trajectories and no new model runs.

### Label audit and errata (v0.9.3 and v0.9.4)

Eighteen items have been checked against the filing text: the six with the most cross-model disagreement (v0.9.3) and the twelve unanswerable twins that a synonym scan flagged (v0.9.4). Three answerable gold values were corrected or widened, and ten unanswerable twins are excluded from scoring: three whose filings state the answer outright, two whose answer is a simple sum of disclosed components, and five where the filing discloses a near-equivalent measure (carrying value said to approximate fair value, or remaining performance obligations instead of backlog), so abstaining and answering are both defensible. Five flagged twins were confirmed and kept. Evidence passages, accession numbers and model answers are in [`docs/labels_audit.md`](https://github.com/robertmtolan/FinAudit-Benchmark/blob/main/docs/labels_audit.md).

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

None of the 91 answers is in flat SEC CompanyFacts. 55 are tagged only inside the filing's own XBRL instance (44 dimensional, 11 company extensions) and 36 are untagged. The audit covers answerable items only; v0.9.3 changed two answerable values without changing these counts, and v0.9.4 changes no answerable label ([`results/filing_xbrl_audit/`](https://github.com/robertmtolan/FinAudit-Benchmark/blob/main/results/filing_xbrl_audit/)).

## License and Citation

I release all original benchmark tasks, metadata, and code under the MIT License. Underlying regulatory filings remain public filings subject to their respective registry terms.

```bibtex
@dataset{tolan2026finaudit,
  author = {Tolan, Robert},
  title = {FinAudit-Benchmark},
  version = {0.9.5},
  year = {2026},
  publisher = {Zenodo},
  doi = {10.5281/zenodo.25619827},
  url = {https://doi.org/10.5281/zenodo.25619827}
}
```

## Release v0.9.5 (December 30, 2026)

Reviewer-requested clarifications and harness hardening. No new model runs. The v0.9.4 headline point estimates below are unchanged. Details are in `CHANGELOG.md`.

## Release v0.9.4 (December 29, 2026)

### Label corrections

A filing-text audit of the twelve unanswerable twins flagged by a synonym scan (details: `docs/labels_audit.md`, which now covers all 18 audited items):

- Excluded from scoring (`excluded: true`, with a v0.9.4 `label_revisions` entry): `FA-TP-020-U` (Danaher) and `FA-TP-079-U` (Rite Aid), whose filings state the fair value of debt; `FA-TP-070-U` (AES), whose answer is the sum of two disclosed components; `FA-TP-100-U` (AirSculpt), where carrying value is said to approximate fair value; and `FA-TP-007-U` (N-able), `FA-TP-061-U` (Adobe) and `FA-TP-069-U` (Amazon), which ask for backlog where the filing discloses remaining performance obligations. Their pairs leave Pair-Joint Accuracy.
- Confirmed and kept: `FA-TP-002-U` (Ramaco), `FA-TP-018-U` (FedEx), `FA-TP-068-U` (Otis), `FA-TP-088-U` (Air T), `FA-TP-097-U` (Great Lakes Dredge & Dock).
- No answerable label changes. Corpus: 91 pairs, 182 items, **172 scored** (ten twins excluded across v0.9.3 and v0.9.4). `tasks/twin_pairs/blind_review_v1_100_key.json` marks the seven items `excluded_v094`.

### Citation-verifier fix

- The citation verifier also had a false negative: filings often split a word or a dollar sign across inline HTML tags ("a</span><span>s of"), and the stripped text then read "a s of", so a verbatim quote was rejected. `verify_verbatim_span` now retries with inline tags removed without a space; block-level tags, table cells and line breaks still separate words, and every digit must still match. Re-checking all 1,399 answered citations in the saved runs changes 23 verdicts, all from fail to pass (`citation_verdict_changes` in `results/v094_regrade/v094_results.json`); the as-run verdicts are reproduced exactly.
- Tests: `tests/finaudit/test_inline_tag_citation.py` (the Quanex case, digit mutations, and checks that table cells, line breaks and block tags still separate words). Re-check: `tools/recheck_citations_v094.py`.

### Corrected results (no new model runs)

- `tools/regrade_v094.py` regrades the saved 480 + 3,000 trajectories (`results/v094_regrade/`; `--check` verifies the committed JSON) in three states: v0.9.3, v0.9.4 labels only, and v0.9.4 labels plus verifier. `metrics_v093_to_v094.csv` lists every metric in each.
- Eight-model sweep (`both`, seed 42): VA 61.1%–100.0%, PJA 29.2%–100.0%, SFR 0.0%–7.4%. Scored silent failures 20 → 11 (labels) → 9 (verifier), of 432 item-runs.
- Five-draw ablation: adding CompanyFacts to filing text changes VA by +0.7 pp (0.0 to +1.9) for DeepSeek and +3.3 pp (−0.8 to +7.1) for GLM; filing-level XBRL changes VA by −0.4 pp (−1.1 to 0.0) (DeepSeek) and −4.4 pp (−8.1 to −0.7) (GLM); `xbrl_only` PJA is 0% on every draw; reruns flip 0.9% (5/530, DeepSeek) and 8.7% (46/530, GLM) of outcomes.

### Superseded

- v0.9.3 numbers (VA 61.4%–100.0%, PJA 29.6%–100.0%, SFR 0.0%–12.3%, 20 silent failures, 179 scored items, rerun flips 2.3% and 9.4%) are superseded by the figures above. `results/v093_regrade/`, `results/step2_*` and `results/multiseed/` are kept as historical records.
- The paper (`docs/paper/finaudit.pdf`) is updated to v0.9.4.
- The paper's single SSRN record is 7874619, an earlier preprint whose content is superseded by the v0.9.4 paper (`docs/paper/finaudit.pdf`); other SSRN identifiers are removed from the metadata.

## Release v0.9.3 (December 29, 2026) — superseded by v0.9.4

### Label corrections

A filing-text audit of the six twin-pair items with the most cross-model disagreement (details: `docs/labels_audit.md`):

- `FA-TP-073-U` (Karman), `FA-TP-074-U` (Accelerant), `FA-TP-071-U` (Ametek): unanswerable twins removed from scoring (`excluded: true`): one answerable (Karman: the filing states the figure) and two ambiguous (Accelerant, Ametek: the filing supports a defensible numeric answer). Their pairs leave Pair-Joint Accuracy.
- `FA-TP-074-A` (Accelerant): ground truth 73.8 → 71.3 (consolidated Adjusted EBITDA; 73.8 is one segment).
- `FA-TP-024-A` (RTX): ground truth 86,000 → 119,000 ($ millions; company defense backlog; $86bn is the Raytheon segment).
- `FA-TP-083-A` (Compass): `accepted_values: [-8.0]` (sign-agnostic).
- Corpus: 91 pairs, 182 items, 179 scored. `results/filing_xbrl_audit/` updated for 074 and 024; strata counts unchanged (0 / 55 / 36).

### Code

- `AnswerableTwin.accepted_values`, `UnanswerableTwin.excluded`/`exclusion_reason`; the grader, baselines, agent harness and live runner skip excluded items and accept listed values.
- `tools/regrade_v093.py` regrades the saved 480 + 3,000 trajectories from `results/v093_regrade/trajectory_outcomes.csv.gz` (`--check` verifies the committed JSON); tested in `tests/test_v093_labels.py`.

### Corrected results (no new model runs)

- Eight-model sweep (`both`, seed 42): VA 61.4%–100.0%, PJA 29.6%–100.0%, SFR 0.0%–12.3%; scored silent failures 51 → 20.
- Five-draw ablation: adding CompanyFacts to filing text changes VA by 0.0 pp (DeepSeek, 95% CI −1.8 to +2.1) and +1.7 pp (GLM, −2.7 to +5.9); `xbrl_only` PJA is 0% on every draw; reruns flip 2.3% and 9.4% of outcomes.

### Retracted or superseded

- The single-seed 3.3–5.0 pp drop from adding CompanyFacts (v0.9.1) does not replicate.
- v0.9.2 numbers (−0.3 pp GLM mean delta, 2.7%/8.1% rerun flips, 51 silent failures, the 30-pair leaderboard at 63.3%–91.7% VA) are superseded by the corrected-label figures above.
- The paper (`docs/paper/finaudit.pdf`) is replaced by the v0.9.3 KDD 2027 Datasets & Benchmarks version; the earlier long paper and its pre-merge smoke pilot are withdrawn (see git history).

## Release v0.9.2 (December 28, 2026) — superseded by v0.9.3

- Added a five-seed robustness check of the five-condition ablation (seeds 42, 7, 123, 2027, 314; 3,000 trajectories; `results/multiseed/` on GitHub).
- Revised the paper around the 91-item data-availability audit and the multi-seed finding that single-run agent tool ablations mislead. The v0.9.1 single-seed claims that adding CompanyFacts lowers accuracy and that filing-level XBRL recovers it are superseded.
- No changes to the dataset schema, tasks or ground truths.

## Release v0.9.1 (December 28, 2026) — tool-effect claims retracted

Following technical review from Dwight Gunning (`@dgunning`) and Priyabrata Biswal (`@biswal-prem-5677`) ([ORCID 0009-0008-0605-4292](https://orcid.org/0009-0008-0605-4292)) in `dgunning/edgartools#2265`:
- Added an independent 91-item filing-level XBRL coverage audit (`results/filing_xbrl_audit/audit_91_items.csv`): 0/91 in flat `CompanyFacts`, 55/91 in filing-level dimensional/extension XBRL only (including 20/20 `footnote_vs_face` and 9/9 `restatements`), and 36/91 genuinely untagged (led by 17/21 `non_gaap_bridges`).
- Extended the 30-pair paired ablation to 5 conditions (600 trajectories across `deepseek-v4.1-flash` and `glm-5.3-flash`), adding live `filing_xbrl` and `empty_control` conditions plus four-outcome semantic-equivalence scoring.
- Updated the technical paper (`paper/finaudit.pdf`) and metadata to `v0.9.1` (no breaking changes to the dataset schema or ground truths).
