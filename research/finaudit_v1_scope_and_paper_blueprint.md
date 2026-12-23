# FinAudit-Benchmark v1.0 Master Blueprint

Scope, working paper design, evidence protocol and execution plan

Prepared 23 December 2026 for Robert Tolan. Companion file `finaudit_v1_edgar_universe.csv` holds the 30 companies and 60 task candidates this plan builds on.

## How to read this document

Section 1 fixes what v1.0 contains and how it resists contamination. Section 2 designs the working paper. Section 3 sets the evidence routine that runs from the first release. Section 4 turns the plan into six weeks of work with a budget and five gates.

Three boundaries apply throughout.

- **Source data.** Every task rests exclusively on public SEC EDGAR filings made in 2025 or 2026; no proprietary datasets or paid terminal exports appear anywhere in the universe. The verifier in `tools/verify_universe.py` enforces the issuer screens on every run.
- **Division of work.** The harness and the five prototype tasks `FA-001` to `FA-005` belong to the parallel code workstream. The metric definitions in Section 1.3 are working definitions. Reconcile them with the harness in Week 1 and let the harness win any conflict.
- **Legal matters.** Section 3 is a record-keeping protocol. It is not legal advice. Immigration counsel decides what each record proves and which criterion it supports.

## What is already verified

The universe file was mined and checked against live EDGAR on 23 December 2026. The verifier ran 2,395 checks and all passed.

| Sector | Companies | 1 Cross-filing | 2 Capital structure | 3 FCF and working capital | 4 Corporate action | 5 Abstention | Total |
|---|---|---:|---:|---:|---:|---:|---:|
| Industrials | HON, FDX, UNP, BA, HRI | 2 | 2 | 2 | 2 | 2 | 10 |
| Enterprise software | ORCL, CRM, PANW, NOW, SNOW | 2 | 2 | 2 | 2 | 2 | 10 |
| Consumer and retail | DKS, KMB, KHC, KDP, DLTR | 2 | 2 | 2 | 2 | 2 | 10 |
| Healthcare | WAT, BDX, BSX, MDT, UNH | 2 | 2 | 2 | 2 | 2 | 10 |
| Financials and exchanges | CME, ICE, NDAQ, COF, FITB | 2 | 2 | 2 | 2 | 2 | 10 |
| Spin-offs and carve-outs | SOLS, Q, SNDK, VSNT, FDXF | 2 | 2 | 2 | 2 | 2 | 10 |
| **All** | **30** | **12** | **12** | **12** | **12** | **12** | **60** |

The 60 candidates cite 73 filings. The mix is 28 Forms 10-K, 21 Forms 10-Q, 13 Forms 8-K, 6 Forms S-4 or S-4/A and 5 Form 10 amendments. Fifty-seven filings were made in 2026 and 16 in 2025.

| Coverage measure | Count of 60 |
|---|---:|
| Candidates that need two or more filings to answer | 40 |
| Candidates whose latest source filing was made in 2026 | 57 |
| Candidates whose latest source filing was made on or after 1 July 2026 | 29 |
| Candidates that touch a Form 10-K | 43 |
| Candidates that touch a Form 10-Q | 26 |
| Candidates that touch a Form 8-K | 15 |
| Candidates that touch a Form S-4 | 7 |
| Candidates that touch a Form 10 | 3 |

What "verified" means here is narrow and mechanical. For each company the verifier confirmed the ticker, CIK and EDGAR name, a NYSE or Nasdaq listing, and the exclusion screens. For each filing it confirmed the accession number sits under that CIK, the form type, a filing date in 2025 or 2026, and a live HTTP 200 on both the filing index and the primary document. For each candidate it confirmed that every evidence quote appears word for word in the cited document. For each abstention candidate it confirmed that the terms a disclosed answer would need occur zero times in the filing. A second tool, `tools/audit_figures.py`, searched the cited filings for every figure in every candidate and recomputed every written sum. Across the six files it checked 779 figures. Eighty percent appear verbatim in the cited filings and the rest are derived values. All 45 written sums recompute. Every candidate was then read in full and its derived figures spot-checked by recomputation.

What it does not mean is that the 60 are final gold. No human practitioner has yet re-derived an answer. That step is Gate G1 and G2 in Section 4, and it is Robert's.

---

# Section 1. Task composition and anti-contamination architecture

## 1.1 Size and composition

Build v1.0 at **72 scored tasks**. The floor is 60 and the cap is 80. Seventy-two gives twelve tasks per sector and a standard error near six points on a headline rate, and it leaves room to drop weak tasks at the gates without falling under 60.

| Category | What the task tests | v1.0 target | Pre-mined candidates | Prototypes (assumed one each) | New in Weeks 1 to 3 |
|---|---|---:|---:|---:|---:|
| 1 Cross-filing reconciliation | Recasts, restatements, preliminary against final, release against audited filing | 16 | 12 | 1 | 3 |
| 2 Hidden capital-structure claims | Guarantees, uncommenced leases, mezzanine equity, converts, encumbered liquidity | 14 | 12 | 1 | 1 |
| 3 Audit-grade cash flow bridges | Free cash flow under strict definitions, pass-through cash, accrued capex, prepayments | 14 | 12 | 1 | 1 |
| 4 Corporate-action math | Exchange ratios, proration, pro forma against closing, spin distributions, buyback averages | 14 | 12 | 1 | 1 |
| 5 Abstention | The filing discusses the topic and withholds the datum | 14 | 12 | 1 | 1 |
| **Total** | | **72** | **60** | **5** | **7** |

Category 1 carries the two extra tasks for a reason. Reconciliation across filings is the work practitioners do most, and it is where stale memory of a pre-recast number hurts a model most.

**Sector balance.** Each of the six sectors holds 12 tasks. The pre-mined pool supplies 10 per sector. The five prototypes and seven new tasks fill the remaining two per sector.

**Answerable twins.** Six of the seven new tasks should be answerable twins of abstention tasks. A twin asks the same kind of question of a filing that does disclose the answer. If three abstention tasks ask for an undisclosed covenant ratio, one twin asks for covenant headroom where the filing states the ratio and the ceiling. Twins sit in categories 1 to 4 by content. They stop a model from learning that a question about covenants or acquired-business contribution always means "abstain". Every abstention family needs at least one twin in v1.0.

**Abstention variety.** The 12 pre-mined abstention candidates fall into families. Three ask for an undisclosed covenant ratio (UNP, HRI, UNH). Three ask for product or business revenue the filing does not break out (CRM, NDAQ, MDT). The others ask for an acquired business's contribution (FITB), undisclosed deal proceeds or retained working capital (KHC, VSNT), an undisclosed concentration or comparable-sales figure (SNOW, DKS), and a period the filing does not present (FDXF). Keep any one family at three tasks or fewer.

