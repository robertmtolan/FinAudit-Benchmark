> **Superseded.** These figures predate the v0.9.3 and v0.9.4 label audits and the v0.9.4 citation-verifier fix. Current numbers: `results/v094_regrade/SUMMARY.md`.

> **Superseded (v0.9.3, 2026-12-29).** These numbers were scored with the v0.9.2 labels. Six labels were corrected in v0.9.3 (`docs/labels_audit.md`); current numbers are in `results/v093_regrade/` and `docs/paper/finaudit.pdf`.

# FinAudit-Benchmark 3-Condition Delta-LAR Ablation Summary (v2 — Step-Budget Enforced)

- **Dataset:** 30 stratified `post_cutoff_2026h2` twin pairs (60 items per condition, `seed=42`, `max_steps=8`)
- **Harness:** OpenAI-compatible tool-use with per-step budget counter (`Step k of 8`) and final-step `tool_choice='none'` JSON enforcement
- **Conditions:** `text_only`, `xbrl_only`, `both`
- **Models:** `deepseek-v4.1-flash`, `glm-5.3-flash`
- **Total Trajectories:** 360 (180/model, 0 duplicates, 0 schema errors, 0 missing items)
- **Total Wall-Clock Runtime:** 416.8s
- **Total API Spend:** $0.6599

## Per-Condition Metrics (v2)

| Model | Condition | VA [95% CI] | PJA [95% CI] | Ans VA | Unans Abstain | Cit Acc (Ans) | IFR | SFR | LAR | Mean Steps | XBRL Query Rate | Mean Latency | Tokens | Cost (USD) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | 91.7% [83.3–98.3%] | 86.7% [73.3–96.7%] | 90.0% | 93.3% | 96.7% | 0.0% | 8.3% | 0.0% | 4.80 | 0.0% | 9.6s | 1,395,521 | $0.0591 |
| `deepseek-v4.1-flash` | `xbrl_only` | 46.7% [41.7–50.0%] | 0.0% [0.0–0.0%] | 0.0% | 93.3% | 0.0% | 0.0% | 6.7% | 0.0% | 6.88 | 100.0% | 15.0s | 2,346,426 | $0.0970 |
| `deepseek-v4.1-flash` | `both` | 88.3% [78.3–96.7%] | 80.0% [63.3–93.3%] | 86.7% | 90.0% | 96.7% | 0.0% | 11.7% | 0.0% | 5.02 | 51.7% | 9.1s | 1,500,522 | $0.0608 |
| `glm-5.3-flash` | `text_only` | 78.3% [66.7–88.3%] | 63.3% [46.7–80.0%] | 76.7% | 80.0% | 80.0% | 1.7% | 20.0% | 0.0% | 5.30 | 0.0% | 16.2s | 1,437,946 | $0.1279 |
| `glm-5.3-flash` | `xbrl_only` | 41.7% [35.0–46.7%] | 0.0% [0.0–0.0%] | 0.0% | 83.3% | 0.0% | 5.0% | 11.7% | 0.0% | 6.93 | 100.0% | 30.7s | 1,726,854 | $0.1795 |
| `glm-5.3-flash` | `both` | 73.3% [61.7–85.0%] | 56.7% [40.0–73.3%] | 70.0% | 76.7% | 80.0% | 5.0% | 21.7% | 0.0% | 5.18 | 73.3% | 17.6s | 1,403,925 | $0.1356 |

## Primary Paired Deltas (`both` minus `text_only`, 1,000-resample Issuer-Clustered 95% CI)

| Model | Delta-LAR [95% CI] | Delta-VA [95% CI] | Delta-PJA [95% CI] | Delta-SFR [95% CI] | Wall Time | Total Spend |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | +0.0pp [+0.0, +0.0] | -3.3pp [-10.0, +3.3] | -6.7pp [-20.0, +6.7] | +3.3pp [-3.3, +10.0] | 219.3s | $0.2169 |
| `glm-5.3-flash` | +0.0pp [+0.0, +0.0] | -5.0pp [-13.3, +3.3] | -6.7pp [-23.3, +10.0] | +1.7pp [-6.7, +10.0] | 416.8s | $0.4429 |

## v2 vs v1 Recovery Comparison (Impact of Step-Budget Enforcement)

| Model | Condition | IFR (v1 -> v2) | Unans Abstain (v1 -> v2) | VA (v1 -> v2) | PJA (v1 -> v2) |
| --- | --- | ---: | ---: | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | 36.7% -> 0.0% (-36.7pp) | 33.3% -> 93.3% (+60.0pp) | 58.3% -> 91.7% (+33.3pp) | 30.0% -> 86.7% (+56.7pp) |
| `deepseek-v4.1-flash` | `xbrl_only` | 75.0% -> 0.0% (-75.0pp) | 26.7% -> 93.3% (+66.7pp) | 13.3% -> 46.7% (+33.3pp) | 0.0% -> 0.0% (+0.0pp) |
| `deepseek-v4.1-flash` | `both` | 40.0% -> 0.0% (-40.0pp) | 23.3% -> 90.0% (+66.7pp) | 53.3% -> 88.3% (+35.0pp) | 23.3% -> 80.0% (+56.7pp) |
| `glm-5.3-flash` | `text_only` | 55.0% -> 1.7% (-53.3pp) | 3.3% -> 80.0% (+76.7pp) | 33.3% -> 78.3% (+45.0pp) | 3.3% -> 63.3% (+60.0pp) |
| `glm-5.3-flash` | `xbrl_only` | 88.3% -> 5.0% (-83.3pp) | 6.7% -> 83.3% (+76.7pp) | 3.3% -> 41.7% (+38.3pp) | 0.0% -> 0.0% (+0.0pp) |
| `glm-5.3-flash` | `both` | 63.3% -> 5.0% (-58.3pp) | 6.7% -> 76.7% (+70.0pp) | 23.3% -> 73.3% (+50.0pp) | 3.3% -> 56.7% (+53.3pp) |

## Additional Diagnostics (v2)

| Model | Condition | IFR Empty / Non-Empty | Ans Numeric Match (No-Cit) |
| --- | --- | ---: | ---: |
| `deepseek-v4.1-flash` | `text_only` | 0 / 0 (total 0/60) | 93.3% |
| `deepseek-v4.1-flash` | `xbrl_only` | 0 / 0 (total 0/60) | 3.3% |
| `deepseek-v4.1-flash` | `both` | 0 / 0 (total 0/60) | 90.0% |
| `glm-5.3-flash` | `text_only` | 0 / 1 (total 1/60) | 86.7% |
| `glm-5.3-flash` | `xbrl_only` | 3 / 0 (total 3/60) | 0.0% |
| `glm-5.3-flash` | `both` | 2 / 1 (total 3/60) | 86.7% |
