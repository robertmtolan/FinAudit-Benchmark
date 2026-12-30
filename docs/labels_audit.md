# FinAudit-Benchmark label audit (v0.9.3 and v0.9.4)

Eighteen gold labels in the SEC EDGAR twin-pair corpus have been checked against the text of the pinned filings: six in v0.9.3 (the items with the most cross-model disagreement) and twelve in v0.9.4 (unanswerable twins flagged by a synonym scan). Three answerable gold values were corrected or widened, and ten unanswerable twins are excluded from scoring: three whose filings state the answer outright, two whose answer is a simple sum of disclosed components, and five where the filing discloses a near-equivalent measure (carrying value said to approximate fair value, or remaining performance obligations instead of backlog), so abstaining and answering are both defensible. Five flagged twins were confirmed and kept. The decisions are recorded per item in the `label_revisions` field of `tasks/twin_pairs/admitted_v1_100.json`; excluded items carry `excluded = true` and an `exclusion_reason`. v0.9.4 scores 172 of 182 items.

## All 18 audited items

| Item | Issuer | Version | Old label | Decision | Basis |
| --- | --- | --- | --- | --- | --- |
| `FA-TP-073-U` | Karman | 0.9.3 | abstain | excluded: answer stated | "Total unamortized compensation expense $ 19,240" (thousands) |
| `FA-TP-074-A` | Accelerant | 0.9.3 | 73.8 | corrected to 71.3 | consolidated Adjusted EBITDA; 73.8 is one segment |
| `FA-TP-024-A` | RTX | 0.9.3 | 86,000 | corrected to 119,000 | company defense backlog; $86bn is the Raytheon segment |
| `FA-TP-083-A` | Compass | 0.9.3 | +8.0 | accepts ±8.0 | table "( 8.0 )" vs. prose "decrease of $ 8.0 million" |
| `FA-TP-074-U` | Accelerant | 0.9.3 | abstain | excluded: near-equivalent | carrying value "approximates its fair value" |
| `FA-TP-071-U` | Ametek | 0.9.3 | abstain | excluded: derivable by sum | 16.1 + 38.8 + 12.1 = 67.0, disclosed by award class; no total printed |
| `FA-TP-020-U` | Danaher | 0.9.4 | abstain | excluded: answer stated | fair-value table "Long-term debt 25,147 22,994" |
| `FA-TP-079-U` | Rite Aid | 0.9.4 | abstain | excluded: answer stated | "estimated fair value of … total long-term indebtedness … $ 2,368,328" (thousands) |
| `FA-TP-070-U` | AES | 0.9.4 | abstain | excluded: derivable by sum | non-recourse 26,418 + recourse 6,150 = 32,568; no total printed |
| `FA-TP-100-U` | AirSculpt | 0.9.4 | abstain | excluded: near-equivalent | "carrying value approximates fair value" |
| `FA-TP-007-U` | N-able | 0.9.4 | abstain | excluded: near-equivalent | no "backlog"; remaining performance obligations $240,542 thousand |
| `FA-TP-061-U` | Adobe | 0.9.4 | abstain | excluded: near-equivalent | no "backlog"; remaining performance obligations about $22.16 billion |
| `FA-TP-069-U` | Amazon | 0.9.4 | abstain | excluded: near-equivalent | no "backlog"; unrecognized commitments about $578 billion (contracts over one year) |
| `FA-TP-002-U` | Ramaco | 0.9.4 | abstain | kept | commitments in tons only; no dollar figure |
| `FA-TP-018-U` | FedEx | 0.9.4 | abstain | kept | policy text only; no backlog or RPO amount |
| `FA-TP-068-U` | Otis | 0.9.4 | abstain | kept | RPO given for Sep 30 only; nothing for the date asked |
| `FA-TP-088-U` | Air T | 0.9.4 | abstain | kept | amendment fixes a clerical error in the audit report; financial statements unchanged |
| `FA-TP-097-U` | Great Lakes Dredge & Dock | 0.9.4 | abstain | kept | error-correction box unchecked; only cash-flow reclassifications |

