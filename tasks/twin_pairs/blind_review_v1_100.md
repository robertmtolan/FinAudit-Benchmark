# FinAudit-Benchmark Blind Dual-Annotator Review Packet (v1-100)

Instructions for independent annotators:
- Each item below is identified solely by a randomized blind ID (`BLIND-0001`..).
- Answerability status, gold values, and lure values are withheld.
- For each item, inspect the linked SEC EDGAR as-filed filing (SHA-256 pinned) and record:
  1. `answerable`: `true` if the filing discloses the requested figure, `false` if genuinely absent.
  2. `numeric_value`: numeric value in the requested unit if `answerable` is `true`, otherwise `null`.
  3. `notes`: optional short verification note citing the filing section.

Total blind items: **212**

## BLIND-0001
- **Issuer:** General Fusion Group Ltd. (GFUZ)
- **Filing:** 10-Q/A filed 2026-09-04 (Accession: `0001104659-26-105499`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2074850/000110465926105499/gfuz-20260331x10qa.htm
- **As-Filed SHA-256:** `dfb29e33f73eeeff15280146c0bedab101b4751fb6e2d284cbb56415a05c13b7`
- **Requested Unit:** `USD_millions`
- **Question:** According to General Fusion Group Ltd.'s 10-Q/A filed 2026-09-04, report the prior-period error correction adjustment for the period ended 2026-03-31 (in USD millions).
- **Filing Excerpt:** > bination will be approximately 60,000,000 (the "Closing Shares") New SVIII common shares ("Common Shares") to be authorized pursuant to the Restated Articles, based on a Company valuation of $600 million.

## BLIND-0002
- **Issuer:** CISCO SYSTEMS, INC. (CSCO)
- **Filing:** 10-K filed 2026-09-02 (Accession: `0000858877-26-000132`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/858877/000085887726000132/csco-20260725.htm
- **As-Filed SHA-256:** `a7a3cba252ca0b2513a931a642416e82c52a3e8ae16c5455876d464dc18afb64`
- **Requested Unit:** `USD_millions`
- **Question:** According to CISCO SYSTEMS, INC.'s 10-K filed 2026-09-02, report Adjusted EBITDA for the period ended 2026-07-25 (in USD millions).
- **Filing Excerpt:** > Credit Facility On February 2, 2024, we entered into an amended and restated 5-year $5.0 billion unsecured revolving credit agreement.

## BLIND-0003
- **Issuer:** HERSHEY CO (HSY)
- **Filing:** 10-Q filed 2026-07-30 (Accession: `0001628280-26-050900`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/47111/000162828026050900/hsy-20260628.htm
- **As-Filed SHA-256:** `2e8d92b358513660a59194a19d448b90bb0b2d2cba49cfc6cc975a7f79a6fce6`
- **Requested Unit:** `USD_millions`
- **Question:** In HERSHEY CO's 10-Q filed 2026-07-30, what was the authorized commercial paper program limit for the period ended 2026-06-28, in USD millions?
- **Filing Excerpt:** > As of June 28, 2026, we maintained a $ 1.875 billion unsecured revolving credit facility with the option to increase the aggregate amount of the commitments by up to $ 1 billion with the consent of the lenders.

## BLIND-0004
- **Issuer:** CONSTELLATION BRANDS, INC. (STZ)
- **Filing:** 10-Q filed 2026-07-01 (Accession: `0000016918-26-000029`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/16918/000001691826000029/stz-20260531.htm
- **As-Filed SHA-256:** `692e772870d123bc0d74aaade6f2e0d53e70d863ab916e9229cf264280249148`
- **Requested Unit:** `USD_millions`
- **Question:** According to CONSTELLATION BRANDS, INC.'s 10-Q filed 2026-07-01, report the authorized commercial paper program limit for the period ended 2026-05-31 (in USD millions).
- **Filing Excerpt:** > Commercial paper program We have a commercial paper program which provides for the issuance of up to an aggregate principal amount of $ 2.25 billion of commercial paper.

## BLIND-0005
- **Issuer:** N-able, Inc. (NABL)
- **Filing:** 10-K/A filed 2026-08-10 (Accession: `0001834488-26-000046`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1834488/000183448826000046/nabl-20251231.htm
- **As-Filed SHA-256:** `0c93d2c86e6721b741a7eb3248bcb5242e1848c3bbe8777124ad21ad331c86b3`
- **Requested Unit:** `USD_millions`
- **Question:** In N-able, Inc.'s 10-K/A filed 2026-08-10, what was Adjusted EBITDA for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > s ended December 31, 2025, 2024, and 2023 our net (loss) income was $(18.8) million, $30.7 million and $23.8 million, respectively, and our adjusted EBITDA was $151.0 million, $169.3 million and $143.9 million, respectively.

## BLIND-0006
- **Issuer:** ILLINOIS TOOL WORKS INC (ITW)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0000049826-26-000049`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/49826/000004982626000049/itw-20260630.htm
- **As-Filed SHA-256:** `b77ea217b51e5f802378b72129c8b62f7905e0a26c0b14600d04706adfda105c`
- **Requested Unit:** `USD_millions`
- **Question:** Based on ILLINOIS TOOL WORKS INC's 10-Q filed 2026-08-06, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, the Company had $839 million of cash and equivalents on hand and no outstanding borrowings under its $ 3.0 billion revolving credit facility.

## BLIND-0007
- **Issuer:** S&P Global Inc. (SPGI)
- **Filing:** 10-Q filed 2026-07-28 (Accession: `0000064040-26-000045`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/64040/000006404026000045/spgi-20260630.htm
- **As-Filed SHA-256:** `9d2bdf83e3070b6186360a92cf8f4d4dc7e4b0ea12fb5495f1e1810137593d13`
- **Requested Unit:** `USD_millions`
- **Question:** In S&P Global Inc.'s 10-Q filed 2026-07-28, what was total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > During the second quarter of 2026, Mobility Global entered into a $ 500 million senior unsecured revolving credit facility, which was undrawn as of June 30, 2026, and became the sole responsibility of Mobility Global after the Separation.

## BLIND-0008
- **Issuer:** T-Mobile US, Inc. (TMUS)
- **Filing:** 10-Q filed 2026-10-28 (Accession: `0001283699-26-000129`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1283699/000128369926000129/tmus-20260930.htm
- **As-Filed SHA-256:** `7334cd37cfe251d3b8ddb018ed7a8da37426b48b6c377abe17d827b14d8c84d1`
- **Requested Unit:** `USD_millions`
- **Question:** In T-Mobile US, Inc.'s 10-Q filed 2026-10-28, what was the prior-period error correction adjustment for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > t Agreement amends and restates in its entirety the Amended and Restated Credit Agreement, dated as of October 17, 2022, and provides for a $ 10.0 billion revolving credit facility, including a letter of credit sub-facility of up to $ 1.5 billion and a swingline loan sub-facility of up to $ 500 million.

## BLIND-0009
- **Issuer:** FEDEX CORP (FDX)
- **Filing:** 10-K filed 2026-07-20 (Accession: `0001048911-26-000105`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1048911/000104891126000105/fdx-20260531.htm
- **As-Filed SHA-256:** `20b1fe94e55baabc4436f2a9c557d0d500a4fbc9343608086e068145142a9e2f`
- **Requested Unit:** `USD_millions`
- **Question:** Based on FEDEX CORP's 10-K filed 2026-07-20, what is the disclosed figure for total order backlog for the period ended 2026-05-31, expressed in USD millions?
- **Filing Excerpt:** > As disclosed in Note 6 to the accompanying consolidated financial statements, we had outstanding fixed-rate long-term debt (exclusive of finance leases) with an estimated fair value of $20.9 billion at May 31, 2026 and outstanding fixed-rate long-term debt (exclusive of finance leases) with an estimated fair value of $17.2 billion at -6

## BLIND-0010
- **Issuer:** INTERNATIONAL BUSINESS MACHINES CORP (IBM)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000051143-26-000078`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/51143/000005114326000078/ibm-20260630.htm
- **As-Filed SHA-256:** `e5af0ab5a0b7401b89f5dc4b5c7bf1740faa19aea58d5947bb057f710df82844`
- **Requested Unit:** `USD_millions`
- **Question:** Based on INTERNATIONAL BUSINESS MACHINES CORP's 10-Q filed 2026-07-23, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > At June 30, 2026, backlog was $30.8 billion.

## BLIND-0011
- **Issuer:** Core Scientific, Inc./tx (CORZ)
- **Filing:** 10-Q/A filed 2026-03-02 (Accession: `0001628280-26-013294`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1839341/000162828026013294/core-20250630.htm
- **As-Filed SHA-256:** `0a42e9452c867732ea62f5fa3d2cdcefeca3511f3511122991664a5344dff716`
- **Requested Unit:** `USD_millions`
- **Question:** In Core Scientific, Inc./tx's 10-Q/A filed 2026-03-02, what was the prior-period error correction adjustment for the period ended 2025-06-30, in USD millions?
- **Filing Excerpt:** > ion demolition costs which were improperly capitalized in previously issued financial statements and reclassified to expense as part of the restatement described in Note 3 - Restatement of Previously Issued Financial Statements; and • a $4.4 million increase in professional services, partially offset by • a $2.1 million decrease in rent expenses.

## BLIND-0012
- **Issuer:** NIKE, Inc. (NKE)
- **Filing:** 10-K filed 2026-07-15 (Accession: `0000320187-26-000088`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/320187/000032018726000088/nke-20260531.htm
- **As-Filed SHA-256:** `2d9bbf0ede63cf9ebee3de048d53934f61c10d92a06f6fbbac0d0124e73dec79`
- **Requested Unit:** `USD_millions`
- **Question:** According to NIKE, Inc.'s 10-K filed 2026-07-15, report total borrowing capacity under the revolving credit facility for the period ended 2026-05-31 (in USD millions).
- **Filing Excerpt:** > As of May 31, 2026, the Company had $ 336 million of unrecognized compensation costs from stock options, net of estimated forfeitures, to be recognized in Cost of sales or Operating overhead expense, as applicable, over a we

## BLIND-0013
- **Issuer:** Paragon 28, Inc. (N/A)
- **Filing:** 10-K/A filed 2024-08-08 (Accession: `0000950170-24-093900`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1531978/000095017024093900/fna-20231231.htm
- **As-Filed SHA-256:** `657fabd5fc2c2a1aeb8055f4ec57a7a3c4f822f949644a2fc51a6ead9b2c3932`
- **Requested Unit:** `USD_millions`
- **Question:** According to Paragon 28, Inc.'s 10-K/A filed 2024-08-08, report disaggregated revenue generated outside the United States for the period ended 2023-12-31 (in USD millions).
- **Filing Excerpt:** > International revenue was $32.9 million, representing growth of 41% compared to the prior year.

## BLIND-0014
- **Issuer:** EDISON INTERNATIONAL (EIX)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0000827052-26-000073`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/827052/000082705226000073/eix-20260930.htm
- **As-Filed SHA-256:** `a11c8dda2ab622e28eb61f22aee03c0446e1a3a8187a7fcb70aa3f21145d5af4`
- **Requested Unit:** `USD_millions`
- **Question:** According to EDISON INTERNATIONAL's 10-Q filed 2026-10-29, report Adjusted EBITDA for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > The aggregate maximum principal amount under the SCE revolving credit facility may be increased up to $4.0 billion, provided that additional lender commitments are obtained.

## BLIND-0015
- **Issuer:** HESS CORP (N/A)
- **Filing:** 10-Q filed 2025-05-08 (Accession: `0001628280-25-023790`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/4447/000162828025023790/hes-20250331.htm
- **As-Filed SHA-256:** `e38ab3e0f2592baed88fcff2b028d79ae5f92b998fe86e036fcec09b15c7704e`
- **Requested Unit:** `USD_millions`
- **Question:** In HESS CORP's 10-Q filed 2025-05-08, what was non-GAAP Adjusted Net Income for the period ended 2025-03-31, in USD millions?
- **Filing Excerpt:** > Excluding items affecting comparability of earnings between periods, adjusted net income was $563 million in the first quarter of 2025.

## BLIND-0016
- **Issuer:** Broadcom Inc. (AVGO)
- **Filing:** 10-Q filed 2026-09-10 (Accession: `0001730168-26-000080`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1730168/000173016826000080/avgo-20260802.htm
- **As-Filed SHA-256:** `2e582e2f7764fb367b1a7b089efc68c9e81792001160823e9759d5af63dc70c4`
- **Requested Unit:** `USD_millions`
- **Question:** According to Broadcom Inc.'s 10-Q filed 2026-09-10, report the estimated fair value of long-term debt for the period ended 2026-08-02 (in USD millions).
- **Filing Excerpt:** > Fair Value of Debt As of August 2, 2026, the estimated aggregate fair value of our debt was $ 55,990 million, which was determined using quoted prices from less active markets or other observable inputs.

## BLIND-0017
- **Issuer:** COMPASS MINERALS INTERNATIONAL INC (CMP)
- **Filing:** 10-K/A filed 2024-10-29 (Accession: `0001227654-24-000210`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1227654/000122765424000210/cmp-20230930.htm
- **As-Filed SHA-256:** `959f553fc0106c3a8512597e33ad5366daf6ad7c07ba58822e4e4e912ee9fea6`
- **Requested Unit:** `USD_millions`
- **Question:** According to COMPASS MINERALS INTERNATIONAL INC's 10-K/A filed 2024-10-29, report the prior-period error correction adjustment for the period ended 2023-09-30 (in USD millions).
- **Filing Excerpt:** > (d) As Restated amount reflects a decrease of $ 8.0 million as a result of the correction of the Fortress contingent liability valuation.

## BLIND-0018
- **Issuer:** CISCO SYSTEMS, INC. (CSCO)
- **Filing:** 10-K filed 2026-09-02 (Accession: `0000858877-26-000132`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/858877/000085887726000132/csco-20260725.htm
- **As-Filed SHA-256:** `a7a3cba252ca0b2513a931a642416e82c52a3e8ae16c5455876d464dc18afb64`
- **Requested Unit:** `USD_millions`
- **Question:** In CISCO SYSTEMS, INC.'s 10-K filed 2026-09-02, what was total borrowing capacity under the revolving credit facility for the period ended 2026-07-25, in USD millions?
- **Filing Excerpt:** > Credit Facility On February 2, 2024, we entered into an amended and restated 5-year $5.0 billion unsecured revolving credit agreement.

## BLIND-0019
- **Issuer:** Cloudflare, Inc. (NET)
- **Filing:** 10-K/A filed 2026-04-29 (Accession: `0001477333-26-000026`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1477333/000147733326000026/cloud-20251231.htm
- **As-Filed SHA-256:** `698295acb3423b3650eb0e3b732f560470ad921777e2989b45d1247c0504313c`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Cloudflare, Inc.'s 10-K/A filed 2026-04-29, what is the disclosed figure for non-GAAP Adjusted Net Income for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > Non-GAAP net income was $342.9 million compared to $269.0 million for fiscal 2024.

## BLIND-0020
- **Issuer:** FLOWSERVE CORP (FLS)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000030625-26-000020`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/30625/000003062526000020/fls-20260630.htm
- **As-Filed SHA-256:** `691102cfc3424b65309235f40de9a11ae87db2bbd399a052e37053db8aac55f3`
- **Requested Unit:** `USD_millions`
- **Question:** In FLOWSERVE CORP's 10-Q filed 2026-07-29, what was total order backlog for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Backlog of $3.3 billion at June 30, 2026 increased by $468.2 million, or 16.3%, as compared to December 31, 2025.

## BLIND-0021
- **Issuer:** Great Lakes Dredge & Dock CORP (N/A)
- **Filing:** 10-K/A filed 2026-03-09 (Accession: `0001193125-26-097043`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1372020/000119312526097043/gldd-20251231.htm
- **As-Filed SHA-256:** `f1c4058fd7926f8e8d2cd282b7529b0903abfdc9291041c2c40697a32988dc45`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Great Lakes Dredge & Dock CORP's 10-K/A filed 2026-03-09, what is the disclosed figure for total order backlog for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > The revenue value remaining in backlog related to the projects totaled approximately $ 554.4 million.

## BLIND-0022
- **Issuer:** Oportun Financial Corp (OPRT)
- **Filing:** 10-K/A filed 2025-04-30 (Accession: `0001193125-25-107464`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1538716/000119312525107464/d933860d10ka.htm
- **As-Filed SHA-256:** `c6f901a01ca3fc927707801c4f02a9f3a56d5051321cffa659b979a59c3579dd`
- **Requested Unit:** `USD_millions`
- **Question:** In Oportun Financial Corp's 10-K/A filed 2025-04-30, what was total borrowing capacity under the revolving credit facility for the period ended 2024-12-31, in USD millions?
- **Filing Excerpt:** > on, an improvement of $101 million compared to 2023 • Adjusted Net Income of $29 million, an improvement of $100 million compared to 2023 • Adjusted EBITDA of $105 million, an increase of $86 million compared to 2023 • Portfolio yield of 33.5%, an increase of 125 basis points compared to 32.2% in 2023 Addition

## BLIND-0023
- **Issuer:** Quanex Building Products CORP (NX)
- **Filing:** 10-K filed 2026-12-11 (Accession: `0001423221-26-000118`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1423221/000142322126000118/nx-20261031.htm
- **As-Filed SHA-256:** `f63ccd28343e07022dcd2fd78837307c73dd6fd4b05dc090aa88b2bce14ce981`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Quanex Building Products CORP's 10-K filed 2026-12-11, what is the disclosed figure for total order backlog for the period ended 2026-10-31, expressed in USD millions?
- **Filing Excerpt:** > 7 Table of Contents Sales Backlog Given the short lead times involved in our business, we have a backlog of approximately $63.4 million a s of October 31, 2026.

## BLIND-0024
- **Issuer:** UNIVERSAL DISPLAY CORP \PA\ (OLED)
- **Filing:** 10-Q filed 2026-10-28 (Accession: `0001193125-26-436148`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1005284/000119312526436148/oled-20260930.htm
- **As-Filed SHA-256:** `ce0ef02209d421b332c7657bebaa381af4bd6d79c7616a92d976469f616a9ba8`
- **Requested Unit:** `USD_millions`
- **Question:** In UNIVERSAL DISPLAY CORP \PA\'s 10-Q filed 2026-10-28, what was the out-of-period error adjustment for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > the result of an $11.1 million favorable period-over-period change in the cumulative catch-up adjustment for royalty and license fees and a $7.1 million out-of-period adjustment that reduced royalty and license fees in the prior-year period, partially offset by lower unit material volume and changes in customer mix.

## BLIND-0025
- **Issuer:** Accelerant Holdings (ARX)
- **Filing:** 10-Q filed 2026-11-12 (Accession: `0001997350-26-000023`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1997350/000199735026000023/arx-20260930.htm
- **As-Filed SHA-256:** `ac9364e3925e573ba2bd7a338610c131cdaabf9410dba1ac15a758c17a9d5517`
- **Requested Unit:** `USD_millions`
- **Question:** In Accelerant Holdings's 10-Q filed 2026-11-12, what was the estimated fair value of long-term debt for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > Adjusted EBITDA was $73.8 million and $215.1 million for three and nine months ended September 30, 2026, respectively, representing increases of $14.6 million (or 25%) and $

## BLIND-0026
- **Issuer:** 3M CO (MMM)
- **Filing:** 10-Q filed 2026-07-21 (Accession: `0000066740-26-000246`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/66740/000006674026000246/mmm-20260630.htm
- **As-Filed SHA-256:** `550cd83744770e1607986151ad94273d550ed72c5582e9924f90d926bac87ecc`
- **Requested Unit:** `USD_millions`
- **Question:** According to 3M CO's 10-Q filed 2026-07-21, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > In April 2026, 3M and a subsidiary entered into a $ 1.43 billion unsecured term loan facility and a $ 200 million revolving credit facility, each with a variable rate and a 364-day term, replacing a facility established in March 2026.

## BLIND-0027
- **Issuer:** AES CORP (AES)
- **Filing:** 10-Q filed 2026-11-03 (Accession: `0000874761-26-000156`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/874761/000087476126000156/aes-20260930.htm
- **As-Filed SHA-256:** `a32e1f0af9ca510a8dee98ff8e7bebea4552f92c53cb066a4dae673d80cbf86c`
- **Requested Unit:** `USD_millions`
- **Question:** According to AES CORP's 10-Q filed 2026-11-03, report the estimated fair value of long-term debt for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > Adjusted EBITDA, a non-GAAP measure, increased $260 million, from $830 million to $1,090 million, driven by higher energy and capacity sales and prices in the spot market, and higher retail rates and demand at our utilities; partially o

## BLIND-0028
- **Issuer:** EDISON INTERNATIONAL (EIX)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0000827052-26-000073`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/827052/000082705226000073/eix-20260930.htm
- **As-Filed SHA-256:** `a11c8dda2ab622e28eb61f22aee03c0446e1a3a8187a7fcb70aa3f21145d5af4`
- **Requested Unit:** `USD_millions`
- **Question:** Based on EDISON INTERNATIONAL's 10-Q filed 2026-10-29, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > The aggregate maximum principal amount under the SCE revolving credit facility may be increased up to $4.0 billion, provided that additional lender commitments are obtained.

## BLIND-0029
- **Issuer:** TSS, Inc. (TSSI)
- **Filing:** 10-Q/A filed 2026-08-14 (Accession: `0001654954-26-007668`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1320760/000165495426007668/tssi_10qa.htm
- **As-Filed SHA-256:** `a134a116fda96c938e82a6932de29802942326e48088274ea3f65d233f9a0e33`
- **Requested Unit:** `USD_millions`
- **Question:** In TSS, Inc.'s 10-Q/A filed 2026-08-14, what was total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, total remaining performance obligations and deferred revenue were $ 115 million.

## BLIND-0030
- **Issuer:** AirJoule Technologies Corp. (AIRJ)
- **Filing:** 10-Q filed 2026-08-14 (Accession: `0001193125-26-350442`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1855474/000119312526350442/airj-20260630.htm
- **As-Filed SHA-256:** `2ccac3418fa222d37fadbe311b265b763567766fb95d1f3051a4c801414ef5ea`
- **Requested Unit:** `USD_millions`
- **Question:** According to AirJoule Technologies Corp.'s 10-Q filed 2026-08-14, report the out-of-period error adjustment for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > As a result, the Company recorded an out-of-period adjustment that reduced the Company's investment in AirJoule, LLC by $ 5.0 million as of March 31, 2026 and resulted in an increase in equity loss from investment in AirJoule, LLC of $ 5.0 million for the three months ende

## BLIND-0031
- **Issuer:** ECOLAB INC. (ECL)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001628280-26-053886`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/31462/000162828026053886/ecl-20260630.htm
- **As-Filed SHA-256:** `0e859f1e5f0b51c5f39b7df2c3ff21a22c24b5bbce8406aca802f5b0391d6b55`
- **Requested Unit:** `USD_millions`
- **Question:** According to ECOLAB INC.'s 10-Q filed 2026-08-06, report total order backlog for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > le 5.4 11.0 Long-term debt, current maturities 1,265.7 759.4 Total $ 1,271.1 $ 870.4 Lines of Credit As of June 30, 2026, the Company had a $ 2.0 billion multi-year revolving credit facility which expires in March 2030.

## BLIND-0032
- **Issuer:** Cloudflare, Inc. (NET)
- **Filing:** 10-K/A filed 2026-04-29 (Accession: `0001477333-26-000026`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1477333/000147733326000026/cloud-20251231.htm
- **As-Filed SHA-256:** `698295acb3423b3650eb0e3b732f560470ad921777e2989b45d1247c0504313c`
- **Requested Unit:** `USD_millions`
- **Question:** In Cloudflare, Inc.'s 10-K/A filed 2026-04-29, what was the foreign currency translation impact on consolidated revenue for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > Non-GAAP net income was $342.9 million compared to $269.0 million for fiscal 2024.

## BLIND-0033
- **Issuer:** I-ON Digital Corp. (IONI)
- **Filing:** 10-Q/A filed 2026-11-23 (Accession: `0001493152-26-053827`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1580490/000149315226053827/form10-qa.htm
- **As-Filed SHA-256:** `edc78c0c8ca3f551532f79fd3a3a62123af8cb69432cf25c99af05ec4c1046ca`
- **Requested Unit:** `USD_millions`
- **Question:** In I-ON Digital Corp.'s 10-Q/A filed 2026-11-23, what was the prior-period error correction adjustment for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > The restated results include digital assets received as investment return of approximately $ 3.14 million, a gain on the exchange of intangible assets of approximately $ 4.06 million, a gain on settlement of debt of approximately $ 0.44 million,

## BLIND-0034
- **Issuer:** INTEL CORP (INTC)
- **Filing:** 10-Q filed 2026-07-24 (Accession: `0000050863-26-000157`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/50863/000005086326000157/intc-20260627.htm
- **As-Filed SHA-256:** `1d533247fdd9ca5e0394439ccd322255b8316d471e3241f961bc142cff4b2cfe`
- **Requested Unit:** `USD_millions`
- **Question:** In INTEL CORP's 10-Q filed 2026-07-24, what was outstanding standby letters of credit for the period ended 2026-06-27, in USD millions?
- **Filing Excerpt:** > Under our commercial paper program, we have an ongoing authorization from our Board of Directors to borrow up to $10.0 billion.

## BLIND-0035
- **Issuer:** Core Scientific, Inc./tx (CORZ)
- **Filing:** 10-Q/A filed 2026-03-02 (Accession: `0001628280-26-013294`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1839341/000162828026013294/core-20250630.htm
- **As-Filed SHA-256:** `0a42e9452c867732ea62f5fa3d2cdcefeca3511f3511122991664a5344dff716`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Core Scientific, Inc./tx's 10-Q/A filed 2026-03-02, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2025-06-30, expressed in USD millions?
- **Filing Excerpt:** > ion demolition costs which were improperly capitalized in previously issued financial statements and reclassified to expense as part of the restatement described in Note 3 - Restatement of Previously Issued Financial Statements; and • a $4.4 million increase in professional services, partially offset by • a $2.1 million decrease in rent expenses.

## BLIND-0036
- **Issuer:** AGILENT TECHNOLOGIES, INC. (A)
- **Filing:** 10-Q filed 2026-09-01 (Accession: `0001090872-26-000064`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1090872/000109087226000064/a-20260731.htm
- **As-Filed SHA-256:** `0eafd4d7b7978f8b8d7db2f72715d62b2d1c3b5acac246b2c16fa716c8719654`
- **Requested Unit:** `USD_millions`
- **Question:** In AGILENT TECHNOLOGIES, INC.'s 10-Q filed 2026-09-01, what was Adjusted EBITDA for the period ended 2026-07-31, in USD millions?
- **Filing Excerpt:** > As of July 31, 2026, the fair value of our senior notes was $ 3,749 million with a carrying value of $ 3,928 million.

## BLIND-0037
- **Issuer:** Airsculpt Technologies, Inc. (AIRS)
- **Filing:** 10-K/A filed 2026-04-06 (Accession: `0001870940-26-000021`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1870940/000187094026000021/airs-20251231.htm
- **As-Filed SHA-256:** `b8b7c068e71ace48d123a75e992969f7844c6f00462dbc9a6bd92810c4e54459`
- **Requested Unit:** `USD_millions`
- **Question:** According to Airsculpt Technologies, Inc.'s 10-K/A filed 2026-04-06, report the estimated fair value of long-term debt for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > 25, 2024, and 2023, respectively; • Net loss was $(11.7) million, $(8.0) million and $(4.2) million in 2025, 2024 and 2023, respectively; • Adjusted EBITDA* was $12.5 million, $21.0 million and $43.5 million in 2025, 2024 and 2023, respectively; • Adjusted EBITDA Margin* was 8.2%, 11.6% and 22.2% in 2025, 2024 an

## BLIND-0038
- **Issuer:** Ramaco Resources, Inc. (METC)
- **Filing:** 10-K/A filed 2026-07-24 (Accession: `0001104659-26-086668`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1687187/000110465926086668/metc-20251231x10ka.htm
- **As-Filed SHA-256:** `56191ab94f936d9173aa32281c1495eb682dc5d515f69ec40d1e0ed25b5c24f6`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Ramaco Resources, Inc.'s 10-K/A filed 2026-07-24, what is the disclosed figure for total order backlog for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > Fair Value -The Company's 2029 Senior Notes had an estimated fair value of $ 58.3 million and $ 58.1 million at December 31, 2025 and December 31, 2024, respectively.

## BLIND-0039
- **Issuer:** DANAHER CORP /DE/ (DHR)
- **Filing:** 10-Q filed 2026-07-21 (Accession: `0000313616-26-000161`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/313616/000031361626000161/dhr-20260626.htm
- **As-Filed SHA-256:** `c4b37f2e8549fc01a4985ad213bd9a100ae3dd73bb03e2199e3042565f65e2c1`
- **Requested Unit:** `USD_millions`
- **Question:** Based on DANAHER CORP /DE/'s 10-Q filed 2026-07-21, what is the disclosed figure for the estimated fair value of long-term debt for the period ended 2026-06-26, expressed in USD millions?
- **Filing Excerpt:** > As of June 26, 2026, $ 357 million of total unrecognized compensation cost related to RSUs/PSUs is expected to be recognized over a weighted average period of approximately two years .

## BLIND-0040
- **Issuer:** NIKE, Inc. (NKE)
- **Filing:** 10-K filed 2026-07-15 (Accession: `0000320187-26-000088`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/320187/000032018726000088/nke-20260531.htm
- **As-Filed SHA-256:** `2d9bbf0ede63cf9ebee3de048d53934f61c10d92a06f6fbbac0d0124e73dec79`
- **Requested Unit:** `USD_millions`
- **Question:** In NIKE, Inc.'s 10-K filed 2026-07-15, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-05-31, in USD millions?
- **Filing Excerpt:** > As of May 31, 2026, the Company had $ 336 million of unrecognized compensation costs from stock options, net of estimated forfeitures, to be recognized in Cost of sales or Operating overhead expense, as applicable, over a we

## BLIND-0041
- **Issuer:** OLAPLEX HOLDINGS, INC. (N/A)
- **Filing:** 10-K/A filed 2026-04-30 (Accession: `0001193125-26-197345`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1868726/000119312526197345/d132542d10ka.htm
- **As-Filed SHA-256:** `15bd35876929343b18472f98ed5a4500da81f0fe54ac8695cd241dd9f2ac3baf`
- **Requested Unit:** `USD_millions`
- **Question:** In OLAPLEX HOLDINGS, INC.'s 10-K/A filed 2026-04-30, what was Adjusted EBITDA for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > nnual cash bonuses would pay out at one hundred percent (100%) of target upon achievement of fiscal year 2025 net sales of $423 million and adjusted EBITDA of $89 million.

## BLIND-0042
- **Issuer:** GENERAL DYNAMICS CORP (GD)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000040533-26-000032`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/40533/000004053326000032/gd-20260705.htm
- **As-Filed SHA-256:** `6ae3a90ce9f66919b301a67e935de816da1387c08218393d2b408b8eff346c71`
- **Requested Unit:** `USD_millions`
- **Question:** In GENERAL DYNAMICS CORP's 10-Q filed 2026-07-29, what was total borrowing capacity under the revolving credit facility for the period ended 2026-07-05, in USD millions?
- **Filing Excerpt:** > BACKLOG AND ESTIMATED POTENTIAL CONTRACT VALUE Our total backlog, including funded and unfunded portions, was $136.5 billion at the end of the second quarter of 2026 compared with $130.8 billion at the end of the first quarter.

## BLIND-0043
- **Issuer:** Paragon 28, Inc. (N/A)
- **Filing:** 10-K/A filed 2024-08-08 (Accession: `0000950170-24-093900`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1531978/000095017024093900/fna-20231231.htm
- **As-Filed SHA-256:** `657fabd5fc2c2a1aeb8055f4ec57a7a3c4f822f949644a2fc51a6ead9b2c3932`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Paragon 28, Inc.'s 10-K/A filed 2024-08-08, what is the disclosed figure for total order backlog for the period ended 2023-12-31, expressed in USD millions?
- **Filing Excerpt:** > International revenue was $32.9 million, representing growth of 41% compared to the prior year.

## BLIND-0044
- **Issuer:** Cerence Inc. (CRNC)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001628280-26-054339`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1768267/000162828026054339/crnc-20260630.htm
- **As-Filed SHA-256:** `3ac1f12685c9cc53c102619ba6a05f490ad34253269556bd532ab7dab75027d5`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Cerence Inc.'s 10-Q filed 2026-08-06, what is the disclosed figure for the estimated fair value of long-term debt for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > As of June 30, 2026 and September 30, 2025, the estimated fair value of our Notes was $ 163.2 million and $ 174.2 million, respectively.

## BLIND-0045
- **Issuer:** Quantum Computing Inc. (QUBT)
- **Filing:** 10-K/A filed 2024-09-11 (Accession: `0001213900-24-077754`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1758009/000121390024077754/ea0213439-10ka1_quantum.htm
- **As-Filed SHA-256:** `23c826e2bf1826e7253d828126540164d2067d180fcf50533c74a610c193d71c`
- **Requested Unit:** `USD_millions`
- **Question:** According to Quantum Computing Inc.'s 10-K/A filed 2024-09-11, report total unrecognized share-based compensation cost for unvested awards for the period ended 2023-12-31 (in USD millions).
- **Filing Excerpt:** > ted during the years ended December 31, 2023 and 2022 was $ 1.38 per share and $ 2.39 per share, respectively, and as of December 31, 2023, total unrecognized compensation cost related to common stock options was $ 5.8 million, which is expected to be recognized over a period of 4.0 years.

## BLIND-0046
- **Issuer:** JOHNSON & JOHNSON (JNJ)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000200406-26-000153`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/200406/000020040626000153/jnj-20260628.htm
- **As-Filed SHA-256:** `d87889fc880b1b16005254198cf2b2f49f13953489f71e1f00359c633e51e00d`
- **Requested Unit:** `USD_millions`
- **Question:** Based on JOHNSON & JOHNSON's 10-Q filed 2026-07-23, what is the disclosed figure for total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-28, expressed in USD millions?
- **Filing Excerpt:** > The excess of the carrying value over the estimated fair value of debt was $ 1.7 billion at December 28, 2025.

## BLIND-0047
- **Issuer:** THERMO FISHER SCIENTIFIC INC. (TMO)
- **Filing:** 10-Q filed 2026-07-31 (Accession: `0000097745-26-000144`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/97745/000009774526000144/tmo-20260627.htm
- **As-Filed SHA-256:** `1267063413f43f40a328c68564cbac361838132277905ccd396d55d4bdce6a14`
- **Requested Unit:** `USD_millions`
- **Question:** Based on THERMO FISHER SCIENTIFIC INC.'s 10-Q filed 2026-07-31, what is the disclosed figure for Adjusted EBITDA for the period ended 2026-06-27, expressed in USD millions?
- **Filing Excerpt:** > NOTES TO CONDENSED CONSOLIDATED FINANCIAL STATEMENTS (Unaudited) Credit Facilities The company has a revolving credit facility (the Facility) with a bank group that provides for up to $ 5.00 billion of unsecured multi-currency revolving credit.

## BLIND-0048
- **Issuer:** AMERICAN TOWER CORP /MA/ (AMT)
- **Filing:** 10-Q filed 2026-07-28 (Accession: `0001053507-26-000133`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1053507/000105350726000133/amt-20260630.htm
- **As-Filed SHA-256:** `2e6f2606b62e86a4a02ed39fa76f0337217dda0872dfb8e860fa3fc770d413d1`
- **Requested Unit:** `USD_millions`
- **Question:** In AMERICAN TOWER CORP /MA/'s 10-Q filed 2026-07-28, what was total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > evolving credit facility, as amended and restated on December 8, 2021, as further amended, (the "2021 Multicurrency Credit Facility"), (ii) $ 4.0 billion senior unsecured revolving credit facility, as amended and restated on December 8, 2021, as further amended, (the "2021 Credit Facility") and (iii) $ 1.0 billion unsecured term loan,

## BLIND-0049
- **Issuer:** DUCOMMUN INC /DE/ (DCO)
- **Filing:** 10-K/A filed 2026-05-08 (Accession: `0001628280-26-032536`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/30305/000162828026032536/dco-20251231.htm
- **As-Filed SHA-256:** `ee0025efbe9edbfc1818970adf089fa134ae65c55a6d0d181bfdf47fd1de5194`
- **Requested Unit:** `USD_millions`
- **Question:** Based on DUCOMMUN INC /DE/'s 10-K/A filed 2026-05-08, what is the disclosed figure for the estimated fair value of long-term debt for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > 25: • Net revenues of $824.8 million (As Restated) • Net loss of $37.4 million, or 4.5% of net revenues, or $2.50 per share (As Restated) • Adjusted EBITDA of $136.1 million, or 16.5% of net revenues (As Restated) 28 Table of Contents RESULTS OF OPERATIONS 2025 Compared to 2024 (As Restated) The following table

## BLIND-0050
- **Issuer:** Driven Brands Holdings Inc. (DRVN)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001804745-26-000075`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1804745/000180474526000075/drvn-20260627.htm
- **As-Filed SHA-256:** `9773c846efc4d6c1dea7f6df57f905d7707896a22293bdc7befbd6045824e1ea`
- **Requested Unit:** `USD_millions`
- **Question:** According to Driven Brands Holdings Inc.'s 10-Q filed 2026-08-06, report Adjusted EBITDA for the period ended 2026-06-27 (in USD millions).
- **Filing Excerpt:** > Adjusted EBITDA Adjusted EBITDA was $211 million for the six months ended June 27, 2026 compared to $217 million for the six months ended June 28, 2025.

## BLIND-0051
- **Issuer:** Broadstone Net Lease, Inc. (BNL)
- **Filing:** 10-Q/A filed 2026-07-29 (Accession: `0001424182-26-000068`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1424182/000142418226000068/bnl-20260630.htm
- **As-Filed SHA-256:** `8c023603d6a0b2375e81137bca1e964cef28b9102119a5ded39a7578d61f0e08`
- **Requested Unit:** `USD_millions`
- **Question:** According to Broadstone Net Lease, Inc.'s 10-Q/A filed 2026-07-29, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > which we are not receiving any rental payment, and (2) the total square footage of our properties; • "Revolving Credit Facility" means our $1.0 billion unsecured revolving credit facility, dated February 28, 2025, with J.P.

## BLIND-0052
- **Issuer:** Karman Holdings Inc. (KRMN)
- **Filing:** 10-Q filed 2026-11-06 (Accession: `0001193125-26-450476`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2040127/000119312526450476/krmn-20260930.htm
- **As-Filed SHA-256:** `20a0ce153d5829ce235289401030df2fb3da150069b937448b59e063686aceda`
- **Requested Unit:** `USD_millions`
- **Question:** According to Karman Holdings Inc.'s 10-Q filed 2026-11-06, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > During the three months ended September 30, 2026, the Company recorded a $ 3.3 million out-of-period adjustment to correct the prior capitalization of debt issuance costs that should have been expensed in connection with the Third Amendment during the

## BLIND-0053
- **Issuer:** Goosehead Insurance, Inc. (GSHD)
- **Filing:** 10-Q/A filed 2026-12-23 (Accession: `0001726978-26-000100`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1726978/000172697826000100/gshd-20260630.htm
- **As-Filed SHA-256:** `492a8aa225f8099e715f7fe7cfa0057ccb6f6d984f6b89e57b3d9e219d8b4da2`
- **Requested Unit:** `USD_millions`
- **Question:** According to Goosehead Insurance, Inc.'s 10-Q/A filed 2026-12-23, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > edit agreement (the "2025 Credit Agreement") providing for an aggregate $ 300 million term notes payable (the "2025 Initial Term Loan") and $ 75 million revolving credit facility (the "2025 Revolving Credit Facility").

## BLIND-0054
- **Issuer:** DOVER Corp (DOV)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000029905-26-000027`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/29905/000002990526000027/dov-20260630.htm
- **As-Filed SHA-256:** `1febdf11f1e51722717dea82a8042c56fcd74077cfac6a3c53b2907152473bde`
- **Requested Unit:** `USD_millions`
- **Question:** Based on DOVER Corp's 10-Q filed 2026-07-23, what is the disclosed figure for non-GAAP Free Cash Flow for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > % Free cash flow as a percentage of earnings from continuing operations 58.0 % 50.2 % For the six months ended June 30, 2026, we generated free cash flow of $319.6 million, representing 7.5% of revenue and 58.0% of earnings from continuing operations.

## BLIND-0055
- **Issuer:** TARGET CORP (TGT)
- **Filing:** 10-Q filed 2026-08-28 (Accession: `0000027419-26-000042`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/27419/000002741926000042/tgt-20260801.htm
- **As-Filed SHA-256:** `06224d1569e8160f26a7ec3e4f11fd7b7a05c8d85e3bbb7e29aabdd7d01c3757`
- **Requested Unit:** `USD_millions`
- **Question:** In TARGET CORP's 10-Q filed 2026-08-28, what was total borrowing capacity under the revolving credit facility for the period ended 2026-08-01, in USD millions?
- **Filing Excerpt:** > ment Date Maturity Date Principal Amount Interest Rate (Fixed) April 2026 April 2026 $ 1,000 2.50 % In August 2026, we obtained a committed $ 4.0 billion unsecured revolving credit facility that will expire in August 2031.

## BLIND-0056
- **Issuer:** N-able, Inc. (NABL)
- **Filing:** 10-K/A filed 2026-08-10 (Accession: `0001834488-26-000046`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1834488/000183448826000046/nabl-20251231.htm
- **As-Filed SHA-256:** `0c93d2c86e6721b741a7eb3248bcb5242e1848c3bbe8777124ad21ad331c86b3`
- **Requested Unit:** `USD_millions`
- **Question:** Based on N-able, Inc.'s 10-K/A filed 2026-08-10, what is the disclosed figure for total order backlog for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > s ended December 31, 2025, 2024, and 2023 our net (loss) income was $(18.8) million, $30.7 million and $23.8 million, respectively, and our adjusted EBITDA was $151.0 million, $169.3 million and $143.9 million, respectively.

## BLIND-0057
- **Issuer:** SIMON PROPERTY GROUP INC. (SPG)
- **Filing:** 10-Q filed 2026-08-10 (Accession: `0001104659-26-093360`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1063761/000110465926093360/spg-20260630x10q.htm
- **As-Filed SHA-256:** `4455feef826d1e4667ef34afed0ad941b2068eefd6c35a956d501e3868ebfe23`
- **Requested Unit:** `USD_millions`
- **Question:** Based on SIMON PROPERTY GROUP INC.'s 10-Q filed 2026-08-10, what is the disclosed figure for the prior-period error correction adjustment for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > The Operating Partnership also has a $ 5.0 billion unsecured revolving credit facility, or Credit Facility, and a $ 3.5 billion unsecured revolving credit facility, or Supplemental Facility, and together with the Credit Facili

## BLIND-0058
- **Issuer:** SPRUCE POWER HOLDING CORP (SPRU)
- **Filing:** 10-K/A filed 2026-07-24 (Accession: `0001628280-26-049579`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1772720/000162828026049579/spru-20251231.htm
- **As-Filed SHA-256:** `d7cf6692f578b8defa0d4b550ad237147c1859e1cccabc0fca87a113360cfb15`
- **Requested Unit:** `USD_millions`
- **Question:** Based on SPRUCE POWER HOLDING CORP's 10-K/A filed 2026-07-24, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > As of December 31, 2025, there was $ 7.2 million of unrecognized compensation cost related to stock options and restricted stock units which is expected to be recognized over the remaining vesting periods, with a weighted-

## BLIND-0059
- **Issuer:** Driven Brands Holdings Inc. (DRVN)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001804745-26-000075`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1804745/000180474526000075/drvn-20260627.htm
- **As-Filed SHA-256:** `9773c846efc4d6c1dea7f6df57f905d7707896a22293bdc7befbd6045824e1ea`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Driven Brands Holdings Inc.'s 10-Q filed 2026-08-06, what is the disclosed figure for total order backlog for the period ended 2026-06-27, expressed in USD millions?
- **Filing Excerpt:** > Adjusted EBITDA Adjusted EBITDA was $211 million for the six months ended June 27, 2026 compared to $217 million for the six months ended June 28, 2025.

## BLIND-0060
- **Issuer:** BWX Technologies, Inc. (BWXT)
- **Filing:** 10-Q/A filed 2026-08-05 (Accession: `0001486957-26-000044`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1486957/000148695726000044/bwxt-20260630.htm
- **As-Filed SHA-256:** `a7055e55a294c277a9eacea16e05e3902056ee5a61ec0950209b15240f632c01`
- **Requested Unit:** `USD_millions`
- **Question:** In BWX Technologies, Inc.'s 10-Q/A filed 2026-08-05, what was total order backlog for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > The value of unexercised options excluded from backlog as of June 30, 2026, including previous awards, was approximately $1,400 million.

## BLIND-0061
- **Issuer:** Archer-Daniels-Midland Co (ADM)
- **Filing:** 10-Q/A filed 2024-11-18 (Accession: `0000007084-24-000053`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/7084/000000708424000053/adm-20240630.htm
- **As-Filed SHA-256:** `25560a70306d68484fc26fe28cb6986a0def69191e660441b6432ffc54e6f2ff`
- **Requested Unit:** `USD_millions`
- **Question:** According to Archer-Daniels-Midland Co's 10-Q/A filed 2024-11-18, report total borrowing capacity under the revolving credit facility for the period ended 2024-06-30 (in USD millions).
- **Filing Excerpt:** > Foreign currency translation decreased revenues by $114 million and cost of products sold by $95 million.

## BLIND-0062
- **Issuer:** Discover Financial Services (N/A)
- **Filing:** 10-Q/A filed 2024-12-23 (Accession: `0001393612-24-000074`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1393612/000139361224000074/dfs-20240331.htm
- **As-Filed SHA-256:** `0e2731a43c20a524a5384d997075e65d7f0f85d1c4913db8907a60d4fe5cfa5d`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Discover Financial Services's 10-Q/A filed 2024-12-23, what is the disclosed figure for non-GAAP Adjusted Net Income for the period ended 2024-03-31, expressed in USD millions?
- **Filing Excerpt:** > Upon recognizing the revenue error correction under the Alternative Approach, the Company will have restated cumulative discount and interchange revenue by a total of approximately $992 million as of June 30, 2023, and $1,047 million as of December 31, 2023.

## BLIND-0063
- **Issuer:** CIM Opportunity Zone Fund, L.P. (N/A)
- **Filing:** 10-Q filed 2026-11-13 (Accession: `0001765107-26-000032`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1765107/000176510726000032/cim-20260930.htm
- **As-Filed SHA-256:** `3b30633343040380acc5b5e0364893094d631ea57df1ad89a762f2e5e041c93a`
- **Requested Unit:** `USD_millions`
- **Question:** According to CIM Opportunity Zone Fund, L.P.'s 10-Q filed 2026-11-13, report the out-of-period error adjustment for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > During the nine months ended September 30, 2026, the Fund recorded an out of period adjustment related to ARO for the Fund's solar facilities, which adjustment included $ 26.4 million to asset retirement obligations with an offset of $ 21.9 million to solar facilities, $ 1.4 million to accumulated depreciation and amortiz

## BLIND-0064
- **Issuer:** CORNING INC /NY (GLW)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000024741-26-000255`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/24741/000002474126000255/glw-20260630.htm
- **As-Filed SHA-256:** `dc8414f312c533bbd357a62226a51641209b3189b6a581ff2fb37c286917719c`
- **Requested Unit:** `USD_millions`
- **Question:** In CORNING INC /NY's 10-Q filed 2026-07-29, what was the estimated fair value of long-term debt for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Debt Based on borrowing rates currently available to us for loans with similar terms and maturities, the fair value of long-term debt was $ 7.4 billion and $ 7.3 billion compared to recorded book values of $ 7.8 billion and $ 7.6 billion as of June 30, 2026 and December 31, 2025, respective

## BLIND-0065
- **Issuer:** FMC CORP (FMC)
- **Filing:** 10-Q filed 2026-07-30 (Accession: `0000037785-26-000142`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/37785/000003778526000142/fmc-20260630.htm
- **As-Filed SHA-256:** `821a6af4eb7dd571917921f19b41d0f4f0b67adbeb0d2abe28448577024b24a6`
- **Requested Unit:** `USD_millions`
- **Question:** Based on FMC CORP's 10-Q filed 2026-07-30, what is the disclosed figure for total order backlog for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > 2025 Adjusted EBITDA of $152.6 million decreased $53.9 million, or approximately 26 percent versus the prior year period.

## BLIND-0066
- **Issuer:** WILLIS LEASE FINANCE CORP (WLFC)
- **Filing:** 10-K/A filed 2026-03-30 (Accession: `0001018164-26-000041`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1018164/000101816426000041/wlfc-20251231.htm
- **As-Filed SHA-256:** `5cf8f8d336e5fe998f61510d9500cba052283dff8a4e39caa4fcca8742338f64`
- **Requested Unit:** `USD_millions`
- **Question:** In WILLIS LEASE FINANCE CORP's 10-K/A filed 2026-03-30, what was non-GAAP Free Cash Flow for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > Adjusted EBITDA was approximately $459.1 million and $393.7 million for the years ended December 31, 2025 and 2024, respectively.

## BLIND-0067
- **Issuer:** VirTra, Inc (VTSI)
- **Filing:** 10-Q filed 2026-08-13 (Accession: `0001437749-26-027657`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1085243/000143774926027657/vtsi20260630_10q.htm
- **As-Filed SHA-256:** `b5845c697a6a75a48ad2127509e8410c4b65c4e3dc83697e31f7b83ea79d640d`
- **Requested Unit:** `USD_millions`
- **Question:** In VirTra, Inc's 10-Q filed 2026-08-13, what was total order backlog for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, the Company's backlog was $13.2 million in Capital, $3.8 million in Service and $7.9 million in STEP, for a total of $24.9 million.

## BLIND-0068
- **Issuer:** GENERAL DYNAMICS CORP (GD)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000040533-26-000032`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/40533/000004053326000032/gd-20260705.htm
- **As-Filed SHA-256:** `6ae3a90ce9f66919b301a67e935de816da1387c08218393d2b408b8eff346c71`
- **Requested Unit:** `USD_millions`
- **Question:** Based on GENERAL DYNAMICS CORP's 10-Q filed 2026-07-29, what is the disclosed figure for total order backlog for the period ended 2026-07-05, expressed in USD millions?
- **Filing Excerpt:** > BACKLOG AND ESTIMATED POTENTIAL CONTRACT VALUE Our total backlog, including funded and unfunded portions, was $136.5 billion at the end of the second quarter of 2026 compared with $130.8 billion at the end of the first quarter.

## BLIND-0069
- **Issuer:** PITNEY BOWES INC /DE/ (PBI)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0001628280-26-068089`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/78814/000162828026068089/pbi-20260930.htm
- **As-Filed SHA-256:** `95f81cfd7e69cc00ceb9608fae9bc730e9226975f0580c22a4bf1427a5ff15ed`
- **Requested Unit:** `USD_millions`
- **Question:** According to PITNEY BOWES INC /DE/'s 10-Q filed 2026-10-29, report the authorized commercial paper program limit for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > We maintain a $ 450 million revolving credit facility (increased from $ 400 million in the first quarter of 2026) that matures in May 2031.

## BLIND-0070
- **Issuer:** COMPASS MINERALS INTERNATIONAL INC (CMP)
- **Filing:** 10-K/A filed 2024-10-29 (Accession: `0001227654-24-000210`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1227654/000122765424000210/cmp-20230930.htm
- **As-Filed SHA-256:** `959f553fc0106c3a8512597e33ad5366daf6ad7c07ba58822e4e4e912ee9fea6`
- **Requested Unit:** `USD_millions`
- **Question:** In COMPASS MINERALS INTERNATIONAL INC's 10-K/A filed 2024-10-29, what was the out-of-period error adjustment for the period ended 2023-09-30, in USD millions?
- **Filing Excerpt:** > (d) As Restated amount reflects a decrease of $ 8.0 million as a result of the correction of the Fortress contingent liability valuation.

## BLIND-0071
- **Issuer:** MOVING iMAGE TECHNOLOGIES INC. (MITQ)
- **Filing:** 10-K/A filed 2025-09-29 (Accession: `0001437749-25-029978`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1770236/000143774925029978/mitq20250927_10ka.htm
- **As-Filed SHA-256:** `468d0bd8d49bf9da170e5f8ac55fcfabd1253804310ce02c83259aaef4095fbb`
- **Requested Unit:** `USD_millions`
- **Question:** According to MOVING iMAGE TECHNOLOGIES INC.'s 10-K/A filed 2025-09-29, report the foreign currency translation impact on consolidated revenue for the period ended 2025-06-30 (in USD millions).
- **Filing Excerpt:** > Backlog Our sales backlog at June 30, 2025 was approximately $7.52 million, which represents orders currently planned for April 30, 2026 shipment.

## BLIND-0072
- **Issuer:** Calumet, Inc. /DE (CLMT)
- **Filing:** 10-Q/A filed 2025-11-10 (Accession: `0002013745-25-000021`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2013745/000201374525000021/clmt-20250630x10qa.htm
- **As-Filed SHA-256:** `7152961fd4eee97cf61f35d712d4d3b62baf48187183a58aed05197292249645`
- **Requested Unit:** `USD_millions`
- **Question:** According to Calumet, Inc. /DE's 10-Q/A filed 2025-11-10, report total unrecognized share-based compensation cost for unvested awards for the period ended 2025-06-30 (in USD millions).
- **Filing Excerpt:** > Specialty Products and Solutions segment Adjusted EBITDA was $66.8 million in the second quarter 2025 versus $72.7 million in the second quarter 2024.

## BLIND-0073
- **Issuer:** CrowdStrike Holdings, Inc. (CRWD)
- **Filing:** 10-Q filed 2026-08-27 (Accession: `0001535527-26-000031`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1535527/000153552726000031/crwd-20260731.htm
- **As-Filed SHA-256:** `ede8e8099ab3e2031c6e4bffded82899fc0e41d220e79c95117b6ea4b828d3b2`
- **Requested Unit:** `USD_millions`
- **Question:** According to CrowdStrike Holdings, Inc.'s 10-Q filed 2026-08-27, report the out-of-period error adjustment for the period ended 2026-07-31 (in USD millions).
- **Filing Excerpt:** > As of July 31, 2026, we had backlog of approximately $5.9 billion.

## BLIND-0074
- **Issuer:** Goosehead Insurance, Inc. (GSHD)
- **Filing:** 10-Q/A filed 2026-12-23 (Accession: `0001726978-26-000100`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1726978/000172697826000100/gshd-20260630.htm
- **As-Filed SHA-256:** `492a8aa225f8099e715f7fe7cfa0057ccb6f6d984f6b89e57b3d9e219d8b4da2`
- **Requested Unit:** `USD_millions`
- **Question:** According to Goosehead Insurance, Inc.'s 10-Q/A filed 2026-12-23, report total order backlog for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > edit agreement (the "2025 Credit Agreement") providing for an aggregate $ 300 million term notes payable (the "2025 Initial Term Loan") and $ 75 million revolving credit facility (the "2025 Revolving Credit Facility").

## BLIND-0075
- **Issuer:** JOHNSON & JOHNSON (JNJ)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000200406-26-000153`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/200406/000020040626000153/jnj-20260628.htm
- **As-Filed SHA-256:** `d87889fc880b1b16005254198cf2b2f49f13953489f71e1f00359c633e51e00d`
- **Requested Unit:** `USD_millions`
- **Question:** Based on JOHNSON & JOHNSON's 10-Q filed 2026-07-23, what is the disclosed figure for the estimated fair value of long-term debt for the period ended 2026-06-28, expressed in USD millions?
- **Filing Excerpt:** > The excess of the carrying value over the estimated fair value of debt was $ 1.7 billion at December 28, 2025.

## BLIND-0076
- **Issuer:** Cerence Inc. (CRNC)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001628280-26-054339`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1768267/000162828026054339/crnc-20260630.htm
- **As-Filed SHA-256:** `3ac1f12685c9cc53c102619ba6a05f490ad34253269556bd532ab7dab75027d5`
- **Requested Unit:** `USD_millions`
- **Question:** According to Cerence Inc.'s 10-Q filed 2026-08-06, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > As of June 30, 2026 and September 30, 2025, the estimated fair value of our Notes was $ 163.2 million and $ 174.2 million, respectively.

## BLIND-0077
- **Issuer:** Archer-Daniels-Midland Co (ADM)
- **Filing:** 10-Q/A filed 2024-11-18 (Accession: `0000007084-24-000053`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/7084/000000708424000053/adm-20240630.htm
- **As-Filed SHA-256:** `25560a70306d68484fc26fe28cb6986a0def69191e660441b6432ffc54e6f2ff`
- **Requested Unit:** `USD_millions`
- **Question:** In Archer-Daniels-Midland Co's 10-Q/A filed 2024-11-18, what was the foreign currency translation impact on consolidated revenue for the period ended 2024-06-30, in USD millions?
- **Filing Excerpt:** > Foreign currency translation decreased revenues by $114 million and cost of products sold by $95 million.

## BLIND-0078
- **Issuer:** LOCKHEED MARTIN CORP (LMT)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0001628280-26-049411`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/936468/000162828026049411/lmt-20260628.htm
- **As-Filed SHA-256:** `87cebd34825a8a58e6dd73feb1900bb42695bfecfe88724ae78f3a2c45bb6b7e`
- **Requested Unit:** `USD_millions`
- **Question:** Based on LOCKHEED MARTIN CORP's 10-Q filed 2026-07-23, what is the disclosed figure for Adjusted EBITDA for the period ended 2026-06-28, expressed in USD millions?
- **Filing Excerpt:** > The increase in backlog of $ 36.8 billion during the six months ended June 28, 2026 was primarily due to an undefinitized contractual action (UCA) awarded for the THAAD program at o

## BLIND-0079
- **Issuer:** INTUIT INC. (INTU)
- **Filing:** 10-K filed 2026-09-09 (Accession: `0000896878-26-000037`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/896878/000089687826000037/intu-20260731.htm
- **As-Filed SHA-256:** `462130db507ac7a5c67490ffe1a6114efe8e5467a56aa7b3e50bc1b696fa71ee`
- **Requested Unit:** `USD_millions`
- **Question:** Based on INTUIT INC.'s 10-K filed 2026-09-09, what is the disclosed figure for total unrecognized share-based compensation cost for unvested awards for the period ended 2026-07-31, expressed in USD millions?
- **Filing Excerpt:** > lified option exercises and disqualifying dispositions under all share-based payment arrangements $ 2 $ 27 $ 49 At July 31, 2026, there was $ 88 million of unrecognized compensation cost related to unvested stock options with a weighted-average vesting period of 2.6 years.

## BLIND-0080
- **Issuer:** ALLURION TECHNOLOGIES, INC. (ALUR)
- **Filing:** 10-Q/A filed 2025-08-19 (Accession: `0000950170-25-110164`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1964979/000095017025110164/alur-20250331.htm
- **As-Filed SHA-256:** `de1db53b48a43d861f182e0d296f398684dd08e4618c3772a0e8a5267a93b123`
- **Requested Unit:** `USD_millions`
- **Question:** Based on ALLURION TECHNOLOGIES, INC.'s 10-Q/A filed 2025-08-19, what is the disclosed figure for total unrecognized share-based compensation cost for unvested awards for the period ended 2025-03-31, expressed in USD millions?
- **Filing Excerpt:** > As of March 31, 2025, there was approximately $ 3.8 million of unrecognized compensation costs related to unvested stock options granted under the 2010 Plan, 2020 Plan, and 2023 Plan, which is expected to be recognized over a weighted

## BLIND-0081
- **Issuer:** BOEING CO (BA)
- **Filing:** 10-Q filed 2026-07-28 (Accession: `0001628280-26-050038`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/12927/000162828026050038/ba-20260630.htm
- **As-Filed SHA-256:** `f9a31e90ccbf4b36dacdcc321dd4ef959452f01ebfd2539b35d6ee7f970ee9b7`
- **Requested Unit:** `USD_millions`
- **Question:** According to BOEING CO's 10-Q filed 2026-07-28, report total order backlog for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > The increase in contractual backlog of $34,785 million during the six months ended June 30, 2026, was primarily due to a $29,434 million increase in BCA backlog.

## BLIND-0082
- **Issuer:** GENCO SHIPPING & TRADING LTD (GNK)
- **Filing:** 10-K/A filed 2026-04-30 (Accession: `0001140361-26-018263`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1326200/000114036126018263/ef20071597_10ka.htm
- **As-Filed SHA-256:** `727377cae4a07a268a086d7c8f341f26f9b8cd23a0cab90edb9aa30cc995d081`
- **Requested Unit:** `USD_millions`
- **Question:** Based on GENCO SHIPPING & TRADING LTD's 10-K/A filed 2026-04-30, what is the disclosed figure for Adjusted EBITDA for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > In 2025, the Adjusted EBITDA result was approximately $93.0 million, representing an achievement of 100%.

## BLIND-0083
- **Issuer:** THERMO FISHER SCIENTIFIC INC. (TMO)
- **Filing:** 10-Q filed 2026-07-31 (Accession: `0000097745-26-000144`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/97745/000009774526000144/tmo-20260627.htm
- **As-Filed SHA-256:** `1267063413f43f40a328c68564cbac361838132277905ccd396d55d4bdce6a14`
- **Requested Unit:** `USD_millions`
- **Question:** According to THERMO FISHER SCIENTIFIC INC.'s 10-Q filed 2026-07-31, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-27 (in USD millions).
- **Filing Excerpt:** > NOTES TO CONDENSED CONSOLIDATED FINANCIAL STATEMENTS (Unaudited) Credit Facilities The company has a revolving credit facility (the Facility) with a bank group that provides for up to $ 5.00 billion of unsecured multi-currency revolving credit.

## BLIND-0084
- **Issuer:** PACCAR INC (PCAR)
- **Filing:** 10-Q filed 2026-10-28 (Accession: `0001193125-26-436124`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/75362/000119312526436124/pcar-20260930.htm
- **As-Filed SHA-256:** `2bfda946ca7dd481c7c89057ced64dbc9fa1e77db662c06140b4c3694d57ec9a`
- **Requested Unit:** `USD_millions`
- **Question:** In PACCAR INC's 10-Q filed 2026-10-28, what was disaggregated revenue generated outside the United States for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > The effects of currency translation increased PFS revenues by $9.3 million and $65.5 million in the three and nine months ended September 30, 2026, respectively.

## BLIND-0085
- **Issuer:** Zoetis Inc. (ZTS)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001555280-26-000040`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1555280/000155528026000040/zts-20260630.htm
- **As-Filed SHA-256:** `9b67fdecda7e6b6e1e948ca00b8fa79dd433a8ef8d03cc7b852ce6cf75bb429f`
- **Requested Unit:** `USD_millions`
- **Question:** According to Zoetis Inc.'s 10-Q filed 2026-08-06, report the estimated fair value of long-term debt for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > fair value adjustment for interest rate swap contracts ( 17 ) ( 15 ) Long-term debt, net of discount and issuance costs $ 9,048 $ 9,042 The fair value of our long-term debt was $ 8,456 million and $ 8,842 million as of June 30, 2026 and December 31, 2025, respectively, and has been determined using a third-party model that uses si

## BLIND-0086
- **Issuer:** LESAKA TECHNOLOGIES INC (LSAK)
- **Filing:** 10-Q/A filed 2025-09-29 (Accession: `0001562762-25-000241`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1041514/000156276225000241/form10q.htm
- **As-Filed SHA-256:** `899d81a0522cba1abbeb96e3afdcb79b356bbec7c187f97e10d5ce05c9453139`
- **Requested Unit:** `USD_millions`
- **Question:** Based on LESAKA TECHNOLOGIES INC's 10-Q/A filed 2025-09-29, what is the disclosed figure for total order backlog for the period ended 2024-12-31, expressed in USD millions?
- **Filing Excerpt:** > 5,146 $ 307,897 Net loss $ ( 3,040 ) $ ( 35,024 ) $ ( 15,088 ) (A) Revenue during the three and six months ended December 31, 2024 has been restated to correct the misstatements of $ 29.4 million and $ 37.4 million, respectively, discussed in Note 1.

## BLIND-0087
- **Issuer:** SPRUCE POWER HOLDING CORP (SPRU)
- **Filing:** 10-K/A filed 2026-07-24 (Accession: `0001628280-26-049579`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1772720/000162828026049579/spru-20251231.htm
- **As-Filed SHA-256:** `d7cf6692f578b8defa0d4b550ad237147c1859e1cccabc0fca87a113360cfb15`
- **Requested Unit:** `USD_millions`
- **Question:** According to SPRUCE POWER HOLDING CORP's 10-K/A filed 2026-07-24, report total unrecognized share-based compensation cost for unvested awards for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > As of December 31, 2025, there was $ 7.2 million of unrecognized compensation cost related to stock options and restricted stock units which is expected to be recognized over the remaining vesting periods, with a weighted-

## BLIND-0088
- **Issuer:** INTERNATIONAL BUSINESS MACHINES CORP (IBM)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000051143-26-000078`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/51143/000005114326000078/ibm-20260630.htm
- **As-Filed SHA-256:** `e5af0ab5a0b7401b89f5dc4b5c7bf1740faa19aea58d5947bb057f710df82844`
- **Requested Unit:** `USD_millions`
- **Question:** In INTERNATIONAL BUSINESS MACHINES CORP's 10-Q filed 2026-07-23, what was total order backlog for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > At June 30, 2026, backlog was $30.8 billion.

## BLIND-0089
- **Issuer:** Otis Worldwide Corp (OTIS)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0001781335-26-000127`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1781335/000178133526000127/otis-20260930.htm
- **As-Filed SHA-256:** `d8df0e1880e061f0d68e6d4d1c720d618462d6af5320e4fb9089f2aa70d3b497`
- **Requested Unit:** `USD_millions`
- **Question:** According to Otis Worldwide Corp's 10-Q filed 2026-10-29, report total order backlog for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > In the quarter ended March 31, 2026, the Company recorded an out of period adjustment to correct an immaterial error within Equity, recognizing $ 114 million in Noncontrolling interest and Retained earnings (accumulated deficit) resulting from previous step acquisitions.

## BLIND-0090
- **Issuer:** AIR T INC (AIRT)
- **Filing:** 10-K/A filed 2025-08-12 (Accession: `0000353184-25-000069`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/353184/000035318425000069/airt-20250331.htm
- **As-Filed SHA-256:** `0d77ff5aa3709afed0ba3deea21e318e14130ae9fd7fcc7a5b59f4b02b26f81a`
- **Requested Unit:** `USD_millions`
- **Question:** In AIR T INC's 10-K/A filed 2025-08-12, what was the out-of-period error adjustment for the period ended 2025-03-31, in USD millions?
- **Filing Excerpt:** > 149 (421) Segments total 15,595 12,463 3,132 Corporate and Other (8,232) (6,273) (1,959) Adjusted EBITDA $ 7,363 $ 6,190 1,173 Consolidated Adjusted EBITDA for the fiscal year ended March 31, 2025 was $7.4 million, an increase of $1.2 million compared to the prior fiscal year.

## BLIND-0091
- **Issuer:** NEW RITE AID, LLC (N/A)
- **Filing:** 10-K/A filed 2024-07-25 (Accession: `0001558370-24-010167`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/84129/000155837024010167/rad-20230304x10ka.htm
- **As-Filed SHA-256:** `0d7861392b9bebba8b288bf141e68e46f964ce379ef92262edc9e575a47fd921`
- **Requested Unit:** `USD_millions`
- **Question:** In NEW RITE AID, LLC's 10-K/A filed 2024-07-25, what was Adjusted EBITDA for the period ended 2023-03-04, in USD millions?
- **Filing Excerpt:** > ​ 32 Table of Contents Adjusted EBITDA: Our Adjusted EBITDA from continuing operations for fiscal 2023 was $429.2 million or 1.8 percent of revenues, compared to $505.9 million or 2.1 percent of revenues for fiscal 2022.

## BLIND-0092
- **Issuer:** ALLURION TECHNOLOGIES, INC. (ALUR)
- **Filing:** 10-Q/A filed 2025-08-19 (Accession: `0000950170-25-110164`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1964979/000095017025110164/alur-20250331.htm
- **As-Filed SHA-256:** `de1db53b48a43d861f182e0d296f398684dd08e4618c3772a0e8a5267a93b123`
- **Requested Unit:** `USD_millions`
- **Question:** Based on ALLURION TECHNOLOGIES, INC.'s 10-Q/A filed 2025-08-19, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2025-03-31, expressed in USD millions?
- **Filing Excerpt:** > As of March 31, 2025, there was approximately $ 3.8 million of unrecognized compensation costs related to unvested stock options granted under the 2010 Plan, 2020 Plan, and 2023 Plan, which is expected to be recognized over a weighted

## BLIND-0093
- **Issuer:** VirTra, Inc (VTSI)
- **Filing:** 10-Q filed 2026-08-13 (Accession: `0001437749-26-027657`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1085243/000143774926027657/vtsi20260630_10q.htm
- **As-Filed SHA-256:** `b5845c697a6a75a48ad2127509e8410c4b65c4e3dc83697e31f7b83ea79d640d`
- **Requested Unit:** `USD_millions`
- **Question:** According to VirTra, Inc's 10-Q filed 2026-08-13, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > As of June 30, 2026, the Company's backlog was $13.2 million in Capital, $3.8 million in Service and $7.9 million in STEP, for a total of $24.9 million.

## BLIND-0094
- **Issuer:** AirJoule Technologies Corp. (AIRJ)
- **Filing:** 10-Q filed 2026-08-14 (Accession: `0001193125-26-350442`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1855474/000119312526350442/airj-20260630.htm
- **As-Filed SHA-256:** `2ccac3418fa222d37fadbe311b265b763567766fb95d1f3051a4c801414ef5ea`
- **Requested Unit:** `USD_millions`
- **Question:** According to AirJoule Technologies Corp.'s 10-Q filed 2026-08-14, report the prior-period error correction adjustment for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > As a result, the Company recorded an out-of-period adjustment that reduced the Company's investment in AirJoule, LLC by $ 5.0 million as of March 31, 2026 and resulted in an increase in equity loss from investment in AirJoule, LLC of $ 5.0 million for the three months ende

## BLIND-0095
- **Issuer:** Apple Inc. (AAPL)
- **Filing:** 10-Q filed 2026-07-31 (Accession: `0000320193-26-000020`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm
- **As-Filed SHA-256:** `6ab3598de23eae5a1f56ae14f740ee0fc93dfb71aa15b0eee6f1f3ca13d2afd4`
- **Requested Unit:** `USD_millions`
- **Question:** According to Apple Inc.'s 10-Q filed 2026-07-31, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-27 (in USD millions).
- **Filing Excerpt:** > 9,680 Income tax benefit related to share-based compensation expense $ ( 1,122 ) $ ( 795 ) $ ( 3,217 ) $ ( 2,870 ) As of June 27, 2026, the total unrecognized compensation cost related to outstanding RSUs was $ 26.7 billion, which the Company expects to recognize over a weighted-average period of 2.7 years.

## BLIND-0096
- **Issuer:** HERSHEY CO (HSY)
- **Filing:** 10-Q filed 2026-07-30 (Accession: `0001628280-26-050900`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/47111/000162828026050900/hsy-20260628.htm
- **As-Filed SHA-256:** `2e8d92b358513660a59194a19d448b90bb0b2d2cba49cfc6cc975a7f79a6fce6`
- **Requested Unit:** `USD_millions`
- **Question:** Based on HERSHEY CO's 10-Q filed 2026-07-30, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-28, expressed in USD millions?
- **Filing Excerpt:** > As of June 28, 2026, we maintained a $ 1.875 billion unsecured revolving credit facility with the option to increase the aggregate amount of the commitments by up to $ 1 billion with the consent of the lenders.

## BLIND-0097
- **Issuer:** AbbVie Inc. (ABBV)
- **Filing:** 10-Q filed 2026-08-03 (Accession: `0001551152-26-000026`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1551152/000155115226000026/abbv-20260630.htm
- **As-Filed SHA-256:** `2fa53cf4cdc973c5e6d3f09590d42d559c3fd9f61b363fd091d5ed9f1ebabe8c`
- **Requested Unit:** `USD_millions`
- **Question:** According to AbbVie Inc.'s 10-Q filed 2026-08-03, report Adjusted EBITDA for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > As of June 30, 2026, $ 11 million of unrecognized compensation cost related to stock options is expected to be recognized as expense over approximately the next two years .

## BLIND-0098
- **Issuer:** Nutex Health Inc. (NUTX)
- **Filing:** 10-Q/A filed 2025-11-18 (Accession: `0001628280-25-052951`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1479681/000162828025052951/nutx-20250331.htm
- **As-Filed SHA-256:** `46e61bba5edc638e4bd997342163d005ce104aa38a1e6958a859480fc6b9f308`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Nutex Health Inc.'s 10-Q/A filed 2025-11-18, what is the disclosed figure for non-GAAP Adjusted Net Income for the period ended 2025-03-31, expressed in USD millions?
- **Filing Excerpt:** > 39 Table of Cont ents Adjusted EBITDA for the three months ended March 31, 2025 increased to $72.8 million from $(0.4) million for the comparable period 2024 .

## BLIND-0099
- **Issuer:** AGILENT TECHNOLOGIES, INC. (A)
- **Filing:** 10-Q filed 2026-09-01 (Accession: `0001090872-26-000064`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1090872/000109087226000064/a-20260731.htm
- **As-Filed SHA-256:** `0eafd4d7b7978f8b8d7db2f72715d62b2d1c3b5acac246b2c16fa716c8719654`
- **Requested Unit:** `USD_millions`
- **Question:** In AGILENT TECHNOLOGIES, INC.'s 10-Q filed 2026-09-01, what was the estimated fair value of long-term debt for the period ended 2026-07-31, in USD millions?
- **Filing Excerpt:** > As of July 31, 2026, the fair value of our senior notes was $ 3,749 million with a carrying value of $ 3,928 million.

## BLIND-0100
- **Issuer:** Blaize Holdings, Inc. (BZAI)
- **Filing:** 10-Q/A filed 2026-07-02 (Accession: `0001871638-26-000035`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1871638/000187163826000035/blz-20260331.htm
- **As-Filed SHA-256:** `ba6d99a0f7eb075a40d5a5a8d82878daba21df73e571315ffc5c809e6e9bd0b8`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Blaize Holdings, Inc.'s 10-Q/A filed 2026-07-02, what is the disclosed figure for the out-of-period error adjustment for the period ended 2026-03-31, expressed in USD millions?
- **Filing Excerpt:** > As of March 31, 2026, there was $ 62.8 million of total unrecognized compensation cost related to the Employee Earnout Shares.

## BLIND-0101
- **Issuer:** HALLADOR ENERGY CO (HNRG)
- **Filing:** 10-Q filed 2026-08-10 (Accession: `0001104659-26-093468`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/788965/000110465926093468/hnrg-20260630x10q.htm
- **As-Filed SHA-256:** `6f9f3572e30d72f1a9c3d272f5863726ef32d22e58357741a868479fa2341da3`
- **Requested Unit:** `USD_millions`
- **Question:** According to HALLADOR ENERGY CO's 10-Q filed 2026-08-10, report the prior-period error correction adjustment for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > Depreciation, Depletion and Amortization increased by $4.0 million compared to the second quarter of 2025, largely as a result of a $4.8 million out-of-period adjustment recorded during the second quarter of 2025 due to an overstatement of depreciation, depletion and amortization expense in the first quarter

## BLIND-0102
- **Issuer:** Salesforce, Inc. (CRM)
- **Filing:** 10-Q filed 2026-08-27 (Accession: `0001108524-26-000190`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1108524/000110852426000190/crm-20260731.htm
- **As-Filed SHA-256:** `e64d5b5847e7999a0fa395a4001078ff6f891b18056e309d17d57a3c2a305227`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Salesforce, Inc.'s 10-Q filed 2026-08-27, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-07-31, expressed in USD millions?
- **Filing Excerpt:** > The Revolving Loan Credit Agreement provides for a $ 5.0 billion unsecured revolving credit facility ("Credit Facility") and matures in October 2029.

## BLIND-0103
- **Issuer:** Accelerant Holdings (ARX)
- **Filing:** 10-Q filed 2026-11-12 (Accession: `0001997350-26-000023`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1997350/000199735026000023/arx-20260930.htm
- **As-Filed SHA-256:** `ac9364e3925e573ba2bd7a338610c131cdaabf9410dba1ac15a758c17a9d5517`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Accelerant Holdings's 10-Q filed 2026-11-12, what is the disclosed figure for Adjusted EBITDA for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > Adjusted EBITDA was $73.8 million and $215.1 million for three and nine months ended September 30, 2026, respectively, representing increases of $14.6 million (or 25%) and $

## BLIND-0104
- **Issuer:** CORNING INC /NY (GLW)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000024741-26-000255`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/24741/000002474126000255/glw-20260630.htm
- **As-Filed SHA-256:** `dc8414f312c533bbd357a62226a51641209b3189b6a581ff2fb37c286917719c`
- **Requested Unit:** `USD_millions`
- **Question:** In CORNING INC /NY's 10-Q filed 2026-07-29, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Debt Based on borrowing rates currently available to us for loans with similar terms and maturities, the fair value of long-term debt was $ 7.4 billion and $ 7.3 billion compared to recorded book values of $ 7.8 billion and $ 7.6 billion as of June 30, 2026 and December 31, 2025, respective

## BLIND-0105
- **Issuer:** OLAPLEX HOLDINGS, INC. (N/A)
- **Filing:** 10-K/A filed 2026-04-30 (Accession: `0001193125-26-197345`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1868726/000119312526197345/d132542d10ka.htm
- **As-Filed SHA-256:** `15bd35876929343b18472f98ed5a4500da81f0fe54ac8695cd241dd9f2ac3baf`
- **Requested Unit:** `USD_millions`
- **Question:** According to OLAPLEX HOLDINGS, INC.'s 10-K/A filed 2026-04-30, report total order backlog for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > nnual cash bonuses would pay out at one hundred percent (100%) of target upon achievement of fiscal year 2025 net sales of $423 million and adjusted EBITDA of $89 million.

## BLIND-0106
- **Issuer:** ECOLAB INC. (ECL)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001628280-26-053886`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/31462/000162828026053886/ecl-20260630.htm
- **As-Filed SHA-256:** `0e859f1e5f0b51c5f39b7df2c3ff21a22c24b5bbce8406aca802f5b0391d6b55`
- **Requested Unit:** `USD_millions`
- **Question:** In ECOLAB INC.'s 10-Q filed 2026-08-06, what was total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > le 5.4 11.0 Long-term debt, current maturities 1,265.7 759.4 Total $ 1,271.1 $ 870.4 Lines of Credit As of June 30, 2026, the Company had a $ 2.0 billion multi-year revolving credit facility which expires in March 2030.

## BLIND-0107
- **Issuer:** Spectrum Brands Holdings, Inc. (SPB)
- **Filing:** 10-K/A filed 2026-01-23 (Accession: `0000109177-26-000003`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/109177/000010917726000003/spb-20250930.htm
- **As-Filed SHA-256:** `225e882c0f10ba96d4cfbab4a7b2f2f69cf7bea1c90a152162064ea63ad00def`
- **Requested Unit:** `USD_millions`
- **Question:** According to Spectrum Brands Holdings, Inc.'s 10-K/A filed 2026-01-23, report non-GAAP Free Cash Flow for the period ended 2025-09-30 (in USD millions).
- **Filing Excerpt:** > d the focus of the Company to maximize cash flow; recognized operating cash flow from continuing operations of $204.1 million with adjusted free cash flow of $170.7 million exceeding our committed cash flow goals.

## BLIND-0108
- **Issuer:** QuidelOrtho Corp (QDEL)
- **Filing:** 10-K/A filed 2024-08-01 (Accession: `0001906324-24-000043`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1906324/000190632424000043/qdel-20231231.htm
- **As-Filed SHA-256:** `95748e9878c273cda49b96d541cbfc3d947ec69f6bcd9ddd680c2ce250894bf0`
- **Requested Unit:** `USD_millions`
- **Question:** According to QuidelOrtho Corp's 10-K/A filed 2024-08-01, report the out-of-period error adjustment for the period ended 2023-12-31 (in USD millions).
- **Filing Excerpt:** > An out-of-period adjustment was included in fiscal year 2023 to increase goodwill and decrease Accumulated other comprehensive loss by $ 15.5 million.

## BLIND-0109
- **Issuer:** Broadcom Inc. (AVGO)
- **Filing:** 10-Q filed 2026-09-10 (Accession: `0001730168-26-000080`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1730168/000173016826000080/avgo-20260802.htm
- **As-Filed SHA-256:** `2e582e2f7764fb367b1a7b089efc68c9e81792001160823e9759d5af63dc70c4`
- **Requested Unit:** `USD_millions`
- **Question:** In Broadcom Inc.'s 10-Q filed 2026-09-10, what was Adjusted EBITDA for the period ended 2026-08-02, in USD millions?
- **Filing Excerpt:** > Fair Value of Debt As of August 2, 2026, the estimated aggregate fair value of our debt was $ 55,990 million, which was determined using quoted prices from less active markets or other observable inputs.

## BLIND-0110
- **Issuer:** TSS, Inc. (TSSI)
- **Filing:** 10-Q/A filed 2026-08-14 (Accession: `0001654954-26-007668`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1320760/000165495426007668/tssi_10qa.htm
- **As-Filed SHA-256:** `a134a116fda96c938e82a6932de29802942326e48088274ea3f65d233f9a0e33`
- **Requested Unit:** `USD_millions`
- **Question:** In TSS, Inc.'s 10-Q/A filed 2026-08-14, what was remaining performance obligations expected to be recognized as revenue for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, total remaining performance obligations and deferred revenue were $ 115 million.

## BLIND-0111
- **Issuer:** American Airlines Group Inc. (AAL)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000006201-26-000052`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/6201/000000620126000052/aal-20260630.htm
- **As-Filed SHA-256:** `774402ad041db60a265a6fa0bb9da083d36c602aeb85092641ca2d2a842b1434`
- **Requested Unit:** `USD_millions`
- **Question:** Based on American Airlines Group Inc.'s 10-Q filed 2026-07-23, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > (Unaudited) (1) Includes a revolving credit facility that provides for borrowing capacity of up to $ 350 million.

## BLIND-0112
- **Issuer:** Quanex Building Products CORP (NX)
- **Filing:** 10-K filed 2026-12-11 (Accession: `0001423221-26-000118`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1423221/000142322126000118/nx-20261031.htm
- **As-Filed SHA-256:** `f63ccd28343e07022dcd2fd78837307c73dd6fd4b05dc090aa88b2bce14ce981`
- **Requested Unit:** `USD_millions`
- **Question:** In Quanex Building Products CORP's 10-K filed 2026-12-11, what was Adjusted EBITDA for the period ended 2026-10-31, in USD millions?
- **Filing Excerpt:** > 7 Table of Contents Sales Backlog Given the short lead times involved in our business, we have a backlog of approximately $63.4 million a s of October 31, 2026.

## BLIND-0113
- **Issuer:** GoodRx Holdings, Inc. (GDRX)
- **Filing:** 10-Q/A filed 2026-11-24 (Accession: `0001809519-26-000228`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1809519/000180951926000228/gdrx-20260630.htm
- **As-Filed SHA-256:** `75eb6d56509a85571d16135e04bc4b1be33863f00e4109737883a2ca9729ec9b`
- **Requested Unit:** `USD_millions`
- **Question:** According to GoodRx Holdings, Inc.'s 10-Q/A filed 2026-11-24, report Adjusted EBITDA for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > n ; • Net income and net income margin were $19.6 million and 8.8% , respectively, compared to $12.8 million and 6.3% , respectively; and • Adjusted EBITDA and Adjusted EBITDA Margin were $79.5 million and 35.7% , respectively, compared to $69.4 million and 34.2% , respectively.

## BLIND-0114
- **Issuer:** GoodRx Holdings, Inc. (GDRX)
- **Filing:** 10-Q/A filed 2026-11-24 (Accession: `0001809519-26-000228`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1809519/000180951926000228/gdrx-20260630.htm
- **As-Filed SHA-256:** `75eb6d56509a85571d16135e04bc4b1be33863f00e4109737883a2ca9729ec9b`
- **Requested Unit:** `USD_millions`
- **Question:** In GoodRx Holdings, Inc.'s 10-Q/A filed 2026-11-24, what was total order backlog for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > n ; • Net income and net income margin were $19.6 million and 8.8% , respectively, compared to $12.8 million and 6.3% , respectively; and • Adjusted EBITDA and Adjusted EBITDA Margin were $79.5 million and 35.7% , respectively, compared to $69.4 million and 34.2% , respectively.

## BLIND-0115
- **Issuer:** Lazydays Holdings, Inc. (N/A)
- **Filing:** 10-K/A filed 2025-04-30 (Accession: `0001628280-25-021100`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1721741/000162828025021100/gorv-20241231.htm
- **As-Filed SHA-256:** `017b3d887650eeb61336b42a5e8ab771b1024b8240b50eafdada8d545e4c689a`
- **Requested Unit:** `USD_millions`
- **Question:** According to Lazydays Holdings, Inc.'s 10-K/A filed 2025-04-30, report the authorized commercial paper program limit for the period ended 2024-12-31 (in USD millions).
- **Filing Excerpt:** > Management identified an error in the calculation of the Company's fourth quarter 2024 fair value of warrant liabilities, which error resulted in an overstatement of the Company's previously reported warrant liabilities and loss on change in fair value of warrant liabilities of $ 16.3 million.

## BLIND-0116
- **Issuer:** AES CORP (AES)
- **Filing:** 10-Q filed 2026-11-03 (Accession: `0000874761-26-000156`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/874761/000087476126000156/aes-20260930.htm
- **As-Filed SHA-256:** `a32e1f0af9ca510a8dee98ff8e7bebea4552f92c53cb066a4dae673d80cbf86c`
- **Requested Unit:** `USD_millions`
- **Question:** According to AES CORP's 10-Q filed 2026-11-03, report Adjusted EBITDA for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > Adjusted EBITDA, a non-GAAP measure, increased $260 million, from $830 million to $1,090 million, driven by higher energy and capacity sales and prices in the spot market, and higher retail rates and demand at our utilities; partially o

## BLIND-0117
- **Issuer:** Snap Inc (SNAP)
- **Filing:** 10-Q filed 2026-08-04 (Accession: `0001564408-26-000052`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1564408/000156440826000052/snap-20260630.htm
- **As-Filed SHA-256:** `ea9a6928931b81fd778580f9c3035795b12ef71bd4d609a6236d95ca2b0f1073`
- **Requested Unit:** `USD_millions`
- **Question:** According to Snap Inc's 10-Q filed 2026-08-04, report the estimated fair value of long-term debt for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > • Free Cash Flow was $120.5 million , compared to $23.8 million in the prior year.

## BLIND-0118
- **Issuer:** CALAVO GROWERS INC (N/A)
- **Filing:** 10-K/A filed 2026-03-02 (Accession: `0001104659-26-022338`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1133470/000110465926022338/cvgw-20251031x10ka.htm
- **As-Filed SHA-256:** `7160f57a74f70056ca1c4ec36c0160fd628e5c55c3cf358dd1cf309648689fff`
- **Requested Unit:** `USD_millions`
- **Question:** Based on CALAVO GROWERS INC's 10-K/A filed 2026-03-02, what is the disclosed figure for non-GAAP Adjusted Net Income for the period ended 2025-10-31, expressed in USD millions?
- **Filing Excerpt:** > Fiscal year 2025 Adjusted Net Income was $28.9 million, which was below the performance threshold.

## BLIND-0119
- **Issuer:** AMETEK INC/ (AME)
- **Filing:** 10-Q filed 2026-11-03 (Accession: `0001037868-26-000196`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1037868/000103786826000196/ame-20260930.htm
- **As-Filed SHA-256:** `686320be3acf0bb6fa958137a25c6065021f92c52d23846de4a49f57a922477b`
- **Requested Unit:** `USD_millions`
- **Question:** According to AMETEK INC/'s 10-Q filed 2026-11-03, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > The Company's backlog of unfilled orders at September 30, 2026 was a record $4,540.5 million, an increase of $959.0 million or 26.8% compared with $3,581.5 million at December 31, 2025.

## BLIND-0120
- **Issuer:** Lazydays Holdings, Inc. (N/A)
- **Filing:** 10-K/A filed 2025-04-30 (Accession: `0001628280-25-021100`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1721741/000162828025021100/gorv-20241231.htm
- **As-Filed SHA-256:** `017b3d887650eeb61336b42a5e8ab771b1024b8240b50eafdada8d545e4c689a`
- **Requested Unit:** `USD_millions`
- **Question:** In Lazydays Holdings, Inc.'s 10-K/A filed 2025-04-30, what was the prior-period error correction adjustment for the period ended 2024-12-31, in USD millions?
- **Filing Excerpt:** > Management identified an error in the calculation of the Company's fourth quarter 2024 fair value of warrant liabilities, which error resulted in an overstatement of the Company's previously reported warrant liabilities and loss on change in fair value of warrant liabilities of $ 16.3 million.

## BLIND-0121
- **Issuer:** ILLINOIS TOOL WORKS INC (ITW)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0000049826-26-000049`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/49826/000004982626000049/itw-20260630.htm
- **As-Filed SHA-256:** `b77ea217b51e5f802378b72129c8b62f7905e0a26c0b14600d04706adfda105c`
- **Requested Unit:** `USD_millions`
- **Question:** In ILLINOIS TOOL WORKS INC's 10-Q filed 2026-08-06, what was the out-of-period error adjustment for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, the Company had $839 million of cash and equivalents on hand and no outstanding borrowings under its $ 3.0 billion revolving credit facility.

## BLIND-0122
- **Issuer:** HUMANA INC (HUM)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000049071-26-000050`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/49071/000004907126000050/hum-20260630.htm
- **As-Filed SHA-256:** `e349e80ec86657dc9aa60820bc56c68d2a916d8c9c7612331f5e253b98adf545`
- **Requested Unit:** `USD_millions`
- **Question:** According to HUMANA INC's 10-Q filed 2026-07-29, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > Revolving Credit Agreements In May 2025, we entered into an amended and restated 5-year , $ 5.0 billion unsecured revolving credit agreement.

## BLIND-0123
- **Issuer:** 3M CO (MMM)
- **Filing:** 10-Q filed 2026-07-21 (Accession: `0000066740-26-000246`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/66740/000006674026000246/mmm-20260630.htm
- **As-Filed SHA-256:** `550cd83744770e1607986151ad94273d550ed72c5582e9924f90d926bac87ecc`
- **Requested Unit:** `USD_millions`
- **Question:** Based on 3M CO's 10-Q filed 2026-07-21, what is the disclosed figure for Adjusted EBITDA for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > In April 2026, 3M and a subsidiary entered into a $ 1.43 billion unsecured term loan facility and a $ 200 million revolving credit facility, each with a variable rate and a 364-day term, replacing a facility established in March 2026.

## BLIND-0124
- **Issuer:** CATERPILLAR INC (CAT)
- **Filing:** 10-Q filed 2026-08-05 (Accession: `0000018230-26-000046`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/18230/000001823026000046/cat-20260630.htm
- **As-Filed SHA-256:** `0a040244edd7314d0a719205a6d7015cd92ea0be3e4f0acf4ecdeea9e77f0999`
- **Requested Unit:** `USD_millions`
- **Question:** Based on CATERPILLAR INC's 10-Q filed 2026-08-05, what is the disclosed figure for the foreign currency translation impact on consolidated revenue for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > l and legal matters" of Part I, Item 1 "Financial Statements." Order Backlog At the end of the second quarter of 2026, the dollar amount of backlog believed to be firm was approximately $72.1 billion, about $9.4 billion higher than the first quarter of 2026.

## BLIND-0125
- **Issuer:** ADOBE INC. (ADBE)
- **Filing:** 10-Q filed 2026-09-22 (Accession: `0000796343-26-000156`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm
- **As-Filed SHA-256:** `b5c0bd8d8db3cf584dcbed05dbe02c16a67f550c16f65da41d857d3cd2e8911a`
- **Requested Unit:** `USD_millions`
- **Question:** In ADOBE INC.'s 10-Q filed 2026-09-22, what was the estimated fair value of long-term debt for the period ended 2026-08-28, in USD millions?
- **Filing Excerpt:** > Assets and Liabilities Measured at Fair Value on a Nonrecurring Basis The fair value of our senior notes was $ 6.03 billion as of August 28, 2026, excluding the associated interest rate swaps, based on observable market prices in less active markets and categoriz

## BLIND-0126
- **Issuer:** Ramaco Resources, Inc. (METC)
- **Filing:** 10-K/A filed 2026-07-24 (Accession: `0001104659-26-086668`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1687187/000110465926086668/metc-20251231x10ka.htm
- **As-Filed SHA-256:** `56191ab94f936d9173aa32281c1495eb682dc5d515f69ec40d1e0ed25b5c24f6`
- **Requested Unit:** `USD_millions`
- **Question:** In Ramaco Resources, Inc.'s 10-K/A filed 2026-07-24, what was the estimated fair value of long-term debt for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > Fair Value -The Company's 2029 Senior Notes had an estimated fair value of $ 58.3 million and $ 58.1 million at December 31, 2025 and December 31, 2024, respectively.

## BLIND-0127
- **Issuer:** OPKO HEALTH, INC. (OPK)
- **Filing:** 10-Q/A filed 2026-08-28 (Accession: `0001193125-26-374509`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/944809/000119312526374509/opk-20260630.htm
- **As-Filed SHA-256:** `a2c3829b991922d689d77211965565e6407f3d1f0a741d8e39d5e2488e004c01`
- **Requested Unit:** `USD_millions`
- **Question:** In OPKO HEALTH, INC.'s 10-Q/A filed 2026-08-28, what was total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Under the terms of the Restated Pfizer Agreement we received non-refundable and non-creditable upfront payments of $ 295.0 million and are eligible to receive up to an additional $ 275.0 million upon the achievement of certain regulatory milestones.

## BLIND-0128
- **Issuer:** Oportun Financial Corp (OPRT)
- **Filing:** 10-K/A filed 2025-04-30 (Accession: `0001193125-25-107464`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1538716/000119312525107464/d933860d10ka.htm
- **As-Filed SHA-256:** `c6f901a01ca3fc927707801c4f02a9f3a56d5051321cffa659b979a59c3579dd`
- **Requested Unit:** `USD_millions`
- **Question:** In Oportun Financial Corp's 10-K/A filed 2025-04-30, what was Adjusted EBITDA for the period ended 2024-12-31, in USD millions?
- **Filing Excerpt:** > on, an improvement of $101 million compared to 2023 • Adjusted Net Income of $29 million, an improvement of $100 million compared to 2023 • Adjusted EBITDA of $105 million, an increase of $86 million compared to 2023 • Portfolio yield of 33.5%, an increase of 125 basis points compared to 32.2% in 2023 Addition

## BLIND-0129
- **Issuer:** MICROSOFT CORP (MSFT)
- **Filing:** 10-K filed 2026-07-29 (Accession: `0001193125-26-323660`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm
- **As-Filed SHA-256:** `9bd5ab7eebaf27cac580dc7d781563491b72842afd116e46f60c054dd8a7ac95`
- **Requested Unit:** `USD_millions`
- **Question:** Based on MICROSOFT CORP's 10-K filed 2026-07-29, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > Revenue allocated to remaining performance obligations related to the commercial portion of revenue was $ 678 billion as of June 30, 2026, with a weighted average duration of approximately 2.3 years.

## BLIND-0130
- **Issuer:** AMAZON COM INC (AMZN)
- **Filing:** 10-Q filed 2026-10-30 (Accession: `0001018724-26-000040`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1018724/000101872426000040/amzn-20260930.htm
- **As-Filed SHA-256:** `df67391a21a4154d07e708876a46aab6215ba6411b4b22c1df1b3a1ed27b0fa8`
- **Requested Unit:** `USD_millions`
- **Question:** In AMAZON COM INC's 10-Q filed 2026-10-30, what was the foreign currency translation impact on consolidated revenue for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > Changes in foreign exchange rates reduced net sales by $896 million for Q3 2026, and increased net sales by $2.1 billion for the nine months ended September 30, 2026.

## BLIND-0131
- **Issuer:** GENCO SHIPPING & TRADING LTD (GNK)
- **Filing:** 10-K/A filed 2026-04-30 (Accession: `0001140361-26-018263`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1326200/000114036126018263/ef20071597_10ka.htm
- **As-Filed SHA-256:** `727377cae4a07a268a086d7c8f341f26f9b8cd23a0cab90edb9aa30cc995d081`
- **Requested Unit:** `USD_millions`
- **Question:** Based on GENCO SHIPPING & TRADING LTD's 10-K/A filed 2026-04-30, what is the disclosed figure for total order backlog for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > In 2025, the Adjusted EBITDA result was approximately $93.0 million, representing an achievement of 100%.

## BLIND-0132
- **Issuer:** CATERPILLAR INC (CAT)
- **Filing:** 10-Q filed 2026-08-05 (Accession: `0000018230-26-000046`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/18230/000001823026000046/cat-20260630.htm
- **As-Filed SHA-256:** `0a040244edd7314d0a719205a6d7015cd92ea0be3e4f0acf4ecdeea9e77f0999`
- **Requested Unit:** `USD_millions`
- **Question:** Based on CATERPILLAR INC's 10-Q filed 2026-08-05, what is the disclosed figure for total order backlog for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > l and legal matters" of Part I, Item 1 "Financial Statements." Order Backlog At the end of the second quarter of 2026, the dollar amount of backlog believed to be firm was approximately $72.1 billion, about $9.4 billion higher than the first quarter of 2026.

## BLIND-0133
- **Issuer:** DUCOMMUN INC /DE/ (DCO)
- **Filing:** 10-K/A filed 2026-05-08 (Accession: `0001628280-26-032536`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/30305/000162828026032536/dco-20251231.htm
- **As-Filed SHA-256:** `ee0025efbe9edbfc1818970adf089fa134ae65c55a6d0d181bfdf47fd1de5194`
- **Requested Unit:** `USD_millions`
- **Question:** In DUCOMMUN INC /DE/'s 10-K/A filed 2026-05-08, what was Adjusted EBITDA for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > 25: • Net revenues of $824.8 million (As Restated) • Net loss of $37.4 million, or 4.5% of net revenues, or $2.50 per share (As Restated) • Adjusted EBITDA of $136.1 million, or 16.5% of net revenues (As Restated) 28 Table of Contents RESULTS OF OPERATIONS 2025 Compared to 2024 (As Restated) The following table

## BLIND-0134
- **Issuer:** ADOBE INC. (ADBE)
- **Filing:** 10-Q filed 2026-09-22 (Accession: `0000796343-26-000156`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm
- **As-Filed SHA-256:** `b5c0bd8d8db3cf584dcbed05dbe02c16a67f550c16f65da41d857d3cd2e8911a`
- **Requested Unit:** `USD_millions`
- **Question:** According to ADOBE INC.'s 10-Q filed 2026-09-22, report total order backlog for the period ended 2026-08-28 (in USD millions).
- **Filing Excerpt:** > Assets and Liabilities Measured at Fair Value on a Nonrecurring Basis The fair value of our senior notes was $ 6.03 billion as of August 28, 2026, excluding the associated interest rate swaps, based on observable market prices in less active markets and categoriz

## BLIND-0135
- **Issuer:** MORGAN STANLEY (MS)
- **Filing:** 10-Q filed 2026-08-04 (Accession: `0000895421-26-000212`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/895421/000089542126000212/ms-20260630.htm
- **As-Filed SHA-256:** `bb63098ad69e3c7ff12d35a3ba56574ff811ef2f0625948ecd22a5326bb21138`
- **Requested Unit:** `USD_millions`
- **Question:** Based on MORGAN STANLEY's 10-Q filed 2026-08-04, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, the carrying amount of standby letters of credit and other financial guarantees issued includes an allowance for credit losses of $ 102 million.

## BLIND-0136
- **Issuer:** OPKO HEALTH, INC. (OPK)
- **Filing:** 10-Q/A filed 2026-08-28 (Accession: `0001193125-26-374509`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/944809/000119312526374509/opk-20260630.htm
- **As-Filed SHA-256:** `a2c3829b991922d689d77211965565e6407f3d1f0a741d8e39d5e2488e004c01`
- **Requested Unit:** `USD_millions`
- **Question:** In OPKO HEALTH, INC.'s 10-Q/A filed 2026-08-28, what was the prior-period error correction adjustment for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Under the terms of the Restated Pfizer Agreement we received non-refundable and non-creditable upfront payments of $ 295.0 million and are eligible to receive up to an additional $ 275.0 million upon the achievement of certain regulatory milestones.

## BLIND-0137
- **Issuer:** HUMANA INC (HUM)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000049071-26-000050`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/49071/000004907126000050/hum-20260630.htm
- **As-Filed SHA-256:** `e349e80ec86657dc9aa60820bc56c68d2a916d8c9c7612331f5e253b98adf545`
- **Requested Unit:** `USD_millions`
- **Question:** According to HUMANA INC's 10-Q filed 2026-07-29, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > Revolving Credit Agreements In May 2025, we entered into an amended and restated 5-year , $ 5.0 billion unsecured revolving credit agreement.

## BLIND-0138
- **Issuer:** TIC Solutions, Inc. (TIC)
- **Filing:** 10-K/A filed 2026-04-30 (Accession: `0001628280-26-028570`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2032966/000162828026028570/tic-20251231.htm
- **As-Filed SHA-256:** `fbb23877e391ca352061000aa5ac153e7fc4062389789bbb29e42b3418f04ce1`
- **Requested Unit:** `USD_millions`
- **Question:** In TIC Solutions, Inc.'s 10-K/A filed 2026-04-30, what was remaining performance obligations expected to be recognized as revenue for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > on Committee determined that the annual cash incentive compensation paid to our NEOs would be based on performance against the consolidated Adjusted EBITDA of $186 million for which the executive would receive 100% of his or her target bonus.

## BLIND-0139
- **Issuer:** VISA INC. (V)
- **Filing:** 10-K filed 2026-11-05 (Accession: `0001403161-26-000134`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1403161/000140316126000134/v-20260930.htm
- **As-Filed SHA-256:** `793e5f019a5f586a9e3aabd8f5b0b30c13a131bad3dfa251b49ee4141528ae42`
- **Requested Unit:** `USD_millions`
- **Question:** In VISA INC.'s 10-K filed 2026-11-05, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > As of September 30, 2026, there was $ 31 million of total unrecognized compensation cost related to unvested options, which is expected to be recognized over a weighted-average period of approximately 0.42 year.

## BLIND-0140
- **Issuer:** WILLIS LEASE FINANCE CORP (WLFC)
- **Filing:** 10-K/A filed 2026-03-30 (Accession: `0001018164-26-000041`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1018164/000101816426000041/wlfc-20251231.htm
- **As-Filed SHA-256:** `5cf8f8d336e5fe998f61510d9500cba052283dff8a4e39caa4fcca8742338f64`
- **Requested Unit:** `USD_millions`
- **Question:** In WILLIS LEASE FINANCE CORP's 10-K/A filed 2026-03-30, what was Adjusted EBITDA for the period ended 2025-12-31, in USD millions?
- **Filing Excerpt:** > Adjusted EBITDA was approximately $459.1 million and $393.7 million for the years ended December 31, 2025 and 2024, respectively.

## BLIND-0141
- **Issuer:** DANAHER CORP /DE/ (DHR)
- **Filing:** 10-Q filed 2026-07-21 (Accession: `0000313616-26-000161`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/313616/000031361626000161/dhr-20260626.htm
- **As-Filed SHA-256:** `c4b37f2e8549fc01a4985ad213bd9a100ae3dd73bb03e2199e3042565f65e2c1`
- **Requested Unit:** `USD_millions`
- **Question:** According to DANAHER CORP /DE/'s 10-Q filed 2026-07-21, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-26 (in USD millions).
- **Filing Excerpt:** > As of June 26, 2026, $ 357 million of total unrecognized compensation cost related to RSUs/PSUs is expected to be recognized over a weighted average period of approximately two years .

## BLIND-0142
- **Issuer:** Zoetis Inc. (ZTS)
- **Filing:** 10-Q filed 2026-08-06 (Accession: `0001555280-26-000040`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1555280/000155528026000040/zts-20260630.htm
- **As-Filed SHA-256:** `9b67fdecda7e6b6e1e948ca00b8fa79dd433a8ef8d03cc7b852ce6cf75bb429f`
- **Requested Unit:** `USD_millions`
- **Question:** In Zoetis Inc.'s 10-Q filed 2026-08-06, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > fair value adjustment for interest rate swap contracts ( 17 ) ( 15 ) Long-term debt, net of discount and issuance costs $ 9,048 $ 9,042 The fair value of our long-term debt was $ 8,456 million and $ 8,842 million as of June 30, 2026 and December 31, 2025, respectively, and has been determined using a third-party model that uses si

## BLIND-0143
- **Issuer:** Salesforce, Inc. (CRM)
- **Filing:** 10-Q filed 2026-08-27 (Accession: `0001108524-26-000190`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1108524/000110852426000190/crm-20260731.htm
- **As-Filed SHA-256:** `e64d5b5847e7999a0fa395a4001078ff6f891b18056e309d17d57a3c2a305227`
- **Requested Unit:** `USD_millions`
- **Question:** According to Salesforce, Inc.'s 10-Q filed 2026-08-27, report Adjusted EBITDA for the period ended 2026-07-31 (in USD millions).
- **Filing Excerpt:** > The Revolving Loan Credit Agreement provides for a $ 5.0 billion unsecured revolving credit facility ("Credit Facility") and matures in October 2029.

## BLIND-0144
- **Issuer:** BOEING CO (BA)
- **Filing:** 10-Q filed 2026-07-28 (Accession: `0001628280-26-050038`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/12927/000162828026050038/ba-20260630.htm
- **As-Filed SHA-256:** `f9a31e90ccbf4b36dacdcc321dd4ef959452f01ebfd2539b35d6ee7f970ee9b7`
- **Requested Unit:** `USD_millions`
- **Question:** According to BOEING CO's 10-Q filed 2026-07-28, report Adjusted EBITDA for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > The increase in contractual backlog of $34,785 million during the six months ended June 30, 2026, was primarily due to a $29,434 million increase in BCA backlog.

## BLIND-0145
- **Issuer:** UNIVERSAL DISPLAY CORP \PA\ (OLED)
- **Filing:** 10-Q filed 2026-10-28 (Accession: `0001193125-26-436148`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1005284/000119312526436148/oled-20260930.htm
- **As-Filed SHA-256:** `ce0ef02209d421b332c7657bebaa381af4bd6d79c7616a92d976469f616a9ba8`
- **Requested Unit:** `USD_millions`
- **Question:** Based on UNIVERSAL DISPLAY CORP \PA\'s 10-Q filed 2026-10-28, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > the result of an $11.1 million favorable period-over-period change in the cumulative catch-up adjustment for royalty and license fees and a $7.1 million out-of-period adjustment that reduced royalty and license fees in the prior-year period, partially offset by lower unit material volume and changes in customer mix.

## BLIND-0146
- **Issuer:** S&P Global Inc. (SPGI)
- **Filing:** 10-Q filed 2026-07-28 (Accession: `0000064040-26-000045`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/64040/000006404026000045/spgi-20260630.htm
- **As-Filed SHA-256:** `9d2bdf83e3070b6186360a92cf8f4d4dc7e4b0ea12fb5495f1e1810137593d13`
- **Requested Unit:** `USD_millions`
- **Question:** According to S&P Global Inc.'s 10-Q filed 2026-07-28, report Adjusted EBITDA for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > During the second quarter of 2026, Mobility Global entered into a $ 500 million senior unsecured revolving credit facility, which was undrawn as of June 30, 2026, and became the sole responsibility of Mobility Global after the Separation.

## BLIND-0147
- **Issuer:** MICROSOFT CORP (MSFT)
- **Filing:** 10-K filed 2026-07-29 (Accession: `0001193125-26-323660`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm
- **As-Filed SHA-256:** `9bd5ab7eebaf27cac580dc7d781563491b72842afd116e46f60c054dd8a7ac95`
- **Requested Unit:** `USD_millions`
- **Question:** Based on MICROSOFT CORP's 10-K filed 2026-07-29, what is the disclosed figure for remaining performance obligations expected to be recognized as revenue for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > Revenue allocated to remaining performance obligations related to the commercial portion of revenue was $ 678 billion as of June 30, 2026, with a weighted average duration of approximately 2.3 years.

## BLIND-0148
- **Issuer:** RTX Corp (RTX)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000101829-26-000027`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/101829/000010182926000027/rtx-20260630.htm
- **As-Filed SHA-256:** `ce0d52b5f98ac4ff5742cc8c246a3b9e80446c6480ed405e25d1abd66c4d9b67`
- **Requested Unit:** `USD_millions`
- **Question:** In RTX Corp's 10-Q filed 2026-07-23, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Defense Backlog and Bookings - Backlog was $86 billion as of June 30, 2026 and $75 billion as of December 31, 2025.

## BLIND-0149
- **Issuer:** AAON, INC. (AAON)
- **Filing:** 10-Q/A filed 2026-11-09 (Accession: `0000824142-26-000086`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/824142/000082414226000086/aaon-20260331.htm
- **As-Filed SHA-256:** `bbcc5990b6adaacb8587a307ab5b7d9b91fb891c18a1bb9d23ec863c3908788f`
- **Requested Unit:** `USD_millions`
- **Question:** Based on AAON, INC.'s 10-Q/A filed 2026-11-09, what is the disclosed figure for total unrecognized share-based compensation cost for unvested awards for the period ended 2026-03-31, expressed in USD millions?
- **Filing Excerpt:** > At March 31, 2026, unrecognized compensation cost related to unvested restricted stock awards was approximately $ 11.6 million which is expected to be recognized over a weighted average period of 2.5 years.

## BLIND-0150
- **Issuer:** NEW RITE AID, LLC (N/A)
- **Filing:** 10-K/A filed 2024-07-25 (Accession: `0001558370-24-010167`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/84129/000155837024010167/rad-20230304x10ka.htm
- **As-Filed SHA-256:** `0d7861392b9bebba8b288bf141e68e46f964ce379ef92262edc9e575a47fd921`
- **Requested Unit:** `USD_millions`
- **Question:** In NEW RITE AID, LLC's 10-K/A filed 2024-07-25, what was the estimated fair value of long-term debt for the period ended 2023-03-04, in USD millions?
- **Filing Excerpt:** > ​ 32 Table of Contents Adjusted EBITDA: Our Adjusted EBITDA from continuing operations for fiscal 2023 was $429.2 million or 1.8 percent of revenues, compared to $505.9 million or 2.1 percent of revenues for fiscal 2022.

## BLIND-0151
- **Issuer:** Karman Holdings Inc. (KRMN)
- **Filing:** 10-Q filed 2026-11-06 (Accession: `0001193125-26-450476`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2040127/000119312526450476/krmn-20260930.htm
- **As-Filed SHA-256:** `20a0ce153d5829ce235289401030df2fb3da150069b937448b59e063686aceda`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Karman Holdings Inc.'s 10-Q filed 2026-11-06, what is the disclosed figure for the out-of-period error adjustment for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > During the three months ended September 30, 2026, the Company recorded a $ 3.3 million out-of-period adjustment to correct the prior capitalization of debt issuance costs that should have been expensed in connection with the Third Amendment during the

## BLIND-0152
- **Issuer:** PACCAR INC (PCAR)
- **Filing:** 10-Q filed 2026-10-28 (Accession: `0001193125-26-436124`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/75362/000119312526436124/pcar-20260930.htm
- **As-Filed SHA-256:** `2bfda946ca7dd481c7c89057ced64dbc9fa1e77db662c06140b4c3694d57ec9a`
- **Requested Unit:** `USD_millions`
- **Question:** Based on PACCAR INC's 10-Q filed 2026-10-28, what is the disclosed figure for the foreign currency translation impact on consolidated revenue for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > The effects of currency translation increased PFS revenues by $9.3 million and $65.5 million in the three and nine months ended September 30, 2026, respectively.

## BLIND-0153
- **Issuer:** Snap Inc (SNAP)
- **Filing:** 10-Q filed 2026-08-04 (Accession: `0001564408-26-000052`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1564408/000156440826000052/snap-20260630.htm
- **As-Filed SHA-256:** `ea9a6928931b81fd778580f9c3035795b12ef71bd4d609a6236d95ca2b0f1073`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Snap Inc's 10-Q filed 2026-08-04, what is the disclosed figure for non-GAAP Free Cash Flow for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > • Free Cash Flow was $120.5 million , compared to $23.8 million in the prior year.

## BLIND-0154
- **Issuer:** CIM Opportunity Zone Fund, L.P. (N/A)
- **Filing:** 10-Q filed 2026-11-13 (Accession: `0001765107-26-000032`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1765107/000176510726000032/cim-20260930.htm
- **As-Filed SHA-256:** `3b30633343040380acc5b5e0364893094d631ea57df1ad89a762f2e5e041c93a`
- **Requested Unit:** `USD_millions`
- **Question:** According to CIM Opportunity Zone Fund, L.P.'s 10-Q filed 2026-11-13, report Adjusted EBITDA for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > During the nine months ended September 30, 2026, the Fund recorded an out of period adjustment related to ARO for the Fund's solar facilities, which adjustment included $ 26.4 million to asset retirement obligations with an offset of $ 21.9 million to solar facilities, $ 1.4 million to accumulated depreciation and amortiz

## BLIND-0155
- **Issuer:** Otis Worldwide Corp (OTIS)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0001781335-26-000127`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1781335/000178133526000127/otis-20260930.htm
- **As-Filed SHA-256:** `d8df0e1880e061f0d68e6d4d1c720d618462d6af5320e4fb9089f2aa70d3b497`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Otis Worldwide Corp's 10-Q filed 2026-10-29, what is the disclosed figure for the out-of-period error adjustment for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > In the quarter ended March 31, 2026, the Company recorded an out of period adjustment to correct an immaterial error within Equity, recognizing $ 114 million in Noncontrolling interest and Retained earnings (accumulated deficit) resulting from previous step acquisitions.

## BLIND-0156
- **Issuer:** RTX Corp (RTX)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000101829-26-000027`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/101829/000010182926000027/rtx-20260630.htm
- **As-Filed SHA-256:** `ce0d52b5f98ac4ff5742cc8c246a3b9e80446c6480ed405e25d1abd66c4d9b67`
- **Requested Unit:** `USD_millions`
- **Question:** Based on RTX Corp's 10-Q filed 2026-07-23, what is the disclosed figure for total order backlog for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > Defense Backlog and Bookings - Backlog was $86 billion as of June 30, 2026 and $75 billion as of December 31, 2025.

## BLIND-0157
- **Issuer:** CBIZ, Inc. (N/A)
- **Filing:** 10-K/A filed 2026-08-04 (Accession: `0000944148-26-000094`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/944148/000094414826000094/cbz-20251231.htm
- **As-Filed SHA-256:** `079f90b2d21336f0bb5747a73c29a6a558fbba6741c287a05924f6cf400d4133`
- **Requested Unit:** `USD_millions`
- **Question:** Based on CBIZ, Inc.'s 10-K/A filed 2026-08-04, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > ties") providing for $2,000.0 million in senior secured credit facilities, consisting of a $1,400.0 million term loan (the "Term Loan") and $600.0 million revolving credit facility (the "Revolving Credit Facility").

## BLIND-0158
- **Issuer:** CrowdStrike Holdings, Inc. (CRWD)
- **Filing:** 10-Q filed 2026-08-27 (Accession: `0001535527-26-000031`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1535527/000153552726000031/crwd-20260731.htm
- **As-Filed SHA-256:** `ede8e8099ab3e2031c6e4bffded82899fc0e41d220e79c95117b6ea4b828d3b2`
- **Requested Unit:** `USD_millions`
- **Question:** In CrowdStrike Holdings, Inc.'s 10-Q filed 2026-08-27, what was total order backlog for the period ended 2026-07-31, in USD millions?
- **Filing Excerpt:** > As of July 31, 2026, we had backlog of approximately $5.9 billion.

## BLIND-0159
- **Issuer:** I-ON Digital Corp. (IONI)
- **Filing:** 10-Q/A filed 2026-11-23 (Accession: `0001493152-26-053827`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1580490/000149315226053827/form10-qa.htm
- **As-Filed SHA-256:** `edc78c0c8ca3f551532f79fd3a3a62123af8cb69432cf25c99af05ec4c1046ca`
- **Requested Unit:** `USD_millions`
- **Question:** Based on I-ON Digital Corp.'s 10-Q/A filed 2026-11-23, what is the disclosed figure for the out-of-period error adjustment for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > The restated results include digital assets received as investment return of approximately $ 3.14 million, a gain on the exchange of intangible assets of approximately $ 4.06 million, a gain on settlement of debt of approximately $ 0.44 million,

## BLIND-0160
- **Issuer:** LOCKHEED MARTIN CORP (LMT)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0001628280-26-049411`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/936468/000162828026049411/lmt-20260628.htm
- **As-Filed SHA-256:** `87cebd34825a8a58e6dd73feb1900bb42695bfecfe88724ae78f3a2c45bb6b7e`
- **Requested Unit:** `USD_millions`
- **Question:** In LOCKHEED MARTIN CORP's 10-Q filed 2026-07-23, what was total order backlog for the period ended 2026-06-28, in USD millions?
- **Filing Excerpt:** > The increase in backlog of $ 36.8 billion during the six months ended June 28, 2026 was primarily due to an undefinitized contractual action (UCA) awarded for the THAAD program at o

## BLIND-0161
- **Issuer:** HESS CORP (N/A)
- **Filing:** 10-Q filed 2025-05-08 (Accession: `0001628280-25-023790`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/4447/000162828025023790/hes-20250331.htm
- **As-Filed SHA-256:** `e38ab3e0f2592baed88fcff2b028d79ae5f92b998fe86e036fcec09b15c7704e`
- **Requested Unit:** `USD_millions`
- **Question:** Based on HESS CORP's 10-Q filed 2025-05-08, what is the disclosed figure for non-GAAP Free Cash Flow for the period ended 2025-03-31, expressed in USD millions?
- **Filing Excerpt:** > Excluding items affecting comparability of earnings between periods, adjusted net income was $563 million in the first quarter of 2025.

## BLIND-0162
- **Issuer:** Spectrum Brands Holdings, Inc. (SPB)
- **Filing:** 10-K/A filed 2026-01-23 (Accession: `0000109177-26-000003`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/109177/000010917726000003/spb-20250930.htm
- **As-Filed SHA-256:** `225e882c0f10ba96d4cfbab4a7b2f2f69cf7bea1c90a152162064ea63ad00def`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Spectrum Brands Holdings, Inc.'s 10-K/A filed 2026-01-23, what is the disclosed figure for the estimated fair value of long-term debt for the period ended 2025-09-30, expressed in USD millions?
- **Filing Excerpt:** > d the focus of the Company to maximize cash flow; recognized operating cash flow from continuing operations of $204.1 million with adjusted free cash flow of $170.7 million exceeding our committed cash flow goals.

## BLIND-0163
- **Issuer:** General Fusion Group Ltd. (GFUZ)
- **Filing:** 10-Q/A filed 2026-09-04 (Accession: `0001104659-26-105499`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2074850/000110465926105499/gfuz-20260331x10qa.htm
- **As-Filed SHA-256:** `dfb29e33f73eeeff15280146c0bedab101b4751fb6e2d284cbb56415a05c13b7`
- **Requested Unit:** `USD_millions`
- **Question:** In General Fusion Group Ltd.'s 10-Q/A filed 2026-09-04, what was remaining performance obligations expected to be recognized as revenue for the period ended 2026-03-31, in USD millions?
- **Filing Excerpt:** > bination will be approximately 60,000,000 (the "Closing Shares") New SVIII common shares ("Common Shares") to be authorized pursuant to the Restated Articles, based on a Company valuation of $600 million.

## BLIND-0164
- **Issuer:** HALLADOR ENERGY CO (HNRG)
- **Filing:** 10-Q filed 2026-08-10 (Accession: `0001104659-26-093468`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/788965/000110465926093468/hnrg-20260630x10q.htm
- **As-Filed SHA-256:** `6f9f3572e30d72f1a9c3d272f5863726ef32d22e58357741a868479fa2341da3`
- **Requested Unit:** `USD_millions`
- **Question:** In HALLADOR ENERGY CO's 10-Q filed 2026-08-10, what was the out-of-period error adjustment for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > Depreciation, Depletion and Amortization increased by $4.0 million compared to the second quarter of 2025, largely as a result of a $4.8 million out-of-period adjustment recorded during the second quarter of 2025 due to an overstatement of depreciation, depletion and amortization expense in the first quarter

## BLIND-0165
- **Issuer:** MOVING iMAGE TECHNOLOGIES INC. (MITQ)
- **Filing:** 10-K/A filed 2025-09-29 (Accession: `0001437749-25-029978`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1770236/000143774925029978/mitq20250927_10ka.htm
- **As-Filed SHA-256:** `468d0bd8d49bf9da170e5f8ac55fcfabd1253804310ce02c83259aaef4095fbb`
- **Requested Unit:** `USD_millions`
- **Question:** Based on MOVING iMAGE TECHNOLOGIES INC.'s 10-K/A filed 2025-09-29, what is the disclosed figure for total order backlog for the period ended 2025-06-30, expressed in USD millions?
- **Filing Excerpt:** > Backlog Our sales backlog at June 30, 2025 was approximately $7.52 million, which represents orders currently planned for April 30, 2026 shipment.

## BLIND-0166
- **Issuer:** CapForce Inc. (CFOR)
- **Filing:** 10-Q filed 2026-12-17 (Accession: `0001829126-26-013566`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1293818/000182912626013566/capforceinc_10q.htm
- **As-Filed SHA-256:** `350d01713595a4e2f1c1832865f300895f441121ac4b521440bfe446a43c8d7a`
- **Requested Unit:** `USD_millions`
- **Question:** According to CapForce Inc.'s 10-Q filed 2026-12-17, report remaining performance obligations expected to be recognized as revenue for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > uring the quarter ended December 31, 2025, CapForce International satisfied the remaining performance obligations under the engagement and earned aggregate equity consideration with a stated contractual value of $26.0 million, consisting of $12.0 million attributable to the original 2.1% interest previously assigned to CapForce International b

## BLIND-0167
- **Issuer:** American Airlines Group Inc. (AAL)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000006201-26-000052`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/6201/000000620126000052/aal-20260630.htm
- **As-Filed SHA-256:** `774402ad041db60a265a6fa0bb9da083d36c602aeb85092641ca2d2a842b1434`
- **Requested Unit:** `USD_millions`
- **Question:** According to American Airlines Group Inc.'s 10-Q filed 2026-07-23, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > (Unaudited) (1) Includes a revolving credit facility that provides for borrowing capacity of up to $ 350 million.

## BLIND-0168
- **Issuer:** FLOWSERVE CORP (FLS)
- **Filing:** 10-Q filed 2026-07-29 (Accession: `0000030625-26-000020`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/30625/000003062526000020/fls-20260630.htm
- **As-Filed SHA-256:** `691102cfc3424b65309235f40de9a11ae87db2bbd399a052e37053db8aac55f3`
- **Requested Unit:** `USD_millions`
- **Question:** According to FLOWSERVE CORP's 10-Q filed 2026-07-29, report the prior-period error correction adjustment for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > Backlog of $3.3 billion at June 30, 2026 increased by $468.2 million, or 16.3%, as compared to December 31, 2025.

## BLIND-0169
- **Issuer:** BWX Technologies, Inc. (BWXT)
- **Filing:** 10-Q/A filed 2026-08-05 (Accession: `0001486957-26-000044`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1486957/000148695726000044/bwxt-20260630.htm
- **As-Filed SHA-256:** `a7055e55a294c277a9eacea16e05e3902056ee5a61ec0950209b15240f632c01`
- **Requested Unit:** `USD_millions`
- **Question:** Based on BWX Technologies, Inc.'s 10-Q/A filed 2026-08-05, what is the disclosed figure for the prior-period error correction adjustment for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > The value of unexercised options excluded from backlog as of June 30, 2026, including previous awards, was approximately $1,400 million.

## BLIND-0170
- **Issuer:** AMAZON COM INC (AMZN)
- **Filing:** 10-Q filed 2026-10-30 (Accession: `0001018724-26-000040`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1018724/000101872426000040/amzn-20260930.htm
- **As-Filed SHA-256:** `df67391a21a4154d07e708876a46aab6215ba6411b4b22c1df1b3a1ed27b0fa8`
- **Requested Unit:** `USD_millions`
- **Question:** According to AMAZON COM INC's 10-Q filed 2026-10-30, report total order backlog for the period ended 2026-09-30 (in USD millions).
- **Filing Excerpt:** > Changes in foreign exchange rates reduced net sales by $896 million for Q3 2026, and increased net sales by $2.1 billion for the nine months ended September 30, 2026.

## BLIND-0171
- **Issuer:** PFIZER INC (PFE)
- **Filing:** 10-Q filed 2026-08-04 (Accession: `0000078003-26-000095`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/78003/000007800326000095/pfe-20260628.htm
- **As-Filed SHA-256:** `eeb5df7a010e36578521435b347c1949378c2f995408fe684e7437b9de0892ef`
- **Requested Unit:** `USD_millions`
- **Question:** According to PFIZER INC's 10-Q filed 2026-08-04, report total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-28 (in USD millions).
- **Filing Excerpt:** > Debt Capacity--Lines of Credit --As of the date of the filing of this Form 10-Q, we had access to a $7.0 billion committed revolving credit facility maturing in October 2030, which may be used for general corporate purposes including to support our global commercial paper borrowings.

## BLIND-0172
- **Issuer:** Calumet, Inc. /DE (CLMT)
- **Filing:** 10-Q/A filed 2025-11-10 (Accession: `0002013745-25-000021`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2013745/000201374525000021/clmt-20250630x10qa.htm
- **As-Filed SHA-256:** `7152961fd4eee97cf61f35d712d4d3b62baf48187183a58aed05197292249645`
- **Requested Unit:** `USD_millions`
- **Question:** According to Calumet, Inc. /DE's 10-Q/A filed 2025-11-10, report Adjusted EBITDA for the period ended 2025-06-30 (in USD millions).
- **Filing Excerpt:** > Specialty Products and Solutions segment Adjusted EBITDA was $66.8 million in the second quarter 2025 versus $72.7 million in the second quarter 2024.

## BLIND-0173
- **Issuer:** CBIZ, Inc. (N/A)
- **Filing:** 10-K/A filed 2026-08-04 (Accession: `0000944148-26-000094`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/944148/000094414826000094/cbz-20251231.htm
- **As-Filed SHA-256:** `079f90b2d21336f0bb5747a73c29a6a558fbba6741c287a05924f6cf400d4133`
- **Requested Unit:** `USD_millions`
- **Question:** According to CBIZ, Inc.'s 10-K/A filed 2026-08-04, report Adjusted EBITDA for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > ties") providing for $2,000.0 million in senior secured credit facilities, consisting of a $1,400.0 million term loan (the "Term Loan") and $600.0 million revolving credit facility (the "Revolving Credit Facility").

## BLIND-0174
- **Issuer:** Innovex International, Inc. (INVX)
- **Filing:** 10-K/A filed 2024-07-08 (Accession: `0000950170-24-082104`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1042893/000095017024082104/drq-20231231.htm
- **As-Filed SHA-256:** `45a104aafe491b359505fd993f7192bc6a0f3ef0045c973ae8399c2a60244875`
- **Requested Unit:** `USD_millions`
- **Question:** In Innovex International, Inc.'s 10-K/A filed 2024-07-08, what was total borrowing capacity under the revolving credit facility for the period ended 2023-12-31, in USD millions?
- **Filing Excerpt:** > The Company's product backlog was approximately $262.8 million and $240.9 million at December 31, 2023 and 2022, respectively.

## BLIND-0175
- **Issuer:** Alphabet Inc. (GOOGL)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0001652044-26-000084`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1652044/000165204426000084/goog-20260930.htm
- **As-Filed SHA-256:** `9370ec3eb1f85415c48563407fd4a417e5580ad703d7c795a1a4199bf3eeb859`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Alphabet Inc.'s 10-Q filed 2026-10-29, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > Debt Short-Term Debt We have a commercial paper program of up to $ 25.0 billion, which is used for general corporate purposes.

## BLIND-0176
- **Issuer:** QuidelOrtho Corp (QDEL)
- **Filing:** 10-K/A filed 2024-08-01 (Accession: `0001906324-24-000043`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1906324/000190632424000043/qdel-20231231.htm
- **As-Filed SHA-256:** `95748e9878c273cda49b96d541cbfc3d947ec69f6bcd9ddd680c2ce250894bf0`
- **Requested Unit:** `USD_millions`
- **Question:** In QuidelOrtho Corp's 10-K/A filed 2024-08-01, what was the prior-period error correction adjustment for the period ended 2023-12-31, in USD millions?
- **Filing Excerpt:** > An out-of-period adjustment was included in fiscal year 2023 to increase goodwill and decrease Accumulated other comprehensive loss by $ 15.5 million.

## BLIND-0177
- **Issuer:** INTUIT INC. (INTU)
- **Filing:** 10-K filed 2026-09-09 (Accession: `0000896878-26-000037`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/896878/000089687826000037/intu-20260731.htm
- **As-Filed SHA-256:** `462130db507ac7a5c67490ffe1a6114efe8e5467a56aa7b3e50bc1b696fa71ee`
- **Requested Unit:** `USD_millions`
- **Question:** According to INTUIT INC.'s 10-K filed 2026-09-09, report Adjusted EBITDA for the period ended 2026-07-31 (in USD millions).
- **Filing Excerpt:** > lified option exercises and disqualifying dispositions under all share-based payment arrangements $ 2 $ 27 $ 49 At July 31, 2026, there was $ 88 million of unrecognized compensation cost related to unvested stock options with a weighted-average vesting period of 2.6 years.

## BLIND-0178
- **Issuer:** GENERAL ELECTRIC CO (GE)
- **Filing:** 10-Q filed 2026-07-16 (Accession: `0000040545-26-000049`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/40545/000004054526000049/ge-20260630.htm
- **As-Filed SHA-256:** `083ed8da8ad52eb89e26c0d85c9b6eab9aa05daca7579770a6bbf37790cf1e18`
- **Requested Unit:** `USD_millions`
- **Question:** Based on GENERAL ELECTRIC CO's 10-Q filed 2026-07-16, what is the disclosed figure for total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > We expect to recognize revenue as we satisfy our remaining performance obligations as follows: (1) equipment-related remaining performance obligation of $ 32,085 million, of which 32 %, 54 % and 91 % is expected to be satisfied within 1 , 2 and 5 years, respectively; and (2) services-related remaining perfor

## BLIND-0179
- **Issuer:** Discover Financial Services (N/A)
- **Filing:** 10-Q/A filed 2024-12-23 (Accession: `0001393612-24-000074`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1393612/000139361224000074/dfs-20240331.htm
- **As-Filed SHA-256:** `0e2731a43c20a524a5384d997075e65d7f0f85d1c4913db8907a60d4fe5cfa5d`
- **Requested Unit:** `USD_millions`
- **Question:** In Discover Financial Services's 10-Q/A filed 2024-12-23, what was the prior-period error correction adjustment for the period ended 2024-03-31, in USD millions?
- **Filing Excerpt:** > Upon recognizing the revenue error correction under the Alternative Approach, the Company will have restated cumulative discount and interchange revenue by a total of approximately $992 million as of June 30, 2023, and $1,047 million as of December 31, 2023.

## BLIND-0180
- **Issuer:** GENERAL ELECTRIC CO (GE)
- **Filing:** 10-Q filed 2026-07-16 (Accession: `0000040545-26-000049`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/40545/000004054526000049/ge-20260630.htm
- **As-Filed SHA-256:** `083ed8da8ad52eb89e26c0d85c9b6eab9aa05daca7579770a6bbf37790cf1e18`
- **Requested Unit:** `USD_millions`
- **Question:** According to GENERAL ELECTRIC CO's 10-Q filed 2026-07-16, report remaining performance obligations expected to be recognized as revenue for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > We expect to recognize revenue as we satisfy our remaining performance obligations as follows: (1) equipment-related remaining performance obligation of $ 32,085 million, of which 32 %, 54 % and 91 % is expected to be satisfied within 1 , 2 and 5 years, respectively; and (2) services-related remaining perfor

## BLIND-0181
- **Issuer:** MORGAN STANLEY (MS)
- **Filing:** 10-Q filed 2026-08-04 (Accession: `0000895421-26-000212`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/895421/000089542126000212/ms-20260630.htm
- **As-Filed SHA-256:** `bb63098ad69e3c7ff12d35a3ba56574ff811ef2f0625948ecd22a5326bb21138`
- **Requested Unit:** `USD_millions`
- **Question:** In MORGAN STANLEY's 10-Q filed 2026-08-04, what was outstanding standby letters of credit for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, the carrying amount of standby letters of credit and other financial guarantees issued includes an allowance for credit losses of $ 102 million.

## BLIND-0182
- **Issuer:** TARGET CORP (TGT)
- **Filing:** 10-Q filed 2026-08-28 (Accession: `0000027419-26-000042`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/27419/000002741926000042/tgt-20260801.htm
- **As-Filed SHA-256:** `06224d1569e8160f26a7ec3e4f11fd7b7a05c8d85e3bbb7e29aabdd7d01c3757`
- **Requested Unit:** `USD_millions`
- **Question:** Based on TARGET CORP's 10-Q filed 2026-08-28, what is the disclosed figure for non-GAAP Adjusted Net Income for the period ended 2026-08-01, expressed in USD millions?
- **Filing Excerpt:** > ment Date Maturity Date Principal Amount Interest Rate (Fixed) April 2026 April 2026 $ 1,000 2.50 % In August 2026, we obtained a committed $ 4.0 billion unsecured revolving credit facility that will expire in August 2031.

## BLIND-0183
- **Issuer:** FEDEX CORP (FDX)
- **Filing:** 10-K filed 2026-07-20 (Accession: `0001048911-26-000105`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1048911/000104891126000105/fdx-20260531.htm
- **As-Filed SHA-256:** `20b1fe94e55baabc4436f2a9c557d0d500a4fbc9343608086e068145142a9e2f`
- **Requested Unit:** `USD_millions`
- **Question:** In FEDEX CORP's 10-K filed 2026-07-20, what was the estimated fair value of long-term debt for the period ended 2026-05-31, in USD millions?
- **Filing Excerpt:** > As disclosed in Note 6 to the accompanying consolidated financial statements, we had outstanding fixed-rate long-term debt (exclusive of finance leases) with an estimated fair value of $20.9 billion at May 31, 2026 and outstanding fixed-rate long-term debt (exclusive of finance leases) with an estimated fair value of $17.2 billion at -6

## BLIND-0184
- **Issuer:** Great Lakes Dredge & Dock CORP (N/A)
- **Filing:** 10-K/A filed 2026-03-09 (Accession: `0001193125-26-097043`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1372020/000119312526097043/gldd-20251231.htm
- **As-Filed SHA-256:** `f1c4058fd7926f8e8d2cd282b7529b0903abfdc9291041c2c40697a32988dc45`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Great Lakes Dredge & Dock CORP's 10-K/A filed 2026-03-09, what is the disclosed figure for the out-of-period error adjustment for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > The revenue value remaining in backlog related to the projects totaled approximately $ 554.4 million.

## BLIND-0185
- **Issuer:** AMETEK INC/ (AME)
- **Filing:** 10-Q filed 2026-11-03 (Accession: `0001037868-26-000196`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1037868/000103786826000196/ame-20260930.htm
- **As-Filed SHA-256:** `686320be3acf0bb6fa958137a25c6065021f92c52d23846de4a49f57a922477b`
- **Requested Unit:** `USD_millions`
- **Question:** In AMETEK INC/'s 10-Q filed 2026-11-03, what was total order backlog for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > The Company's backlog of unfilled orders at September 30, 2026 was a record $4,540.5 million, an increase of $959.0 million or 26.8% compared with $3,581.5 million at December 31, 2025.

## BLIND-0186
- **Issuer:** CapForce Inc. (CFOR)
- **Filing:** 10-Q filed 2026-12-17 (Accession: `0001829126-26-013566`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1293818/000182912626013566/capforceinc_10q.htm
- **As-Filed SHA-256:** `350d01713595a4e2f1c1832865f300895f441121ac4b521440bfe446a43c8d7a`
- **Requested Unit:** `USD_millions`
- **Question:** In CapForce Inc.'s 10-Q filed 2026-12-17, what was total borrowing capacity under the revolving credit facility for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > uring the quarter ended December 31, 2025, CapForce International satisfied the remaining performance obligations under the engagement and earned aggregate equity consideration with a stated contractual value of $26.0 million, consisting of $12.0 million attributable to the original 2.1% interest previously assigned to CapForce International b

## BLIND-0187
- **Issuer:** Quantum Computing Inc. (QUBT)
- **Filing:** 10-K/A filed 2024-09-11 (Accession: `0001213900-24-077754`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1758009/000121390024077754/ea0213439-10ka1_quantum.htm
- **As-Filed SHA-256:** `23c826e2bf1826e7253d828126540164d2067d180fcf50533c74a610c193d71c`
- **Requested Unit:** `USD_millions`
- **Question:** According to Quantum Computing Inc.'s 10-K/A filed 2024-09-11, report total borrowing capacity under the revolving credit facility for the period ended 2023-12-31 (in USD millions).
- **Filing Excerpt:** > ted during the years ended December 31, 2023 and 2022 was $ 1.38 per share and $ 2.39 per share, respectively, and as of December 31, 2023, total unrecognized compensation cost related to common stock options was $ 5.8 million, which is expected to be recognized over a period of 4.0 years.

## BLIND-0188
- **Issuer:** ASPEN AEROGELS INC (ASPN)
- **Filing:** 10-K/A filed 2026-03-23 (Accession: `0001193125-26-119892`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1145986/000119312526119892/aspn-20251231.htm
- **As-Filed SHA-256:** `a3c4b246e546d0a215b7e49425f871f5d51dc0ea12ffe53793036216a1a2650f`
- **Requested Unit:** `USD_millions`
- **Question:** According to ASPEN AEROGELS INC's 10-K/A filed 2026-03-23, report the estimated fair value of long-term debt for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > As of December 31, 2025, total unrecognized compensation cost related to RSUs of $ 2.3 million is expected to be recognized over a weighted average period of 1.72 years.

## BLIND-0189
- **Issuer:** PITNEY BOWES INC /DE/ (PBI)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0001628280-26-068089`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/78814/000162828026068089/pbi-20260930.htm
- **As-Filed SHA-256:** `95f81cfd7e69cc00ceb9608fae9bc730e9226975f0580c22a4bf1427a5ff15ed`
- **Requested Unit:** `USD_millions`
- **Question:** Based on PITNEY BOWES INC /DE/'s 10-Q filed 2026-10-29, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-09-30, expressed in USD millions?
- **Filing Excerpt:** > We maintain a $ 450 million revolving credit facility (increased from $ 400 million in the first quarter of 2026) that matures in May 2031.

## BLIND-0190
- **Issuer:** Apple Inc. (AAPL)
- **Filing:** 10-Q filed 2026-07-31 (Accession: `0000320193-26-000020`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm
- **As-Filed SHA-256:** `6ab3598de23eae5a1f56ae14f740ee0fc93dfb71aa15b0eee6f1f3ca13d2afd4`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Apple Inc.'s 10-Q filed 2026-07-31, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-27, expressed in USD millions?
- **Filing Excerpt:** > 9,680 Income tax benefit related to share-based compensation expense $ ( 1,122 ) $ ( 795 ) $ ( 3,217 ) $ ( 2,870 ) As of June 27, 2026, the total unrecognized compensation cost related to outstanding RSUs was $ 26.7 billion, which the Company expects to recognize over a weighted-average period of 2.7 years.

## BLIND-0191
- **Issuer:** AbbVie Inc. (ABBV)
- **Filing:** 10-Q filed 2026-08-03 (Accession: `0001551152-26-000026`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1551152/000155115226000026/abbv-20260630.htm
- **As-Filed SHA-256:** `2fa53cf4cdc973c5e6d3f09590d42d559c3fd9f61b363fd091d5ed9f1ebabe8c`
- **Requested Unit:** `USD_millions`
- **Question:** In AbbVie Inc.'s 10-Q filed 2026-08-03, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > As of June 30, 2026, $ 11 million of unrecognized compensation cost related to stock options is expected to be recognized as expense over approximately the next two years .

## BLIND-0192
- **Issuer:** LESAKA TECHNOLOGIES INC (LSAK)
- **Filing:** 10-Q/A filed 2025-09-29 (Accession: `0001562762-25-000241`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1041514/000156276225000241/form10q.htm
- **As-Filed SHA-256:** `899d81a0522cba1abbeb96e3afdcb79b356bbec7c187f97e10d5ce05c9453139`
- **Requested Unit:** `USD_millions`
- **Question:** Based on LESAKA TECHNOLOGIES INC's 10-Q/A filed 2025-09-29, what is the disclosed figure for the prior-period error correction adjustment for the period ended 2024-12-31, expressed in USD millions?
- **Filing Excerpt:** > 5,146 $ 307,897 Net loss $ ( 3,040 ) $ ( 35,024 ) $ ( 15,088 ) (A) Revenue during the three and six months ended December 31, 2024 has been restated to correct the misstatements of $ 29.4 million and $ 37.4 million, respectively, discussed in Note 1.

## BLIND-0193
- **Issuer:** Nutex Health Inc. (NUTX)
- **Filing:** 10-Q/A filed 2025-11-18 (Accession: `0001628280-25-052951`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1479681/000162828025052951/nutx-20250331.htm
- **As-Filed SHA-256:** `46e61bba5edc638e4bd997342163d005ce104aa38a1e6958a859480fc6b9f308`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Nutex Health Inc.'s 10-Q/A filed 2025-11-18, what is the disclosed figure for Adjusted EBITDA for the period ended 2025-03-31, expressed in USD millions?
- **Filing Excerpt:** > 39 Table of Cont ents Adjusted EBITDA for the three months ended March 31, 2025 increased to $72.8 million from $(0.4) million for the comparable period 2024 .

## BLIND-0194
- **Issuer:** AMERICAN TOWER CORP /MA/ (AMT)
- **Filing:** 10-Q filed 2026-07-28 (Accession: `0001053507-26-000133`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1053507/000105350726000133/amt-20260630.htm
- **As-Filed SHA-256:** `2e6f2606b62e86a4a02ed39fa76f0337217dda0872dfb8e860fa3fc770d413d1`
- **Requested Unit:** `USD_millions`
- **Question:** According to AMERICAN TOWER CORP /MA/'s 10-Q filed 2026-07-28, report remaining performance obligations expected to be recognized as revenue for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > evolving credit facility, as amended and restated on December 8, 2021, as further amended, (the "2021 Multicurrency Credit Facility"), (ii) $ 4.0 billion senior unsecured revolving credit facility, as amended and restated on December 8, 2021, as further amended, (the "2021 Credit Facility") and (iii) $ 1.0 billion unsecured term loan,

## BLIND-0195
- **Issuer:** AAON, INC. (AAON)
- **Filing:** 10-Q/A filed 2026-11-09 (Accession: `0000824142-26-000086`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/824142/000082414226000086/aaon-20260331.htm
- **As-Filed SHA-256:** `bbcc5990b6adaacb8587a307ab5b7d9b91fb891c18a1bb9d23ec863c3908788f`
- **Requested Unit:** `USD_millions`
- **Question:** Based on AAON, INC.'s 10-Q/A filed 2026-11-09, what is the disclosed figure for Adjusted EBITDA for the period ended 2026-03-31, expressed in USD millions?
- **Filing Excerpt:** > At March 31, 2026, unrecognized compensation cost related to unvested restricted stock awards was approximately $ 11.6 million which is expected to be recognized over a weighted average period of 2.5 years.

## BLIND-0196
- **Issuer:** INTEL CORP (INTC)
- **Filing:** 10-Q filed 2026-07-24 (Accession: `0000050863-26-000157`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/50863/000005086326000157/intc-20260627.htm
- **As-Filed SHA-256:** `1d533247fdd9ca5e0394439ccd322255b8316d471e3241f961bc142cff4b2cfe`
- **Requested Unit:** `USD_millions`
- **Question:** In INTEL CORP's 10-Q filed 2026-07-24, what was the authorized commercial paper program limit for the period ended 2026-06-27, in USD millions?
- **Filing Excerpt:** > Under our commercial paper program, we have an ongoing authorization from our Board of Directors to borrow up to $10.0 billion.

## BLIND-0197
- **Issuer:** Airsculpt Technologies, Inc. (AIRS)
- **Filing:** 10-K/A filed 2026-04-06 (Accession: `0001870940-26-000021`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1870940/000187094026000021/airs-20251231.htm
- **As-Filed SHA-256:** `b8b7c068e71ace48d123a75e992969f7844c6f00462dbc9a6bd92810c4e54459`
- **Requested Unit:** `USD_millions`
- **Question:** Based on Airsculpt Technologies, Inc.'s 10-K/A filed 2026-04-06, what is the disclosed figure for Adjusted EBITDA for the period ended 2025-12-31, expressed in USD millions?
- **Filing Excerpt:** > 25, 2024, and 2023, respectively; • Net loss was $(11.7) million, $(8.0) million and $(4.2) million in 2025, 2024 and 2023, respectively; • Adjusted EBITDA* was $12.5 million, $21.0 million and $43.5 million in 2025, 2024 and 2023, respectively; • Adjusted EBITDA Margin* was 8.2%, 11.6% and 22.2% in 2025, 2024 an

## BLIND-0198
- **Issuer:** VISA INC. (V)
- **Filing:** 10-K filed 2026-11-05 (Accession: `0001403161-26-000134`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1403161/000140316126000134/v-20260930.htm
- **As-Filed SHA-256:** `793e5f019a5f586a9e3aabd8f5b0b30c13a131bad3dfa251b49ee4141528ae42`
- **Requested Unit:** `USD_millions`
- **Question:** In VISA INC.'s 10-K filed 2026-11-05, what was Adjusted EBITDA for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > As of September 30, 2026, there was $ 31 million of total unrecognized compensation cost related to unvested options, which is expected to be recognized over a weighted-average period of approximately 0.42 year.

## BLIND-0199
- **Issuer:** Blaize Holdings, Inc. (BZAI)
- **Filing:** 10-Q/A filed 2026-07-02 (Accession: `0001871638-26-000035`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1871638/000187163826000035/blz-20260331.htm
- **As-Filed SHA-256:** `ba6d99a0f7eb075a40d5a5a8d82878daba21df73e571315ffc5c809e6e9bd0b8`
- **Requested Unit:** `USD_millions`
- **Question:** In Blaize Holdings, Inc.'s 10-Q/A filed 2026-07-02, what was total unrecognized share-based compensation cost for unvested awards for the period ended 2026-03-31, in USD millions?
- **Filing Excerpt:** > As of March 31, 2026, there was $ 62.8 million of total unrecognized compensation cost related to the Employee Earnout Shares.

## BLIND-0200
- **Issuer:** DOVER Corp (DOV)
- **Filing:** 10-Q filed 2026-07-23 (Accession: `0000029905-26-000027`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/29905/000002990526000027/dov-20260630.htm
- **As-Filed SHA-256:** `1febdf11f1e51722717dea82a8042c56fcd74077cfac6a3c53b2907152473bde`
- **Requested Unit:** `USD_millions`
- **Question:** Based on DOVER Corp's 10-Q filed 2026-07-23, what is the disclosed figure for the prior-period error correction adjustment for the period ended 2026-06-30, expressed in USD millions?
- **Filing Excerpt:** > % Free cash flow as a percentage of earnings from continuing operations 58.0 % 50.2 % For the six months ended June 30, 2026, we generated free cash flow of $319.6 million, representing 7.5% of revenue and 58.0% of earnings from continuing operations.

## BLIND-0201
- **Issuer:** TIC Solutions, Inc. (TIC)
- **Filing:** 10-K/A filed 2026-04-30 (Accession: `0001628280-26-028570`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/2032966/000162828026028570/tic-20251231.htm
- **As-Filed SHA-256:** `fbb23877e391ca352061000aa5ac153e7fc4062389789bbb29e42b3418f04ce1`
- **Requested Unit:** `USD_millions`
- **Question:** According to TIC Solutions, Inc.'s 10-K/A filed 2026-04-30, report Adjusted EBITDA for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > on Committee determined that the annual cash incentive compensation paid to our NEOs would be based on performance against the consolidated Adjusted EBITDA of $186 million for which the executive would receive 100% of his or her target bonus.

## BLIND-0202
- **Issuer:** CALAVO GROWERS INC (N/A)
- **Filing:** 10-K/A filed 2026-03-02 (Accession: `0001104659-26-022338`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1133470/000110465926022338/cvgw-20251031x10ka.htm
- **As-Filed SHA-256:** `7160f57a74f70056ca1c4ec36c0160fd628e5c55c3cf358dd1cf309648689fff`
- **Requested Unit:** `USD_millions`
- **Question:** According to CALAVO GROWERS INC's 10-K/A filed 2026-03-02, report non-GAAP Free Cash Flow for the period ended 2025-10-31 (in USD millions).
- **Filing Excerpt:** > Fiscal year 2025 Adjusted Net Income was $28.9 million, which was below the performance threshold.

## BLIND-0203
- **Issuer:** AIR T INC (AIRT)
- **Filing:** 10-K/A filed 2025-08-12 (Accession: `0000353184-25-000069`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/353184/000035318425000069/airt-20250331.htm
- **As-Filed SHA-256:** `0d77ff5aa3709afed0ba3deea21e318e14130ae9fd7fcc7a5b59f4b02b26f81a`
- **Requested Unit:** `USD_millions`
- **Question:** In AIR T INC's 10-K/A filed 2025-08-12, what was Adjusted EBITDA for the period ended 2025-03-31, in USD millions?
- **Filing Excerpt:** > 149 (421) Segments total 15,595 12,463 3,132 Corporate and Other (8,232) (6,273) (1,959) Adjusted EBITDA $ 7,363 $ 6,190 1,173 Consolidated Adjusted EBITDA for the fiscal year ended March 31, 2025 was $7.4 million, an increase of $1.2 million compared to the prior fiscal year.

## BLIND-0204
- **Issuer:** PFIZER INC (PFE)
- **Filing:** 10-Q filed 2026-08-04 (Accession: `0000078003-26-000095`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/78003/000007800326000095/pfe-20260628.htm
- **As-Filed SHA-256:** `eeb5df7a010e36578521435b347c1949378c2f995408fe684e7437b9de0892ef`
- **Requested Unit:** `USD_millions`
- **Question:** Based on PFIZER INC's 10-Q filed 2026-08-04, what is the disclosed figure for total borrowing capacity under the revolving credit facility for the period ended 2026-06-28, expressed in USD millions?
- **Filing Excerpt:** > Debt Capacity--Lines of Credit --As of the date of the filing of this Form 10-Q, we had access to a $7.0 billion committed revolving credit facility maturing in October 2030, which may be used for general corporate purposes including to support our global commercial paper borrowings.

## BLIND-0205
- **Issuer:** Broadstone Net Lease, Inc. (BNL)
- **Filing:** 10-Q/A filed 2026-07-29 (Accession: `0001424182-26-000068`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1424182/000142418226000068/bnl-20260630.htm
- **As-Filed SHA-256:** `8c023603d6a0b2375e81137bca1e964cef28b9102119a5ded39a7578d61f0e08`
- **Requested Unit:** `USD_millions`
- **Question:** In Broadstone Net Lease, Inc.'s 10-Q/A filed 2026-07-29, what was total order backlog for the period ended 2026-06-30, in USD millions?
- **Filing Excerpt:** > which we are not receiving any rental payment, and (2) the total square footage of our properties; • "Revolving Credit Facility" means our $1.0 billion unsecured revolving credit facility, dated February 28, 2025, with J.P.

## BLIND-0206
- **Issuer:** FMC CORP (FMC)
- **Filing:** 10-Q filed 2026-07-30 (Accession: `0000037785-26-000142`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/37785/000003778526000142/fmc-20260630.htm
- **As-Filed SHA-256:** `821a6af4eb7dd571917921f19b41d0f4f0b67adbeb0d2abe28448577024b24a6`
- **Requested Unit:** `USD_millions`
- **Question:** According to FMC CORP's 10-Q filed 2026-07-30, report Adjusted EBITDA for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > 2025 Adjusted EBITDA of $152.6 million decreased $53.9 million, or approximately 26 percent versus the prior year period.

## BLIND-0207
- **Issuer:** Alphabet Inc. (GOOGL)
- **Filing:** 10-Q filed 2026-10-29 (Accession: `0001652044-26-000084`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1652044/000165204426000084/goog-20260930.htm
- **As-Filed SHA-256:** `9370ec3eb1f85415c48563407fd4a417e5580ad703d7c795a1a4199bf3eeb859`
- **Requested Unit:** `USD_millions`
- **Question:** In Alphabet Inc.'s 10-Q filed 2026-10-29, what was the authorized commercial paper program limit for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > Debt Short-Term Debt We have a commercial paper program of up to $ 25.0 billion, which is used for general corporate purposes.

## BLIND-0208
- **Issuer:** Innovex International, Inc. (INVX)
- **Filing:** 10-K/A filed 2024-07-08 (Accession: `0000950170-24-082104`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1042893/000095017024082104/drq-20231231.htm
- **As-Filed SHA-256:** `45a104aafe491b359505fd993f7192bc6a0f3ef0045c973ae8399c2a60244875`
- **Requested Unit:** `USD_millions`
- **Question:** According to Innovex International, Inc.'s 10-K/A filed 2024-07-08, report total order backlog for the period ended 2023-12-31 (in USD millions).
- **Filing Excerpt:** > The Company's product backlog was approximately $262.8 million and $240.9 million at December 31, 2023 and 2022, respectively.

## BLIND-0209
- **Issuer:** T-Mobile US, Inc. (TMUS)
- **Filing:** 10-Q filed 2026-10-28 (Accession: `0001283699-26-000129`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1283699/000128369926000129/tmus-20260930.htm
- **As-Filed SHA-256:** `7334cd37cfe251d3b8ddb018ed7a8da37426b48b6c377abe17d827b14d8c84d1`
- **Requested Unit:** `USD_millions`
- **Question:** In T-Mobile US, Inc.'s 10-Q filed 2026-10-28, what was total borrowing capacity under the revolving credit facility for the period ended 2026-09-30, in USD millions?
- **Filing Excerpt:** > t Agreement amends and restates in its entirety the Amended and Restated Credit Agreement, dated as of October 17, 2022, and provides for a $ 10.0 billion revolving credit facility, including a letter of credit sub-facility of up to $ 1.5 billion and a swingline loan sub-facility of up to $ 500 million.

## BLIND-0210
- **Issuer:** ASPEN AEROGELS INC (ASPN)
- **Filing:** 10-K/A filed 2026-03-23 (Accession: `0001193125-26-119892`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1145986/000119312526119892/aspn-20251231.htm
- **As-Filed SHA-256:** `a3c4b246e546d0a215b7e49425f871f5d51dc0ea12ffe53793036216a1a2650f`
- **Requested Unit:** `USD_millions`
- **Question:** According to ASPEN AEROGELS INC's 10-K/A filed 2026-03-23, report total unrecognized share-based compensation cost for unvested awards for the period ended 2025-12-31 (in USD millions).
- **Filing Excerpt:** > As of December 31, 2025, total unrecognized compensation cost related to RSUs of $ 2.3 million is expected to be recognized over a weighted average period of 1.72 years.

## BLIND-0211
- **Issuer:** SIMON PROPERTY GROUP INC. (SPG)
- **Filing:** 10-Q filed 2026-08-10 (Accession: `0001104659-26-093360`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/1063761/000110465926093360/spg-20260630x10q.htm
- **As-Filed SHA-256:** `4455feef826d1e4667ef34afed0ad941b2068eefd6c35a956d501e3868ebfe23`
- **Requested Unit:** `USD_millions`
- **Question:** According to SIMON PROPERTY GROUP INC.'s 10-Q filed 2026-08-10, report total borrowing capacity under the revolving credit facility for the period ended 2026-06-30 (in USD millions).
- **Filing Excerpt:** > The Operating Partnership also has a $ 5.0 billion unsecured revolving credit facility, or Credit Facility, and a $ 3.5 billion unsecured revolving credit facility, or Supplemental Facility, and together with the Credit Facili

## BLIND-0212
- **Issuer:** CONSTELLATION BRANDS, INC. (STZ)
- **Filing:** 10-Q filed 2026-07-01 (Accession: `0000016918-26-000029`)
- **As-Filed URL:** https://www.sec.gov/Archives/edgar/data/16918/000001691826000029/stz-20260531.htm
- **As-Filed SHA-256:** `692e772870d123bc0d74aaade6f2e0d53e70d863ab916e9229cf264280249148`
- **Requested Unit:** `USD_millions`
- **Question:** Based on CONSTELLATION BRANDS, INC.'s 10-Q filed 2026-07-01, what is the disclosed figure for remaining performance obligations expected to be recognized as revenue for the period ended 2026-05-31, expressed in USD millions?
- **Filing Excerpt:** > Commercial paper program We have a commercial paper program which provides for the issuance of up to an aggregate principal amount of $ 2.25 billion of commercial paper.