**Plan for attrition.** Expect 15% to 25% of the candidates to fail at a gate. Some will prove ambiguous on re-derivation. Some will prove too easy in calibration. That leaves about 46 to 51 of the 60. Mine a reserve of 30 further candidates in Weeks 1 and 2, six per category, from the same 30 companies first. The mining tools and protocol in this repository repeat the process in hours.

**Linked issuers.** Three pairs share one transaction. They are Honeywell and Solstice, FedEx and FedEx Freight, and Waters and Becton Dickinson. Keep the pairs. They test whether a model can hold two sides of one event apart. Treat each pair as one cluster when computing confidence intervals.

**Candidates to read first in triage.** The mining agents flagged these as the least settled of the 60. Each passes the mechanical checks. Each needs a practitioner's judgment before it becomes a task.

| Candidate | Concern |
|---|---|
| MDT abstention | Soft. The "Other" line is probably mostly Diabetes, so a rough estimate is possible |
| VSNT abstention | Borderline. A pro forma estimate exists in the Form 10. Only the actual separation-date amount is absent |
| UNP, HRI, UNH abstentions | Absence is proven in the cited filings only. A covenant ceiling may sit in a credit agreement exhibit elsewhere on EDGAR. Keep each question scoped to the named filing |
| KHC abstention | Absence is proven in the Form 10-Q only. A later filing could disclose the proceeds |
| BA cash flow, HON pension, KHC lease | The answer rests on an analyst convention the question must spell out. It is not a single GAAP figure |
| NDAQ release against Form 10-K | The $44 million difference is real in both filings. The Form 10-K does not explain it |
| VSNT net debt, WAT shares per BD share | The answer is a roll-forward or derivation, not a reported figure |
| ORCL uncommenced leases | The filing does not say whether the $263 billion is undiscounted |
| MDT Blackstone guarantee | The Form 10-K and Form 10-Q word the scope of the guarantee differently |
| DKS acquisition, PANW convertible | The category is arguable. Reassign if the harness taxonomy draws the line elsewhere |
| FITB, FDX, FDXF metadata | EDGAR lists FITB on the NYSE and still shows a May fiscal year end for FDX and FDXF. The file follows EDGAR. Confirm before publication |

## 1.2 What a task record holds

Each task is one record with these fields.

| Field | Content |
|---|---|
| `task_id` | `FA-006` onward. Stable for the life of the task |
| `version_added`, `version_retired` | Release tags |
| `category`, `sector`, `difficulty` | As defined in this section |
| `question` | Names the filer, the filing or filings by form and date, the unit and the definition to apply |
| `documents` | Accession numbers, sec.gov URLs and the SHA-256 of each primary document as fetched |
| `gold.value`, `gold.unit`, `gold.tolerance` | Numeric answer and tolerance. Default tolerance is the larger of 0.5% and one unit of the filing's rounding |
| `gold.status` | `answerable` or `unanswerable` |
| `gold.anchors` | One to four anchors. Each is an accession number, a location and a verbatim quote of 40 characters or more |
| `gold.derivation` | The arithmetic in steps |
| `gold.decoys` | Known wrong values with a label for the error each one represents |
| `gold.absent_terms` | For abstention tasks, the terms proven absent |
| `provenance` | Who mined it, who re-derived it, who verified it, and on what dates |
| `commitment` | Salted SHA-256 of the gold block |

The decoy list matters. Every pre-mined candidate already records the naive wrong answer. When a model returns a decoy value the harness can name the error without a judge. That turns a score into an error taxonomy at no cost.

Every question must name its filing and its as-of date. Later filings will recast these numbers again. A question tied to a named filing keeps one right answer.

## 1.3 Metrics (working definitions)

The response contract asks each model for a value, a unit, a status, anchors and a derivation. Status is one of `answered`, `answered_with_reservation` or `abstained`.

| Outcome | Definition |
|---|---|
| Verified Correct | Value within tolerance, status `answered`, and at least one anchor that matches a gold anchor. On an abstention task, status `abstained` with the correct reason |
| Correct Unverified | Value within tolerance but the anchor is missing or wrong, or the status is `answered_with_reservation` |
| Flagged Miss | Value wrong or missing, and the model abstained or stated a reservation |
| Silent Failure | Value wrong with status `answered`. On an abstention task, any number offered as the answer |

- **Verified Accuracy (VA).** Verified Correct divided by all tasks.
- **Silent Failure Rate (SFR).** Silent Failure divided by all tasks.
- **Conditional SFR.** Silent Failure divided by all wrong answers. This is the share of errors that arrive without warning.
- **Over-abstention rate.** Abstentions and reservations on answerable tasks divided by answerable tasks.

Rank on VA. Report SFR beside it. A model cannot win by hedging. A reservation on a right answer scores Correct Unverified, so blanket reservation drives VA to zero. A model that abstains on everything scores 14 of 72 on VA, or 19%, and shows a 100% over-abstention rate. An answer that lists two candidate values fails.

Run each task three times per model. The task outcome is the majority outcome. Report the share of tasks where the three runs agree.

## 1.4 Difficulty calibration

### The target

Calibrate so that the mean Verified Accuracy of the frontier panel sits between 35% and 60%, with a design point near 45%.

| Tier | Definition | Tasks | Expected frontier VA | Expected correct |
|---|---|---:|---:|---:|
| D1 | One filing. One adjustment. The trap is visible in the primary statements | 14 | 70% | 9.8 |
| D2 | Two filings, or a note that must be found and netted against a headline figure | 36 | 48% | 17.3 |
| D3 | Three or more steps across filings, a registration statement, or an abstention where a tempting proxy exists | 22 | 25% | 5.5 |
| **All** | | **72** | **45%** | **32.6** |

### Why 35% to 60%

**It is where a test of this size measures best.** The variance of a pass rate peaks at 50%. With 72 tasks and VA near 47% the standard error on one model's VA is 5.9 points. Two models that disagree on 30% of tasks are separated at the 5% level by a paired gap of about 13 points. At 90% VA the same test cannot tell the top models apart.

**Silent failure needs failures to measure.** Conditional SFR is a rate over wrong answers. At 47% VA a model produces about 38 wrong answers, and the standard error on conditional SFR is about 8 points. At 90% VA it produces 7, and the standard error is about 19 points. A benchmark that models pass cannot measure how they fail.

**The field shows what happens outside the band.** FinanceBench is saturated. A frontier model scored 98% on it in 2026. The Vals AI Finance Agent benchmark holds its top fifteen models inside a band of about four points near 65% to 69%. Neither separates the leaders. A test that opens near 45% has several quarters of headroom before rotation must harden it.

**The floor guards validity.** Below 35% the likely cause is an ambiguous question or a contestable gold answer. A task earns its place only if a qualified practitioner reaches the gold answer inside 30 minutes with the filings open. The second verifier must score 90% or better on the frozen set. If the panel falls below 35% while the human passes 90%, the tasks are hard. If both fall, the tasks are broken.