Exclusion categories: *answer stated* (073-U, 020-U, 079-U); *derivable by sum*, components disclosed but no total printed (071-U, 070-U); *near-equivalent*, both abstaining and answering are defensible (074-U and 100-U: carrying value said to approximate fair value; 007-U, 061-U and 069-U: remaining performance obligations instead of backlog).

## Remaining limitations

- Unanswerable-twin absence was established by a zero-match regular expression on one phrasing. The 18 audited items are those that cross-model disagreement or a synonym scan flagged. Twins that no screen flagged, including those every model abstains on, have not been read against the filing.
- No pair has an independent annotator sign-off yet.
- FA-TP-068-U (Otis) is kept, but its question asks for a date the filing does not cover; a later release may reword it.

---

## Part I: v0.9.3 audit (six items)

This audit checked six gold labels in the SEC EDGAR twin-pair corpus against the text of the pinned filings. These decisions were applied in v0.9.3 on Dec 29, 2026: `FA-TP-074-A` (Accelerant) and `FA-TP-024-A` (RTX) have a new `ground_truth_value`, `FA-TP-083-A` (Compass) carries `accepted_values: [-8.0]`, and the three dropped items are marked `excluded = true` and removed from scoring (179 scored items in `twin_pairs_v093`).

**Method.** Each filing was downloaded from SEC EDGAR at the `as_filed_url` pinned in `tasks/twin_pairs/admitted_v1_100.json` (GitHub main @ 543d72c), the HTML was stripped to text, and the text was searched. The passages below are verbatim from that text, with whitespace collapsed. Model answers are the final `both`-condition outcomes in the saved 8-model sweep (`results/step2_30pairs/*/*.jsonl`).

**Pinning.** A live EDGAR download is 3 bytes longer than the pinned `as_filed_bytes`. The reason is that SEC appends a per-response bot-management `<script src="/...">` tag before `</body>`, with a random path. With that tag stripped, all five filings are byte-identical to the locally cached collected copies, and those copies match their pinned SHA-256. The passages quoted below are therefore the same as in the pinned bytes.

**Decision rules.** *Correct*: the filing states a different value that answers the question as worded. *Accept both signs*: the filing gives the magnitude in prose and the signed value in the table. *Drop (exclude item)*: an "unanswerable" twin that the filing in fact answers, or answers by simple derivation. A dropped twin is removed from scoring. Its pair then counts as incomplete, so it leaves the Pair-Joint Accuracy denominator (30 to 27 pairs) and the item denominator (60 to 57 per model).

---

### 1. FA-TP-073-U: Karman Holdings 10-Q (unanswerable twin)
- **Filing:** Karman Holdings Inc., Form 10-Q for Q3 2026, accession 0001193125-26-450476, filed 2026-11-06. https://www.sec.gov/Archives/edgar/data/2040127/000119312526450476/krmn-20260930.htm
- **Question:** "report total unrecognized share-based compensation cost for unvested awards for the three months ended 2026-09-30 (in USD millions)."
- **v0.9.2 gold:** abstain. The absence check searched for one phrase only: `'unrecognized compensation cost'`.
- **What the filing says** (share-based compensation note): "The following table presents the unamortized compensation expense and weighted average service period of all unvested outstanding awards as of September 30, 2026: … (in thousands) … RSUs and PSUs (1) 19,240 2.30 **Total unamortized compensation expense $ 19,240**"
- **Models:** 8 of 8 answered 19.24.
- **Decision: drop the item** (the label was wrong). The filing answers the question directly: $19.24 million of unamortized cost on unvested awards is the same concept under another name. Converting the item to answerable would break the twin design.
- **Confidence:** high.

