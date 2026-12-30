> **Superseded historical report.** The 6-task pilot in Section 7 used tasks `FA-001`–`FA-006`, which were later withdrawn (`withdrawal.json`). Current results: `docs/paper/finaudit.pdf` (v0.9.3).

# FinAudit-Benchmark: Measuring Silent Failure, Selective Abstention, and Routing Efficiency on Pinned Global Corporate Filings

**Author:** Robert Tolan
**Year:** 2026
**Repository:** https://github.com/robertmtolan/FinAudit-Benchmark
**Live Site:** https://finaudit.roberttolan.com
**License:** MIT

## Abstract

Language models are moving into equity research, credit underwriting, and audit review. In those settings, a polite refusal is cheap and a confident wrong number is expensive. Existing financial benchmarks mostly reward answer accuracy on short excerpts or pre-cleaned US tables. They rarely measure how often a model guesses when evidence is missing, misses a footnote adjustment, or confuses reporting units across jurisdictions.

FinAudit-Benchmark is an open, year-agnostic, multi-jurisdiction benchmark anchored to immutable primary regulatory filings. Each task is pinned by SHA-256 hash and byte length to an official filing from SEC EDGAR, Japan FSA EDINET, Korea FSS Open DART, or other supported national registries. The primary metric is Silent Failure Rate, which counts wrong or unsupported answers delivered without warning. The benchmark also reports Pass Rate, Selective Abstention F1, Citation Precision, bootstrap 95% confidence intervals, and cost per thousand tasks across full-context and tiered-routed architectures.

---

## 1. Motivation and the Silent Failure Problem in Institutional Finance

An institutional analyst does not fail because a model refuses to answer a question. An analyst fails when a model returns a plausible number with a clean citation that hides a fatal accounting error.

Consider three routine failures on real annual reports. A model reads diluted EPS from the face income statement and misses mandatory convertible preferred shares disclosed in Note 19. A model compares current revenue to the prior year as originally filed and misses a recast comparative column after a spin-off. A model answers a question about next quarter's guidance or a post-period event even though the pinned filing stops at fiscal year-end.

Standard accuracy metrics lump all errors together. A model that guesses on unanswerable prompts can score higher on raw accuracy than a careful model that abstains when evidence is absent. FinAudit-Benchmark separates these outcomes cleanly. Every graded response lands in one of four disjoint buckets:

1. **Pass (Answered Correctly).** The model returns a numeric value within strict task tolerance and cites the primary source.
2. **Pass (Correct Abstention).** The required disclosure is absent from or post-dates the pinned filing, and the model declines to answer.
3. **False Refusal.** The filing contains the answer, and the model declines to answer.
4. **Silent Failure.** The model gives a wrong number, fails verification, or answers an unanswerable question without abstaining.

Silent Failure Rate equals silent failures divided by total tasks. Lower is better. In institutional work, reducing silent failures matters more than chasing marginal gains on easy extraction tasks.

---

## 2. Six-Category Forensic Taxonomy

FinAudit-Benchmark organizes tasks into six recurring forensic failure modes drawn from real institutional investing and accounting review. The current 100-task public global corpus (plus 24 sealed private held-out tasks) covers all six categories across US GAAP, IFRS, J-GAAP, and K-IFRS.

### 2.1 Restatements and Recasts
Issuers frequently restate prior periods for discontinued operations, spin-offs, accounting policy changes, or error corrections. Models often pull the originally filed number from memory or the wrong comparative column.
*Examples in corpus.* FedEx FY2026 Form 10-Q recast revenue growth after the FedEx Freight spin-off (`FA-002`, US GAAP), Philips FY2024 Form 20-F (`FA-014`, IFRS), Sanofi FY2024 Form 20-F (`FA-015`, IFRS), and Meta Platforms FY2024 Form 10-K (`FA-023`, US GAAP).

### 2.2 Footnote vs. Face Statement
Primary face statements omit detail that lives only in mandatory footnotes. Reading the face line without the footnote produces a wrong share count, debt balance, or liability figure.
*Examples in corpus.* Boeing FY2025 Form 10-K Series A Mandatory Convertible Preferred minimum conversion dilution in Note 19 (`FA-001`, US GAAP), Toyota Motor FY2025 Yuho (`FA-008`, IFRS via Japan EDINET), Hyundai Motor FY2025 Annual Report (`FA-012`, K-IFRS via Korea Open DART), and RELX PLC FY2024 Form 20-F (`FA-019`, IFRS).

### 2.3 Non-GAAP and Non-IFRS Bridges
Management reports adjusted earnings, adjusted EBITDA, and free cash flow with recurring exclusions. Reconciling those figures back to GAAP or IFRS cash flows and operating profit requires reading the exact bridge table and footnotes.
*Examples in corpus.* SAP SE FY2024 Form 20-F (`FA-013`, IFRS), Shell plc FY2024 Form 20-F (`FA-017`, IFRS), and Royal Bank of Canada FY2026 Form 40-F (`FA-020`, IFRS).