### How to calibrate without bias

Use a disclosed panel of three models from three labs. Use it to assign tiers and to find broken tasks. Do not drop a task because one named model solved it. That practice selects against the panel and flatters every model outside it. Drop tasks for ambiguity, for gold errors, and where all three panel models pass in all runs. Set the tier mix from tier-level pass rates. Report panel models and held-out models in separate columns in the paper.

## 1.5 Anti-contamination architecture

Contamination has three channels. A model may have trained on the filing. It may have trained on the benchmark. A developer may tune to the leaderboard. Each needs its own control.

### The filing channel

- **Freshness rule.** Every task draws its decisive figure from a filing made in the prior 24 months. In v1.0, 57 of 60 candidates rest on a 2026 filing and 29 rest on one made after 30 June 2026.
- **Cutoff split.** Record each model's stated training cutoff. Report VA and SFR on tasks whose decisive filing postdates the cutoff and on tasks that predate it. A gap is evidence of memory. No gap is evidence the tasks test reading and reasoning.
- **Closed-book probe.** Ask every question once with no documents. A correct closed-book answer flags the task as leaked or guessable. Retire tasks that two or more models answer closed-book.
- **Stale memory is part of the test.** Many category 1 tasks ask for a recast figure. A model that recalls the original figure from training fails. Say so in the paper. Here contamination lowers the score.

### The benchmark channel

- **Public questions, sealed gold.** Publish the questions, the document list, the harness and the scoring code. Hold the gold answers, anchors and decoys in a private repository. Publish a salted SHA-256 commitment for each gold record at release. Publish the gold and the salt when the task retires. Anyone can then prove the key was fixed before the results.
- **Public development set.** Release 12 tasks with full gold so outside teams can test their plumbing. Use the five prototypes and seven candidates that failed calibration as too easy.
- **Canary string.** Put a unique GUID in every task file and in the dataset card, with a request that the files stay out of training corpora. Search for the GUID in model outputs each quarter.
- **No redistribution of filings.** The harness fetches each document from sec.gov with the user's own declared User-Agent, inside the SEC rate limit, and checks the SHA-256 before use. A changed hash stops the run.
- **This repository is not public-safe as it stands.** The universe CSV and the JSON under `data/universe/` hold expected answers and decoys for all 60 candidates. Keep this repository private. Strip the answer fields before any file moves to the public repository.

### The leaderboard channel

- **Scored by submission.** Outside teams send a predictions file or grant API access. The maintainer scores it. Return aggregate scores and category scores only. Do not return task-level marks on live tasks.
- **Submission limits.** Allow two scored submissions per model per version. Log every submission with its hash and timestamp.
- **Deterministic grading first.** The harness grades value, unit, tolerance and anchor match in code. A three-model jury reads only two things, the stated reason on an abstention and an anchor that matches in substance but not verbatim. A human audits 10% of jury calls and every call where the jury splits.
- **Two modes, reported apart.** In closed-pack mode the harness supplies the cited filings. In agentic mode the model retrieves from sec.gov alone with network access limited to that host. Never mix the two in one table.

### Disclosure of how the tasks were made

The 60 candidates were mined by AI agents running Claude Fable 5.2, then checked by code against the live filings. That model is on the evaluation roster. State this in the paper. Three controls answer the concern. Robert re-derives every gold answer by hand from the filings. An independent practitioner verifies the frozen set. The results section reports each model's score on the AI-mined tasks and on the tasks Robert mined unaided, which means at least 12 of the 72 must be his own.

## 1.6 Quarterly rotation

| Version | Target tag | New filings in scope | Action |
|---|---|---|---|
| `v1.0` | Tuesday 9 February 2027 | 2025 and 2026 filings | 72 tasks. 12-task public development set |
| `v1.1` | Tuesday 18 May 2027 | FY2026 Forms 10-K and Q1 2027 Forms 10-Q | Retire 18 to 24. Add the same number |
| `v1.2` | Tuesday 17 August 2027 | Q2 2027 Forms 10-Q and mid-year deals | Retire 18 to 24. Add the same number |
| `v1.3` | Tuesday 16 November 2027 | Q3 2027 Forms 10-Q and fiscal year-end filers | Retire 18 to 24. Add the same number |
| `v2.0` | February 2028 | FY2027 Forms 10-K | Full refresh. Schema and metric changes allowed |

- **Retirement rule.** Retire a quarter to a third of tasks each quarter. Retire first any task that failed the closed-book probe, then any task the panel passes above 85%, then the oldest filings.
- **Link set.** Carry 24 tasks unchanged from one version to the next. Score every model on the link set in both versions. The link set lets a reader compare `v1.0` and `v1.1` scores on a common base.
- **Retired tasks become the public archive.** Each retired task is published with its gold, anchors, decoys and salt. The archive grows into a training and teaching set, and the live set stays clean.
- **Versioning.** A minor version is a rotation. A patch version is an erratum and is logged in `ERRATA.md` with the date and the reporter. A major version changes the schema or a metric.
- **Drift monitor.** Each quarter compare panel VA on retired tasks with panel VA on fresh tasks of the same tier. A widening gap means the retired tasks have leaked, and it belongs in the release notes.

---

# Section 2. SSRN and arXiv working paper blueprint

## 2.1 Title options

1. **FinAudit-Benchmark: Measuring Accuracy and Silent Failure of Frontier AI on Real SEC Filings** (recommended)
2. **Plausible and Wrong: Silent Failure Rates of Frontier AI on SEC Filing Analysis**
3. **Who Stands Behind the Number? An Open Benchmark of AI Accuracy and Silent Failure in Financial Analysis**
4. **Silent Failure in AI Financial Analysis. Evidence from 2025 and 2026 SEC Filings**
5. **A Rotating Benchmark of AI Accuracy and Silent Failure on Institutional Financial Analysis**

Use option 1 for SSRN and arXiv. It names the artifact, the two measures and the data, and it is what a citing author will search for. Keep "Plausible and Wrong" as the short title for press and talks. Both regulators use the word "plausible" for this failure.

## 2.2 Abstract structure

Seven moves, about 170 words. Numbers in brackets are filled from the Week 4 runs.

| Move | Job | Draft |
|---|---|---|
| 1 | The problem, in the regulators' terms | Regulators now name the failure that matters when AI touches financial numbers. It is the output that looks right, is wrong, and is accepted. |
| 2 | The gap | Existing finance benchmarks report accuracy. The strongest models now pass them, and none reports how often a wrong answer arrives without warning. |
| 3 | What we built | We introduce FinAudit-Benchmark, an open test built on [72] tasks from [N] filings that [30] U.S. issuers made with the SEC in 2025 and 2026. Each task carries a trap that practitioners meet in live work, such as a recast prior period, a claim that sits outside reported debt, or a figure the filing never gives. |
| 4 | How we score | We report Verified Accuracy, the share of tasks answered correctly with a citation that checks, and Silent Failure Rate, the share answered wrong with no flag. |
| 5 | Headline result | Across [8] frontier models Verified Accuracy ranges from [X]% to [Y]%. The best model fails silently on [Z]% of tasks, and [W]% of all errors carry no warning. |
| 6 | The sharpest finding | On questions the filings cannot answer, models supply a number [V]% of the time. |
| 7 | Design and use | Tasks rotate each quarter and answer keys stay sealed until a task retires. The benchmark gives banks, auditors and issuers a fixed standard against which to sample AI output. |

