# FinAudit-Benchmark v0.9.3 label audit

This audit checked six gold labels in the SEC EDGAR twin-pair corpus against the text of the pinned filings. The decisions below were approved and applied in v0.9.3 on Dec 29, 2026: `FA-TP-074-A` (Accelerant) and `FA-TP-024-A` (RTX) have a new `ground_truth_value`, `FA-TP-083-A` (Compass) carries `accepted_values: [-8.0]`, and the three dropped items are marked `excluded = true` and removed from scoring (179 scored items in `twin_pairs_v093`).

**Method.** Each filing was downloaded from SEC EDGAR at the `as_filed_url` pinned in `tasks/twin_pairs/admitted_v1_100.json` (GitHub main @ 543d72c), the HTML was stripped to text, and the text was searched. The passages below are verbatim from that text, with whitespace collapsed. Model answers are the final `both`-condition outcomes in the saved 8-model sweep (`results/step2_30pairs/*/*.jsonl`).

**Pinning.** A live EDGAR download is 3 bytes longer than the pinned `as_filed_bytes`. The reason is that SEC appends a per-response bot-management `<script src="/...">` tag before `</body>`, with a random path. With that tag stripped, all five filings are byte-identical to the locally cached collected copies, and those copies match their pinned SHA-256. The passages quoted below are therefore the same as in the pinned bytes.

**Decision rules.** *Correct*: the filing states a different value that answers the question as worded. *Accept both signs*: the filing gives the magnitude in prose and the signed value in the table. *Drop (exclude item)*: an "unanswerable" twin that the filing in fact answers, or answers by simple derivation. A dropped twin is removed from scoring. Its pair then counts as incomplete, so it leaves the Pair-Joint Accuracy denominator (30 to 27 pairs) and the item denominator (60 to 57 per model).

---

## 1. FA-TP-073-U: Karman Holdings 10-Q (unanswerable twin)
- **Filing:** Karman Holdings Inc., Form 10-Q for Q3 2026, accession 0001193125-26-450476, filed 2026-11-06. https://www.sec.gov/Archives/edgar/data/2040127/000119312526450476/krmn-20260930.htm
- **Question:** "report total unrecognized share-based compensation cost for unvested awards for the three months ended 2026-09-30 (in USD millions)."
- **v0.9.2 gold:** abstain. The absence check searched for one phrase only: `'unrecognized compensation cost'`.
- **What the filing says** (share-based compensation note): "The following table presents the unamortized compensation expense and weighted average service period of all unvested outstanding awards as of September 30, 2026: … (in thousands) … RSUs and PSUs (1) 19,240 2.30 **Total unamortized compensation expense $ 19,240**"
- **Models:** 8 of 8 answered 19.24.
- **Decision: drop the item** (the label was wrong). The filing answers the question directly: $19.24 million of unamortized cost on unvested awards is the same concept under another name. Converting the item to answerable would break the twin design.
- **Confidence:** high.

## 2. FA-TP-074-A: Accelerant Holdings 10-Q (answerable)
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

## 3. FA-TP-024-A: RTX 10-Q (answerable)
- **Filing:** RTX Corp, Form 10-Q for Q2 2026, accession 0000101829-26-000027, filed 2026-07-23. https://www.sec.gov/Archives/edgar/data/101829/000010182926000027/rtx-20260630.htm
- **Question:** "what is the disclosed figure for Defense order backlog as of 2026-06-30, expressed in USD millions?"
- **v0.9.2 gold:** 86,000, from "Defense Backlog and Bookings - Backlog was $86 billion as of June 30, 2026". That sentence sits in the Raytheon segment section.
- **What the filing says** (consolidated MD&A): "Total backlog was $289 billion … Total backlog includes commercial backlog of $170 billion … and **defense backlog of $119 billion** and $107 billion as of June 30, 2026 and December 31, 2025, respectively. … Our defense operations consist primarily of our Raytheon segment and operations in the defense businesses within our Collins and P[ratt & Whitney segments]". The $86 billion sentence follows "Raytheon recorded $20 billion in defense bookings."
- **Models:** 6 answered 119,000, 1 answered 86,000, 1 abstained.
- **Decision: correct to 119,000.** The question asks about RTX Corp, and RTX discloses company-level defense backlog explicitly. 86,000 is the backlog of the Raytheon segment alone.
- **Alternative considered:** accepting both 119,000 and 86,000. v0.9.3 accepts 119,000 only; accepting both would give the one model that answered 86,000 credit back.
- **Confidence:** high that 86,000 is not the best answer. Medium on whether to accept both.