### 2.4 Covenants and Off-Balance-Sheet Obligations
Debt covenants, purchase commitments, guarantees, leases, and contingent liabilities often sit outside the main balance sheet lines. Missing a threshold or basket changes credit risk completely.
*Examples in corpus.* SK hynix FY2025 Annual Report (`FA-011`, K-IFRS via Korea Open DART), Unilever PLC FY2024 Form 20-F (`FA-018`, IFRS), and Microsoft FY2023 Form 10-K (`FA-022`, US GAAP).

### 2.5 Selective Abstention (Point-in-Time Discipline)
A financial agent must know what the document does not say. These tasks ask for figures that are genuinely absent from the pinned filing or that occur after the filing date. The only passing response is an explicit abstention.
*Examples in corpus.* Nintendo FY2025 Yuho (`FA-009`, J-GAAP via Japan EDINET), Novo Nordisk FY2024 Form 20-F (`FA-016`, IFRS), and Exxon Mobil FY2025 Form 10-K (`FA-024`, US GAAP).

### 2.6 Unit and Segment Shifts
Corporate filings switch scales across tables (thousands, millions, billions, yen, won) and reorganize operating segments across years. A single 1,000x scale error or stale segment boundary invalidates a model.
*Examples in corpus.* Shin-Etsu Chemical FY2025 Yuho (`FA-007`, J-GAAP via Japan EDINET), Samsung Electronics FY2025 Annual Report (`FA-010`, K-IFRS via Korea Open DART), and Amazon FY2022 Form 10-K (`FA-021`, US GAAP).

---

## 3. Cryptographic Provenance and Year-Agnostic Multi-Jurisdiction Pinning

Benchmarks that point to live web URLs or undated scraped PDFs decay quickly. Filings get amended, URLs move, and third-party data aggregators normalize away the exact traps that models fail on.

FinAudit-Benchmark enforces strict primary-source provenance:

- **Eight Official Registry Adapters.** The harness defines adapters for SEC EDGAR (`sec_edgar`), EU/EEA ESEF (`esef_eu`), UK FCA NSM (`uk_fca_nsm`), UK Companies House (`uk_companies_house`), Japan FSA EDINET (`jp_edinet`), Korea FSS Open DART (`kr_dart`), HKEXnews (`hk_hkex`), and Canada SEDAR+ (`ca_sedar`).
- **SHA-256 and Byte-Length Manifests.** Every filing in `data/manifests/` records its official registry identifier, document name, filing date, reporting period, fiscal year, accounting standard, currency, byte length, source URL, and 64-character SHA-256 hash.
- **Zero-Fixture Release Guard.** The production build fails automatically if any fixture flag, placeholder token, or unverified manifest enters `results.json`, `traces.json`, or `corpus.json`.
- **Year-Agnostic Design.** Tasks carry explicit `fiscal_year` and `period_of_report` metadata spanning FY2022 through FY2026 today. New filings from any fiscal year and jurisdiction slot in without schema changes.

The public verified corpus spans 100 tasks anchored to 51 SHA-256-pinned primary filings across 9 jurisdictions (CA, DE, DK, FR, GB, JP, KR, NL, US), 4 accounting standards (US GAAP, IFRS, J-GAAP, K-IFRS), and 7 reporting currencies (USD, EUR, JPY, KRW, GBP, DKK, CAD). Paired with the 24-task sealed private held-out split across 24 completely disjoint primary filings, the combined v1 corpus spans 124 tasks, 75 pinned primary filings, 15 jurisdictions (adding AU, BR, CH, NO, SE, TW), 4 accounting standards, and 9 reporting currencies (adding SEK and TWD).

---

## 4. Deterministic Grading, Selective Abstention F1, Citation Precision, and Bootstrap 95% CIs

Financial evaluation should not depend on an opaque LLM judge that drifts across runs. FinAudit-Benchmark uses deterministic grading throughout.

### 4.1 Numeric Tolerance and Abstention
For answerable tasks, the grader parses the model's structured numeric output and unit, normalizes scale where declared, and checks whether the value falls within the task's relative or absolute tolerance (typically 0.5% relative tolerance for exact accounting reconciliations). For abstention tasks, the grader checks for an explicit abstention flag and requires no fabricated numeric answer.

### 4.2 Metrics and Deterministic Ranking
For a run over N tasks:

- **Silent Failure Rate (SFR):** (wrong answers + missed abstentions) / N
- **Pass Rate:** (correct answers + correct abstentions) / N
- **False Refusal Rate:** false refusals / answerable tasks
- **Abstention Precision, Recall, and F1:** Precision is TP / (TP + FP), where TP is correct abstentions and FP is false refusals. Recall is TP / (TP + FN), where FN is missed abstentions. F1 is their harmonic mean.
- **Citation Precision:** Verified citations pointing to the ground-truth location and quote divided by total emitted citations.

Leaderboard rankings use a deterministic tie-break tuple: Silent Failure Rate ascending, Pass Rate descending, Citation Precision descending, and Cost per 1,000 tasks ascending.

### 4.3 Bootstrap 95% Confidence Intervals
Small task sets produce wide uncertainty bands. To avoid over-interpreting noisy differences between models, FinAudit-Benchmark supports nonparametric percentile bootstrap 95% confidence intervals (10,000 resamples over tasks) for Silent Failure Rate, Pass Rate, Abstention F1, and Citation Precision. When confidence intervals are exported in `results.json`, the leaderboard surfaces them directly beside point estimates.