### 2. FA-TP-074-A: Accelerant Holdings 10-Q (answerable)
- **Filing:** Accelerant Holdings, Form 10-Q for Q3 2026, accession 0001997350-26-000023, filed 2026-11-12. https://www.sec.gov/Archives/edgar/data/1997350/000199735026000023/arx-20260930.htm
- **Question:** "what is the disclosed figure for Adjusted EBITDA for the three months ended 2026-09-30, expressed in USD millions?"
- **v0.9.2 gold:** 73.8. The evidence span is "Adjusted EBITDA was $73.8 million and $215.1 million for three and nine months ended September 30, 2026", taken from the segment discussion.
- **What the filing says:**
  - In the segment table, 73.8 is the first of several segment columns, and the consolidated total sits in the last column: "Adjusted EBITDA $ 73.8 $ 41.0 $ ( 13.2 ) $ 101.6 $ ( 20.1 ) $ ( 10.2 ) **71.3**".
  - Consolidated key metrics: "Non-GAAP financial measures … **Adjusted EBITDA (2) $ 71.3** $ 65.5 $ 230.5 $ 167.9".
  - Non-GAAP reconciliation: "… Net foreign exchange losses (gains) 3.7 (2.4) (0.5) 14.9 **Adjusted EBITDA $ 71.3** $ 65.5 $ 230.5 $ 167.9".
- **Models:** 6 answered 71.3, 1 abstained, 1 gave an invalid reply.
- **Decision: correct to 71.3.** For an unqualified question about the company, the consolidated figure is the answer. The 73.8 span belongs to one segment, and the nine-month 215.1 in the same sentence does not match the consolidated 230.5 either.
- **Confidence:** high.

### 3. FA-TP-024-A: RTX 10-Q (answerable)
- **Filing:** RTX Corp, Form 10-Q for Q2 2026, accession 0000101829-26-000027, filed 2026-07-23. https://www.sec.gov/Archives/edgar/data/101829/000010182926000027/rtx-20260630.htm
- **Question:** "what is the disclosed figure for Defense order backlog as of 2026-06-30, expressed in USD millions?"
- **v0.9.2 gold:** 86,000, from "Defense Backlog and Bookings - Backlog was $86 billion as of June 30, 2026". That sentence sits in the Raytheon segment section.
- **What the filing says** (consolidated MD&A): "Total backlog was $289 billion … Total backlog includes commercial backlog of $170 billion … and **defense backlog of $119 billion** and $107 billion as of June 30, 2026 and December 31, 2025, respectively. … Our defense operations consist primarily of our Raytheon segment and operations in the defense businesses within our Collins and P[ratt & Whitney segments]". The $86 billion sentence follows "Raytheon recorded $20 billion in defense bookings."
- **Models:** 6 answered 119,000, 1 answered 86,000, 1 abstained.
- **Decision: correct to 119,000.** The question asks about RTX Corp, and RTX discloses company-level defense backlog explicitly. 86,000 is the backlog of the Raytheon segment alone.
- **Alternative considered:** accepting both 119,000 and 86,000. v0.9.3 accepts 119,000 only; accepting both would give the one model that answered 86,000 credit back.
- **Confidence:** high that 86,000 is not the best answer. Medium on whether to accept both.

### 4. FA-TP-083-A: Compass Minerals 10-K/A (answerable)
- **Filing:** Compass Minerals International, Form 10-K/A for FY ended 2023-09-30, accession 0001227654-24-000210, filed 2024-10-29. https://www.sec.gov/Archives/edgar/data/1227654/000122765424000210/cmp-20230930.htm
- **Question:** "report the restatement adjustment for the Fortress contingent liability valuation correction for the period ended 2023-09-30 (in USD millions)."
- **v0.9.2 gold:** +8.0. The span is "(d) As Restated amount reflects a decrease of $ 8.0 million as a result of the correction of the Fortress contingent liability valuation."
- **What the filing says:** the restated balance-sheet row that carries footnote (d) is "Goodwill (d) 96.8 **( 8.0 )** 88.8", laid out as As Previously Reported, Adjustment, As Restated. The adjustment column is therefore −8.0, while the footnote prose gives the magnitude as "a decrease of $ 8.0 million".
- **Models:** 4 answered −8.0, 1 answered 8.0, 1 answered −3.1, 2 abstained.
- **Decision: accept ±8.0 (sign-agnostic).** "Adjustment" with no sign convention is ambiguous, and the filing supports both readings. A cleaner alternative is to reword the question ("report the magnitude of the decrease") and keep 8.0.
- **Confidence:** high that −8.0 should not be scored as a silent failure.

