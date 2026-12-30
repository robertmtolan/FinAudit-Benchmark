# v0.9.3 regrade of saved trajectories

> **Superseded.** These figures predate the v0.9.4 label audit and citation-verifier fix. Current numbers: `results/v094_regrade/SUMMARY.md`.

Produced by `python tools/regrade_v093.py` from `trajectory_outcomes.csv.gz` (3,480 graded outcomes: 480 eight-model rows and 3,000 five-draw rows; no prompts, filing text or model reasoning) and the v0.9.3 labels in `tasks/twin_pairs/admitted_v1_100.json`. `v093_results.json` holds both the as-run (`v092`) and corrected (`v093`) scores; `metrics_before_after.csv` lists each metric before and after.

The twin-pair corpus has **91 pairs from 91 SEC issuers** (182 items; **179 scored in v0.9.3**), 65 of them filed in the second half of 2026. Each pair joins an answerable footnote question, whose answer is absent from SEC CompanyFacts, with an unanswerable twin on the same filing. The paper is [`docs/paper/finaudit.pdf`](../../docs/paper/finaudit.pdf). Every number below is produced by [`tools/regrade_v093.py`](../../tools/regrade_v093.py) from [`results/v093_regrade/`](../../results/v093_regrade/), using the saved trajectories and no new model runs.

### Label audit and errata (v0.9.3)

A filing-text audit of the six items with the most cross-model disagreement found that all six labels needed changing: three gold answers were corrected and three unanswerable twins were removed from scoring (one answerable, two ambiguous). In the v0.9.2 eight-model sweep, 36 of the 51 scored silent failures fell on these items. Evidence passages, accession numbers and model answers are in [`docs/labels_audit.md`](../../docs/labels_audit.md).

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

None of the 91 answers is in flat SEC CompanyFacts. 55 are tagged only inside the filing's own XBRL instance (44 dimensional, 11 company extensions) and 36 are untagged. The v0.9.3 corrections do not change these counts ([`results/filing_xbrl_audit/`](../../results/filing_xbrl_audit/)).
