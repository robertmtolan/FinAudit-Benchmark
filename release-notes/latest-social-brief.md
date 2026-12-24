# FinAudit-Benchmark | 2026-12-24

Drafts by Robert Tolan for human review. Nothing has been posted.

## X thread

1/ When a number is missing from a corporate filing, will AI say so? I built FinAudit-Benchmark — a year-agnostic, global primary-filing eval — to test when models answer, abstain, or fail silently.

2/ 50 SHA-256-pinned primary filings across 9 jurisdictions (FY2022–FY2026). Each pin records the registry identifier, document name and SHA-256 digest so you can verify the exact source behind every question.

3/ 13 verified live model runs. Across all runs: 0 silent failures in 156 graded responses. Explore the evidence and grading rules: https://finaudit.roberttolan.com/

## LinkedIn

A fluent answer can hide a bad number. I built FinAudit-Benchmark as a year-agnostic, multi-jurisdiction benchmark to check whether financial AI can reconcile primary regulatory filings (US GAAP, IFRS, J-GAAP, K-IFRS) and decline to answer when evidence is missing.

50 SHA-256-pinned primary filings (21 × 10-K, 1 × 10-Q, 13 × 20-F, 1 × 40-F, 6 × Business Report, 8 × Yuho; CA, DE, DK, FR, GB, JP, KR, NL, US), filed in 2023, 2024, 2025, 2026 (FY2022–FY2026). Silent Failure Rate counts wrong or unsupported answers across all graded tasks. I track false refusals separately, because refusing every question would hide the problem.

13 verified live model runs. Across all runs: 0 silent failures in 156 graded responses. Read the methodology and check the source records: https://finaudit.roberttolan.com/

## Hacker News

Show HN: FinAudit-Benchmark – Can AI tell when a corporate filing lacks an answer?

https://finaudit.roberttolan.com/

I’m Robert Tolan. I built a deterministic, year-agnostic benchmark for numerical answers and abstention on SHA-256-pinned global primary filings. 50 SHA-256-pinned primary filings (21 × 10-K, 1 × 10-Q, 13 × 20-F, 1 × 40-F, 6 × Business Report, 8 × Yuho; CA, DE, DK, FR, GB, JP, KR, NL, US), filed in 2023, 2024, 2025, 2026 (FY2022–FY2026). 13 verified live model runs. Across all runs: 0 silent failures in 156 graded responses. I’d welcome feedback on which cross-border filing disclosures make the best tests of when to abstain.