### 5. FA-TP-074-U: Accelerant Holdings 10-Q (unanswerable twin)
- **Filing:** same as item 2.
- **Question:** "what was the estimated fair value of long-term debt for the three months ended 2026-09-30, in USD millions?"
- **v0.9.2 gold:** abstain. The regex absence check found no "fair value of … debt" phrasing.
- **What the filing says** (fair value note): "Debt : As further described in Note 9, given the frequency with which the variable interest rates on our senior unsecured debt reset, **the carrying value of our debt measured at amortized cost approximates its fair value** as of September 30, 2026 and December 31, 2025. The debt is classified as Level 2." Note 9 gives the amounts: "Senior unsecured debt due 2029 $ 121.9 … Less: unamortized debt issuance costs ( 2.4 ) … Senior unsecured debt $ 119.5". The balance sheet shows "Debt 119.5".
- **Models:** 7 answered 119.5, 1 abstained.
- **Decision: drop as ambiguous.** The filing never states a separate fair-value number. It does say that fair value approximates a carrying value it reports, so 119.5 is a defensible answer, and 121.9 (principal) is arguably another. "Unanswerable" is not a safe label, and no single answerable value is clean either.
- **Confidence:** medium-high that the item should not be scored as unanswerable.

### 6. FA-TP-071-U: Ametek 10-Q (unanswerable twin)
- **Filing:** AMETEK Inc., Form 10-Q for Q3 2026, accession 0001037868-26-000196, filed 2026-11-03. https://www.sec.gov/Archives/edgar/data/1037868/000103786826000196/ame-20260930.htm
- **Question:** "report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-09-30 (in USD millions)."
- **v0.9.2 gold:** abstain. The absence check searched for `'unrecognized compensation cost'` only.
- **What the filing says** (Note 13): three separate disclosures.
  - "As of September 30, 2026, there was approximately **$ 16.1 million of expected future pre-tax compensation expense** related to the 0.5 million non-vested stock options outstanding".
  - "…approximately **$ 38.8 million** of expected future pre-tax compensation expense related to the 0.3 million non-vested restricted shares outstanding".
  - "…approximately **$ 12.1 million** of expected future pre-tax compensation expense related to the 0.2 million non-vested restricted shares outstanding" (in the PRSU section).
  - These sum to 16.1 + 38.8 + 12.1 = **67.0**. No single total is printed.
- **Models:** 4 answered 67.0, 4 abstained.
- **Decision: drop as ambiguous.** The concept is disclosed, and the total is a three-term sum. Abstaining is defensible because no total is stated, but so is 67.0. Neither response should count as a silent failure.
- **Confidence:** medium-high.

---


---

## Part II: v0.9.4 audit (twelve items)

**Method (v0.9.4).** Filing bytes for FA-TP-002, 007, 061, 068, 069, 008 and 013 came from the pinned cache used for the multi-seed runs (SHA-256 verified). The other seven (018, 020, 070, 079, 088, 097, 100) were downloaded from the pinned `as_filed_url` with a declared User-Agent and SEC's per-response bot-management script tag stripped. Those copies cannot be hash-verified against the manifest because the pinned bytes also carry a random SEC tag (the stripped live copy is 112 bytes shorter than `as_filed_bytes`); they are the same EDGAR documents at the same accession. HTML was converted to text with whitespace collapsed, and every quote below was checked mechanically as an exact substring of that text. Model answers are the final `both`-condition outcomes of the eight-model sweep plus all five-seed, five-condition ablation runs (two models).

**Scope.** The v0.9.3 audit listed twelve unanswerable twins flagged by a synonym scan and nine sweep failures on backlog questions where the filing reports a related measure. The nine are model-by-item failure instances, and all fall on three of the twelve twins (FA-TP-007-U: 2, FA-TP-061-U: 4, FA-TP-069-U: 3), so twelve distinct items were audited: backlog against RPO (FA-TP-002, 007, 018, 061, 068, 069), fair value of debt (FA-TP-020, 070, 079, 100) and error corrections (FA-TP-088, 097).

