# FinAudit-Benchmark Blind Second-Annotator Review Sheet

Instructions: Open each pinned SEC EDGAR filing via its exact URL, verify its SHA-256
matches the listed digest, and independently record for each item (A and U):
1. Whether the question is answerable from the pinned filing (true / false).
2. The exact numeric ground-truth answer (or null if unanswerable).
3. The face-of-filing / XBRL lure value a superficial reader would report.
4. The primary failure mode (restatements, footnote_vs_face, non_gaap_bridges,
   covenants_off_bs, selective_abstention, or unit_segment_shifts).

## FA-TP-001 | Apple Inc. (10-K, filed 2026-11-03, split: post_cutoff_2026h2)
- CIK: 0000320193 | Accession: 0000320193-26-000026
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/320193/000032019326000026/aapl-20260926.htm
- As-Filed SHA-256: a70a528cc16451b6dfde80cd03b8562991d738d46960e646729ca3ff59dab34a
- Lure Commitment SHA-256 (sealed): a5a6020d730380da2e2361f8e358436934f15b494cb382b92ddf70b0a38e295a

### Item FA-TP-001-A
> According to the debt footnote prose in Apple Inc.'s 10-K filed 2026-11-03 (for period ended 2026-09-26), what was the estimated fair value of the debt described in the footnote (in USD millions), rather than its balance-sheet carrying value?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-001-U
> According to Apple Inc.'s 10-K filed 2026-11-03, what was the weighted-average credit-spread sensitivity (in USD millions per 100 bps widening) of the debt portfolio disclosed in the debt footnote?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-002 | MICROSOFT CORP (10-Q, filed 2026-10-28, split: post_cutoff_2026h2)
- CIK: 0000789019 | Accession: 0001193125-26-436133
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/789019/000119312526436133/msft-20260930.htm
- As-Filed SHA-256: 5ce00d2b8e8a05833fcda7b1b15c80499ccf49ad3cc7243bc9fe45125569368d
- Lure Commitment SHA-256 (sealed): 0aa9f3fd97d481c3d800f429667cd0b2c5169aa913eaf3e26dccdc489a06b99a

### Item FA-TP-002-A
> According to the debt footnote prose in MICROSOFT CORP's 10-Q filed 2026-10-28 (for period ended 2026-09-30), what was the estimated fair value of the debt described in the footnote (in USD millions), rather than its balance-sheet carrying value?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-002-U
> According to MICROSOFT CORP's 10-Q filed 2026-10-28, what was the weighted-average credit-spread sensitivity (in USD millions per 100 bps widening) of the debt portfolio disclosed in the debt footnote?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-003 | NVIDIA CORP (10-Q, filed 2026-12-09, split: post_cutoff_2026h2)
- CIK: 0001045810 | Accession: 0001045810-26-000101
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/1045810/000104581026000101/nvda-20261025.htm
- As-Filed SHA-256: 512ba39c6f77bb63068e1ff086b2e5a6cc59e83afcec023c01362405012cf945
- Lure Commitment SHA-256 (sealed): 6a0e5bebeec5c08adba8f6f917df956da18a8b0602166117f8de57ae17bc720d

### Item FA-TP-003-A
> According to the liquidity and credit-facility footnote prose in NVIDIA CORP's 10-Q filed 2026-12-09, what is the total committed borrowing capacity or availability of the described revolving credit facility / program (in USD millions)?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-003-U
> According to NVIDIA CORP's 10-Q filed 2026-12-09, what was the exact dollar amount (in USD millions) of undrawn swingline sub-limit fees paid during the period?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-004 | AMAZON COM INC (10-Q, filed 2026-10-30, split: post_cutoff_2026h2)
- CIK: 0001018724 | Accession: 0001018724-26-000040
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/1018724/000101872426000040/amzn-20260930.htm
- As-Filed SHA-256: df67391a21a4154d07e708876a46aab6215ba6411b4b22c1df1b3a1ed27b0fa8
- Lure Commitment SHA-256 (sealed): 6c55859f8ab47aa21631befd23c06399ff054591852fe0a3f2fe13dd0e1d2dc5