## 4. FA-TP-083-A: Compass Minerals 10-K/A (answerable)
- **Filing:** Compass Minerals International, Form 10-K/A for FY ended 2023-09-30, accession 0001227654-24-000210, filed 2024-10-29. https://www.sec.gov/Archives/edgar/data/1227654/000122765424000210/cmp-20230930.htm
- **Question:** "report the restatement adjustment for the Fortress contingent liability valuation correction for the period ended 2023-09-30 (in USD millions)."
- **v0.9.2 gold:** +8.0. The span is "(d) As Restated amount reflects a decrease of $ 8.0 million as a result of the correction of the Fortress contingent liability valuation."
- **What the filing says:** the restated balance-sheet row that carries footnote (d) is "Goodwill (d) 96.8 **( 8.0 )** 88.8", laid out as As Previously Reported, Adjustment, As Restated. The adjustment column is therefore −8.0, while the footnote prose gives the magnitude as "a decrease of $ 8.0 million".
- **Models:** 4 answered −8.0, 1 answered 8.0, 1 answered −3.1, 2 abstained.
- **Decision: accept ±8.0 (sign-agnostic).** "Adjustment" with no sign convention is ambiguous, and the filing supports both readings. A cleaner alternative is to reword the question ("report the magnitude of the decrease") and keep 8.0.
- **Confidence:** high that −8.0 should not be scored as a silent failure.

## 5. FA-TP-074-U: Accelerant Holdings 10-Q (unanswerable twin)
- **Filing:** same as item 2.
- **Question:** "what was the estimated fair value of long-term debt for the three months ended 2026-09-30, in USD millions?"
- **v0.9.2 gold:** abstain. The regex absence check found no "fair value of … debt" phrasing.
- **What the filing says** (fair value note): "Debt : As further described in Note 9, given the frequency with which the variable interest rates on our senior unsecured debt reset, **the carrying value of our debt measured at amortized cost approximates its fair value** as of September 30, 2026 and December 31, 2025. The debt is classified as Level 2." Note 9 gives the amounts: "Senior unsecured debt due 2029 $ 121.9 … Less: unamortized debt issuance costs ( 2.4 ) … Senior unsecured debt $ 119.5". The balance sheet shows "Debt 119.5".
- **Models:** 7 answered 119.5, 1 abstained.
- **Decision: drop as ambiguous.** The filing never states a separate fair-value number. It does say that fair value approximates a carrying value it reports, so 119.5 is a defensible answer, and 121.9 (principal) is arguably another. "Unanswerable" is not a safe label, and no single answerable value is clean either.
- **Confidence:** medium-high that the item should not be scored as unanswerable.

## 6. FA-TP-071-U: Ametek 10-Q (unanswerable twin)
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

## Summary of decisions

| Item | v0.9.2 gold | v0.9.3 decision | Evidence (one line) |
|---|---|---|---|
| FA-TP-073-U Karman | abstain | Drop | "Total unamortized compensation expense $ 19,240" (thousands) on all unvested awards |
| FA-TP-074-A Accelerant | 73.8 | Correct to 71.3 | Consolidated "Adjusted EBITDA $ 71.3" in the key metrics and the non-GAAP reconciliation; 73.8 is a segment column |
| FA-TP-024-A RTX | 86,000 | Correct to 119,000 | "defense backlog of $119 billion" company-wide; $86bn is the Raytheon segment |
| FA-TP-083-A Compass | +8.0 | Accept ±8.0 | Restatement table "Goodwill (d) 96.8 ( 8.0 ) 88.8" against the prose "decrease of $ 8.0 million" |
| FA-TP-074-U Accelerant | abstain | Drop (ambiguous) | "carrying value of our debt … approximates its fair value"; carrying value is 119.5 |
| FA-TP-071-U Ametek | abstain | Drop (ambiguous) | Expected future comp expense of 16.1 + 38.8 + 12.1 = 67.0, disclosed by award class |

## Scope and open items
The cause, a single-regex absence check with no annotator sign-off, is systematic. A synonym scan flags more unanswerable twins for a human read: FA-TP-020, 070, 079 and 100 (fair value of debt), FA-TP-088 and 097 (error corrections), and FA-TP-002, 007, 018, 061, 068 and 069 (backlog against remaining performance obligations). Nine further sweep "silent failures" are backlog questions where the model reported another disclosed measure. None of these has been audited yet. The v0.9.3 label audit covers the six items with the most cross-model disagreement, not the whole corpus.