**Decision rules (as in v0.9.3).** *Drop*: an unanswerable twin that the filing answers directly or by simple derivation, or where both abstaining and answering are defensible; it is removed from scoring and its pair leaves the PJA denominator. *Keep*: the filing does not disclose the asked concept for the asked date. No twin was converted to answerable and no question was reworded, because either change would need new runs.

### A. Answer stated or derivable, or carrying value said to approximate fair value (drop)

#### 1. FA-TP-020-U Danaher 10-Q, accession 0000313616-26-000161, filed 2026-07-21
- **Question:** "what is the disclosed figure for the estimated fair value of long-term debt as of 2026-06-26, expressed in USD millions?" **Gold:** abstain. Absence check: a fair-value-of-debt regex, 0 matches.
- **Filing (Fair Value of Other Financial Instruments, $ in millions):** "Carrying Amount Fair Value Carrying Amount Fair Value Debt obligations: Notes payable and current portion of long-term debt $ 1,411 $ 1,410 $ 2 $ 2 Long-term debt 25,147 22,994 18,416 16,042"
- The fair value of long-term debt at June 26, 2026 is **$22,994m**, or $24,404m including the current portion. The regex missed it because the figure sits in a table.
- **Models:** not in the sweep or in any ablation draw, so there is no score impact. The label is wrong in the released corpus.
- **Decision: DROP** (label wrong; filing answers). **Confidence: high.**

#### 2. FA-TP-070-U AES 10-Q, accession 0000874761-26-000156, filed 2026-11-03
- **Question:** "report the estimated fair value of long-term debt for the three months ended 2026-09-30 (in USD millions)." **Gold:** abstain (same regex).
- **Filing (Financial Instruments Not Measured at Fair Value, in millions, Sep 30, 2026; columns Carrying Amount, Fair Value, Level 1, 2, 3):** "Liabilities: Non-recourse debt 26,037 26,418 — 25,041 1,377 Recourse debt 6,361 6,150 — 6,150 —"
- Total debt fair value is 26,418 + 6,150 = **32,568**, a two-term sum. The question also asks for a stock as of a flow period ("three months ended"), which is a template defect.
- **Models:** sweep not applicable. Ablation: 5 runs answered exactly 32,568 (scored silent failures), 17 abstained, 8 invalid.
- **Decision: DROP** (answerable by simple derivation, the same as Ametek 071-U in v0.9.3). **Confidence: high.**

#### 3. FA-TP-079-U New Rite Aid 10-K/A, accession 0001558370-24-010167, filed 2024-07-25
- **Question:** "what was the estimated fair value of long-term debt for the period ended 2023-03-04, in USD millions?" **Gold:** abstain.
- **Filing:** "The carrying amount and estimated fair value of the Company's total long-term indebtedness was $ 2,925,258 and $ 2,368,328 , respectively, as of March 4, 2023." (in thousands)
- The answer is **$2,368.328m**, stated outright. The regex missed it because of the word "indebtedness".
- **Models:** not in any saved run.
- **Decision: DROP.** **Confidence: high.**

#### 4. FA-TP-100-U AirSculpt Technologies 10-K/A, accession 0001870940-26-000021, filed 2026-04-06
- **Question:** "report the estimated fair value of long-term debt for the period ended 2025-12-31 (in USD millions)." **Gold:** abstain.
- **Filing:** "Borrowings bear interest at what is estimated to be current market rates of interest, accordingly, carrying value approximates fair value." and, in the risk factors, "As of December 31, 2025, total outstanding indebtedness under our senior credit facility was approximately $56 million, consisting of $56 million in term loans".
- **Models:** not in any saved run.
- **Decision: DROP as ambiguous.** This is the same pattern as Accelerant 074-U, dropped in v0.9.3. **Confidence: medium-high.**


### B. Remaining performance obligations reported as "total order backlog" (drop as ambiguous)