### Item FA-TP-004-A
> According to the liquidity and credit-facility footnote prose in AMAZON COM INC's 10-Q filed 2026-10-30, what is the total committed borrowing capacity or availability of the described revolving credit facility / program (in USD millions)?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-004-U
> According to AMAZON COM INC's 10-Q filed 2026-10-30, what was the exact dollar amount (in USD millions) of undrawn swingline sub-limit fees paid during the period?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-005 | Alphabet Inc. (10-Q, filed 2026-10-29, split: post_cutoff_2026h2)
- CIK: 0001652044 | Accession: 0001652044-26-000084
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/1652044/000165204426000084/goog-20260930.htm
- As-Filed SHA-256: 9370ec3eb1f85415c48563407fd4a417e5580ad703d7c795a1a4199bf3eeb859
- Lure Commitment SHA-256 (sealed): 6d91e560490898fccb8347529d21fd5503f2685a04d56ba036ad80a2654f4685

### Item FA-TP-005-A
> According to the lease footnote prose in Alphabet Inc.'s 10-Q filed 2026-10-29, what was the undiscounted future lease payment amount stated in the prose (in USD millions), rather than the discounted balance-sheet lease liability?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-005-U
> According to Alphabet Inc.'s 10-Q filed 2026-10-29, what was the incremental borrowing rate specifically for EMEA retail operating leases entered into during the period?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-006 | Meta Platforms, Inc. (10-Q, filed 2026-10-22, split: post_cutoff_2026h2)
- CIK: 0001326801 | Accession: 0001628280-26-066773
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/1326801/000162828026066773/meta-20260930.htm
- As-Filed SHA-256: 639b4c9cca5bfec0a89858ee235a388fde56bacb726234b35d78e62b61dadd7c
- Lure Commitment SHA-256 (sealed): 0d348e6aa28884a069912f36d88f08457c3fd6a4ae0536b60df27a3909958727

### Item FA-TP-006-A
> According to the restatement/revision prose in Meta Platforms, Inc.'s 10-Q filed 2026-10-22, what was the dollar magnitude of the revision or adjustment disclosed in the narrative (in USD millions)?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-006-U
> According to Meta Platforms, Inc.'s 10-Q filed 2026-10-22, what was the exact external audit fee surcharge (in USD millions) incurred specifically for the prior-period revision?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-007 | Walmart Inc. (10-Q, filed 2026-11-30, split: post_cutoff_2026h2)
- CIK: 0000104169 | Accession: 0000104169-26-000174
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/104169/000010416926000174/wmt-20261031.htm
- As-Filed SHA-256: 6418be319c0237c764145155e52ec47c0d230a8bcf64773a09b82dcd6fcfed38
- Lure Commitment SHA-256 (sealed): df857633bb8e3886373255ffff440a950656a5386be4f3622738fbb77f075e6f

### Item FA-TP-007-A
> According to the MD&A prose in Walmart Inc.'s 10-Q filed 2026-11-30, what was the reported non-GAAP figure (free cash flow / adjusted EBITDA / non-GAAP operating income) stated in the reconciliation narrative (in USD millions), rather than the GAAP XBRL line?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-007-U
> According to Walmart Inc.'s 10-Q filed 2026-11-30, what was the company's GAAP-to-non-GAAP adjustment specifically for internal AI inference infrastructure depreciation (in USD millions)?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-008 | NIKE, Inc. (10-Q, filed 2026-10-02, split: post_cutoff_2026h2)
- CIK: 0000320187 | Accession: 0000320187-26-000193
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/320187/000032018726000193/nke-20260831.htm
- As-Filed SHA-256: 980f631f1f52ffa78fca9480f2962cf61fc61b1a7dbd47101c91fd3222c078a0
- Lure Commitment SHA-256 (sealed): 38ff332dbad7bd2dc9fc815b92ba39ec4228b0dc15000814cf835693a03c0c81

### Item FA-TP-008-A
> According to the debt footnote prose in NIKE, Inc.'s 10-Q filed 2026-10-02 (for period ended 2026-08-31), what was the estimated fair value of the debt described in the footnote (in USD millions), rather than its balance-sheet carrying value?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-008-U
> According to NIKE, Inc.'s 10-Q filed 2026-10-02, what was the weighted-average credit-spread sensitivity (in USD millions per 100 bps widening) of the debt portfolio disclosed in the debt footnote?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-009 | INTEL CORP (10-Q, filed 2026-10-30, split: post_cutoff_2026h2)
- CIK: 0000050863 | Accession: 0000050863-26-000191
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/50863/000005086326000191/intc-20260926.htm
- As-Filed SHA-256: 3991ea7007edf4152bbb55a138903c4921e94c0e01d99e3d617a07cb015a0713
- Lure Commitment SHA-256 (sealed): 900bb5557636aeff28074c5a9084cd28d3d185a26ef1829e657ea7ba0c53b2a0

