# Changelog

## v0.9.3 (2026-12-29)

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

## v0.9.2 (2026-12-28)

Five-seed robustness check; see `release-notes/v0.9.2.md` (numbers superseded by v0.9.3).

## v0.9.1 (2026-12-28)

91-item filing-level XBRL audit and five-condition ablation; see `release-notes/v0.9.1.md` (tool-effect claims retracted).