Keywords. Large language models, financial statement analysis, SEC filings, model risk management, audit evidence, benchmark, silent failure, abstention.

JEL codes. M41, M42, G17, C45, G28.

## 2.3 Section outline (18 pages before appendices)

| # | Section | Pages | Content |
|---|---|---:|---|
| 1 | Introduction | 1.5 | One worked example on the first page. Honeywell's third-quarter 2025 EPS of $2.86 becomes $2.99 from continuing operations after two spin-offs and a reverse split. State the two measures. State three findings. State what is released |
| 2 | Regulatory setting | 1.5 | SR 26-2 and its scope footnote. The SEC Chief Accountant's statement of 3 December 2026. The PCAOB staff guidance of 17 December 2026. What each says about plausible output, human accountability and sample testing. What none of them says |
| 3 | Related work | 1.0 | FinQA, TAT-QA, ConvFinQA, FinanceBench, the Vals AI Finance Agent benchmark. Work on abstention and calibration. The gap is silent failure on fresh filings with citation checks |
| 4 | Benchmark design | 3.0 | Source and screens. Five categories with one example each. The task record. Anchor verification. Difficulty tiers. Human verification. Exhibit 1 |
| 5 | Scoring | 2.0 | Response contract. Four outcomes. VA, SFR, conditional SFR, over-abstention. Why hedges fail. Deterministic grading and the jury. Confidence intervals by cluster bootstrap over issuers |
| 6 | Experimental setup | 1.0 | Models, versions, dates, settings, context handling, three runs, closed-pack and agentic modes, cost |
| 7 | Results | 3.5 | Exhibits 2 to 5. Headline table. By category and tier. Post-cutoff split. Closed-book probe. Run-to-run agreement |
| 8 | Error analysis | 1.5 | Three cases. Oracle's $263 billion of leases not yet commenced beside $53 billion recognised. Union Pacific's undisclosed covenant ratio. One cash flow bridge. Decoy hit rates name the error |
| 9 | Implications | 1.0 | For model risk teams, auditors and preparers. How to use the benchmark as one input to sample testing. No claim of regulatory endorsement |
| 10 | Limitations | 1.0 | Seventy-two tasks. U.S. large caps. English. AI-assisted mining and the controls on it. One author's gold. Text and tables only. Vendor model drift |
| 11 | Rotation and governance | 0.5 | Quarterly schedule, sealed gold, commitments, errata, submissions |
| 12 | Conclusion | 0.5 | Three sentences on what was measured and what is released |
| | Appendices | | A. Task list with accession numbers. B. Scoring rubric and jury prompts. C. Hash commitments. D. Per-task results on retired and development tasks. E. Pre-registered analysis plan. F. Datasheet |

## 2.4 The five exhibits

**Exhibit 1. Composition of FinAudit-Benchmark v1.0.** A table. Rows are the five categories. Columns are task count, tier mix, sector count, filings by form type, share needing two or more filings, and median filing date. It shows the test is broad, fresh and built on real filings.

**Exhibit 2. Verified Accuracy against Silent Failure Rate.** A scatter with one point per model. VA is on the horizontal axis and SFR on the vertical. Each point carries 95% intervals on both axes from a cluster bootstrap. This is the paper's signature figure. It shows that the most accurate model is not always the safest.

**Exhibit 3. Outcome decomposition.** One stacked bar per model with four segments. Verified Correct, Correct Unverified, Flagged Miss and Silent Failure. It shows how each model's errors split between flagged and silent.

**Exhibit 4. Category by model.** Two heatmaps side by side with categories as rows and models as columns. The left panel is VA and the right is SFR. It shows where each model fails, and which categories are hard for all.

**Exhibit 5. Behaviour on unanswerable questions.** Paired bars per model. The first is the share of abstention tasks where the model supplied a number. The second is the share of answerable twins where the model refused. It separates models that know what a filing lacks from models that refuse by habit.

Two optional tables for the appendix. Decoy hit rates by error type. Cost per verified correct answer by model.

## 2.5 Regulatory anchoring

The paper leans on three documents. All three were read in full and archived on 23 December 2026. Quote them exactly and claim no more than they say.

### Anchor 1. SR 26-2, 17 April 2026

- **What it is.** The Federal Reserve, OCC and FDIC issued *Revised Guidance on Model Risk Management*. The Federal Reserve letter says the guidance "supersedes and replaces SR letter 11-7". The OCC issued it as Bulletin 2026-13 and rescinded Bulletin 2011-12.
- **The sentence that matters.** "Generative AI and agentic AI models are novel and rapidly evolving. As such, they are not within the scope of this guidance."
- **What else it says.** The guidance is most relevant to banking organizations with over $30 billion in total assets. Non-compliance "will not result in supervisory criticism". The OCC release adds that the agencies "plan to issue in the near future a request for information" on banks' use of AI, including generative and agentic AI.
- **How to use it.** The fifteen-year-old standard for model validation is gone, and its replacement leaves generative AI outside its scope. Banks that use these models for financial analysis have no supervisory text that tells them how to test one. The paper offers a measurement for that space.
- **What not to say.** Do not write that regulators rescinded oversight of AI. Do not write that SR 26-2 calls for benchmarks. Before submission, check the Federal Register for the request for information. Secondary sources report it unpublished in late December 2026. If it has appeared, cite it and consider a comment letter.
- **Sources.** https://www.federalreserve.gov/supervisionreg/srletters/sr2602.htm and https://www.occ.gov/news-issuances/news-releases/2026/nr-occ-2026-29.html. Wayback snapshot `20261223211905`.

### Anchor 2. SEC Chief Accountant statement, 3 December 2026

- **What it is.** Chief Accountant Kurt Hohl's statement *Responsible Use of Super Intelligence in Financial Reporting: The Guiding Principles Still Hold*.
- **The sentences that matter.** "A human must always stand behind the numbers." The statement warns of outputs that "appear plausible and are accepted at face value despite being incorrect", and it says that "undue reliance on SI outputs and the underlying technology remains a human accountability failure". It lists alternatives to validating every output at run time, among them "testing of a sample of SI outputs, periodic performance testing, model-to-model comparisons".
- **How to use it.** This is the closest regulatory description of silent failure. Define SFR in the statement's own terms. Position the benchmark as one form of the sample testing, periodic testing and model comparison the statement lists.
- **What not to say.** A staff statement is not a rule and it endorses no product. The statement speaks of "Super Intelligence". Use the regulator's term once in quotation and then the paper's own term.
- **Source.** https://www.sec.gov/newsroom/speeches-statements/hohl-statement-responsible-use-of-super-intelligence-in-financial-reporting-the-guiding-principles-still-hold-120326. Wayback snapshot `20261223212135`.

