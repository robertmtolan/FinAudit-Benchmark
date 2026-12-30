> **Superseded.** These figures predate the v0.9.4 label audit and citation-verifier fix. Current numbers: `results/v094_regrade/SUMMARY.md`.

> **Superseded (v0.9.3, 2026-12-29).** These numbers were scored with the v0.9.2 labels. Six labels were corrected in v0.9.3 (`docs/labels_audit.md`); current numbers are in `results/v093_regrade/` and `docs/paper/finaudit.pdf`.

# FinAudit-Benchmark multi-seed robustness check (5 conditions × 2 models)

## Setup
- **Seeds:** 42, 7, 123, 2027, 314. Seed 42 is the original v0.9.1 run; seeds 7, 123, 2027 and 314 are new (run 2026-12-28).
- **What a seed controls:** in the ablation runners, `--seed` sets the failure-mode-stratified **draw of 30 twin pairs** from the 91-pair admitted corpus. Sampling is at temperature 0, so a seed does not set sampling randomness. Each new seed is therefore a different 30-pair draw that overlaps the seed-42 set by 14 to 18 pairs. Together the five seeds cover 62 of the 91 pairs.
- **Protocol:** max_steps 8, temperature 0, models `deepseek-v4.1-flash` and `glm-5.3-flash` via an OpenAI-compatible API. The runners, prompts, tools and scorer are unchanged from the v0.9.1 five-condition ablation (`results/step2_ablation_5cond/`).
- **Filing-XBRL strata per seed** (filing_xbrl_only / untagged): 42: 20/10; 7: 21/9; 123: 20/10; 2027: 19/11; 314: 20/10.
- **Trajectories:** 2400 new (4 seeds × 5 conditions × 2 models × 60 items), 3000 including seed 42.
- **Cost of new runs:** USD 3.77 (seed 7 $1.00, seed 123 $0.94, seed 314 $0.92, seed 2027 $0.91).
- **Re-fetched filings:** 32 filings outside the seed-42 set had no local pinned copy, so they were re-fetched from SEC EDGAR. On every response SEC appends a random bot-management `<script src="/...">` tag before `</body>`, which means re-fetched bytes can never match the corpus SHA-256 pin. On three pinned filings the tag was confirmed to be the only byte difference. Re-fetched SHAs are recorded in `refetch_manifest.json`. Pairs shared with seed 42 use the original pinned bytes.

