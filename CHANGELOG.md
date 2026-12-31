# Changelog

## Unreleased

- `text_plus_secfsd` and `secfsd_only` look up one accession in the SEC Financial Statement Data Sets through a pinned subset built with secfsdstools (Hansjoerg Wingeier). No model has been run. Numeric presence of the 91 gold answers is in `results/secfsd_coverage/`. Headline results are unchanged.

## v0.9.5 (2026-12-30)

Reviewer-requested clarifications and harness hardening. No new model runs, and no v0.9.4 headline point estimate moves.

- Question-wording leakage is restated from a committed recomputation (`tools/v095_clarifications.py`): the first-reported 0.4994 / 0.4851 stay as the earlier feature pass, and the released-corpus, template-held-out and concept-only figures are generated into the paper.
- Lure adoption is stated as a count over lure-bearing answerable trajectories. The `gpt-5.2` row is given as raw reply counts, with a footnote on trajectories that made no tool call. The claim that its SFR is low only because it abstains is withdrawn.
- `xbrl_only` numeric-match rates on the seed-42 draw are reported beside the existing verified-accuracy floor, with the note that a null citation cannot verify.
- Leaderboard VA and PJA now show pair-clustered bootstrap intervals beside the Wilson intervals. The intervals are produced by `issuer_cluster_bootstrap_ci`.
- The harness caps regex match length (2,000 characters), serialized tool-response size (48,000 characters) and tool calls per step (8). Each default is configurable; 0 disables the match cap or the response cap.
- The December 25 pilot traces are tracked under `results/pilot_step1/`. Their per-item file carries `parse_error` recomputed from the saved replies, and the paper splits that pilot's invalid-format rate by cause. The sweep and ablation dumps are not in this revision, so those IFR columns stay unsplit.
- Rendered system prompts and tool schemas for `text_only`, `xbrl_only`, `both`, `filing_xbrl` and `empty_control` are under `docs/prompts/`.

## v0.9.4 (2026-12-29)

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

### Inspect task

- `finaudit_twin_pairs` now loads the `twin_pairs_v094` split pinned at Hugging Face revision `e84fc0beaa71f13f64dce668f552db15c946e25d` (172 scored items). The `verified_v090` and `public_corpus_v1_preview` files are unchanged.

### Superseded

- v0.9.3 numbers (VA 61.4%–100.0%, PJA 29.6%–100.0%, SFR 0.0%–12.3%, 20 silent failures, 179 scored items, rerun flips 2.3% and 9.4%) are superseded by the figures above. `results/v093_regrade/`, `results/step2_*` and `results/multiseed/` are kept as historical records.
- The paper (`docs/paper/finaudit.pdf`) is updated to v0.9.4.
- The paper's single SSRN record is 7874619, an earlier preprint whose content is superseded by the v0.9.4 paper (`docs/paper/finaudit.pdf`); other SSRN identifiers are removed from the metadata.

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