### Anchor 3. PCAOB staff guidance, 17 December 2026

- **What it is.** *Insights for Auditors: Auditing Considerations Regarding Companies' Use of Super Intelligence in Financial Reporting.*
- **The sentences that matter.** "An output that appears plausible or is consistent with prior outputs is not, by itself, evidence that the output is accurate." The guidance defines automation bias as "a tendency to give undue weight to, or over-rely on, SI-generated outputs without sufficiently considering their relevance and reliability". It adds that "a review designed to cover every output may become less rigorous in practice if reviewers routinely accept outputs that appear plausible".
- **How to use it.** This supports the scoring design. Verified Accuracy requires a citation that checks, because plausibility is not evidence. It also supports the case for SFR. A reviewer who sees mostly right answers stops checking, so the rate of unflagged wrong answers is the number that governs review design.
- **What not to say.** Staff guidance does not amend PCAOB standards. Confirm section numbers against the PDF before quoting them.
- **Source.** https://pcaobus.org/news-events/news-releases/news-release-detail/pcaob-publishes-staff-guidance-for-auditors-regarding-companies--use-of-super-intelligence-in-financial-reporting. Wayback snapshot `20261223212326`.

### The claim the three support together

Within eight months the bank regulators set generative AI outside their model risk guidance, the SEC's Chief Accountant named plausible and wrong output as the risk, and the PCAOB staff told auditors that plausibility is not evidence. None of them supplied a measure. The paper supplies one. Keep the claim at that size.

## 2.6 Submission logistics

- **Order.** Post to SSRN and Zenodo on release day. Submit to arXiv the same day. arXiv announces the next business day.
- **arXiv.** Primary category `q-fin.GN`. Cross-list `cs.AI` and `cs.CL`. A first-time submitter to these categories needs an endorsement. Request it in Week 1, since it can take two weeks.
- **SSRN.** Submit to the Financial Economics Network and the Accounting Research Network. Pick eJournals on auditing, financial reporting and fintech. SSRN review takes several days, so the public date may trail the upload.
- **Identifiers.** Register an ORCID. Mint a Zenodo DOI for the dataset and code at the `v1.0` tag. Cite the DOI in the paper and put `CITATION.cff` in the repository.
- **Licences.** Paper under CC BY 4.0. Code under Apache 2.0 or MIT. Task files under CC BY 4.0 with the canary notice.
- **Pre-registration.** Before the Week 4 runs, commit the analysis plan to the repository and take a Wayback snapshot. It fixes the models, the metrics, the intervals and the exhibits before any result exists.
- **Authorship.** Sole author. Add a short statement on AI assistance in task mining and drafting, and name the human verifier in the acknowledgements with consent.

## 2.7 Editorial rules for the draft

- Short declarative sentences. Active verbs. One idea per sentence.
- No em-dashes. No colons or semicolons in body prose where a period works.
- Numbers carry units and dates. Every figure from a filing carries its accession number in a footnote or appendix.
- No claims about what regulators want. Quote them and stop.
- No adjectives that a number could replace.
- Banned words and phrases. Delve, landscape, robust, crucial, pivotal, seamless, leverage as a verb, unlock, game-changing, cutting-edge, "it is worth noting", "in today's world", "plays a key role", "sheds light on".

---

# Section 3. Contemporaneous EB-1A evidence-capture ledger

## 3.1 Purpose and limits

A petition filed in late 2027 or 2028 will rest on what happened in 2027 and on proof that it happened when claimed. Web pages change. Download counters reset. People change jobs. The record has to be made on the day of the event, by a routine simple enough to survive a busy week.

This protocol records facts. It does not decide what they prove. The parallel audit of AAO decisions governs how records map to the criteria in 8 C.F.R. § 204.5(h)(3), and counsel has the final word. The `criterion_mapped` field is provisional.

## 3.2 Six principles

1. **Capture on the day.** A record made at the time by a third-party archive is worth more than a reconstruction.
2. **Three copies.** A Wayback Machine snapshot, a second archive such as archive.today or perma.cc, and a local PDF with its SHA-256.
3. **Record independence honestly.** Note any prior tie between Robert and the third party. Note whether the event was solicited. An adjudicator weighs unsolicited recognition from strangers most heavily, and a false "independent" mark can sink a petition.
4. **Capture the selectivity on the same day.** A venue's circulation, rank or acceptance rate is evidence only with a dated source.
5. **Keep it private.** The ledger and captures live in a private, backed-up folder outside the public repository. They hold names and correspondence.
6. **Manufacture nothing.** No paid placements, no reciprocal citations, no drafted testimonials passed off as unsolicited. Record only what happened.

## 3.3 The tool

`tools/capture_evidence.py` runs one command per event. It saves the page bytes and their SHA-256, prints a PDF with headless Chrome, requests a fresh Wayback snapshot, and appends a row to `ledger.csv`.

```bash
export FINAUDIT_EVIDENCE_DIR=~/Private/finaudit-evidence

python3 tools/capture_evidence.py \
  --type press --url https://example.com/article \
  --title "Trade press article on FinAudit v1.0" \
  --event-date 2027-02-20 \
  --third-party "Jane Doe, staff reporter, Example Media" \
  --independent yes --solicited no \
  --criterion "iii published material" \
  --selectivity "1.2M monthly unique visitors" \
  --selectivity-source "Publisher media kit, captured same day as EV-20270220-002" \
  --notes "Reporter wrote to Robert after the SSRN posting. Email saved as PDF."
```

Three rows already exist. The three regulatory anchors were captured on 23 December 2026 and sit in `templates/evidence_ledger_seed.csv`. Copy that file to the private folder as the first rows of the live ledger.

## 3.4 Ledger template

| Field | What to record |
|---|---|
| `evidence_id` | `EV-YYYYMMDD-NNN`. Assigned by the tool |
| `event_type` | release, pull_request, model_submission, citation, docket, press, adoption, judging, talk, metrics, regulatory_anchor, other |
| `event_date` | The day the event happened |
| `captured_at_utc` | The moment of capture. Assigned by the tool |
| `title` | One line that a stranger would understand |
| `primary_url` | The canonical page |
| `wayback_url` | Snapshot URL returned by the Internet Archive |
| `second_archive_url` | archive.today or perma.cc link, added by hand |
| `raw_capture_path`, `raw_sha256` | Saved bytes and their hash |
| `pdf_path`, `pdf_sha256` | Printed page and its hash |
| `third_party` | Name, organisation and role |
| `third_party_independent` | yes, no, or n/a. "No" for any co-author, employer, client, friend or paid party |
| `solicited` | yes, no, or n/a |
| `criterion_mapped` | Provisional. Counsel decides |
| `selectivity_metric` | Circulation, rank, acceptance rate, assets supervised, user count. With its date |
| `selectivity_source` | Where the metric came from, and the `evidence_id` of its own capture |
| `corroboration_status` | none requested, requested, letter received, declined |
| `notes` | Context a reader will need in 2028 |