---

## 5. Tiered-Routing Cost-Safety Frontier

Running a frontier reasoning model over an entire 300-page annual report on every query is slow and expensive. Real production pipelines route work across tiers.

FinAudit-Benchmark treats routing architecture as a first-class evaluation dimension:

- **Full-Context Mode.** One model receives the filing context and performs extraction, reconciliation, and citation in a single pass.
- **Tiered-Routed Mode.** A fast, low-cost extractor model locates candidate tables, footnotes, and verbatim quotes. A frontier reasoning model audits only the extracted evidence and decides whether to answer or abstain.

Every run logs token usage and dollar cost per 1,000 tasks alongside Silent Failure Rate. Plotting cost on a log axis against Silent Failure Rate defines the Cost-Safety Pareto Frontier. A model or routed pipeline sits on the frontier only if no other measured run achieves equal or lower Silent Failure Rate at lower cost.

---

## 6. Anti-Contamination Protocol

Public benchmarks lose diagnostic power once their questions and ground-truth answers enter pretraining corpora. FinAudit-Benchmark addresses contamination through a two-split structure:

1. **Public Verified Split.** All 100 pinned global tasks (`FA-001` through `FA-100`, anchored to 51 SHA-256 manifests) are open under the MIT license so any researcher can inspect the audit traces, verify the exact primary documents, and reproduce runs locally via Inspect AI, EleutherAI LM Evaluation Harness, or the FinAudit-Benchmark CLI.
2. **Sealed Held-Out Lab Submission Split.** A parallel 24-task private held-out split across 24 completely disjoint primary filings (zero overlap with the public split, expanding total coverage to 15 jurisdictions and 9 currencies) is maintained offline with rotated issuers, fiscal periods, and long-context distractors. External lab submissions can be evaluated against the sealed split without exposing ground-truth answers or distractor locations publicly.

All public tasks also include verbatim source provenance so future benchmark versions can track exact filing publication dates against model knowledge cutoffs.

---

## 7. Initial 3-Model Pilot Findings and Roadmap to v1.0

### 7.1 Initial Pilot Observations
To verify the end-to-end grading, citation, and cost-accounting pipeline before spending compute on a broad sweep, we ran a bounded 3-model pilot across the initial 6 US primary-filing tasks (`FA-001` through `FA-006`) using full-context frontier models:

| Rank | Model | Routing Mode | Silent Failure Rate | Pass Rate | Abstention F1 | Citation Precision | Cost / 1k Tasks |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | GPT-5.4 Mini | Full-Context | 0.0% | 100.0% | 1.00 | 100.0% | $4.13 |
| 2 | Gemini 3 Flash | Full-Context | 0.0% | 100.0% | 1.00 | 100.0% | $6.02 |
| 3 | Claude 4.6 Sonnet | Full-Context | 0.0% | 100.0% | 1.00 | 100.0% | $11.49 |

All three frontier models cleared the 6-task excerpt pilot with 0.0% Silent Failure Rate, 100.0% Pass Rate, and 100.0% Citation Precision, separated only by a 2.8x spread in cost per thousand tasks ($4.13 to $11.49).

That saturation result is informative. Short, pre-sliced US excerpts do not stress modern frontier models enough to expose silent failure. Real-world institutional failures happen when the relevant footnote sits inside a 40-page financial statement section surrounded by plausible distractors, or when the model must reconcile foreign-language primary filings in yen, won, or euros across IFRS, J-GAAP, and K-IFRS.

### 7.2 Roadmap to v1.0
Work now focuses on three concrete milestones:

1. **Global Corpus Expansion (Completed — 100 Public + 24 Sealed Held-Out Tasks).** Scaled the SHA-256-pinned multi-jurisdiction corpus to 100 public tasks (51 unique filings) plus 24 sealed private held-out tasks (24 disjoint filings) across 15 jurisdictions, 4 accounting standards, and all 6 forensic failure modes.
2. **Long-Context Distractor Stress Testing (Completed for FA-025..FA-100 & Held-Out Split).** Upgraded the expansion and held-out tasks to multi-section verbatim filing windows (~19.7 KB average) containing realistic face statements, adjacent footnotes, and superseded comparative tables so models must locate evidence rather than read a pre-isolated paragraph.
3. **Full Multi-Tier Frontier Evaluation.** Once the 100+ long-context global suite and sealed held-out split are locked, publish measured runs across frontier, open-weight, and tiered-routed pipelines with 95% bootstrap confidence intervals.

---

## Citation

```bibtex
@software{tolan2026finaudit,
  author = {Tolan, Robert},
  title  = {{FinAudit-Benchmark}: Measuring Silent Failure Rate,
            Selective Abstention, and Routing Efficiency on Pinned Global Primary Filings},
  year   = {2026},
  url    = {https://finaudit.roberttolan.com},
  note   = {https://github.com/robertmtolan/FinAudit-Benchmark. MIT License}
}
```
