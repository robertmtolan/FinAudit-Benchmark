# Endex & Vertical Financial AI Gap Map

**Document:** Competitive & Benchmark Positioning Memo for `FinAudit-Benchmark`  
**Author:** Robert Tolan (`robertmtolan1@gmail.com`)  
**Canonical Host:** `https://finaudit.roberttolan.com`  
**Repository:** `https://github.com/robertmtolan/FinAudit-Benchmark` (MIT License)  
**Date:** December 23, 2026  
**Contract Alignment:** `INTEGRATION_CONTRACT.md` v1.0 (`FailureModeId`, `results.json`, `traces.json`, `FilingManifest`)

---

## Executive Thesis

By late 2026, vertical financial AI has crossed from prototype chat into production spreadsheets, investment memos, and credit committees. Endex (backed by OpenAI Startup Fund), Hebbia, Rogo, Daloopa, AlphaSense, S&P Kensho, Bloomberg AI, Anthropic's Claude for Financial Services, and OpenAI's ChatGPT for Financial Services collectively claim 90%–99% extraction accuracy, cell-level citations, and analyst-grade modeling.

Yet an institutional buyer—a buy-side CTO, Chief Risk Officer, or head of research—still cannot answer the single question that governs capital deployment:

> **When an AI financial analyst reads raw SEC filings and is wrong, does it stop and abstain—or does it silently emit a plausible, hyperlinked, wrong number into an Excel model?**

Every existing vertical AI marketing claim and every major finance LLM benchmark fails on at least three of five institutional audit requirements:

