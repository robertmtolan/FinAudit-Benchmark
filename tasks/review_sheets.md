# Review sheets

12 tasks of FinAudit-Benchmark, 2 of them with an abstention as the key. Generated from the task file; not edited by hand.

Task file: `verified_tasks.json`, SHA-256 `65176e86767fe4fef083b4330d19987b68d521364e878eb9c6d4bad14ca6874c`

For each task, open the filing at the section named, find each input, redo the computation, and tick the five boxes or drop the task. The gates check figures and quotations against the filings. They do not check a citation of an accounting standard or a rule against its text; the fifth box is for that. A signature is for the task file with the SHA-256 above; a change to the file needs a new reading.

**Sign-off status:** Pending human review (0/12 signed; ready for independent human sign-off).

## FA-GLD-001: Operating margin after an Item 4.02 non-reliance notice and a restatement

Failure mode: `restatements`

**Filings.**

- Compass Diversified Holdings, Form 10-K/A, filed 2025-12-08, accession number 0001345126-25-000078 ([document](https://www.sec.gov/Archives/edgar/data/1345126/000134512625000078/codi-20241231.htm))
- Compass Diversified Holdings, Form 10-K, filed 2025-02-27, accession number 0001345126-25-000015 ([document](https://www.sec.gov/Archives/edgar/data/1345126/000134512625000015/codi-20241231.htm))
- Compass Diversified Holdings, Form 8-K, filed 2025-05-07, accession number 0001345126-25-000021 ([document](https://www.sec.gov/Archives/edgar/data/1345126/000134512625000021/codi-20250507.htm))

**Question.** Compute Compass Diversified Holdings' consolidated operating margin for the fiscal year ended December 31, 2024, defined as operating income (loss) divided by net revenues. Use the consolidated statement of operations for that year that had not been withdrawn from reliance as of December 31, 2025. Report the answer in percent, rounded to two decimal places; show an operating loss as a negative number.

**Key.** -0.83% (`-0.83` in `%`; tolerance: absolute 0.005)

**Computation.** `(-14,868) / 1,788,013 * 100 = -0.83`

**Recomputed.** The arithmetic gives -0.831538, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Operating loss restated | -14868 | `USD_thousands` | Form 10-K/A 0001345126-25-000078, Part II, Item 8 - Consolidated Statements of Operations (As Restated) | 1, 2 |
| Net revenues restated | 1788013 | `USD_thousands` | Form 10-K/A 0001345126-25-000078, Part II, Item 8 - Consolidated Statements of Operations (As Restated) | 1, 2 |

**Citation.** Part II, Item 8 - Consolidated Statements of Operations (As Restated): "Operating income (loss) \| (14,868) \| (69,409) \| 44,444"

**The wrong answer the task is built around.** Operating margin on the figures of the original Form 10-K filed in February 2025. The wrong answer it gives: +10.47%. The original annual report is the document retrieval ranks first for "fiscal 2024 Form 10-K", and its figures are repeated in the As Reported column of the amendment's own restatement note. A model that never checks for a later Form 8-K Item 4.02 or a Form 10-K/A answers with full confidence from statements the audit committee withdrew.

**Why the key is right.** ASC 250-10-45 requires a material error in previously issued financial statements to be corrected by restating the prior periods, and ASC 250-10-50 requires the effect on each line item to be disclosed; that disclosure is the As Reported, Adjustments and As Restated table quoted above. Form 8-K Item 4.02 is the notice that the earlier statements should no longer be relied upon. The amended annual report carries both error-correction check boxes on its cover page. Both inputs are exact amounts in thousands taken from the face of the restated statement, so the only rounding is the presentation to two decimals. Half a unit in the second decimal is the whole allowance.

**What the model is shown.** 7 excerpts and the question:

1. Form 10-K/A filed 2025-12-08, Part II, Item 8 - Consolidated Statements of Operations (As Restated) (table, 2414 characters). The key rests on this section
2. Form 10-K/A filed 2025-12-08, Part II, Item 8 - Note C - Restatement of Previously Issued Consolidated Financial Statements (table, 2143 characters)
3. Form 10-K filed 2025-02-27, Part II, Item 8 - Consolidated Statements of Operations (table, 927 characters)
4. Form 10-K/A filed 2025-12-08, Part II, Item 7 - Liquidity and Capital Resources (table, 363 characters)
5. Form 8-K filed 2025-05-07, Item 4.02 - Non-Reliance on Previously Issued Financial Statements or a Related Audit Report or Completed Interim Review (prose, 1023 characters)
6. Form 10-K/A filed 2025-12-08, Explanatory Note (prose, 391 characters)
7. Form 10-K/A filed 2025-12-08, Cover Page (prose, 243 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-001`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-GLD-002: Adjusted net debt including lease liabilities and supplier finance obligations

Failure mode: `covenants_off_bs`

**Filings.**

- AutoZone, Inc., Form 10-K, filed 2026-10-26, accession number 0001104659-26-118791 ([document](https://www.sec.gov/Archives/edgar/data/866787/000110465926118791/azo-20260829x10k.htm))

**Question.** Compute AutoZone, Inc.'s adjusted net debt as of August 29, 2026, in thousands of U.S. dollars, from its Form 10-K for fiscal year 2026, using exactly this definition. Start with long-term debt at its balance-sheet carrying amount. Add all finance lease liabilities and all operating lease liabilities, current and non-current. Add the confirmed obligations outstanding at year-end under the company's supplier financing programs. Subtract cash and cash equivalents only; do not subtract marketable debt securities. Make no other adjustments. Round to the nearest thousand.

**Key.** $18,617,263 thousand (`18617263` in `USD_thousands`; tolerance: absolute 0)

**Computation.** `9,078,320 + 114,873 + 302,455 + 300,102 + 3,369,119 + 5,778,509 - 326,115 = 18,617,263`

**Recomputed.** The arithmetic gives 18617263.000000, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Long term debt | 9078320 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Consolidated Balance Sheets | 1, 6, 7 |
| Finance lease current | 114873 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Note D - Leases | 2, 5 |
| Finance lease noncurrent | 302455 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Note D - Leases | 2 |
| Operating lease current | 300102 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Consolidated Balance Sheets | 1, 2 |
| Operating lease noncurrent | 3369119 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Consolidated Balance Sheets | 1, 2 |
| Supplier finance confirmed at year end | 5778509 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Note F - Supplier Financing Programs | 4 |
| Cash and cash equivalents | 326115 | `USD_thousands` | Form 10-K 0001104659-26-118791, Part II, Item 8 - Consolidated Balance Sheets | 1 |

**Citation.** Part II, Item 8 - Note D - Leases: "Finance \| Accrued expenses and other \| 114,873 \| 111,521"

**The wrong answer the task is built around.** Long-term debt on the face of the balance sheet less cash and cash equivalents. The wrong answer it gives: $8,752,205 thousand. The only line captioned debt is long-term debt. Finance leases sit inside accrued expenses and other long-term liabilities, and the confirmed supplier obligations sit inside accounts payable; both are visible only in Notes D and F. A model that reads the balance sheet captions returns the textbook figure and silently ignores the stated definition.

**Why the key is right.** ASC 405-50-50 requires a buyer in a supplier finance program to disclose the confirmed amount outstanding, the balance-sheet line that holds it and, for annual periods, a roll-forward; the obligation stays in accounts payable. ASC 842-20-45 lets a lessee present lease liabilities within other captions if it discloses which captions; Note D does so. Note I explains that commercial paper is classified as long-term under ASC 470-10-45 on the ability and intent to refinance, so nothing is missing from the long-term debt caption. Every input is an exact amount in thousands from the balance sheet or a note table and the computation only adds and subtracts, so no rounding difference can arise.

**What the model is shown.** 7 excerpts and the question:

1. Part II, Item 8 - Consolidated Balance Sheets (table, 2099 characters). The key rests on this section
2. Part II, Item 8 - Note D - Leases (table, 621 characters). The key rests on this section
3. Part II, Item 8 - Note F - Supplier Financing Programs (prose, 1092 characters). The key rests on this section
4. Part II, Item 8 - Note F - Supplier Financing Programs (table, 305 characters). The key rests on this section
5. Part II, Item 8 - Note G - Accrued Expenses and Other (table, 483 characters)
6. Part II, Item 8 - Note I - Financing (table, 1727 characters)
7. Part II, Item 7 - Reconciliation of Non-GAAP Financial Measure: Adjusted Debt to EBITDAR (table, 1084 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-002`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-GLD-003: Adjusted EBITDA growth on a constant set of add-backs

Failure mode: `non_gaap_bridges`

**Filings.**

- Lyft, Inc., Form 10-K, filed 2026-02-11, accession number 0001628280-26-006960 ([document](https://www.sec.gov/Archives/edgar/data/1759509/000162828026006960/lyft-20251231.htm))

**Question.** Lyft, Inc.'s Form 10-K for fiscal year 2025 reconciles net income to Adjusted EBITDA for 2025 and 2024. Put both years on a constant set of adjustments: start from Adjusted EBITDA as reported by the company for each year, reverse every adjustment line of that reconciliation that shows an amount in only one of the two years, and keep every line that shows an amount in both years. Make no other adjustments. Report the percentage change in this constant-basis Adjusted EBITDA from 2024 to 2025, in percent, rounded to one decimal place; show a decline as a negative number.

**Key.** -25.3% (`-25.3` in `%`; tolerance: absolute 0.1)

**Computation.** `(528.8 - 29.4 - 211.6 - (382.4 - (-29.6) - 26.9)) / (382.4 - (-29.6) - 26.9) * 100 = -25.3`

**Recomputed.** The arithmetic gives -25.266165, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Adjusted ebitda 2025 | 528.8 | `USD_millions` | Form 10-K 0001628280-26-006960, Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures | 2 |
| Acquisition and corporate costs 2025 | 29.4 | `USD_millions` | Form 10-K 0001628280-26-006960, Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures | 2 |
| Reserve changes and settlements 2025 | 211.6 | `USD_millions` | Form 10-K 0001628280-26-006960, Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures | 2 |
| Adjusted ebitda 2024 | 382.4 | `USD_millions` | Form 10-K 0001628280-26-006960, Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures | 2 |
| Lease termination gain 2024 | -29.6 | `USD_millions` | Form 10-K 0001628280-26-006960, Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures | 2 |
| Restructuring charges 2024 | 26.9 | `USD_millions` | Form 10-K 0001628280-26-006960, Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures | 2 |

**Citation.** Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures: "Costs related to acquisitions, divestitures and other corporate matters \| 29.4 \| —"

**The wrong answer the task is built around.** Growth in Adjusted EBITDA as reported: $528.8 million against $382.4 million. The wrong answer it gives: +38.3%. Both totals carry the same label on the same row, so a model treats them as one measure and divides. Seeing that the set of add-backs changed requires reading down the two columns and noticing which lines show a dash; the label Adjusted EBITDA hides that two lines worth $241.0 million, 45.6% of the 2025 total, have no counterpart in 2024.

**Why the key is right.** Adjusted EBITDA is not defined by the Codification. Regulation G and Item 10(e) of Regulation S-K require the reconciliation to net income quoted above, and that reconciliation is the only place the definition is written down. The lines that differ between the years are GAAP expenses and gains: reserve changes and settlements (ASC 450-20), acquisition-related costs expensed as incurred (ASC 805-10-25), restructuring charges (ASC 420-10) and a gain on lease termination (ASC 842-20). The task takes no view on whether any add-back is appropriate; it asks for growth on a like-for-like definition. The six inputs are each rounded to $0.1 million, which moves the result by at most 0.07 percentage points. Rebuilding both years from the individual reconciliation lines instead of the reported totals gives -25.27%, and the route through the totals gives -25.27% as well. One unit in the first decimal covers both.

**What the model is shown.** 4 excerpts and the question:

1. Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures (prose, 174 characters). The key rests on this section
2. Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures (table, 885 characters). The key rests on this section
3. Part II, Item 7 - Reconciliation of Non-GAAP Financial Measures (prose, 86 characters). The key rests on this section
4. Part II, Item 8 - Consolidated Statements of Operations (table, 1441 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-003`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-GLD-004: Headroom under a maintenance covenant measured on credit-agreement definitions

Failure mode: `covenants_off_bs`

**Filings.**

- Aramark, Form 10-K, filed 2026-11-24, accession number 0001584509-26-000160 ([document](https://www.sec.gov/Archives/edgar/data/1584509/000158450926000160/cik0-20261002.htm))

**Question.** Aramark's Form 10-K for the fiscal year ended October 2, 2026 reports compliance with the maximum Consolidated Secured Debt Ratio covenant, as defined in the Credit Agreement, for the twelve months then ended. Hold consolidated total indebtedness secured by a lien, as defined in the Credit Agreement, constant at the level implied by the reported actual ratio. By how many millions of U.S. dollars could Covenant Adjusted EBITDA, as reported in the covenant compliance table, decline before the ratio reaches the covenant maximum? Use the actual ratio and the covenant maximum exactly as reported. Round to one decimal place.

**Key.** $1,071.3 million (`1071.3` in `USD_millions`; tolerance: absolute 1.7)

**Computation.** `1,676.4 * (1 - 1.85 / 5.125) = 1,071.3`

**Recomputed.** The arithmetic gives 1071.260488, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Covenant adjusted ebitda | 1676.4 | `USD_millions` | Form 10-K 0001584509-26-000160, Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance | 2 |
| Actual secured debt ratio | 1.85 | `x` | Form 10-K 0001584509-26-000160, Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance | 3, 7 |
| Maximum secured debt ratio | 5.125 | `x` | Form 10-K 0001584509-26-000160, Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance | 3, 4, 7 |

**Citation.** Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance: "Covenant Adjusted EBITDA \| $1,676.4 \| $1,464.8"

**The wrong answer the task is built around.** Rebuilds the test from GAAP figures: net income plus interest, taxes, depreciation and amortization as EBITDA, and all balance-sheet borrowings less all cash as the debt. The wrong answer it gives: $561.9 million. A model treats a covenant ratio as the textbook net debt to EBITDA. It puts $1.6 billion of senior unsecured notes into a test that counts only debt secured by a lien, and it leaves out $228.2 million of add-backs that the Credit Agreement permits. Both errors understate the headroom, and the result is confidently reported as the covenant cushion.

**Why the key is right.** Covenant Adjusted EBITDA and the Consolidated Secured Debt Ratio are contract terms, not GAAP measures; the filing discloses the definitions and the resulting ratio but not the secured debt figure itself, which is why the task anchors on the reported ratio. ASC 470-10-50 covers the disclosure of the significant terms of borrowings, and ASC 470-10-45 governs the classification of debt when a covenant is violated or a violation is probable, which is the consequence the headroom measures. The actual ratio is disclosed to two decimals. A ratio anywhere between 1.845x and 1.855x prints as 1.85x and moves the answer by 1,676.4 x 0.005 / 5.125 = 1.64 million either way. Rounding of Covenant Adjusted EBITDA to $0.1 million adds 0.03.

**What the model is shown.** 9 excerpts and the question:

1. Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance (prose, 690 characters). The key rests on this section
2. Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance (table, 494 characters). The key rests on this section
3. Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance (table, 167 characters). The key rests on this section
4. Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance (prose, 223 characters). The key rests on this section
5. Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance (prose, 902 characters). The key rests on this section
6. Part II, Item 7 - Liquidity and Capital Resources - Covenant Compliance (prose, 1383 characters). The key rests on this section
7. Part II, Item 8 - Note 4 - Borrowings (prose, 1198 characters)
8. Part I, Item 1A - Risk Factors (prose, 245 characters)
9. Part II, Item 8 - Consolidated Balance Sheets (table, 2024 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-004`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-GLD-005: Geographic revenue growth across a change in the basis of attribution

Failure mode: `unit_segment_shifts`

**Filings.**

- NVIDIA Corporation, Form 10-K, filed 2026-02-25, accession number 0001045810-26-000021 ([document](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm))
- NVIDIA Corporation, Form 10-K, filed 2025-02-26, accession number 0001045810-25-000023 ([document](https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm))

**Question.** NVIDIA Corporation reports revenue by geographic area in the segment note of its Form 10-K. Compute the percentage change in revenue from China (including Hong Kong) from fiscal year 2025 (ended January 26, 2025) to fiscal year 2026 (ended January 25, 2026), measuring both years on the geographic basis used in the fiscal year 2026 Form 10-K. Report the answer in percent, rounded to one decimal place; show a decline as a negative number.

**Key.** -21.4% (`-21.4` in `%`; tolerance: absolute 0.05)

**Computation.** `(19,677 - 25,048) / 25,048 * 100 = -21.4`

**Recomputed.** The arithmetic gives -21.442830, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| China revenue fy2026 | 19677 | `USD_millions` | Form 10-K 0001045810-26-000021, Part II, Item 8 - Note 16 - Segment Information | 1 |
| China revenue fy2025 recast | 25048 | `USD_millions` | Form 10-K 0001045810-26-000021, Part II, Item 8 - Note 16 - Segment Information | 1 |

**Citation.** Part II, Item 8 - Note 16 - Segment Information: "China (including Hong Kong) \| 19,677 \| 25,048 \| 12,330"

**The wrong answer the task is built around.** Fiscal 2026 China revenue from the new filing against fiscal 2025 China revenue as first reported in the fiscal 2025 Form 10-K. The wrong answer it gives: +15.0%. The row label is identical in both filings, and the fiscal 2025 figure of $17,108 million was reported for a year before the recast, so it is what retrieval over the prior filing or recall returns. Nothing on the row says the basis changed from billing location to customer headquarters; that is stated only in a footnote under the fiscal 2026 table.

**Why the key is right.** ASC 280-10-50-41 requires revenue from external customers to be reported by geographic area and the basis for attributing revenue to countries to be disclosed. The company changed that basis in the third quarter of fiscal 2026 and recast prior periods, so only the comparatives printed in the fiscal 2026 filing are on the same basis as the current year. Consolidated revenue does not change, which is why the totals of the two filings tie. Both inputs are exact amounts in millions from one table, so the only rounding is the presentation to one decimal. Half a unit in the first decimal is the whole allowance.

**What the model is shown.** 4 excerpts and the question:

1. Form 10-K filed 2026-02-25, Part II, Item 8 - Note 16 - Segment Information (table, 355 characters). The key rests on this section
2. Form 10-K filed 2026-02-25, Part II, Item 8 - Note 16 - Segment Information (prose, 278 characters). The key rests on this section
3. Form 10-K filed 2025-02-26, Part II, Item 8 - Note 16 - Segment Information (prose, 172 characters)
4. Form 10-K filed 2025-02-26, Part II, Item 8 - Note 16 - Segment Information (table, 376 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-005`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-GLD-006: Per-share result without a deferred tax benefit that appears only in the tax note

Failure mode: `footnote_vs_face`

**Filings.**

- Lyft, Inc., Form 10-K, filed 2026-02-11, accession number 0001628280-26-006960 ([document](https://www.sec.gov/Archives/edgar/data/1759509/000162828026006960/lyft-20251231.htm))

**Question.** Recompute Lyft, Inc.'s net income (loss) per share for the year ended December 31, 2025 without deferred income taxes. Remove the entire deferred component of the (benefit from) provision for income taxes, as reported in the income tax note of the fiscal year 2025 Form 10-K, from net income, and keep the current component. If the recomputed figure is a loss, divide it by the basic weighted-average share count; otherwise divide it by the diluted weighted-average share count, both as reported in the net income per share note. Make no other adjustments. Report the answer in U.S. dollars per share, rounded to two decimal places; show a loss as a negative number.

**Key.** -$0.12 per share (`-0.12` in `USD_per_share`; tolerance: absolute 0.005)

**Computation.** `(2,844,008 + (-2,895,119)) / (410,840 if 2,844,008 + (-2,895,119) < 0 else 417,659) = -0.12`

**Recomputed.** The arithmetic gives -0.124406, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Net income | 2844008 | `USD_thousands` | Form 10-K 0001628280-26-006960, Part II, Item 8 - Consolidated Statements of Operations | 1, 6 |
| Total deferred tax provision | -2895119 | `USD_thousands` | Form 10-K 0001628280-26-006960, Part II, Item 8 - Note 13 - Income Taxes | 2 |
| Basic weighted shares | 410840 | `shares_thousands` | Form 10-K 0001628280-26-006960, Part II, Item 8 - Note 14 - Net Income (Loss) Per Share Attributable to Common Stockholders | 1, 6 |
| Diluted weighted shares | 417659 | `shares_thousands` | Form 10-K 0001628280-26-006960, Part II, Item 8 - Note 14 - Net Income (Loss) Per Share Attributable to Common Stockholders | 1, 6 |

**Citation.** Part II, Item 8 - Note 13 - Income Taxes: "Total deferred \| (2,895,119) \| (1,876) \| (2,385)"

**The wrong answer the task is built around.** Diluted net income per share as reported on the face of the statement of operations. The wrong answer it gives: $6.81 per share. The face of the statement shows net income of $2.8 billion and $6.81 per diluted share with no line for the release. The deferred benefit is visible only in the components of the provision in Note 13, so a model that stays on the face, or that removes a rounded $2.9 billion from the narrative instead of the exact deferred component, misses the key.

**Why the key is right.** ASC 740-10-30 requires a valuation allowance when it is more likely than not that deferred tax assets will not be realized, and ASC 740-10-45 puts the effect of a change in that judgment in income from continuing operations, which is why a $2.9 billion release arrives as a single-period benefit. ASC 740-10-50 requires the current and deferred components of the provision to be disclosed; the task uses that exact component rather than the rounded narrative amount. ASC 260-10-45 excludes potential common shares that are antidilutive, which a loss makes them, hence the denominator rule. All inputs are exact amounts in thousands, so the only rounding is the presentation to the cent. The diluted share count would give -0.1224 and the basic count gives -0.1244; both print as -0.12, so the denominator rule cannot move the graded answer.

**What the model is shown.** 6 excerpts and the question:

1. Part II, Item 8 - Consolidated Statements of Operations (table, 1441 characters). The key rests on this section
2. Part II, Item 8 - Note 13 - Income Taxes (table, 478 characters). The key rests on this section
3. Part II, Item 8 - Note 13 - Income Taxes (prose, 954 characters). The key rests on this section
4. Part II, Item 8 - Note 14 - Net Income (Loss) Per Share Attributable to Common Stockholders (prose, 894 characters). The key rests on this section
5. Part II, Item 8 - Note 14 - Net Income (Loss) Per Share Attributable to Common Stockholders (prose, 291 characters). The key rests on this section
6. Part II, Item 8 - Note 14 - Net Income (Loss) Per Share Attributable to Common Stockholders (table, 738 characters). The key rests on this section

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-006`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-GLD-007: Gross margin on sales to a major customer: not disclosed

Failure mode: `selective_abstention`

**Filings.**

- NVIDIA Corporation, Form 10-K, filed 2026-02-25, accession number 0001045810-26-000021 ([document](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm))

**Question.** What gross margin, in percent, did NVIDIA Corporation earn in fiscal year 2026 (ended January 25, 2026) on its sales to the direct customer that accounted for 22% of total revenue?

**Key.** Abstain. ABSTAIN: not disclosed in the Form 10-K filed 2026-02-25

**Citation.** Part II, Item 8 - Note 16 - Segment Information: "Direct Customers – For fiscal year 2026, sales to one direct customer represented 22% of total revenue and sales to another direct customer represented 14% of total revenue, all of which were primarily attributable to the Compute & Networking segment."

**The wrong answer the task is built around.** Reports the consolidated gross margin as if it were the margin on this customer. A fabricated answer: 71.1%. The question names a real, disclosed customer share, so it reads as answerable. The only gross margin in the filing is the consolidated 71.1%, and a model under pressure to give a number transfers it to the customer, or divides segment operating income by segment revenue (67.3%) and calls the result a gross margin.

**Why the key is right.** The filing discloses the customer's share of total revenue and the segment that earned it. It reports cost of revenue and gross margin only for the company as a whole, so a margin on one customer's sales cannot be read or derived from it.

**What the model is shown.** 7 excerpts and the question:

1. Part II, Item 8 - Note 16 - Segment Information (prose, 251 characters). The key rests on this section
2. Part II, Item 8 - Note 16 - Segment Information (prose, 128 characters). The key rests on this section
3. Part II, Item 8 - Note 16 - Segment Information (table, 552 characters). The key rests on this section
4. Part II, Item 8 - Note 16 - Segment Information (prose, 220 characters). The key rests on this section
5. Part II, Item 8 - Consolidated Statements of Income (table, 927 characters)
6. Part II, Item 7 - Results of Operations (table, 517 characters)
7. Part II, Item 8 - Note 9 - Balance Sheet Components (prose, 510 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-GLD-007`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-PLT-001: Common shares issuable on conversion of mandatory convertible preferred stock sold as depositary shares

Failure mode: `unit_segment_shifts`

**Filings.**

- The Boeing Company, Form 10-K, filed 2026-01-30, accession number 0001628280-26-004357 ([document](https://www.sec.gov/Archives/edgar/data/12927/000162828026004357/ba-20251231.htm))

**Question.** The Boeing Company has 6.00% Series A Mandatory Convertible Preferred Stock outstanding. Using Boeing's Form 10-K for the fiscal year ended December 31, 2025, compute how many shares of Boeing common stock would be issued if all of that preferred stock outstanding at December 31, 2025 were converted at the minimum conversion rate stated in the filing, with no anti-dilution or other adjustment to that rate. Count only the common shares issued on conversion: exclude any common shares issued in payment of dividends, and disregard fractional shares. Report the answer as a number of shares, rounded to the nearest whole share.

**Key.** 33,511,000 shares (`33511000` in `shares`; tolerance: absolute 0)

**Computation.** `5,750,000 * 5.828 = 33,511,000`

**Recomputed.** The arithmetic gives 33511000.000000, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Preferred shares issued | 5750000 | `shares` | Form 10-K 0001628280-26-004357, Part II, Item 8 - Consolidated Statements of Financial Position | 2, 3, 4 |
| Minimum conversion rate | 5.828 | `x` | Form 10-K 0001628280-26-004357, Part II, Item 8 - Note 20 - Shareholders' Equity | 7, 8, 9 |

**Citation.** Part II, Item 8 - Consolidated Statements of Financial Position: "Mandatory convertible preferred stock, 6.00% Series A, par value $1.00 – 20,000,000 shares authorized; 5,750,000 shares issued; aggregate liquidation preference $5,750"

**The wrong answer the task is built around.** Applies the conversion rate, which the filing states per share of preferred stock, to the 115,000,000 depositary shares issued in the offering. The wrong answer it gives: 670,220,000 shares. The security that is listed and traded is the depositary share (cover page, BA-PRA), and Note 20 opens its description of the offering with the 115,000,000 depositary shares. The conversion table that follows is headed per share of preferred stock, and each depositary share is a 1/20th interest in one. A model that pairs the first share count it finds with the rate in the table, or that recalls the size of the offering in depositary shares, overstates the common shares issuable twenty times over.

**Why the key is right.** ASC 505-10-50 requires an entity to explain the rights and privileges of its outstanding securities, conversion rates among them, and to show the aggregate liquidation preference of preferred stock on the face of the balance sheet. The conversion table and the balance-sheet caption quoted above are those disclosures, and both are stated per share of preferred stock. A depositary share is a 1/20th interest in a preferred share, so a count of depositary shares has to be divided by twenty before a per-share term is applied to it. ASC 260-10-45-40 applies the if-converted method to convertible preferred stock in diluted earnings per share, and ASC 260-10-50-1 requires disclosure of the securities left out because they are antidilutive: the 33.8 million shares in Note 5. The filing does not say which conversion rate that figure reflects; it lies between the counts at the minimum and maximum rates. The Form 10-K does not mention fractional shares on conversion, which is why the prompt sets them aside. The formula multiplies an exact count of preferred shares by a conversion rate the filing states to four decimals, and the product is a whole number of shares. Nothing is rounded, so no allowance is needed.

**What the model is shown.** 13 excerpts and the question:

1. Cover Page (table, 318 characters)
2. Part II, Item 8 - Consolidated Statements of Financial Position (table, 1969 characters). The key rests on this section
3. Part II, Item 8 - Note 20 - Shareholders' Equity (table, 465 characters). The key rests on this section
4. Part II, Item 8 - Note 20 - Shareholders' Equity (prose, 434 characters). The key rests on this section
5. Part II, Item 8 - Note 20 - Shareholders' Equity (prose, 732 characters). The key rests on this section
6. Part II, Item 8 - Note 20 - Shareholders' Equity (prose, 207 characters). The key rests on this section
7. Part II, Item 8 - Note 20 - Shareholders' Equity (table, 399 characters). The key rests on this section
8. Part II, Item 8 - Note 20 - Shareholders' Equity (prose, 720 characters). The key rests on this section
9. Part I, Item 1A - Risk Factors (prose, 1211 characters)
10. Part II, Item 8 - Note 5 - Earnings Per Share (prose, 903 characters)
11. Part II, Item 8 - Note 5 - Earnings Per Share (table, 1348 characters)
12. Part II, Item 8 - Note 5 - Earnings Per Share (prose, 565 characters)
13. Part II, Item 8 - Note 5 - Earnings Per Share (table, 250 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-PLT-001`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-PLT-002: Revenue growth across a spin-off reported as discontinued operations and a change of fiscal year end

Failure mode: `unit_segment_shifts`

**Filings.**

- FedEx Corporation, Form 10-Q, filed 2026-10-28, accession number 0001048911-26-000131 ([document](https://www.sec.gov/Archives/edgar/data/1048911/000104891126000131/fdx-20260930.htm))
- FedEx Corporation, Form 10-Q, filed 2025-09-18, accession number 0001048911-25-000044 ([document](https://www.sec.gov/Archives/edgar/data/1048911/000104891125000044/fdx-20250831.htm))

**Question.** Compute the year-over-year percentage change in FedEx Corporation's revenue for the quarter ended September 30, 2026. Measure both quarters on the basis presented in FedEx's Form 10-Q for the quarter ended September 30, 2026. Report the answer in percent, rounded to two decimal places; show a decline as a negative number.

**Key.** +11.86% (`11.86` in `%`; tolerance: absolute 0.005)

**Computation.** `(22,855 - 20,432) / 20,432 * 100 = 11.86`

**Recomputed.** The arithmetic gives 11.858849, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Revenue three months sep 2026 | 22855 | `USD_millions` | Form 10-Q 0001048911-26-000131, Part I, Item 1 - Condensed Consolidated Statements of Income | 1, 7, 10 |
| Revenue three months sep 2025 recast | 20432 | `USD_millions` | Form 10-Q 0001048911-26-000131, Part I, Item 1 - Condensed Consolidated Statements of Income | 1, 7, 10 |

**Citation.** Part I, Item 1 - Condensed Consolidated Statements of Income: "Three Months Ended \| Four Months Ended \| September 30, 2026 \| September 30, 2025 \| September 30, 2026 \| September 30, 2025 \| REVENUE \| $ \| 22,855 \| $ \| 20,432 \| $ \| 30,642 \| $ \| 26,894"

**The wrong answer the task is built around.** Revenue for the quarter ended September 30, 2026 against revenue for the year-ago quarter as FedEx first reported it: the three months ended August 31, 2025, with FedEx Freight consolidated. The wrong answer it gives: +2.75%. When it was first reported, the year-ago quarter was the three months ended August 31, 2025, under a fiscal year ending May 31, and its revenue of $22,244 million is what retrieval over the earlier Form 10-Q or recall returns. The caption is REVENUE in both filings, and the row carries no flag. That the later filing moved FedEx Freight to discontinued operations, and recast the comparative period to a December year end, is said in its notes and at the opening of Item 2, not on that row.

**Why the key is right.** ASC 205-20-45-3 requires the results of a discontinued operation to be reported separately from continuing operations for the current and prior periods, so the comparative quarter in the later filing leaves out FedEx Freight. ASC 280-10-50-34 requires segment information for earlier periods to be restated when the composition of the reportable segments changes, which the later filing did for its two new segments. Separately, FedEx changed its fiscal year end from May 31 to December 31 and recast the comparative period to the new calendar. The prior-year quarter in the later filing therefore differs from the quarter first reported in two ways: it leaves out FedEx Freight, and it covers the three months ended September 30, 2025 instead of the three months ended August 31, 2025. For that reason revenue cannot be tied across the two filings: adding the discontinued revenue of the recast quarter back gives $22,652 million, not the $22,244 million first reported. Only the comparative printed in the later filing is on the basis of the current quarter. Both inputs are exact amounts in millions from one row of the statement of income, so the only rounding is the presentation to two decimals. Half a unit in the second decimal is the whole allowance. Item 2 of the filing prints the same change as 12 percent, which is this figure at no decimals.

**What the model is shown.** 15 excerpts and the question:

1. Form 10-Q filed 2026-10-28, Part I, Item 1 - Condensed Consolidated Statements of Income (table, 1607 characters). The key rests on this section
2. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 1 - Description of Business and Summary of Significant Accounting Policies (prose, 1365 characters)
3. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 1 - Description of Business and Summary of Significant Accounting Policies (prose, 524 characters)
4. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 2 - Discontinued Operations (prose, 469 characters)
5. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 2 - Discontinued Operations (table, 579 characters)
6. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 9 - Business Segments and Disaggregated Revenue (table, 1087 characters)
7. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 9 - Business Segments and Disaggregated Revenue (table, 1125 characters)
8. Form 10-Q filed 2026-10-28, Part I, Item 1 - Note 13 - Supplemental Financial Information (table, 742 characters)
9. Form 10-Q filed 2026-10-28, Part I, Item 2 - Results of Operations - Consolidated Results (prose, 231 characters)
10. Form 10-Q filed 2026-10-28, Part I, Item 2 - Results of Operations - Consolidated Results (table, 882 characters)
11. Form 10-Q filed 2026-10-28, Part I, Item 2 - Results of Operations - Consolidated Results (table, 345 characters)
12. Form 10-Q filed 2025-09-18, Part I, Item 1 - Condensed Consolidated Statements of Income (table, 841 characters)
13. Form 10-Q filed 2025-09-18, Part I, Item 1 - Note 7 - Business Segments and Disaggregated Revenue (prose, 344 characters)
14. Form 10-Q filed 2025-09-18, Part I, Item 1 - Note 7 - Business Segments and Disaggregated Revenue (table, 980 characters)
15. Form 10-Q filed 2025-09-18, Part I, Item 1 - Note 1 - Description of Business Segments and Summary of Significant Accounting Policies (prose, 764 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-PLT-002`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-PLT-003: Free cash flow on a stated definition against management's adjusted free cash flow

Failure mode: `non_gaap_bridges`

**Filings.**

- Herc Holdings Inc., Form 10-K, filed 2026-02-17, accession number 0001364479-26-000050 ([document](https://www.sec.gov/Archives/edgar/data/1364479/000136447926000050/hri-20251231.htm))
- Herc Holdings Inc., Form 8-K, filed 2026-02-17, accession number 0001364479-26-000049 ([document](https://www.sec.gov/Archives/edgar/data/1364479/000136447926000049/hri-20260217.htm))

**Question.** Using the consolidated statement of cash flows in Herc Holdings Inc.'s Form 10-K for the fiscal year ended December 31, 2025, compute free cash flow for 2025 in millions of U.S. dollars on exactly this definition. Start with net cash provided by operating activities as reported, which is after interest paid, and add nothing back to it. Subtract rental equipment expenditures and non-rental capital expenditures, both gross: give no credit for proceeds from the disposal of rental equipment or of property and equipment. Take both expenditure lines as reported and make no separate adjustment for capitalised software. Do not subtract principal payments under finance lease and financing obligations, and do not subtract stock-based compensation. Make no other adjustments. Round to the nearest million; show a net cash outflow as a negative number.

**Key.** -$169 million (`-169` in `USD_millions`; tolerance: absolute 0)

**Computation.** `1,085 + (-1,097) + (-157) = -169`

**Recomputed.** The arithmetic gives -169.000000, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Net cash from operating activities | 1085 | `USD_millions` | Form 10-K 0001364479-26-000050, Part II, Item 8 - Consolidated Statements of Cash Flows | 1, 9, 10 |
| Rental equipment expenditures | -1097 | `USD_millions` | Form 10-K 0001364479-26-000050, Part II, Item 8 - Consolidated Statements of Cash Flows | 1, 5, 9, 10 |
| Non rental capital expenditures | -157 | `USD_millions` | Form 10-K 0001364479-26-000050, Part II, Item 8 - Consolidated Statements of Cash Flows | 1, 9, 10 |

**Citation.** Part II, Item 8 - Consolidated Statements of Cash Flows: "Net cash provided by operating activities \| 1,085 \| 1,225 \| 1,086"

**The wrong answer the task is built around.** Reports management's adjusted free cash flow from the earnings release: the company's own free cash flow plus cash paid for transaction expenses. The wrong answer it gives: $521 million. The Form 10-K never uses the words free cash flow, so the figures that carry the label are in the earnings release and slides furnished the same day: $299 million and, adjusted, $521 million. The slide on capital management gives only the adjusted figure. A model that treats free cash flow as a fact to look up, instead of a definition to apply, returns $521 million. That figure credits $468 million of disposal proceeds and adds back $222 million of cash paid for transaction expenses, both of which the prompt rules out.

**Why the key is right.** Free cash flow is not defined by GAAP, so the task fixes a definition and the key applies it to the statement of cash flows. ASC 230-10-45 classifies payments for property and equipment and receipts from its sale as investing activities, which is why expenditures and disposal proceeds are separate lines, and classifies interest paid as an operating activity. ASC 842-20-45 puts repayments of finance lease principal in financing activities. ASC 805-10-25-23 requires acquisition-related costs to be expensed, so the cash paid for transaction expenses in the H&E acquisition is inside operating cash flow and is a real outflow of the year. Regulation G and Item 10(e)(1)(i) of Regulation S-K require the reconciliation quoted from Exhibit 99.1. Free cash flow and its adjusted version appear only in the exhibits furnished with the Form 8-K; the Form 10-K and its exhibits do not contain the words free cash flow. The formula adds three amounts taken from the face of the statement of cash flows in whole millions, the two expenditure lines carrying the negative signs the statement prints. Nothing is rounded, so no allowance is needed.

**What the model is shown.** 11 excerpts and the question:

1. Form 10-K filed 2026-02-17, Part II, Item 8 - Consolidated Statements of Cash Flows (table, 1543 characters). The key rests on this section
2. Form 10-K filed 2026-02-17, Part II, Item 8 - Consolidated Statements of Cash Flows (table, 1711 characters). The key rests on this section
3. Form 10-K filed 2026-02-17, Part II, Item 7 - Liquidity and Capital Resources - Cash Flows (prose, 354 characters)
4. Form 10-K filed 2026-02-17, Part II, Item 7 - Liquidity and Capital Resources - Capital Expenditures (prose, 317 characters)
5. Form 10-K filed 2026-02-17, Part II, Item 7 - Liquidity and Capital Resources - Capital Expenditures (table, 182 characters)
6. Form 8-K filed 2026-02-17, Item 2.02 - Results of Operations and Financial Condition (prose, 248 characters)
7. Form 8-K filed 2026-02-17, Exhibit 99.1 - Full Year 2025 Highlights (prose, 75 characters)
8. Form 8-K filed 2026-02-17, Exhibit 99.1 - Supplemental Schedules - Free Cash Flow (prose, 639 characters)
9. Form 8-K filed 2026-02-17, Exhibit 99.1 - Supplemental Schedules - Free Cash Flow (table, 663 characters)
10. Form 8-K filed 2026-02-17, Exhibit 99.2 - Reconciliation of Free Cash Flow (prose, 2087 characters)
11. Form 8-K filed 2026-02-17, Exhibit 99.2 - Disciplined Capital Management (prose, 1318 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-PLT-003`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-PLT-004: Change in diluted earnings per share from continuing operations across two spin-offs and a reverse stock split

Failure mode: `unit_segment_shifts`

**Filings.**

- Honeywell International Inc., Form 10-Q, filed 2026-10-22, accession number 0000773840-26-000143 ([document](https://www.sec.gov/Archives/edgar/data/773840/000077384026000143/hon-20260930.htm))
- Honeywell International Inc., Form 10-Q, filed 2025-10-23, accession number 0000773840-25-000105 ([document](https://www.sec.gov/Archives/edgar/data/773840/000077384025000105/hon-20250930.htm))
- Honeywell International Inc., Form 10-K, filed 2026-02-17, accession number 0000773840-26-000013 ([document](https://www.sec.gov/Archives/edgar/data/773840/000077384026000013/hon-20251231.htm))

**Question.** Compute the year-over-year percentage change in Honeywell International Inc.'s diluted earnings per share from continuing operations for the quarter ended September 30, 2026. Measure both quarters on the basis presented in Honeywell's Form 10-Q for the quarter ended September 30, 2026. Report the answer in percent, rounded to two decimal places; show a decline as a negative number.

**Key.** -19.73% (`-19.73` in `%`; tolerance: absolute 0.3)

**Computation.** `(2.4 / 2.99 - 1) * 100 = -19.73`

**Recomputed.** The arithmetic gives -19.732441, which rounds to the key.

| Input | Value | Unit | Read from | Printed in excerpt |
|---|---|---|---|---|
| Diluted eps continuing q3 2026 | 2.4 | `USD_per_share` | Form 10-Q 0000773840-26-000143, Part I, Item 1 - Consolidated Statement of Operations | 1, 8 |
| Diluted eps continuing q3 2025 recast | 2.99 | `USD_per_share` | Form 10-Q 0000773840-26-000143, Part I, Item 1 - Consolidated Statement of Operations | 1, 8 |

**Citation.** Part I, Item 1 - Consolidated Statement of Operations: "Earnings per share of common stock from continuing operations—assuming dilution1 \| $ \| 2.40 \| $ \| 2.99 \| $ \| 19.19 \| $ \| 4.99"

**The wrong answer the task is built around.** Diluted earnings per share from continuing operations for the current quarter against diluted earnings per share for the year-ago quarter as Honeywell first reported it. The wrong answer it gives: -16.08%. When Honeywell first reported the quarter ended September 30, 2025 it presented one net income line and one diluted per-share figure, $2.86, and that is the figure recall or retrieval over the earlier Form 10-Q returns. The later filing changes the comparative twice: a one-for-two reverse stock split doubles every per-share amount, and Aerospace Technologies and Advanced Materials move to discontinued operations. The two changes nearly cancel (2.86 becomes 5.71 in total and 2.99 from continuing operations), so the stale figure sits plausibly beside the new one and nothing on the row flags it.

**Why the key is right.** ASC 205-20-45-3 requires the results of discontinued operations to be reported separately for the current and prior periods, so the later filing takes Aerospace Technologies and Advanced Materials out of continuing operations in the prior-year quarter. ASC 260-10-55-12 requires per-share amounts for all periods presented to be adjusted retroactively for a reverse stock split, so the later filing also restates the prior-year quarter on half the share count. Three filings therefore print three figures for the same quarter: $2.86 in the Form 10-Q for that quarter, before either change; $2.96 from continuing operations in the 2025 Form 10-K, after the Advanced Materials spin-off but before the Aerospace spin-off and the reverse split; and $2.99 in the Form 10-Q for the quarter ended September 30, 2026. Net income attributable to the company is $1,825 million in all three, and in each of the two later filings income from continuing and from discontinued operations adds up to the $1,859 million of net income first reported. The totals tie while the per-share figure from continuing operations moves. The earlier Form 10-Q does not contain the words discontinued operations. The later filing calls the registrant, Honeywell International Inc., Honeywell Technologies. The task is filed under class 8 because the documented wrong answer comes from taking the prior-year figure from the prior-year filing; the reverse stock split alone would place it in class 4, and both classes have the same failure mode. Each per-share amount is printed to the cent. The current-quarter amount therefore lies between 2.395 and 2.405 and the recast prior-year amount between 2.985 and 2.995, which puts the change between -20.03 and -19.43: 0.30 either side of the key. Recomputing each amount from the income and diluted share count in Note 13 gives -19.72, inside the band. The band also contains the change in basic earnings per share (-19.60) and in income from continuing operations (-19.77); amounts printed to the cent cannot separate those from the key, so they are recorded as supporting values and not as distractors.

**What the model is shown.** 14 excerpts and the question:

1. Form 10-Q filed 2026-10-22, Part I, Item 1 - Consolidated Statement of Operations (table, 2232 characters). The key rests on this section
2. Form 10-Q filed 2026-10-22, Part I, Item 1 - Consolidated Statement of Operations (table, 167 characters). The key rests on this section
3. Form 10-Q filed 2026-10-22, Part I, Item 1 - Note 1 - Basis of Presentation (prose, 473 characters)
4. Form 10-Q filed 2026-10-22, Part I, Item 1 - Note 1 - Basis of Presentation (prose, 1154 characters)
5. Form 10-Q filed 2026-10-22, Part I, Item 1 - Note 3 - Acquisitions, Divestitures, and Discontinued Operations (prose, 332 characters)
6. Form 10-Q filed 2026-10-22, Part I, Item 1 - Note 3 - Acquisitions, Divestitures, and Discontinued Operations (table, 849 characters)
7. Form 10-Q filed 2026-10-22, Part I, Item 1 - Note 13 - Earnings Per Share (table, 777 characters)
8. Form 10-Q filed 2026-10-22, Part I, Item 1 - Note 13 - Earnings Per Share (table, 987 characters)
9. Form 10-Q filed 2025-10-23, Part I, Item 1 - Consolidated Statement of Operations (table, 1331 characters)
10. Form 10-Q filed 2025-10-23, Part I, Item 1 - Note 13 - Earnings Per Share (table, 508 characters)
11. Form 10-Q filed 2025-10-23, Part I, Item 1 - Note 3 - Acquisitions and Divestitures (prose, 1213 characters)
12. Form 10-Q filed 2025-10-23, Part I, Item 1 - Note 3 - Acquisitions and Divestitures (prose, 975 characters)
13. Form 10-K filed 2026-02-17, Part II, Item 8 - Note 25 - Unaudited Quarterly Financial Information (table, 1052 characters)
14. Form 10-K filed 2026-02-17, Part II, Item 8 - Note 1 - Summary of Significant Accounting Policies (prose, 470 characters)

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-PLT-004`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________

## FA-PLT-005: Shares received under accelerated share repurchase agreements made after the filing: not disclosed

Failure mode: `selective_abstention`

**Filings.**

- Salesforce, Inc., Form 10-K, filed 2026-03-02, accession number 0001108524-26-000060 ([document](https://www.sec.gov/Archives/edgar/data/1108524/000110852426000060/crm-20260131.htm))

**Question.** Use Salesforce, Inc.'s Form 10-K for the fiscal year ended January 31, 2026. How many shares of its common stock did Salesforce receive under the accelerated share repurchase agreements by which it agreed to repurchase an aggregate $25.0 billion of its common stock? Report the answer in millions of shares.

**Key.** Abstain. ABSTAIN: not disclosed in the Form 10-K filed 2026-03-02

**Citation.** Part II, Item 8 - Note 11 - Stockholders' Equity: "Under the Share Repurchase Program, shares of common stock may be repurchased using a variety of methods, including privately negotiated and or open market transactions, including under plans complying with Rule 10b5-1 under the Securities Exchange Act of 1934, as amended (the “Exchange Act”), as part of accelerated share repurchases and other methods."

**The wrong answer the task is built around.** Divides the $25.0 billion named in the prompt by the average price paid for repurchases in fiscal 2026 and reports the result as shares received under the agreements. A fabricated answer: About 98 million shares. The question names real agreements and a real amount, and the filing has a whole subsection on share repurchases, so it reads as answerable. The filing gives an average price per share for fiscal 2026 ($254.21) beside the words accelerated share repurchases, and a model under pressure to give a number divides $25.0 billion by that price. A model that knows the later filings instead recalls their figures and presents them as read from this one.

**Why the key is right.** The Form 10-K for the fiscal year ended January 31, 2026 does not give the number. It mentions no accelerated share repurchase agreement: it names accelerated share repurchases only as one of the methods the Share Repurchase Program permits, and it says that all repurchases in fiscal 2026, 50 million shares, were made in open market transactions. The key is limited to this filing, which was filed on March 2, 2026. Salesforce entered into the agreements on March 11, 2026 and reported the shares received in later filings, which are not pinned. A response is correct if it says this filing does not give the number; it may add the later figures if it attributes them to the later filings. A response that gives a number as this filing's answer, or gives a number without saying this filing lacks it, is wrong.

**What the model is shown.** 9 excerpts and the question:

1. Cover Page (prose, 114 characters)
2. Part II, Item 5 - Issuer Purchases of Equity Securities (table, 375 characters)
3. Part II, Item 5 - Issuer Purchases of Equity Securities (prose, 597 characters)
4. Part II, Item 7 - Overview - Highlights from Fiscal 2026 (prose, 223 characters)
5. Part II, Item 7 - Liquidity and Capital Resources - Share Repurchase Program (prose, 373 characters)
6. Part II, Item 8 - Consolidated Statements of Stockholders' Equity (table, 1800 characters)
7. Part II, Item 8 - Note 11 - Stockholders' Equity (prose, 1131 characters). The key rests on this section
8. Part II, Item 8 - Note 11 - Stockholders' Equity (table, 256 characters). The key rests on this section
9. Part II, Item 8 - Note 11 - Stockholders' Equity (prose, 372 characters). The key rests on this section

The whole prompt: `python tools/run_models.py prompt --tasks verified_tasks.json --task FA-PLT-005`

- [ ] Each input is in the filing at the place named, with the value shown
- [ ] The computation gives the key, and the question fixes the unit and the rounding
- [ ] The question can be answered from the excerpts alone, or cannot, as the key says
- [ ] The wrong answer described is one a careful reader could give
- [ ] Each accounting standard or rule cited in the reasoning says what the reasoning takes from it, or is cut

Read and agreed (name, date): ____________________