## Metrics: mean ± std (min to max) across 5 seeds, all 30 pairs per seed (%)
| Model | Condition | VA | PJA | Abstain_U | Cit. (Ans.) | SFR | IFR |
|---|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | text_only | 90.0 ± 3.1 (86.7 to 93.3) | 83.4 ± 6.2 (76.7 to 90.0) | 88.7 ± 4.5 (83.3 to 93.3) | 98.0 ± 1.8 (96.7 to 100.0) | 10.0 ± 3.1 (6.7 to 13.3) | 0.0 ± 0.0 (0.0 to 0.0) |
| deepseek-v4.1-flash | xbrl_only | 47.0 ± 1.4 (45.0 to 48.3) | 0.0 ± 0.0 (0.0 to 0.0) | 94.0 ± 2.8 (90.0 to 96.7) | 0.0 ± 0.0 (0.0 to 0.0) | 8.3 ± 1.7 (6.7 to 10.0) | 0.3 ± 0.8 (0.0 to 1.7) |
| deepseek-v4.1-flash | both | 90.0 ± 3.1 (86.7 to 93.3) | 83.3 ± 6.2 (76.7 to 90.0) | 89.3 ± 2.8 (86.7 to 93.3) | 98.0 ± 1.8 (96.7 to 100.0) | 10.0 ± 3.1 (6.7 to 13.3) | 0.0 ± 0.0 (0.0 to 0.0) |
| deepseek-v4.1-flash | filing_xbrl | 91.7 ± 2.6 (88.3 to 95.0) | 86.0 ± 6.0 (80.0 to 93.3) | 90.7 ± 2.8 (86.7 to 93.3) | 99.3 ± 1.5 (96.7 to 100.0) | 8.0 ± 2.5 (5.0 to 11.7) | 0.3 ± 0.8 (0.0 to 1.7) |
| deepseek-v4.1-flash | empty_control | 90.7 ± 1.9 (88.3 to 93.3) | 83.3 ± 2.4 (80.0 to 86.7) | 90.0 ± 3.3 (86.7 to 93.3) | 98.7 ± 1.8 (96.7 to 100.0) | 8.7 ± 2.5 (5.0 to 11.7) | 0.3 ± 0.8 (0.0 to 1.7) |
| glm-5.3-flash | text_only | 79.3 ± 3.3 (76.7 to 85.0) | 64.0 ± 5.9 (56.7 to 73.3) | 79.3 ± 2.8 (76.7 to 83.3) | 82.7 ± 6.4 (76.7 to 93.3) | 19.0 ± 3.3 (13.3 to 21.7) | 1.7 ± 0.0 (1.7 to 1.7) |
| glm-5.3-flash | xbrl_only | 43.3 ± 2.0 (41.7 to 46.7) | 0.0 ± 0.0 (0.0 to 0.0) | 86.7 ± 4.1 (83.3 to 93.3) | 0.0 ± 0.0 (0.0 to 0.0) | 11.7 ± 1.2 (10.0 to 13.3) | 3.7 ± 2.2 (1.7 to 6.7) |
| glm-5.3-flash | both | 79.0 ± 4.3 (73.3 to 83.3) | 64.7 ± 6.9 (56.7 to 73.3) | 79.3 ± 3.6 (76.7 to 83.3) | 86.0 ± 6.0 (80.0 to 93.3) | 18.7 ± 3.8 (15.0 to 23.3) | 2.3 ± 1.9 (0.0 to 5.0) |
| glm-5.3-flash | filing_xbrl | 77.0 ± 2.7 (73.3 to 80.0) | 60.7 ± 5.5 (53.3 to 66.7) | 80.7 ± 3.6 (76.7 to 83.3) | 80.0 ± 5.3 (73.3 to 86.7) | 21.3 ± 3.8 (16.7 to 26.7) | 1.7 ± 1.2 (0.0 to 3.3) |
| glm-5.3-flash | empty_control | 77.0 ± 2.7 (73.3 to 80.0) | 62.7 ± 6.0 (56.7 to 70.0) | 78.7 ± 3.0 (76.7 to 83.3) | 80.6 ± 4.3 (73.3 to 83.3) | 21.7 ± 2.6 (18.3 to 25.0) | 1.4 ± 0.8 (0.0 to 1.7) |

## Paired per-seed deltas (pp, same pairs within a seed)
Per-seed values are listed in seed order 42, 7, 123, 2027, 314.