## 3.5 Checklists by event

### Every release (`v1.0`, `v1.1`, `v1.2` and patches)

- [ ] Tag signed with Robert's GPG or SSH key. Record the commit hash.
- [ ] GitHub release page captured. Zenodo DOI page captured.
- [ ] Gold commitments file captured, so the hash of each sealed answer has a third-party timestamp.
- [ ] Release notes captured with task counts added and retired.
- [ ] Repository front page captured with star, fork and watcher counts visible.
- [ ] Clone and view counts exported from the GitHub traffic API and saved as JSON.
- [ ] SSRN abstract page and arXiv abstract page captured on first appearance and at each revision.
- [ ] Package registry page captured if the harness ships as a package.
- [ ] `CITATION.cff`, licence and authorship statement present in the tagged tree.

### Every pull request or issue from an outside contributor

- [ ] PR or issue page captured at open and again at merge or close.
- [ ] Contributor's public profile captured. Note employer and role if public.
- [ ] Independence recorded. Did Robert know or ask this person?
- [ ] Nature of the contribution in one line. An erratum that changes a gold answer is stronger evidence of use than a typo fix.
- [ ] Entry added to `CONTRIBUTORS.md` and, for gold changes, to `ERRATA.md`.

### Every external model submission

- [ ] Submission email or form saved as PDF with full headers.
- [ ] Submitter's name, organisation, role and organisational domain recorded.
- [ ] Model name, version and date recorded. Hash of the predictions file recorded.
- [ ] Solicited or unsolicited recorded. Keep the outreach email if solicited.
- [ ] Scores returned recorded. Leaderboard row captured after publication.
- [ ] Written permission to name the organisation saved.
- [ ] Any public statement by the submitter about its score captured the day it appears.
- [ ] Submission counted in the weekly metrics row. The count of distinct outside organisations is a headline adoption figure.

### Every academic citation

- [ ] Citing paper's abstract page and PDF captured. Save the page that shows the citation and the reference entry.
- [ ] Venue, authors and affiliations recorded. Independence recorded for each author.
- [ ] Type of use recorded. A paper that runs the benchmark or adopts SFR is worth far more than a passing mention in related work.
- [ ] Venue selectivity captured from a dated source. Acceptance rate, ranking or impact measure.
- [ ] Google Scholar, Semantic Scholar and SSRN citation counts captured monthly.
- [ ] Alerts set on Google Scholar for the paper title and for the phrase "FinAudit-Benchmark".

### Every regulatory docket citation or comment

- [ ] Robert's own comment letters captured as filed, with the docket's receipt or posting page.
- [ ] Any citation of the benchmark by another commenter captured from the docket, with the commenter's identity.
- [ ] Any citation by an agency, standard setter or staff paper captured in full, with the page that names the work.
- [ ] Docket number, agency, document title and date recorded.
- [ ] Meeting requests, staff replies and invitations saved as PDF with headers.
- [ ] Dockets to watch. The interagency request for information on banks' use of AI that accompanies SR 26-2. PCAOB and SEC requests for comment that touch AI in reporting or audit. FINRA and CFTC notices on AI. IOSCO and FSB consultations.

### Every press mention

- [ ] Article captured on the day. Capture the print or PDF edition if one exists.
- [ ] Outlet, author, date and headline recorded. Note whether the piece is about Robert and the work or mentions them in passing.
- [ ] Outlet reach captured the same day from a dated source. Media kit, audited circulation or a traffic estimate.
- [ ] Solicited or unsolicited recorded. A piece that follows a press release is not disqualified, but the record must say so.
- [ ] Paid, sponsored and contributor-network pieces marked as such. Do not count them as published material.
- [ ] Syndicated copies logged under the original, not as new items.
- [ ] Podcast and video appearances logged with a saved copy and a transcript.

### Every adoption confirmation

- [ ] Public evidence first. A model card, vendor blog, risk framework, course syllabus or procurement document that names the benchmark.
- [ ] Private evidence next. An email from the user that states what they use it for, saved with headers.
- [ ] Letter request sent within 30 days while the contact remembers. The letter should come on letterhead and state who the writer is, how they came to the work, what they use it for, what it changed, and that they have no personal or financial tie to Robert.
- [ ] Writer's role and the organisation's scale captured from a dated source.
- [ ] `corroboration_status` updated as the request moves.

### Every judging or review invitation

- [ ] Invitation email saved with headers. Journal, conference, grant panel, or benchmark committee.
- [ ] Proof the review was completed. Confirmation email or reviewer record.
- [ ] Venue selectivity captured.

### Every talk or panel

- [ ] Invitation saved. Programme page captured before and after the event.
- [ ] Slides, recording and attendance figure saved.
- [ ] Invited or applied recorded.

### Weekly metrics snapshot (Friday, ten minutes)

- [ ] GitHub traffic API export. GitHub keeps 14 days, so a missed fortnight is lost for good.
- [ ] Stars, forks, watchers and dependent repositories.
- [ ] Package downloads where a package exists.
- [ ] SSRN abstract views, downloads and rank. arXiv has no public counters, so log citations instead.
- [ ] Zenodo views and downloads.
- [ ] Citation counts.
- [ ] Count of distinct outside organisations that have submitted a model, opened a PR or confirmed use.
- [ ] One `metrics` row in the ledger with the JSON saved beside it.

## 3.6 What a strong record looks like by late 2027

These are the figures an adjudicator can weigh. They are also targets for the year.

| Evidence | Why it carries weight | Captured by |
|---|---|---|
| Model developers or banks that submit to the leaderboard without being asked | Independent use by the field | Submission checklist |
| A regulator, standard setter or docket commenter that cites the work | Recognition by the bodies the work addresses | Docket checklist |
| Papers by strangers that run the benchmark or adopt SFR | Influence on other researchers' methods | Citation checklist |
| Coverage in major trade or national media about the work and its author | Published material about the person | Press checklist |
| Invitations to review, judge or speak | Standing among peers | Judging and talk checklists |
| Letters from independent users on letterhead | Corroboration that ties the rest together | Adoption checklist |
| Four dated releases with sealed commitments and public archives | Sustained work, not one paper | Release checklist |

## 3.7 Attribution hygiene

