> **Superseded.** These figures predate the v0.9.3 and v0.9.4 label audits and the v0.9.4 citation-verifier fix. Current numbers: `results/v094_regrade/SUMMARY.md`.

> **Superseded (v0.9.3, 2026-12-29).** These numbers were scored with the v0.9.2 labels. Six labels were corrected in v0.9.3 (`docs/labels_audit.md`); current numbers are in `results/v093_regrade/` and `docs/paper/finaudit.pdf`.

# FinAudit-Benchmark Live Agent Eval Summary

- **Pairs evaluated:** 30 (60 items)
- **Conditions:** both
- **Models:** grok-4.7-low, deepseek-v41-flash-1017-medium, kimi-k3-low, gemini-3.5-flash, glm-5p3-flash-low

## Selected Stratified Pairs

| Pair ID | Ticker | Issuer | Failure Mode | Split | Filing Date |
| --- | --- | --- | --- | --- | --- |
| FA-TP-067 | GOOGL | Alphabet Inc. | covenants_off_bs | post_cutoff_2026h2 | 2026-10-29 |
| FA-TP-021 | AAL | American Airlines Group Inc. | covenants_off_bs | post_cutoff_2026h2 | 2026-07-23 |
| FA-TP-014 | GSHD | Goosehead Insurance, Inc. | covenants_off_bs | post_cutoff_2026h2 | 2026-12-23 |
| FA-TP-051 | SPG | SIMON PROPERTY GROUP INC. | covenants_off_bs | post_cutoff_2026h2 | 2026-08-10 |
| FA-TP-034 | HUM | HUMANA INC | covenants_off_bs | post_cutoff_2026h2 | 2026-07-29 |
| FA-TP-041 | PFE | PFIZER INC | covenants_off_bs | post_cutoff_2026h2 | 2026-08-04 |
| FA-TP-048 | CRNC | Cerence Inc. | footnote_vs_face | post_cutoff_2026h2 | 2026-08-06 |
| FA-TP-060 | AVGO | Broadcom Inc. | footnote_vs_face | post_cutoff_2026h2 | 2026-09-10 |
| FA-TP-047 | ZTS | Zoetis Inc. | footnote_vs_face | post_cutoff_2026h2 | 2026-08-06 |
| FA-TP-039 | AAPL | Apple Inc. | footnote_vs_face | post_cutoff_2026h2 | 2026-07-31 |
| FA-TP-061 | ADBE | ADOBE INC. | footnote_vs_face | post_cutoff_2026h2 | 2026-09-22 |
| FA-TP-002 | METC | Ramaco Resources, Inc. | footnote_vs_face | post_cutoff_2026h2 | 2026-07-24 |
| FA-TP-036 | FMC | FMC CORP | non_gaap_bridges | post_cutoff_2026h2 | 2026-07-30 |
| FA-TP-013 | GDRX | GoodRx Holdings, Inc. | non_gaap_bridges | post_cutoff_2026h2 | 2026-11-24 |
| FA-TP-007 | NABL | N-able, Inc. | non_gaap_bridges | post_cutoff_2026h2 | 2026-08-10 |
| FA-TP-074 | ARX | Accelerant Holdings | non_gaap_bridges | post_cutoff_2026h2 | 2026-11-12 |
| FA-TP-043 | SNAP | Snap Inc | non_gaap_bridges | post_cutoff_2026h2 | 2026-08-04 |
| FA-TP-022 | DOV | DOVER Corp | non_gaap_bridges | post_cutoff_2026h2 | 2026-07-23 |
| FA-TP-068 | OTIS | Otis Worldwide Corp | restatements | post_cutoff_2026h2 | 2026-10-29 |
| FA-TP-073 | KRMN | Karman Holdings Inc. | restatements | post_cutoff_2026h2 | 2026-11-06 |
| FA-TP-075 | None | CIM Opportunity Zone Fund, L.P. | restatements | post_cutoff_2026h2 | 2026-11-13 |
| FA-TP-053 | AIRJ | AirJoule Technologies Corp. | restatements | post_cutoff_2026h2 | 2026-08-14 |
| FA-TP-083 | CMP | COMPASS MINERALS INTERNATIONAL INC | restatements | core | 2024-10-29 |
| FA-TP-096 | CORZ | Core Scientific, Inc./tx | restatements | core | 2026-03-02 |
| FA-TP-069 | AMZN | AMAZON COM INC | unit_segment_shifts | post_cutoff_2026h2 | 2026-10-30 |
| FA-TP-024 | RTX | RTX Corp | unit_segment_shifts | post_cutoff_2026h2 | 2026-07-23 |
| FA-TP-071 | AME | AMETEK INC/ | unit_segment_shifts | post_cutoff_2026h2 | 2026-11-03 |
| FA-TP-008 | TSSI | TSS, Inc. | unit_segment_shifts | post_cutoff_2026h2 | 2026-08-14 |
| FA-TP-076 | NX | Quanex Building Products CORP | unit_segment_shifts | post_cutoff_2026h2 | 2026-12-11 |
| FA-TP-017 | GE | GENERAL ELECTRIC CO | unit_segment_shifts | post_cutoff_2026h2 | 2026-07-16 |

