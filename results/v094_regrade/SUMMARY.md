# v0.9.4 regrade of saved trajectories

Produced by `python tools/regrade_v094.py` from `trajectory_outcomes.csv.gz` (3,480 graded outcomes: 480 eight-model rows and 3,000 five-draw rows, with each answered citation's quote and its v0.9.4 verifier verdict from `tools/recheck_citations_v094.py`) and the v0.9.4 labels in `tasks/twin_pairs/admitted_v1_100.json`. `v094_results.json` holds three states: `v093` (v0.9.3 labels, verdicts as run), `v094_labels` (v0.9.4 labels, verdicts as run) and `v094` (v0.9.4 labels and verifier). `metrics_v093_to_v094.csv` lists every metric in all three.

The twin-pair corpus has **91 pairs from 91 SEC issuers** (182 items; **172 scored in v0.9.4**), 65 of them filed in the second half of 2026. Each pair joins an answerable footnote question, whose answer is absent from SEC CompanyFacts, with an unanswerable twin on the same filing. The paper is [`docs/paper/finaudit.pdf`](../../docs/paper/finaudit.pdf). Every number below is produced by [`tools/regrade_v094.py`](../../tools/regrade_v094.py) from [`results/v094_regrade/`](../../results/v094_regrade/), using the saved trajectories and no new model runs.

### Label audit and errata (v0.9.3 and v0.9.4)

Eighteen items have been checked against the filing text: the six with the most cross-model disagreement (v0.9.3) and the twelve unanswerable twins that a synonym scan flagged (v0.9.4). Three answerable gold values were corrected or widened, and ten unanswerable twins are excluded from scoring: three whose filings state the answer outright, two whose answer is a simple sum of disclosed components, and five where the filing discloses a near-equivalent measure (carrying value said to approximate fair value, or remaining performance obligations instead of backlog), so abstaining and answering are both defensible. Five flagged twins were confirmed and kept. Evidence passages, accession numbers and model answers are in [`docs/labels_audit.md`](../../docs/labels_audit.md).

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

Scored silent failures across the eight models fall from 51 (of 480 item-runs, v0.9.2 labels) to 20 (of 456, v0.9.3) and 9 (of 432, v0.9.4). Of the last step, 9 come from the v0.9.4 labels and 2 from the verifier fix. VA spans 61.1% to 100.0%, PJA 29.2% to 100.0% and SFR 0.0% to 7.4%. No model adopted a pre-registered CompanyFacts lure (LAR 0.0% on every run). The lure-adoption count, the `gpt-5.2` reply breakdown and the pair-clustered intervals are recomputed in `results/v095_clarifications/clarifications.json` by `tools/v095_clarifications.py`. Identical reruns flip 0.9% to 8.7% of item outcomes, so gaps of a few points between neighbouring models are not a firm ranking.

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

None of the 91 answers is in flat SEC CompanyFacts. 55 are tagged only inside the filing's own XBRL instance (44 dimensional, 11 company extensions) and 36 are untagged. The audit covers answerable items only; v0.9.3 changed two answerable values without changing these counts, and v0.9.4 changes no answerable label ([`results/filing_xbrl_audit/`](../../results/filing_xbrl_audit/)).