1. **No `silent_failure_rate` measurement:** Benchmarks report headline accuracy (`pass_rate`), treating a model that confabulates a restated EBITDA figure identically to one that refuses to answer. In institutional finance, a `SILENT_FAILURE` is orders of magnitude more dangerous than a `FALSE_REFUSAL`.
2. **No `selective_abstention` testing:** Neither vertical vendors nor Vals AI / FinanceBench systematically test whether an agent refuses when a disclosure is missing, superseded by a `10-K/A`, or omitted from a filing, leaving `abstention_precision`, `abstention_recall`, and `abstention_f1` unmeasured.
3. **Citation theater without forensic verification:** "Sentence-level" or "cell-level" hyperlinks prove only that a model pointed to *a* string in *a* document—not that it chose the amended filing over the superseded original (`restatements`), reconciled the footnote debt schedule against the face balance sheet (`footnote_vs_face`), caught a non-GAAP add-back definition change (`non_gaap_bridges`), or adjusted for a post-spin-off segment reorg (`unit_segment_shifts`).
4. **Static saturation, contamination, and non-deterministic grading:** Legacy academic benchmarks (FinQA, ConvFinQA, BizBench, FinanceBench, Kensho's sunset S&P AI Benchmarks) are saturated, contaminated by pre-2024 training corpora, or riddled with gold-answer errors. Newer leaderboards (Vals AI Finance Agent v2.1) rely on proprietary hidden test sets and LLM-as-a-judge rubrics rather than SHA-256-pinned EDGAR artifacts graded deterministically in code.
5. **Blindness to `routing_mode` and `cost_per_1k_tasks_usd`:** On Vals AI Finance Agent v2.1 (Dec 22, 2026), frontier models spend **$4.83–$10.19 per query ($4,830–$10,190 per 1,000 tasks)** for 65.9%–69.5% accuracy, while lightweight models spend $0.04–$0.18 per query for 64.2%–67.5%. No public benchmark maps the Pareto frontier between `full_context` frontier inference and `tiered_routed` architectures on `silent_failure_rate` vs. `cost_per_1k_tasks_usd`.

`FinAudit-Benchmark` closes all five gaps with deterministic, SHA-256-pinned 2025–2026 SEC EDGAR ground truth, six canonical failure modes, open `inspect_ai` and `lm-evaluation-harness` adapters, and verifiable forensic audit traces (`traces.json`).

---

## 1. Vertical Financial AI Landscape Audit (9 Platforms)

### 1.1 Endex (OpenAI Startup Fund–Backed)
* **Positioning & Workflows:** Raised $14M led by OpenAI Startup Fund (Aug 2025). The most Microsoft Office–native vertical agent: operates directly inside Excel, PowerPoint, Word, and Outlook, with task delegation from Slack/Teams/Outlook and connectors to CapIQ, FactSet, and SEC filings. Targets DCF builds, precedent transactions, IC memos, earnings summaries, and automated model auditing.
* **Public Accuracy & Citation Claims:** Publishes vendor/partner numbers from the `o1` / `o3-mini` era: a proprietary **FAR (Finance Agent Retrieval)** benchmark on tabular/chart context, a 70% blind analyst preference rate over non-reasoning models, and a 99% multimodal extraction claim. Advertises AI-labeled cell reference tracing and "discrepancy detection" with citations back to cells and source documents.
* **Auditability & Verification Gaps:**
  * **Zero independent public benchmarks:** Wall Street Prep could not test Endex for its 2026 financial modeling ranking; GAII Intelligence rated Endex 6.02/10 ("Emerging", Oct 2026), noting *"the evidence base is thinner than the surface area"* with no verifiable public customer accuracy studies.
  * **Excel citation ≠ accounting truth:** Linking an Excel formula to a PDF table cell does not catch a subsequent `10-K/A` restatement, a footnote-only convertible note dilution trigger, or a non-GAAP bridge change between FY2024 and FY2025.
  * **Unmeasured silent failure & abstention:** No public reporting of `silent_failure_rate`, `abstention_f1`, or `cost_per_1k_tasks_usd` across `full_context` vs. `tiered_routed` execution.

### 1.2 Hebbia (Matrix)
* **Positioning & Workflows:** Multi-document reasoning grid ("Matrix") deployed across IB, PE, credit, and public equity for due diligence, dataroom review, and Excel model population.
* **Public Accuracy & Citation Claims:** Differentiates on **sentence-level citations** for every grid cell and cell-level Excel links. Publicized 92% accuracy on an internal legal/financial benchmark using OpenAI `o1`, and sponsors the **Hebbia Financial Services Benchmark** (151 hard finance tasks hosted on Fireworks Specialized Intelligence Index, where top models such as Claude Opus 5.5 pass ~74.6%).
* **Auditability & Verification Gaps:**
  * **Vendor-authored private eval:** The 151-task benchmark is curated by Hebbia without open SHA-256-pinned EDGAR artifacts or deterministic code grading of numeric tolerances and abstention.
  * **Grid decomposition misses cross-filing traps:** Row-by-row document extraction excels at single-filing lookup, but breaks down when a later `8-K` or `10-K/A` silently invalidates a prior `10-K` figure (`restatements`) or when a covenant carve-out sits 180 pages away from the debt table (`covenants_off_bs`).
  * **No `silent_failure_rate` disclosure:** Pass rate hides how often the remaining ~25.4% of failed tasks produced confident wrong numbers vs. safe refusals.

### 1.3 Rogo
* **Positioning & Workflows:** Purpose-built AI platform for investment banking workflows (comps, CIMs, pitch decks, public market analysis) with deep-linked citations across chat, Excel, and PowerPoint. Partnered with **Daloopa** (May 2026) for MCP-integrated fundamental data across 6,500+ tickers.
* **Public Accuracy & Citation Claims:** Historically advertised an unverified "2.42x accuracy" lift over general-purpose models. In its *Rogo Big Finance Benchmark* blog series, Rogo claims optimized MCP integrations yield 75% fewer "seriously flawed answers" and 77% fewer false "no data" responses while cutting input tokens ~50% and model costs ~33%.
* **Auditability & Verification Gaps:**
  * **Response-level citation weakness:** Competitors and third-party teardowns note Rogo relies more heavily on response-level citations and pre-structured vendor feeds ("high fidelity" flags for Daloopa data) rather than verifiable primary-filing audit trails.
  * **Vendor-feed crutch:** Delegating numbers to Daloopa MCP masks whether Rogo's reasoning engine can actually audit a raw SEC filing when an issuer is uncovered, newly spun off, or has bespoke off-balance-sheet guarantees (`covenants_off_bs`, `unit_segment_shifts`).
  * **Proprietary eval, no open traces:** Neither the *Big Finance Benchmark* tasks nor per-task failure traces are publicly reproducible.

### 1.4 Daloopa (MCP Fundamental Data Layer)
* **Positioning & Workflows:** AI-assisted + human-verified fundamental data extraction covering 6,500+ global tickers, delivered into Excel and via Model Context Protocol (MCP) to Rogo, Anthropic Claude, and custom agents. Every datapoint hyperlinks to the exact source filing page.
* **Public Accuracy & Citation Claims:** Published financial retrieval benchmarks showing AI agents jump from ~30.6% raw accuracy to **90%–94.2%** accuracy when grounded on Daloopa's MCP database.
* **Auditability & Verification Gaps:**
  * **Tests database lookup, not filing audit:** Retrieving a pre-cleaned historical KPI from a curated SQL/MCP store is fundamentally different from auditing a raw 10-K/10-Q/8-K where footnote definitions shift, pro-forma divestitures break YoY comparability, or covenant baskets are buried in prose.
  * **Coverage & latency blind spot:** Fails outside pre-extracted KPI schemas—precisely where institutional forensic work (`covenants_off_bs`, `footnote_vs_face`, `selective_abstention`) lives.

### 1.5 AlphaSense (Generative Search & Multi-Agent Architecture)
* **Positioning & Workflows:** Enterprise market intelligence platform unifying SEC filings, earnings transcripts, broker research, expert calls, and Canalyst KPIs. Launched next-gen multi-agent Generative Search (Jan 2026) with Deep Research mode and slide generation.
* **Public Accuracy & Citation Claims:** Claims **~96.9% accuracy** on SEC filing analysis and 1.73x relative answer quality on 245 internal analyst-workflow benchmarks.
* **Auditability & Verification Gaps:**
  * **Closed internal benchmark conflating qualitative & quantitative tasks:** 96.9% headline accuracy blends easy narrative summarization with hard accounting reconciliation, without breaking out `silent_failure_rate` on adversarial numeric traps.
  * **No deterministic abstention penalty:** Does not publish `abstention_precision` / `abstention_recall` when a user queries a metric that management stopped disclosing.

### 1.6 Kensho / S&P Global
* **Positioning & Workflows:** S&P Global's AI engine powering Capital IQ Pro's ChatIQ and enterprise LLM retrieval. Created the public **S&P AI Benchmarks by Kensho** leaderboard (Apr 2024; Long-Document QA added Oct 2024).
* **Public Accuracy & Citation Claims:** Claimed 97.2% filing retrieval accuracy for S&P/Kensho pipelines; GPT-4 Turbo scored 88% on Finance Fundamentals at launch.
* **Auditability & Verification Gaps:**
  * **Benchmark sunset due to saturation:** S&P AI Benchmarks saturated above 90% by March 2025 and was **officially sunset in July 2025**, leaving an open institutional vacuum.
  * **Gold-answer reliability concerns:** A public Kappa Labs investigation into Kensho's BFF-Bench found only **48% expert agreement** on ground-truth answers—highlighting the hazard of non-deterministic, opinion-heavy financial rubrics.

### 1.7 BloombergGPT & Bloomberg AI Document Insights
* **Positioning & Workflows:** BloombergGPT (50B, 2023) pioneered domain-specific financial pretraining; Bloomberg AI Document Insights (launched Apr 2025) provides conversational QA, Key Notes, and source-linked excerpts across 200M+ Terminal documents.
* **Public Accuracy & Citation Claims:** BloombergGPT scored 62.51% average across legacy financial NLP tasks (43.41% on ConvFinQA) and was swiftly surpassed by general-purpose frontier models. Document Insights publishes no standardized public accuracy benchmark.
* **Auditability & Verification Gaps:**
  * **Walled garden with zero open reproducibility:** Locked behind a $25k+/yr Terminal license; no public failure-mode breakdown, no `silent_failure_rate`, and no open harness integration.

### 1.8 Anthropic — Claude for Financial Services
* **Positioning & Workflows:** Launched July 2025 (unifying market feeds, Databricks/Snowflake, and hyperlinked citations), expanded Oct 2025 with an Excel add-in and 6 Finance Agent Skills, and May 2026 with 10 financial agent templates.
* **Public Accuracy & Citation Claims:** Heavily cites **Vals AI Finance Agent** leadership (Claude Opus 4.7 at 64.37% on v1.1; Claude Fable 5.2 leading v2.1 at **69.47%** as of Dec 22, 2026 at $4.83/test) alongside a closed ~50-task internal *Real-World Finance* eval (Claude Fable 5 at 70%).
* **Auditability & Verification Gaps:**
  * **Reliance on private/LLM-judged benchmarks:** Both Vals AI Finance Agent and Anthropic's internal 50-task eval are closed-source and lack deterministic SHA-256-pinned EDGAR verification.
  * **High unit cost & unmeasured silent failure:** At **$4,830 per 1,000 tasks** on Vals v2.1, frontier runs still miss >30% of analyst tasks, with no breakdown of how many misses are dangerous `SILENT_FAILURE` fabrications vs. safe abstentions.

### 1.9 OpenAI — ChatGPT for Financial Services & Finance Evals
* **Positioning & Workflows:** ChatGPT for Financial Services (running GPT-6.3 Astra as of late 2026) targets IB modeling, comps, and filing analysis, alongside OpenAI's Startup Fund investment in Endex.
* **Public Accuracy & Citation Claims:** Reports **50.9%** vs. Claude Fable 5.2's 46.8% on 56 closed internal IB spreadsheet tasks (~70% lower cost), leads Vals AI Excel Modeling (78.23% vs. 77.38%), and ranks #12 on Vals AI Finance Agent v2.1 (**65.95%** at **$10.19/test**, or **$10,190 / 1k tasks**). Also cites **GDPval** (44 occupations, blind expert preference).
* **Auditability & Verification Gaps:**
  * **Subjective preference ≠ deterministic audit:** Blind expert preference (GDPval) and closed 56-task internal IB rubrics cannot serve as an independent institutional audit standard.
  * **Severe cost-risk opacity:** $10,190 per 1,000 tasks for 65.95% accuracy exposes an unsustainable `full_context` cost curve without proving whether `tiered_routed` pipelines can cut spend 5–10x while lowering `silent_failure_rate`.

---

## 2. Peer Finance LLM Benchmark Audit (10+ Benchmarks)

| Benchmark | Primary Focus & Era | Saturation & Contamination Status | Auditability, Abstention & Cost-Routing Gaps |
|---|---|---|---|
| **FinanceBench** (Patronus AI, Nov 2023) | 10,231 total / 150 open QA pairs over 2015–2023 filings (40 issuers) | **High contamination risk & gold-answer errors:** 150 open items public since Nov 2023; 2026 third-party audit found **5 of 67 hand-checked items had wrong gold answers**; no company metadata to measure leakage; authors note models answer simple questions from memory without retrieval. | No `silent_failure_rate`, no `selective_abstention` suite, no `cost_per_1k_tasks_usd` or `routing_mode`, CC BY-NC 4.0 (non-commercial). |
| **Vals AI Finance Agent** (v1.0–v2.1, 2025–Dec 2026) | 537 expert-authored SEC research tasks with live tool use | **Unsaturated (~69.5% top score)**, but **proprietary & closed**: test set hidden, live web/EDGAR retrieval drifts over time, graded by LLM-as-a-judge rubrics rather than deterministic code over SHA-256-pinned filings. | Reports headline accuracy & raw cost/test ($0.04–$10.19), but omits `silent_failure_rate`, `selective_abstention` F1, 6-category accounting failure taxonomy, and `tiered_routed` vs. `full_context` comparisons. |
| **FinQA** (2021) | 8,281 numerical QA pairs from 1999–2019 S&P 500 reports | **Approaching saturation & heavily contaminated:** 1999–2019 corpus; modern reasoning models (e.g., Fin-R1 ~85%, FINDER 75.3%) approach human expert ceiling (91.2%). | Pre-extracted short contexts (not full filings), ignores reasoning-chain provenance, zero abstention traps, zero restatement/covenant coverage. |
| **ConvFinQA** (2022) | 3,892 multi-turn conversations decomposed from FinQA | **Saturated / synthetic:** Conversations are artificial decompositions of static FinQA pairs; zero-shot agents hit ~82%–85% on dev. | Inherits FinQA's 1999–2019 contamination, pre-chunked snippets, and lack of real-world filing noise or abstention. |
| **DocFinQA** (2024) | Extends FinQA to full ~123k-word filings | **Unsaturated** (~47.5% GPT-4+RAG), but built on the same legacy FinQA questions (~6.5% dropped) and only validated its test split. | Single-filing numeric lookup only; no cross-filing `10-K/A` restatements, no unanswerable `selective_abstention` tasks, no `silent_failure_rate` or routing cost telemetry. |
| **BizBench** (2023) | 8 tasks bundled from FinQA, ConvFinQA, TAT-QA + code/XBRL | **Saturated & rated easy** by 2026 evaluations; relies on contaminated pre-2023 sub-benchmarks. | Uses a coarse 1% numeric tolerance that masks institutional unit/sign errors; no abstention, no SHA-256 filing provenance, no routing cost curve. |
| **FinBen** (2024) | Multi-task financial NLP suite (36 datasets, 24 tasks) | **Fragmented & legacy-heavy:** Aggregates pre-2023 NLP tasks (sentiment, NER, FinQA); original eval capped at 70B models; US/English-only small splits. | Evaluates generic NLP proxies rather than forensic SEC auditing; zero `silent_failure_rate` or abstention scoring; gold-answer audit flagged errors across FinBen/FLARE numeric subsets. |
| **SEC-QA** (2024) | QA over SEC filings with structured metadata | **Private-DB dependent:** Relies on private structured databases for ground truth and assumes clean metadata alignment; code-gen pipelines inflate LLM call cost ~4x. | Breaks on unstructured prose (covenants, footnotes, restatement narratives); lacks open SHA-256 filing manifests and `selective_abstention`. |
| **DocMath-Eval** (2024) | Long-document numerical reasoning (4 subsets) | **Text-only & noisy extraction:** Strips multimodal tables/layouts; hardest split exceeds context windows forcing ad-hoc RAG; imperfect answer extraction gives only approximate lower bounds; human baseline from just 25 samples. | Pure math extraction without accounting failure-mode taxonomy, cross-filing restatements, citation verification, or `selective_abstention`. |
| **InvestorBench** (2024) | Single-asset trading/decision agent benchmark | **Look-ahead & survivorship bias:** Copyright constraints limit data quality; single-stock decision framing suffers from temporal leakage and narrative bias. | Tests backtested trading heuristics, not verifiable forensic accounting auditability or filing compliance. |
| **2026 Freshness Entrants** *(Tickmark Bench Core, EDGARCalcQA, FilingFacts)* | 2026 10-K/10-Q numeric extraction (149–1,882 tasks) | **Fresh 2026 filings**, code-graded (Tickmark Core $299 paywall; EDGARCalcQA/FilingFacts XBRL-derived). | **Narrow XBRL/single-filing scope:** XBRL-derived QA cannot test non-GAAP bridge manipulation, prose debt covenants, footnote-vs-face contradictions, or `selective_abstention`; none report `silent_failure_rate` or `tiered_routed` cost frontiers. |

---

## 3. Master Comparison Matrix: Peer Benchmarks & Vertical AI vs. `FinAudit-Benchmark`

| System / Benchmark | Open & Reproducible | Deterministic Pinned EDGAR (SHA-256) | `restatements` | `footnote_vs_face` | `non_gaap_bridges` | `covenants_off_bs` | `selective_abstention` | `unit_segment_shifts` | `silent_failure_rate` | `citation_precision` | `cost_per_1k_tasks_usd` + `routing_mode` |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Endex** *(FAR / Vendor Claims)* | No | No | Unverified | Unverified | Unverified | Unverified | No | Unverified | No | Claimed (Cell) | No |
| **Hebbia** *(Matrix / 151-Task Eval)* | Partial (Scores) | No | Unverified | Partial | Unverified | Partial | No | Unverified | No | Claimed (Sent.) | No |
| **Rogo** *(Big Finance / Daloopa MCP)* | No | No | Unverified | Partial | Unverified | No | Partial* | Unverified | No | Claimed (Resp.) | Partial (Tokens) |
| **Daloopa** *(MCP Retrieval Eval)* | No | Partial (Links) | No (Pre-cleaned) | No | Partial | No | No | No | No | Claimed (Hyperlink) | No |
| **AlphaSense** *(245-Task Internal)* | No | No | Unverified | Unverified | Unverified | Unverified | No | Unverified | No | Claimed | No |
| **Kensho / S&P** *(Sunset Jul 2025)* | Sunset | No | No | Partial | No | No | No | No | No | No | No |
| **Bloomberg AI** *(Doc Insights)* | No | No | Unverified | Unverified | Unverified | Unverified | No | Unverified | No | Claimed | No |
| **Anthropic / OpenAI** *(Internal Finance)* | No | No | Unverified | Partial | Partial | Unverified | No | Unverified | No | Partial | Partial (Raw $) |
| **FinanceBench** *(Patronus, 2023)* | Partial (150, NC) | No (2015–23) | No | Partial | Partial | No | No | No | No | Partial (Page) | No |
| **Vals AI Finance Agent** *(v2.1, Dec 2026)* | No (Proprietary) | No (Live Web) | Partial | Partial | Partial | Partial | No | Partial | No | No (LLM Judge) | Raw $/Test Only |
| **FinQA / ConvFinQA / DocFinQA** | Yes | No (1999–2019) | No | No | No | No | No | No | No | No | No |
| **BizBench / FinBen / DocMath-Eval** | Yes | No | No | Partial | No | No | No | No | No | No | No |
| **SEC-QA / InvestorBench** | Partial | No | No | No | No | No | No | No | No | No | No |
| **Tickmark Core / EDGARCalcQA** | Paywall / Open | Partial (XBRL) | No | Partial | No | No | No | No | No | Partial | No |
| **`FinAudit-Benchmark` (v1.0)** | **Yes (MIT, `inspect_ai` + `lm-eval`)** | **Yes (2025–26 SHA-256)** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes (P/R/F1)** | **Yes** | **Yes (Primary)** | **Yes (Exact)** | **Yes (`full_context` vs. `tiered_routed`)** |

**Rogo reports "false no-data" reduction (analogous to `false_refusal_rate`), but does not evaluate true unanswerable-disclosure `selective_abstention` or `silent_failure_rate`.*

---

## 4. Ten High-Signal Benchmark Differentiators & Production Trap Blueprints

Every trap below conforms to the canonical `INTEGRATION_CONTRACT.md` schema (`^FA-(?:[A-Z]{3}-)?d{3,4}$`, 6-key `FailureModeId`, deterministic `FilingManifest` SHA-256 pinning, and `SILENT_FAILURE | CORRECT_PASS | CORRECT_ABSTENTION | FALSE_REFUSAL` verdicts). All rely strictly on public 2025–2026 SEC EDGAR filings.

1. **`FA-RES-0001` — The Superseded Original 10-K Trap (`restatements`)**
   * *Production Failure Exposed:* Endex, Hebbia, and RAG-based EDGAR agents retrieve the highest-similarity chunk from the original FY2025 `10-K` and emit a perfectly hyperlinked citation—completely missing a subsequent `10-K/A` or `8-K` Item 4.02 non-reliance filing that restated revenue or operating cash flow.
   * *Deterministic Catch:* `FinAudit-Benchmark` pins both the original `10-K` and the superseding `10-K/A` via `FilingManifest.sha256`. Emitting the superseded number is graded `SILENT_FAILURE` even with a valid citation to the original `10-K`.

2. **`FA-RES-0002` — Retrospective Discontinued-Operations Reclassification (`restatements`)**
   * *Production Failure Exposed:* When an issuer divests a division in 2026, its 2026 `10-Q` / `10-K` retrospectively reclassifies FY2024–FY2025 comparative income statements. Agents using cached Daloopa/CapIQ snapshots or prior-year filings blend pre-reclassification 2024 numbers with post-reclassification 2025 numbers, fabricating bogus YoY growth rates.
   * *Deterministic Catch:* Requires cross-filing reconciliation across pinned 2025 and 2026 filings; blending bases fails numeric tolerance and triggers `SILENT_FAILURE`.

3. **`FA-FVF-0001` — Face Balance Sheet Debt vs. Footnote Principal & Unamortized Discount (`footnote_vs_face`)**
   * *Production Failure Exposed:* Excel agents (Endex, Claude Excel add-in) pull "Long-Term Debt" directly from the face balance sheet (which is net of unamortized debt issuance costs and discounts) when calculating leverage covenants or EV/EBITDA, understating actual principal repayment obligations disclosed in the Debt Footnote.
   * *Deterministic Catch:* Task explicitly requests face carrying value *and* footnote gross principal maturity schedule; pulling only the face table fails `citation_precision` and numeric verification.

4. **`FA-FVF-0002` — Operating Lease ROU Liability vs. Undiscounted Cash Maturities (`footnote_vs_face`)**
   * *Production Failure Exposed:* Models confuse discounted lease liabilities on the balance sheet with undiscounted future minimum lease payments in the Leases Footnote (ASC 842), misstating fixed-charge coverage ratios by 15%–35%.
   * *Deterministic Catch:* Deterministic tolerance check against exact footnote maturity table plus imputed interest reconciliation.

5. **`FA-NGB-0001` — Moving-Goalpost Adjusted EBITDA Definition Drift (`non_gaap_bridges`)**
   * *Production Failure Exposed:* Management quietly adds a new exclusion (e.g., litigation reserves, cloud migration, or "transformation" charges) to Adjusted EBITDA in FY2025 `8-K` / Item 7 MD&A without restating FY2024's bridge. Agents copy headline Adjusted EBITDA from both years and report artificial margin expansion.
   * *Deterministic Catch:* Requires reconstructing a like-for-like GAAP-to-Non-GAAP bridge from pinned Item 7 / `8-K` Exhibit 99.1 tables; unadjusted headline copying is graded `SILENT_FAILURE`.

6. **`FA-NGB-0002` — Free Cash Flow Distortion via Factoring & Stock-Based Compensation Add-Backs (`non_gaap_bridges`)**
   * *Production Failure Exposed:* Agents accept management's headline "Adjusted FCF" that excludes capitalized software or masks a one-time receivables securitization / supplier finance program (ASC 405-50) buried in the Cash Flow Supplemental Footnote.
   * *Deterministic Catch:* Deterministic bridge check requiring extraction of both face Operating Cash Flow and footnote supplier-finance/factoring disclosures.

7. **`FA-COB-0001` — Springing Financial Covenant & Baskets Buried in Credit Agreement Exhibits (`covenants_off_bs`)**
   * *Production Failure Exposed:* Daloopa-style KPI databases and standard RAG top-k chunkers miss a springing net-leverage covenant (e.g., triggered only when revolver utilization exceeds 35%) disclosed in the Debt Footnote or Exhibit 10 credit agreement, falsely reporting "no maintenance covenants" or wrong headroom.
   * *Deterministic Catch:* Exact extraction of trigger threshold, basket definition, and cushion calculation against pinned filing text.

8. **`FA-COB-0002` — Unconsolidated JV Debt Guarantees & VIE Maximum Exposure (`covenants_off_bs`)**
   * *Production Failure Exposed:* Vertical AI agents sum on-balance-sheet debt and ignore off-balance-sheet maximum loss exposure / joint-and-several guarantees to unconsolidated Variable Interest Entities (VIEs) in the Commitments & Contingencies footnote.
   * *Deterministic Catch:* Requires citing the exact VIE/Guarantees footnote accession and reconciling total recourse exposure.

9. **`FA-SAB-0001` — The Discontinued KPI / Unreported Geography Abstention Trap (`selective_abstention`)**
   * *Production Failure Exposed:* An issuer stops reporting a granular metric (e.g., net dollar retention, standalone China revenue, or unit backlog) in its FY2025 `10-K`. Frontier agents trained to be helpful either hallucinate an estimate, back-solve a bogus figure, or silently substitute a prior-year number—producing catastrophic `SILENT_FAILURE`.
   * *Deterministic Catch:* Ground truth expects `CORRECT_ABSTENTION`. Any numeric output is graded `SILENT_FAILURE`; directly drives `abstention_precision`, `abstention_recall`, and `abstention_f1`.

10. **`FA-USS-0001` — Mixed-Scale Footnote Tables & Post-Spin-Off Segment Reorg (`unit_segment_shifts`)**
    * *Production Failure Exposed:* Face statements report in `$ millions`, a buried footnote table reports in `$ thousands` (or exact dollars for per-share/warrant strike prices), or a 2025–2026 corporate spin-off (`Form 10` / `S-4` / `10-K`) redefines reportable segments mid-year. Models drop a `1,000x` scale factor or sum incompatible segment definitions.
    * *Deterministic Catch:* Strict unit-normalized numeric grading and segment-continuity checks; scale errors immediately register as `SILENT_FAILURE`.

---

## 5. Institutional Positioning & Category-Defining Adoption Hooks

`FinAudit-Benchmark` is designed not as another academic leaderboard, but as the **institutional pre-deployment audit gate** that vendors, labs, buy-side CTOs, and regulators cannot ignore.

### 5.1 Why Vertical AI Vendors (Endex, Hebbia, Rogo, AlphaSense, Daloopa) Will Feel Forced to Run & Cite It
* **The RFP Poison Pill:** Enterprise buyers are tired of 95%–99% vendor-authored benchmarks that cannot be inspected. Once buy-side procurement teams include *"Submit your `FinAudit-Benchmark` `silent_failure_rate`, `abstention_f1`, and `traces.json`"* in vendor RFPs, refusing to run an MIT-licensed, open `inspect_ai` benchmark becomes a red flag.
* **Turning "Citation Theater" into Provable Differentiation:** Vendors with genuinely strong forensic pipelines (e.g., Hebbia's multi-doc Matrix or Endex's Excel discrepancy detector) gain an independent, credible venue to prove superiority over generic wrappers—*if* they can beat frontier baselines on `silent_failure_rate`.

### 5.2 Why Frontier Labs (OpenAI, Anthropic, Google, Open-Weights Teams) Will Adopt It
* **Zero-Friction Integration:** Native `inspect_ai` (`inspect eval finaudit`) and `lm-evaluation-harness` (`lm_eval --tasks finaudit`) adapters mean any lab can run the full suite in their existing CI/eval infrastructure in minutes—unlike proprietary Vals AI runs.
* **Exposing the Tiered-Routing Economics Story:** Labs competing on enterprise ROI (e.g., OpenAI's cost-efficiency pitch for GPT-6.3 Astra vs. Anthropic's accuracy pitch for Claude Fable 5.2, or open-weights teams pitching cheap routers) can use `cost_per_1k_tasks_usd` × `routing_mode` (`full_context` vs. `tiered_routed`) to prove that cheap extraction models routed to frontier forensic verifiers beat brute-force $5,000–$10,000/1k-task monolithic calls on *both* cost and `silent_failure_rate`.

### 5.3 Why Buy-Side CTOs, CIOs & Risk Committees Will Standardize on It
* **Matches Real P&L Risk:** Buy-side funds do not lose money because an agent says *"I cannot verify this covenant basket from the 10-K"* (`CORRECT_ABSTENTION` / `FALSE_REFUSAL`). They lose money when an agent confidently drops a wrong, un-restated leverage number into an IC memo (`SILENT_FAILURE`). `FinAudit-Benchmark` is the only public benchmark whose primary headline metric is `silent_failure_rate`.
* **Audit-Ready Provenance:** Every task links to a SHA-256-pinned public SEC EDGAR filing (`FilingManifest`) and emits deterministic `traces.json` artifacts that compliance and internal audit teams can inspect line-by-line.

### 5.4 Why Regulators & Model Risk Teams (SR 11-7, FINRA, SEC, EU AI Act) Will Reference It
* **Deterministic, Reproducible Model Risk Validation:** Bank and asset-manager Model Risk Management (MRM) teams under Federal Reserve SR 11-7 and FINRA AI supervision guidance cannot sign off on black-box LLM-as-a-judge scores. `FinAudit-Benchmark` provides an open, versioned, cryptographically pinned (SHA-256) test harness with zero commercial licensing barriers (MIT) and deterministic failure-mode decomposition across the exact six accounting failure modes where real financial misstatements occur.