| Model | Contrast | Stratum | ΔVA per seed | ΔVA mean ± std | ΔPJA per seed | ΔSFR per seed |
|---|---|---|---|---|---|---|
| deepseek-v4.1-flash | both - text_only | all | -3.4, +1.6, 0.0, 0.0, +1.6 | 0.0 ± 2.0 | -6.7, +3.3, 0.0, 0.0, +3.3 | +3.4, -1.6, 0.0, 0.0, -1.6 |
| deepseek-v4.1-flash | both - text_only | filing_xbrl_only | -5.0, 0.0, 0.0, 0.0, +2.5 | -0.5 ± 2.7 | -10.0, 0.0, 0.0, 0.0, +5.0 | +5.0, 0.0, 0.0, 0.0, -2.5 |
| deepseek-v4.1-flash | both - text_only | untagged | 0.0, +5.6, 0.0, 0.0, 0.0 | +1.1 ± 2.5 | 0.0, +11.1, 0.0, 0.0, 0.0 | 0.0, -5.6, 0.0, 0.0, 0.0 |
| deepseek-v4.1-flash | filing_xbrl - both | all | +3.4, +1.7, +1.7, +1.6, 0.0 | +1.7 ± 1.2 | +6.7, 0.0, +3.3, +3.3, 0.0 | -3.4, -3.4, -1.7, -1.6, 0.0 |
| deepseek-v4.1-flash | filing_xbrl - both | filing_xbrl_only | +5.0, +2.4, +2.5, +2.6, 0.0 | +2.5 ± 1.8 | +10.0, 0.0, +5.0, +5.3, 0.0 | -5.0, -4.8, -2.5, -2.6, 0.0 |
| deepseek-v4.1-flash | filing_xbrl - both | untagged | 0.0, 0.0, 0.0, 0.0, 0.0 | 0.0 ± 0.0 | 0.0, 0.0, 0.0, 0.0, 0.0 | 0.0, 0.0, 0.0, 0.0, 0.0 |
| deepseek-v4.1-flash | filing_xbrl - text_only | all | 0.0, +3.3, +1.7, +1.6, +1.6 | +1.6 ± 1.2 | 0.0, +3.3, +3.3, +3.3, +3.3 | 0.0, -5.0, -1.7, -1.6, -1.6 |
| deepseek-v4.1-flash | filing_xbrl - text_only | filing_xbrl_only | 0.0, +2.4, +2.5, +2.6, +2.5 | +2.0 ± 1.1 | 0.0, 0.0, +5.0, +5.3, +5.0 | 0.0, -4.8, -2.5, -2.6, -2.5 |
| deepseek-v4.1-flash | filing_xbrl - text_only | untagged | 0.0, +5.6, 0.0, 0.0, 0.0 | +1.1 ± 2.5 | 0.0, +11.1, 0.0, 0.0, 0.0 | 0.0, -5.6, 0.0, 0.0, 0.0 |
| deepseek-v4.1-flash | empty_control - both | all | +1.7, +3.4, 0.0, +1.6, -3.3 | +0.7 ± 2.5 | +3.3, +3.3, -3.3, +3.3, -6.7 | -1.7, -3.4, -1.7, -1.6, +1.6 |
| deepseek-v4.1-flash | empty_control - both | filing_xbrl_only | +2.5, +4.8, 0.0, +2.6, -2.5 | +1.5 ± 2.8 | +5.0, +4.7, -5.0, +5.3, -5.0 | -2.5, -4.8, -2.5, -2.6, +2.5 |
| deepseek-v4.1-flash | empty_control - both | untagged | 0.0, 0.0, 0.0, 0.0, -5.0 | -1.0 ± 2.2 | 0.0, 0.0, 0.0, 0.0, -10.0 | 0.0, 0.0, 0.0, 0.0, 0.0 |
| glm-5.3-flash | both - text_only | all | -5.0, 0.0, +5.0, 0.0, -1.7 | -0.3 ± 3.6 | -6.6, 0.0, +6.7, +3.3, 0.0 | +1.7, -1.7, -5.0, +1.6, +1.7 |
| glm-5.3-flash | both - text_only | filing_xbrl_only | -2.5, +2.4, 0.0, +2.6, +2.5 | +1.0 ± 2.2 | -5.0, +4.8, 0.0, +5.2, +5.0 | +2.5, -2.4, 0.0, 0.0, -2.5 |
| glm-5.3-flash | both - text_only | untagged | -10.0, -5.6, +15.0, -4.5, -10.0 | -3.0 ± 10.4 | -10.0, -11.1, +20.0, 0.0, -10.0 | 0.0, 0.0, -15.0, +4.5, +10.0 |
| glm-5.3-flash | filing_xbrl - both | all | 0.0, 0.0, -5.0, -1.7, -3.3 | -2.0 ± 2.2 | -3.4, 0.0, -6.7, -3.3, -6.6 | +5.0, +1.7, +5.0, 0.0, +1.7 |
| glm-5.3-flash | filing_xbrl - both | filing_xbrl_only | -2.5, 0.0, -2.5, -2.6, -7.5 | -3.0 ± 2.7 | -5.0, 0.0, 0.0, -5.2, -10.0 | +5.0, +2.4, +2.5, +2.6, +5.0 |
| glm-5.3-flash | filing_xbrl - both | untagged | +5.0, 0.0, -10.0, 0.0, +5.0 | 0.0 ± 6.1 | 0.0, 0.0, -20.0, 0.0, 0.0 | +5.0, 0.0, +10.0, -4.5, -5.0 |
| glm-5.3-flash | filing_xbrl - text_only | all | -5.0, 0.0, 0.0, -1.7, -5.0 | -2.3 ± 2.5 | -10.0, 0.0, 0.0, 0.0, -6.6 | +6.7, 0.0, 0.0, +1.6, +3.4 |
| glm-5.3-flash | filing_xbrl - text_only | filing_xbrl_only | -5.0, +2.4, -2.5, 0.0, -5.0 | -2.0 ± 3.2 | -10.0, +4.8, 0.0, 0.0, -5.0 | +7.5, 0.0, +2.5, +2.6, +2.5 |
| glm-5.3-flash | filing_xbrl - text_only | untagged | -5.0, -5.6, +5.0, -4.5, -5.0 | -3.0 ± 4.5 | -10.0, -11.1, 0.0, 0.0, -10.0 | +5.0, 0.0, -5.0, 0.0, +5.0 |
| glm-5.3-flash | empty_control - both | all | 0.0, -3.3, -3.3, +1.6, -5.0 | -2.0 ± 2.7 | 0.0, -6.6, 0.0, +3.3, -6.6 | +3.3, +5.0, +3.3, -3.3, +6.7 |
| glm-5.3-flash | empty_control - both | filing_xbrl_only | -5.0, 0.0, -2.5, 0.0, -2.5 | -2.0 ± 2.1 | -5.0, 0.0, 0.0, 0.0, 0.0 | +5.0, 0.0, +2.5, -2.7, +5.0 |
| glm-5.3-flash | empty_control - both | untagged | +10.0, -11.1, -5.0, +4.5, -10.0 | -2.3 ± 9.2 | +10.0, -22.2, 0.0, +9.1, -20.0 | 0.0, +16.7, +5.0, -4.5, +10.0 |

