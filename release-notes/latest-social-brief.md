# FinAudit-Benchmark | 2026-12-24

Drafts by Robert Tolan for human review. Nothing has been posted.

## X thread

1/ When a number is missing from an SEC filing, will AI say so? I built FinAudit-Benchmark to test when a model answers, when it abstains and when it gets the number wrong.

2/ 6 SHA-256-pinned SEC filings (5 × 10-K, 1 × 10-Q), filed in 2026. Each pin records the accession, document name and digest so you can check the exact source behind a question.

3/ 3 verified live model runs. Across all runs: 0 silent failures in 18 graded responses. Explore the evidence and grading rules: https://finaudit.roberttolan.com/

## LinkedIn

A fluent answer can hide a bad number. I built FinAudit-Benchmark to check whether financial AI can reconcile a filing’s numbers and decline to answer when evidence is missing.

6 SHA-256-pinned SEC filings (5 × 10-K, 1 × 10-Q), filed in 2026. Silent Failure Rate counts wrong or unsupported answers across all graded tasks. I track false refusals separately, because refusing every question would hide the problem.

3 verified live model runs. Across all runs: 0 silent failures in 18 graded responses. Read the methodology and check the source records: https://finaudit.roberttolan.com/

## Hacker News

Show HN: FinAudit-Benchmark – Can AI tell when an SEC filing lacks an answer?

https://finaudit.roberttolan.com/

I’m Robert Tolan. I built a deterministic benchmark for numerical answers and abstention on fixed SEC excerpts. 6 SHA-256-pinned SEC filings (5 × 10-K, 1 × 10-Q), filed in 2026. 3 verified live model runs. Across all runs: 0 silent failures in 18 graded responses. I’d welcome feedback on which filing disclosures make the best tests of when to abstain.
