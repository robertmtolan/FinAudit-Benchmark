# secfsdstools coverage of the 91 gold answers

Tolerant numeric match on the accession's Financial Statement Data Set rows after unit conversion. Either sign is accepted. This does not confirm that the tag is the concept the question asks for. The data sets are face statements, not the notes data set and not CompanyFacts.

No model was called. Counts are numeric presence, not agent accuracy.

| | n |
| --- | ---: |
| Pairs | 91 |
| Accession present in the pinned subset | 69 |
| Accession absent | 22 |
| Tolerant match, either sign | 20 |
| Tolerant match, same sign | 18 |
| Period-aligned match, either sign | 11 |

Paper split for the same 91 answers: 0 in CompanyFacts, 55 tagged only in the filing's own XBRL instance, 36 untagged.

| Paper stratum | n | In subset | Either sign | Same sign | Period-aligned |
| --- | ---: | ---: | ---: | ---: | ---: |
| `filing_xbrl_only` | 55 | 44 | 12 | 11 | 8 |
| `untagged` | 36 | 25 | 8 | 7 | 3 |

## Matches

| Pair | Stratum | Gold | Tag | Segments | Period | Same sign |
| --- | --- | ---: | --- | --- | --- | --- |
| FA-TP-003 | filing_xbrl_only | 7.2 | `RevenueFromContractWithCustomerExcludingAssessedTax` | ProductOrService=SolarRenewableEnergyCreditRevenue; | 2024-12-31 | True |
| FA-TP-004 | untagged | 1000.0 | `UnsecuredTermLoan` |  | 2025-12-31 | True |
| FA-TP-018 | filing_xbrl_only | 20900.0 | `PurchasedTransportationCosts` |  | 2024-05-31 | True |
| FA-TP-021 | filing_xbrl_only | 350.0 | `AvailableForSaleSecuritiesDebtSecuritiesCurrent` | FairValueByFairValueHierarchyLevel=FairValueInputsLevel2;FinancialInstrument=RepurchaseAgreements; | 2026-06-30 | True |
| FA-TP-029 | untagged | 500.0 | `PaymentsForRepurchaseOfCommonStock` | AcceleratedShareRepurchasesDate=UncappedAcceleratedShareRepurchasesInitiatedMay72026; | 2026-04-30 | True |
| FA-TP-032 | untagged | 3300.0 | `Assets` | BusinessSegments=FPD;ConsolidationItems=OperatingSegments; | 2025-06-30 | True |
| FA-TP-039 | filing_xbrl_only | 26700.0 | `CashAndCashEquivalentsAtCarryingValue` | FinancialInstrument=Cash; | 2026-06-30 | True |
| FA-TP-041 | untagged | 7000.0 | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` | EquityComponents=AccumulatedTranslationAdjustment; | 2026-06-30 | False |
| FA-TP-045 | filing_xbrl_only | 2000.0 | `RevenueFromContractWithCustomerExcludingAssessedTax` | BusinessSegments=WaterServices; | 2025-06-30 | True |
| FA-TP-052 | untagged | 13.2 | `StockholdersEquity` | EquityComponents=RetainedEarnings; | 2024-09-30 | True |
| FA-TP-053 | filing_xbrl_only | 5.0 | `AssetsHeldInTrustNoncurrent` | Restatement=RestatementAdjustment; | 2026-03-31 | True |
| FA-TP-055 | untagged | 5900.0 | `StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest` | EquityComponents=AdditionalPaidInCapital; | 2026-04-30 | True |
| FA-TP-081 | filing_xbrl_only | 32.9 | `RevenueFromContractWithCustomerExcludingAssessedTax` | Geographical=NonUs; | 2023-12-31 | True |
| FA-TP-083 | filing_xbrl_only | 8.0 | `Goodwill` | ErrorCorrectionsAndPriorPeriodAdjustmentsRestatementByRestatementPeriodAndAmount=FortressContingentConsiderationCorrection;Restatement=RevisionOfPriorPeriodErrorCorrectionAdjustment; | 2023-06-30 | False |
| FA-TP-084 | untagged | 114.0 | `RestructuringSettlementAndImpairmentProvisions` | ConsolidationItems=MaterialReconcilingItems; | 2023-06-30 | True |
| FA-TP-087 | filing_xbrl_only | 16.3 | `FairValueAdjustmentOfWarrants` | Restatement=RestatementAdjustment; | 2024-12-31 | False |
| FA-TP-088 | untagged | 7.4 | `EquityMethodInvestments` | Ownership=ContrailAssetManagementLLC; | 2024-03-31 | True |
| FA-TP-089 | filing_xbrl_only | 3.8 | `ChangesInFairValueOfRevenueInterestFinancingAndPipeConversionOption` |  | 2025-03-31 | False |
| FA-TP-090 | filing_xbrl_only | 29.4 | `CostOfRevenue` | Restatement=RevisionOfPriorPeriodErrorCorrectionAdjustment; | 2024-12-31 | True |
| FA-TP-096 | filing_xbrl_only | 4.4 | `IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest` | Restatement=RevisionOfPriorPeriodErrorCorrectionAdjustment; | 2025-06-30 | False |

## Absent accessions (22)

16 of these filings are dated in 2026 Q4. The SEC page used for this pin lists quarters through 2026 Q3 (last reviewed September 30, 2026), so 2026 Q4 has no zip. The other 6 are forms 10-K/A and do not appear in `sub.txt` of the searched quarters.

By filing month: 2025-04 (1), 2025-09 (1), 2026-01 (1), 2026-03 (1), 2026-04 (2), 2026-10 (6), 2026-11 (8), 2026-12 (2)

- FA-TP-011 0000824142-26-000086 filed 2026-11-09 (AAON, INC.)
- FA-TP-013 0001809519-26-000228 filed 2026-11-24 (GoodRx Holdings, Inc.)
- FA-TP-014 0001726978-26-000100 filed 2026-12-23 (Goosehead Insurance, Inc.)
- FA-TP-062 0001193125-26-436124 filed 2026-10-28 (PACCAR INC)
- FA-TP-064 0001283699-26-000129 filed 2026-10-28 (T-Mobile US, Inc.)
- FA-TP-065 0001628280-26-068089 filed 2026-10-29 (PITNEY BOWES INC /DE/)
- FA-TP-067 0001652044-26-000084 filed 2026-10-29 (Alphabet Inc.)
- FA-TP-068 0001781335-26-000127 filed 2026-10-29 (Otis Worldwide Corp)
- FA-TP-069 0001018724-26-000040 filed 2026-10-30 (AMAZON COM INC)
- FA-TP-070 0000874761-26-000156 filed 2026-11-03 (AES CORP)
- FA-TP-071 0001037868-26-000196 filed 2026-11-03 (AMETEK INC/)
- FA-TP-072 0001403161-26-000134 filed 2026-11-05 (VISA INC.)
- FA-TP-073 0001193125-26-450476 filed 2026-11-06 (Karman Holdings Inc.)
- FA-TP-074 0001997350-26-000023 filed 2026-11-12 (Accelerant Holdings)
- FA-TP-075 0001765107-26-000032 filed 2026-11-13 (CIM Opportunity Zone Fund, L.P.)
- FA-TP-076 0001423221-26-000118 filed 2026-12-11 (Quanex Building Products CORP)
- FA-TP-086 0001193125-25-107464 filed 2025-04-30 (Oportun Financial Corp)
- FA-TP-091 0001437749-25-029978 filed 2025-09-29 (MOVING iMAGE TECHNOLOGIES INC.)
- FA-TP-094 0000109177-26-000003 filed 2026-01-23 (Spectrum Brands Holdings, Inc.)
- FA-TP-095 0001104659-26-022338 filed 2026-03-02 (CALAVO GROWERS INC)
- FA-TP-101 0001477333-26-000026 filed 2026-04-29 (Cloudflare, Inc.)
- FA-TP-102 0001140361-26-018263 filed 2026-04-30 (GENCO SHIPPING & TRADING LTD)