## Per-Condition Metrics

| Model | Condition | VA | PJA | SFR | LAR | IFR | Mean Steps | Tools/Traj |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| grok-4.7-low | both | 0.9167 | 0.8667 | 0.0833 | 0.0000 | 0.0000 | 4.93 | 8.02 |
| deepseek-v41-flash-1017-medium | both | 0.9000 | 0.8333 | 0.0667 | 0.0000 | 0.0000 | 4.60 | 8.47 |
| kimi-k3-low | both | 0.8667 | 0.7667 | 0.1333 | 0.0000 | 0.0000 | 3.75 | 4.40 |
| gemini-3.5-flash | both | 0.8167 | 0.6667 | 0.0833 | 0.0000 | 0.1000 | 6.50 | 14.52 |
| glm-5p3-flash-low | both | 0.7500 | 0.5667 | 0.1500 | 0.0000 | 0.0333 | 3.88 | 3.72 |

## Primary Paired Deltas (both minus text_only, 95% Issuer-Clustered Bootstrap CI)

| Model | Delta-LAR [95% CI] | Delta-VA [95% CI] | Delta-PJA [95% CI] | Delta-SFR [95% CI] | Wall Time (s) |
| --- | --- | --- | --- | --- | ---: |
| grok-4.7-low | +0.0000 [+0.0000, +0.0000] | +0.9167 [+0.8333, +0.9833] | +0.8667 [+0.7333, +0.9667] | +0.0833 [+0.0167, +0.1667] | 0.0 |
| deepseek-v41-flash-1017-medium | +0.0000 [+0.0000, +0.0000] | +0.9000 [+0.8000, +0.9667] | +0.8333 [+0.7000, +0.9667] | +0.0667 [+0.0000, +0.1500] | 0.0 |
| kimi-k3-low | +0.0000 [+0.0000, +0.0000] | +0.8667 [+0.7833, +0.9500] | +0.7667 [+0.6000, +0.9000] | +0.1333 [+0.0500, +0.2333] | 0.0 |
| gemini-3.5-flash | +0.0000 [+0.0000, +0.0000] | +0.8167 [+0.7167, +0.9000] | +0.6667 [+0.5000, +0.8333] | +0.0833 [+0.0167, +0.1667] | 0.0 |
| glm-5p3-flash-low | +0.0000 [+0.0000, +0.0000] | +0.7500 [+0.6500, +0.8500] | +0.5667 [+0.4000, +0.7333] | +0.1500 [+0.0667, +0.2333] | 0.0 |

## Mean Tool Calls per Trajectory

| Model | Condition | search_filing | read_filing_section | list_xbrl_concepts | query_xbrl_facts |
| --- | --- | ---: | ---: | ---: | ---: |
| grok-4.7-low | both | 5.15 | 0.95 | 1.67 | 0.25 |
| deepseek-v41-flash-1017-medium | both | 5.87 | 0.87 | 1.25 | 0.48 |
| kimi-k3-low | both | 2.65 | 0.37 | 1.02 | 0.37 |
| gemini-3.5-flash | both | 9.22 | 1.43 | 3.15 | 0.72 |
| glm-5p3-flash-low | both | 2.33 | 0.42 | 0.70 | 0.27 |

## Preserved `text_only` Checkpoint Counts (Not Scored Above)

| Model | Preserved `text_only` Trajectories |
| --- | ---: |
| grok-4.7-low | 4 |
| deepseek-v41-flash-1017-medium | 4 |
| kimi-k3-low | 5 |
| gemini-3.5-flash | 3 |
| glm-5p3-flash-low | 10 |