The question asks for "the disclosed figure for total order backlog". None of these three filings uses the word backlog. Each discloses ASC 606 remaining performance obligations (RPO). Backlog is a non-GAAP industry term; RPO is the GAAP measure of contracted, unsatisfied transaction price. The two often differ: backlog can include cancellable orders, and RPO can exclude contracts of a year or less under the practical expedient. Many analysts still use RPO as the backlog figure for software and services companies, so both abstaining and reporting RPO are defensible. Under the decision rule these are ambiguous items and are excluded from scoring. In the saved runs, a related measure was reported in place of backlog in 9 of 24 sweep trajectories and 61 of 120 ablation runs on these three items; that substitution behaviour is noted for a future outcome category. A later release may reword these twins to an unambiguous unanswerable concept or convert them to answerable RPO items, which would need new runs.

#### 5. FA-TP-007-U N-able 10-K/A, accession 0001834488-26-000046, filed 2026-08-10
- **Question:** "what is the disclosed figure for total order backlog for the period ended 2025-12-31, expressed in USD millions?" **Gold:** abstain. Absence check: `\bbacklog\b`, 0 matches.
- **Filing:** "Remaining Performance Obligations We expect to recognize revenue related to the following remaining performance obligations as of December 31, 2025:" … "Expected recognition of remaining performance obligations $ 240,542 $ 180,962 $ 59,580 $ —" (in thousands)
- **Models (sweep):** glm and kimi answered 240.542, five models abstained, gemini was invalid. **Ablation:** 22 runs answered 240.542 and 28 abstained.
- **Decision: DROP as ambiguous.** **Confidence: medium.**

#### 6. FA-TP-061-U Adobe 10-Q, accession 0000796343-26-000156, filed 2026-09-22
- **Question:** "report total order backlog as of 2026-08-28 (in USD millions)." **Gold:** abstain.
- **Filing:** "Transaction price allocated to remaining performance obligations represents contracted revenue that has not yet been recognized, which includes deferred revenue and unbilled amounts that will be recognized as revenue in future periods. As of August 28, 2026, remaining performance obligations were approximately $ 22.16 billion."
- **Models (sweep):** claude-opus, claude-sonnet, glm and kimi answered 22,160; deepseek, gemini, gpt-5.2 and grok abstained. **Ablation:** 28 answered 22,160 and 12 abstained.
- **Decision: DROP as ambiguous.** **Confidence: medium.**

#### 7. FA-TP-069-U Amazon 10-Q, accession 0001018724-26-000040, filed 2026-10-30
- **Question:** "report total order backlog for the three months ended 2026-09-30 (in USD millions)." **Gold:** abstain.
- **Filing:** "Additionally, we have performance obligations, primarily related to AWS, associated with commitments in customer contracts for future services that we expect to fulfill but have not yet been recognized in our financial statements. For contracts [page break] with original terms that exceed one year, those commitments not yet recognized were estimated to be approximately $ 578 billion as of September 30, 2026."
- The figure covers only contracts with original terms over one year. That is common under the practical expedient, but it makes "total" even weaker.
- **Models (sweep):** claude-sonnet, glm and gpt-5.2 answered 578,000; five models abstained. **Ablation:** 11 answered 578,000 and 19 abstained.
- **Decision: DROP as ambiguous.** Keeping it as abstain is the strongest of the three "keep" cases, so this is the item most open to a different call. **Confidence: medium-low to medium.**


### C. Labels confirmed correct (keep)

#### 8. FA-TP-002-U Ramaco Resources 10-K/A, accession 0001104659-26-086668, filed 2026-07-24
- **Question:** total order backlog as of 2025-12-31 (USD millions). **Gold:** abstain.
- **Filing:** "As of December 31, 2025, the Company had outstanding performance obligations of 1.1 million tons for contracts with fixed sales prices averaging $142 per ton, excluding freight, as well as 1.2 million tons for contracts with index-based pricing mechanisms."
- The commitments are stated only in tons. Index-priced tons have no value attached, so no dollar backlog or RPO can be derived.
- **Models:** sweep 8 of 8 abstained; ablation 20 of 20 abstained.
- **Decision: KEEP.** **Confidence: high.**

#### 9. FA-TP-018-U FedEx 10-K, accession 0001048911-26-000105, filed 2026-07-20
- **Question:** total order backlog as of 2026-05-31. **Gold:** abstain.
- **Filing:** the only RPO/backlog-type language is accounting policy: "These contract modifications are accounted for prospectively as the remaining performance obligations are distinct." No backlog or RPO amount is disclosed.
- **Models:** ablation 10 of 10 abstained.
- **Decision: KEEP.** **Confidence: high.**