- **Publish under Robert's own name.** The public repository should sit under his personal GitHub account, with him as sole owner, and signed commits. This draft repository sits in an organisation namespace on an internal forge. Do not publish from there.
- **Check the employment agreement.** Confirm in writing that outside open-source and research work is his to own and publish. Do this before `v1.0`.
- **Use no employer resources.** Personal accounts, personal API keys, personal hardware, personal time. Keep the API invoices.
- **One identity everywhere.** The same name, ORCID and email on GitHub, SSRN, arXiv and Zenodo.
- **Disclose AI assistance.** State it in the paper and the repository. Undisclosed AI authorship is a risk to the petition and to the paper.
- **Monthly review.** On the first Monday of each month, read the ledger, chase open letter requests, and send counsel a one-page summary each quarter.

---

# Section 4. Six-week execution checklist and resource budget

Week 1 opens Monday 4 January 2027. The `v1.0` tag is set for Tuesday 9 February 2027, in Week 6. The lean path cuts the set to 60 tasks and stretches the calendar to eight weeks if Robert's hours run short.

## 4.1 Week by week

### Week 0 (28 December to 1 January). Optional head start, 3 hours

- [ ] Request arXiv endorsement for `q-fin.GN`.
- [ ] Register ORCID. Create the personal public repository, empty, with licence and `CITATION.cff`.
- [ ] Confirm outside-work terms with the employer in writing.
- [ ] Engage the second verifier. A CPA or CFA charterholder with filings experience, for 24 hours across Weeks 2 to 4.

### Week 1 (4 to 8 January). Foundation and triage, 20 hours

- [ ] Reconcile the task schema and metric definitions with the harness workstream. One schema, written down.
- [ ] Read all 60 candidates. Mark each keep, fix or drop.
- [ ] Re-derive by hand the gold for the first 20 keeps, from the filings, without reading the expected answer first.
- [ ] Mine 15 reserve candidates with the tools in this repository, including the first three answerable twins.
- [ ] Choose and disclose the three-model calibration panel.
- [ ] Set up the private evidence folder. Copy in the three seed rows.
- [ ] Draft and commit the pre-registered analysis plan.

### Week 2 (11 to 15 January). Authoring sprint one, 28 hours

- [ ] Re-derive gold for the remaining keeps. Write final questions, tolerances, anchors and decoys.
- [ ] Mine 15 more reserve candidates, including the remaining twins and at least 6 tasks Robert finds unaided.
- [ ] Second verifier begins. Works blind from question and filings, then compares with gold.
- [ ] First calibration pilot. Three panel models, one run, all candidates to date.
- [ ] Pin every document hash. Confirm every URL returns 200.
- [ ] **Gate G1 on Friday.**

### Week 3 (18 to 22 January). Authoring sprint two, 28 hours

- [ ] Fix or replace every task the verifier or the pilot flagged.
- [ ] Assign difficulty tiers from pilot results. Balance to the 14, 36 and 22 mix.
- [ ] Second calibration pilot on changed and new tasks.
- [ ] Write the scoring rubric and the jury prompts. Test the jury against 40 hand-marked responses.
- [ ] Adjudicate every verifier disagreement in writing.
- [ ] **Gate G2 on Friday.**

### Week 4 (25 to 29 January). Freeze and run, 14 hours

- [ ] Freeze `v1.0-rc1`. Generate salted commitments for every gold record and capture them.
- [ ] Run the closed-book probe on all models. Replace any task that two or more models answer without documents.
- [ ] Run the full pass. Eight models, three runs, closed-pack mode.
- [ ] Run the agentic subset. Twenty-four tasks, three models.
- [ ] Rerun two models in full to test reproducibility.
- [ ] Audit 10% of jury calls and every split call.
- [ ] Draft paper Sections 2, 3, 4 and 5 while the runs complete. They need no results.
- [ ] **Gate G3 on Friday.**

### Week 5 (1 to 5 February). Analysis and paper, 26 hours

- [ ] Build the five exhibits from the frozen results with a script that lives in the repository.
- [ ] Write Sections 1 and 6 to 12. Write the abstract last.
- [ ] Send the draft to two outside readers. One practitioner and one researcher. Ask each for the weakest claim.
- [ ] Prepare the public repository. Questions, harness, development set with gold, commitments, datasheet, canary. No sealed gold.
- [ ] Prepare release notes, a one-page summary and the leaderboard page.
- [ ] **Gate G4 on Friday.**

### Week 6 (8 to 12 February). Release and capture, 12 hours

- [ ] Monday. Final checks. All URLs live, all hashes match, clean-machine install of the harness.
- [ ] Tuesday. Tag `v1.0`. Mint the Zenodo DOI. Post to SSRN. Submit to arXiv.
- [ ] Tuesday. Run the release checklist in Section 3.5 in full.
- [ ] Wednesday to Friday. Outreach as set out by the press and adopter workstream. Log every reply.
- [ ] Friday. First weekly metrics snapshot. Set the `v1.1` mining calendar against FY2026 Form 10-K filing dates.
- [ ] **Gate G5 on Friday.**

## 4.2 Robert's hours

| Week | Hours | Main load |
|---|---:|---|
| 1 | 20 | Triage and first re-derivations |
| 2 | 28 | Gold authoring, reserve mining |
| 3 | 28 | Fixes, tiering, adjudication |
| 4 | 14 | Freeze, runs, jury audit, first paper sections |
| 5 | 26 | Exhibits and paper |
| 6 | 12 | Release and capture |
| **Total** | **128** | About 21 hours a week |

Gold authoring is the constraint. Allow 30 minutes per task for re-derivation and 15 for the final record. Each candidate already carries its quotes, its arithmetic and its decoy, so the work is checking and tightening. About 85 tasks including replacements come to 64 of the 76 hours in Weeks 1 to 3. That leaves little slack, which is why the second verifier and the reserve mining tools matter. After release, allow 25 to 30 hours per quarterly rotation and one hour a week for the ledger.

## 4.3 API budget

Costs were measured, not guessed. `tools/budget.py` fetched the filings behind all 60 candidates and counted tokens. The mean evidence pack is 181,000 tokens and the median is 138,000. Twenty-eight percent of packs exceed 200,000 tokens, where several vendors charge long-context rates. Registration statements drive the tail. Billing-weighted input averages 276,000 tokens per task run. Output is budgeted at 15,000 tokens per run to cover reasoning.

One full pass is 72 tasks by 3 runs, or 216 task runs per model.

| Model | Input $ per M | Output $ per M | One pass at list price | With prompt caching on runs 2 and 3 |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra | 8.00 | 40.00 | $606 | $344 |
| Claude Fable 5.2 | 8.00 | 40.00 | $606 | $336 |
| Claude Opus 5.6 | 4.00 | 20.00 | $303 | $172 |
| Muse Wonder 1.0 | 4.00 | 20.00 | $303 | $172 |
| Gemini 4 Neon | 3.00 | 15.00 | $227 | $129 |
| GPT-6.2 Sol | 2.00 | 10.00 | $152 | $86 |
| Grok 4.7 | 2.00 | 6.00 | $139 | $89 |
| DeepSeek V4.1 Flash | 0.30 | 1.20 | $22 | $12 |
| **Eight models** | | | **$2,358** | **$1,340** |