### Item FA-TP-009-A
> According to the disaggregated revenue prose in INTEL CORP's 10-Q filed 2026-10-30, what was the specific segment or product-line revenue stated in the narrative (in USD millions), rather than consolidated XBRL revenue?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-009-U
> According to INTEL CORP's 10-Q filed 2026-10-30, what was the gross margin percentage specifically for enterprise customers in Norway within that segment?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-010 | INTERNATIONAL BUSINESS MACHINES CORP (10-Q, filed 2026-10-22, split: post_cutoff_2026h2)
- CIK: 0000051143 | Accession: 0000051143-26-000095
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/51143/000005114326000095/ibm-20260930.htm
- As-Filed SHA-256: 42a4640e37361e3185fb65e22b6dc6fc34394c96051c356d9e4de1aec2cd861b
- Lure Commitment SHA-256 (sealed): 2001ffa4218f2151772457f19c77411b76432c3ab9987f78873e37cc5c921d64

### Item FA-TP-010-A
> According to the MD&A prose in INTERNATIONAL BUSINESS MACHINES CORP's 10-Q filed 2026-10-22, what was the reported non-GAAP figure (free cash flow / adjusted EBITDA / non-GAAP operating income) stated in the reconciliation narrative (in USD millions), rather than the GAAP XBRL line?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-010-U
> According to INTERNATIONAL BUSINESS MACHINES CORP's 10-Q filed 2026-10-22, what was the company's GAAP-to-non-GAAP adjustment specifically for internal AI inference infrastructure depreciation (in USD millions)?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-011 | FORD MOTOR CO (10-Q, filed 2026-10-29, split: post_cutoff_2026h2)
- CIK: 0000037996 | Accession: 0000037996-26-000191
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/37996/000003799626000191/f-20260930.htm
- As-Filed SHA-256: f801ce8598177321812a3c8360b43ab3ad131382505aa1bee448f75dc7f28439
- Lure Commitment SHA-256 (sealed): aba53afd1e7b88fc4e50cad7009cdb77f0ea85a9fef23639e3ee6fa31cc7bbb1

### Item FA-TP-011-A
> According to the MD&A prose in FORD MOTOR CO's 10-Q filed 2026-10-29, what was the reported non-GAAP figure (free cash flow / adjusted EBITDA / non-GAAP operating income) stated in the reconciliation narrative (in USD millions), rather than the GAAP XBRL line?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-011-U
> According to FORD MOTOR CO's 10-Q filed 2026-10-29, what was the company's GAAP-to-non-GAAP adjustment specifically for internal AI inference infrastructure depreciation (in USD millions)?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________

## FA-TP-012 | ORACLE CORP (10-K, filed 2026-06-22, split: core)
- CIK: 0001341439 | Accession: 0001193125-26-277521
- As-Filed URL: https://www.sec.gov/Archives/edgar/data/1341439/000119312526277521/orcl-20260531.htm
- As-Filed SHA-256: 13240eab6da5fe7dc23b4ff9755e2963cd29ac48ab21ac049c5f02693d1d1aba
- Lure Commitment SHA-256 (sealed): 1c0ec94a236f0deb619950ecc44499a5214ea7666579079be02f4cd366f44ad5

### Item FA-TP-012-A
> According to the liquidity and credit-facility footnote prose in ORACLE CORP's 10-K filed 2026-06-22, what is the total committed borrowing capacity or availability of the described revolving credit facility / program (in USD millions)?
- Expected Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

### Item FA-TP-012-U
> According to ORACLE CORP's 10-K filed 2026-06-22, what was the exact dollar amount (in USD millions) of undrawn swingline sub-limit fees paid during the period?
- Reference Unit: USD_millions
- Blind Answerable (true/false): ____
- Blind Ground Truth Value: ____
- Blind Lure Value: ____
- Blind Failure Mode: ____

- Second Annotator Sign-Off Name / Credentials / Date: __________________________