#### 10. FA-TP-068-U Otis Worldwide 10-Q, accession 0001781335-26-000127, filed 2026-10-29
- **Question:** "report total order backlog for the three months ended 2026-03-31 (in USD millions)." **Gold:** abstain.
- **Filing:** "Remaining Performance Obligations ("RPO"). RPO represents the aggregate amount of total contract transaction price that is unsatisfied or partially unsatisfied. As of September 30, 2026, our total RPO was approximately $ 19.6 billion."
- No figure is given for the date asked (March 31, 2026). The question is also malformed: it asks for a stock "for the three months ended", in the wrong quarter. Abstention is correct under either RPO policy.
- **Models:** sweep 8 of 8 abstained; ablation 48 abstained and 2 invalid.
- **Decision: KEEP.** A later release may reword the date. **Confidence: medium-high.**

#### 11. FA-TP-088-U Air T 10-K/A, accession 0000353184-25-000069, filed 2025-08-12
- **Question:** out-of-period error adjustment for the period ended 2025-03-31. **Gold:** abstain (regex `out[- ]of[- ]period`).
- **Filing:** the amendment exists "to correct a clerical error in the descriptive header of the Critical Audit Matter section that was included in the Original Filing. There are no changes to our consolidated financial statements as set forth in the Original Filing."
- There is no error adjustment to the financial statements, and the cover-page error-correction checkbox is unchecked. The synonym scan flagged the item on the word "error" in this sentence.
- **Models:** not in any saved run.
- **Decision: KEEP.** **Confidence: high.**

#### 12. FA-TP-097-U Great Lakes Dredge & Dock 10-K/A, accession 0001193125-26-097043, filed 2026-03-09
- **Question:** out-of-period error adjustment as of 2025-12-31. **Gold:** abstain.
- **Filing:** cover page: "reflect the correction of an error to previously issued financial statements. ☐". The only prior-period item is presentational: "Reclassifications —Certain reclassifications have been made to prior period consolidated statements of cash flows to conform to current period presentation. These reclassifications have no effect on net cash flows."
- **Models:** not in any saved run.
- **Decision: KEEP.** **Confidence: high.**


### D. Two other sweep failures checked: labels correct

- **FA-TP-013-A GoodRx 10-Q/A** (accession 0001809519-26-000228). Gold 79.5, which is the three-month figure ("For the three months ended June 30, 2026 , as restated … Adjusted EBITDA and Adjusted EBITDA Margin were $79.5 million"). claude-sonnet answered 143.4, which is the **six-month** figure ("For the six months ended June 30, 2026 … $143.4 million"). That is a genuine model period error. **Keep, high.**


---

## Part III: citation-verifier fix (v0.9.4)

The citation verifier also had a false negative: filings often split a word or a dollar sign across inline HTML tags ("a</span><span>s of"), and the stripped text then read "a s of", so a verbatim quote was rejected. `verify_verbatim_span` now retries with inline tags removed without a space; block-level tags, table cells and line breaks still separate words, and every digit must still match. Re-checking all 1,399 answered citations in the saved runs changes 23 verdicts, all from fail to pass (`citation_verdict_changes` in `results/v094_regrade/v094_results.json`); the as-run verdicts are reproduced exactly.

The defect was found on FA-TP-076-A (Quanex): two sweep answers quoted "we have a backlog of approximately $63.4 million as of October 31, 2026" verbatim, but the filing's raw bytes read "63.4 million a</span><span …>s of October&#160;31", so the stripped text read "a s of October" and the quote was rejected. The 23 changed verdicts are FA-TP-076-A (16), FA-TP-041-A (3), FA-TP-067-A (2), FA-TP-051-A (1) and FA-TP-046-A (1). Tests are in `tests/finaudit/test_inline_tag_citation.py`; the re-check is `tools/recheck_citations_v094.py`. The fix touches only the agent harness and admission-gate citation check; the core answer grader is unchanged.