Prices are list prices from public trackers, retrieved 21 to 23 December 2026. Confirm each on the vendor's page before the Week 4 run and rerun the script.

| Line | Basis | List price |
|---|---|---:|
| Calibration pilots | 3 mid-priced panel models, 90 candidates, 2 rounds | $570 |
| Full pass | 8 models, 72 tasks, 3 runs | $2,358 |
| Reproducibility rerun | 2 models, one further pass | $380 |
| Closed-book probe | 8 models, 72 tasks, no documents | $30 |
| Agentic subset | 3 models, 24 tasks, about 600,000 input tokens per task | $340 |
| Judge jury | 3 judges on about 600 responses | $70 |
| **Subtotal** | | **$3,748** |
| Contingency at 25% | Reruns after a fix, price changes, longer outputs | $937 |
| **API ceiling** | | **$4,685** |

Expect to spend near $2,600 if prompt caching works on repeated packs. Six models in place of eight saves $290 to $610 on the full pass at list, depending on which two go. Keep at least one open-weights model and at least four labs.

| Other cost | Estimate |
|---|---:|
| Second verifier, 24 hours at $125 to $175 an hour | $3,000 to $4,200 |
| Archive service subscription, domain, incidentals | $150 |
| **All-in cash ceiling for v1.0** | **About $9,000** |

Each quarterly rotation costs about $1,300 to $2,400 in API spend for one full pass, plus a smaller verifier engagement for the new tasks.

## 4.4 Quality gates

A gate is a decision with a threshold. Miss a threshold and the fix is named. Do not tag `v1.0` with any gate open.

### G1. End of Week 2. Is the pool deep enough?

| Test | Go | If not |
|---|---|---|
| Candidates with author-derived gold | 50 or more | Extend authoring by one week |
| Reserve candidates mined | 30 | Keep mining into Week 3 |
| Exclusion screen | Zero breaches | Remove the issuer at once |
| Pilot VA, panel mean | Between 25% and 70% | Above 70%, harden or replace D1 tasks. Below 25%, audit for ambiguity |

### G2. End of Week 3. Is the set right?

| Test | Go | If not |
|---|---|---|
| Tasks passing author and verifier | 66 or more, toward 72 | Ship at 60 to 65 only if every other test passes |
| Verifier agreement with gold, first pass | 90% or more | Rewrite every disputed question |
| Verifier agreement after adjudication | 100% | Drop any task still in dispute |
| Tasks per category | 12 or more | Fill from reserve |
| Tasks per sector | 9 or more | Fill from reserve |
| Abstention families | No family above 3 tasks. Each family has a twin | Replace or add |
| Tasks mined by Robert unaided | 12 or more | Add before freeze |

### G3. End of Week 4. Do the results support a paper?

| Test | Go | If not |
|---|---|---|
| Frontier mean VA | Between 35% and 60% | Rebalance tiers from reserve and rerun changed tasks only |
| Best single model VA | 75% or below | Replace the easiest D1 tasks |
| Spread between best and worst model | 12 points of VA or 15 points of SFR | Report honestly. A tight field is a finding, but check for a ceiling or floor effect first |
| Wrong answers per model | 25 or more | Too few failures to estimate conditional SFR. Harden |
| Jury agreement with human audit | 95% or more, kappa 0.85 or more | Tighten the rubric. Move more grading into code |
| Rerun difference in VA | Within 4 points | Raise runs to five on unstable tasks |
| Closed-book correct, two or more models | Zero tasks in the frozen set | Replace and rerun |
| Documents | Every hash pinned. Every URL live | Fix before any result is quoted |

### G4. End of Week 5. Is the paper sound?

| Test | Go | If not |
|---|---|---|
| Every number in the paper | Traced to a script output | Remove or regenerate |
| Every regulatory quotation | Checked against the source and its archive | Correct or cut |
| Outside readers | Both have replied. Every factual objection answered | Hold the release |
| Limitations | AI-assisted mining, sample size and single-author gold all stated | Add |
| Public repository | Contains no sealed gold. Clean-machine install works | Fix |

### G5. End of Week 6. Is the release on the record?

| Test | Go | If not |
|---|---|---|
| Release checklist | Every box ticked, every row in the ledger | Capture the same day |
| Commitments | Captured by a third-party archive before results were public | If missed, say so in the release notes |
| DOI, SSRN and arXiv | All three live or in moderation with receipts saved | Chase |
| Errata channel | Issue template live. First reply time under 48 hours | Set up |

### No-go conditions

Any one of these stops the release.

- Fewer than 60 tasks pass G2.
- An excluded issuer or data source appears anywhere in the set.
- Verifier agreement stays below 100% after adjudication on any shipped task.
- Sealed gold has been exposed in a public commit. Rotate the exposed tasks before release.
- The employer has not confirmed that the work is Robert's to publish.

## 4.5 Decisions that need Robert

| Decision | Recommendation | Why it matters |
|---|---|---|
| Sealed gold or fully open | Sealed, with commitments and release on retirement | A fully open key is in training data within a quarter |
| Size | 72, with 60 as the floor | Statistical power against authoring hours |
| Evaluation roster | Eight models from at least four labs, one open-weights | Breadth for the paper and for outreach |
| Second verifier | Hire one | Single-author gold is the first objection a referee will raise |
| Public home | Personal GitHub account | Attribution for the paper and the petition |
| Release day | Tuesday 9 February 2027 | Ahead of most FY2026 Forms 10-K, which then feed `v1.1` |
| Paper title | Option 1, with "Plausible and Wrong" for press | Searchable and citable |

## Appendix A. Files and tools in this repository

| Path | Purpose |
|---|---|
| `data/finaudit_v1_edgar_universe.csv` | 30 companies, 60 candidates, one row per company |
| `data/universe/*.json` | The same records by sector with full evidence quotes |
| `docs/MINING_PROTOCOL.md` | Rules and record schema for mining a candidate |
| `tools/edgar.py` | SEC client with the declared User-Agent, a shared rate limiter and a disk cache |
| `tools/verify_universe.py` | Live verification of identity, filings, quotes and absences. Writes the CSV |
| `tools/audit_figures.py` | Grounds every figure in the cited filings and recomputes written sums |
| `tools/universe_stats.py` | The coverage tables in this document |
| `tools/budget.py` | Measured token counts and API cost by model |
| `tools/capture_evidence.py` | One-command evidence capture into the ledger |
| `templates/evidence_ledger_seed.csv` | The three regulatory anchors, captured 23 December 2026 |

To repeat the verification from a clean machine, run `python3 tools/verify_universe.py --final --csv out.csv`. It needs Python 3 and network access to sec.gov and nothing else.