## Rerun noise at temperature 0
Items that appear in both seed 42 and a later seed were rerun under the identical protocol. Correctness matched in 97.3% of 620 shared item-runs for DeepSeek and 91.9% of 620 for GLM, so about 3% (DeepSeek) and 8% (GLM) of items flip between identical runs. At 60 items per cell, one item is 1.7 pp of VA. A single-run delta of 3 to 5 pp is therefore within rerun noise.

## Verdict on the v0.9.1 headline
- **"CompanyFacts (both) hurts vs text_only": not robust.** Seed 42 showed ΔVA −3.4 pp (DeepSeek) and −5.0 pp (GLM). The four new draws give DeepSeek +1.6, 0.0, 0.0, +1.6 and GLM 0.0, +5.0, 0.0, −1.7. The 5-seed means are about 0 pp for both models (DeepSeek 0.0, GLM −0.3). The seed-42 harm does not replicate. GLM's untagged stratum leans negative (4 of 5 seeds), but with 9 to 11 pairs per seed it is noisy, and seed 123 flips it to +15.
- **"filing_xbrl recovers vs both": holds for DeepSeek only, and the effect is small.** For DeepSeek, ΔVA is ≥ 0 in 5 of 5 seeds (mean +1.7 pp, SFR −2.0 pp), driven entirely by the filing_xbrl_only stratum (mean +2.5 pp) with exactly 0 on untagged pairs. That is the expected mechanism, but each step is one or two items. For GLM, ΔVA is ≤ 0 in 5 of 5 seeds (mean −2.0 pp, SFR +2.7 pp), so filing-level XBRL does not help GLM and slightly hurts it.
- **The empty_control matches filing_xbrl closely** (DeepSeek VA 90.7 vs 91.7; GLM 77.0 vs 77.0). Most of any "structured tool" effect is therefore not attributable to filing-XBRL content.
- **Stable across seeds:** xbrl_only collapses (PJA 0 in every seed, both models), and the DeepSeek > GLM ordering holds in every condition.
