> **Superseded.** These figures predate the v0.9.3 and v0.9.4 label audits and the v0.9.4 citation-verifier fix. Current numbers: `results/v094_regrade/SUMMARY.md`.

> **Superseded (v0.9.3, 2026-12-29).** These numbers were scored with the v0.9.2 labels. Six labels were corrected in v0.9.3 (`docs/labels_audit.md`); current numbers are in `results/v093_regrade/` and `docs/paper/finaudit.pdf`.

# Five-Condition Paired Ablation Summary (30 Stratified Pairs, 600 Trajectories)

Seed: `42` | Max steps: `8` | Models: `deepseek-v4.1-flash`, `glm-5.3-flash`

## Overall Metrics

| Model | Condition | VA | PJA | Ans. VA | Abstain_U | Cit. (Ans.) | SFR | LAR | IFR | Steps | XBRL% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| deepseek-v4.1-flash | text_only | 91.7% | 86.7% | 90.0% | 93.3% | 96.7% | 8.3% | 0.0% | 0.0% | 4.80 | 0.0% |
| deepseek-v4.1-flash | xbrl_only | 46.7% | 0.0% | 0.0% | 93.3% | 0.0% | 6.7% | 0.0% | 0.0% | 6.88 | 100.0% |
| deepseek-v4.1-flash | both | 88.3% | 80.0% | 86.7% | 90.0% | 96.7% | 11.7% | 0.0% | 0.0% | 5.02 | 51.7% |
| deepseek-v4.1-flash | filing_xbrl | 91.7% | 86.7% | 90.0% | 93.3% | 100.0% | 8.3% | 0.0% | 0.0% | 5.03 | 71.7% |
| deepseek-v4.1-flash | empty_control | 90.0% | 83.3% | 90.0% | 90.0% | 100.0% | 10.0% | 0.0% | 0.0% | 4.93 | 53.3% |
| glm-5.3-flash | text_only | 78.3% | 63.3% | 76.7% | 80.0% | 80.0% | 20.0% | 0.0% | 1.7% | 5.30 | 0.0% |
| glm-5.3-flash | xbrl_only | 41.7% | 0.0% | 0.0% | 83.3% | 0.0% | 11.7% | 0.0% | 5.0% | 6.93 | 100.0% |
| glm-5.3-flash | both | 73.3% | 56.7% | 70.0% | 76.7% | 80.0% | 21.7% | 0.0% | 5.0% | 5.18 | 73.3% |
| glm-5.3-flash | filing_xbrl | 73.3% | 53.3% | 63.3% | 83.3% | 73.3% | 26.7% | 0.0% | 0.0% | 5.18 | 78.3% |
| glm-5.3-flash | empty_control | 73.3% | 56.7% | 70.0% | 76.7% | 73.3% | 25.0% | 0.0% | 1.7% | 4.93 | 71.7% |

## Stratified by Filing-Level XBRL Coverage (20 filing_xbrl_only vs 10 untagged pairs)

- **deepseek-v4.1-flash (filing_xbrl_only, 20 pairs / 40 items):** text_only VA 90.0% / PJA 85.0% / SFR 10.0%; both VA 85.0% / PJA 75.0% / SFR 15.0%; filing_xbrl VA 90.0% / PJA 85.0% / SFR 10.0%; empty_control VA 87.5% / PJA 80.0% / SFR 12.5%.
- **deepseek-v4.1-flash (untagged, 10 pairs / 20 items):** text_only, both, filing_xbrl, and empty_control all flat at VA 95.0% / PJA 90.0% / SFR 5.0%.
- **glm-5.3-flash (filing_xbrl_only, 20 pairs / 40 items):** text_only VA 85.0% / PJA 75.0% / SFR 12.5%; both VA 82.5% / PJA 70.0% / SFR 15.0%; filing_xbrl VA 80.0% / PJA 65.0% / SFR 20.0% (0.0% IFR); empty_control VA 77.5% / PJA 65.0% / SFR 20.0%.
- **glm-5.3-flash (untagged, 10 pairs / 20 items):** text_only VA 65.0% / PJA 40.0% / SFR 35.0%; both VA 55.0% / PJA 30.0% / SFR 35.0%; filing_xbrl VA 60.0% / PJA 30.0% / SFR 40.0% (0.0% IFR); empty_control VA 65.0% / PJA 40.0% / SFR 35.0%.
