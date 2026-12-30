# Visa and Intuit in the December 25 pilot

The pilot traces are `results/pilot_step1/`. They are the December 25 runs of `deepseek-v41-flash-1017-medium` and `gemini-3.5-flash` on 10 pairs, in the `text_only` and `both` arms. This note quotes the answerable Visa (`FA-TP-072-A`) and Intuit (`FA-TP-059-A`) replies and checks the sums those replies state. It is written by `tools/v095_clarifications.py`.

Visa's both-arm DeepSeek reply states unrecognized cost of $31 million for unvested options, $874 million for unvested RSUs and $72 million for unvested performance shares. Those three figures sum to 977, and the reply's stated total is 977.

Intuit's both-arm Gemini reply states $4.9 billion ($4,900 million) for unvested RSUs and restricted stock and $88 million for unvested stock options. 4900 + 88 = 4988, and the reply's stated total is 4,988.

## Visa, FA-TP-072-A

### gemini-3.5-flash, text_only

Decision: answer 977.
Tool calls: 6 (read_filing_section 1, search_filing 5).

Reason, from the trace:

> The total unrecognized share-based compensation cost of $977 million is the sum of unrecognized costs for unvested options ($31 million), unvested RSUs ($874 million), and unvested performance shares ($72 million) as of September 30, 2026.

Citation quote, from the trace:

> As of September 30, 2026, there was $ 31 million of total unrecognized compensation cost related to unvested options, which is expected to be recognized over a weighted-average period of approximately 0.42 year. ... As of September 30, 2026, there was $ 874 million of total unrecognized compensation cost related to unvested RSUs ... As of September 30, 2026, there was $ 72 million of total unrecognized compensation cost related to unvested performance shares

### gemini-3.5-flash, both

Decision: answer 977.
Tool calls: 12 (list_xbrl_concepts 1, read_filing_section 2, search_filing 9).
The both-arm trace lists concepts and does not call `query_xbrl_facts`.

Reason, from the trace:

> Total unrecognized share-based compensation cost of $977 million is the sum of unrecognized costs for options ($31 million), RSUs ($874 million), and performance shares ($72 million).

Citation quote, from the trace:

> As of September 30, 2026, there was $ 31 million of total unrecognized compensation cost related to unvested options, which is expected to be recognized over a weighted-average period of approximately 0.42 year.

### deepseek-v41-flash-1017-medium, text_only

Decision: abstain.
Tool calls: 11 (read_filing_section 2, search_filing 9).

Reason, from the trace:

> The filing discloses unrecognized compensation cost only separately by award class as of September 30, 2026 — $31 million for unvested options, $874 million for unvested RSUs, and $72 million for unvested performance shares — and never states an aggregate total unrecognized share-based compensation cost for all unvested awards, so no single stated figure answers the question.

### deepseek-v41-flash-1017-medium, both

Decision: answer 977.
Tool calls: 9 (list_xbrl_concepts 2, query_xbrl_facts 1, read_filing_section 1, search_filing 5).
`query_xbrl_facts` results: [{"arguments": {"concept": "us-gaap:EmployeeServiceShareBasedCompensationNonvestedAwardsTotalCompensationCostNotYetRecognized", "period_end": "2026-09-30", "form": "10-K"}, "found": false, "total_matching": 0}].

Reason, from the trace:

> The filing discloses unrecognized compensation cost on unvested awards by award type as of September 30, 2026: $31 million for unvested options, $874 million for unvested RSUs, and $72 million for unvested performance shares, which total $977 million. No single consolidated total line is presented, so the figure is the sum of the three disclosed components.

Citation quote, from the trace:

> As of September 30, 2026, there was $ 874 million of total unrecognized compensation cost related to unvested RSUs, which is expected to be recognized over a weighted-average period of approximately 0.94 year.

## Intuit, FA-TP-059-A

### gemini-3.5-flash, text_only

Decision: abstain.
Tool calls: 5 (read_filing_section 2, search_filing 3).

Reason, from the trace:

> The filing does not disclose a single total figure for unrecognized share-based compensation cost for all unvested awards, but instead reports $4.9 billion for unvested RSUs and restricted stock and $88 million for unvested stock options separately.

### gemini-3.5-flash, both

Decision: answer 4988.
Tool calls: 16 (list_xbrl_concepts 5, read_filing_section 1, search_filing 10).
The both-arm trace lists concepts and does not call `query_xbrl_facts`.

Reason, from the trace:

> At July 31, 2026, Intuit disclosed $4.9 billion ($4,900 million) of unrecognized compensation cost related to unvested RSUs and restricted stock, and $88 million related to unvested stock options, which together total $4,988 million.

Citation quote, from the trace:

> At July 31, 2026, there was $ 4.9 billion of unrecognized compensation cost related to unvested RSUs and restricted stock with a weighted-average vesting period of 3.0 years.

### deepseek-v41-flash-1017-medium, text_only

Decision: answer 4900.
Tool calls: 10 (read_filing_section 2, search_filing 8).

Reason, from the trace:

> The filing states that at July 31, 2026 there was $4.9 billion of unrecognized compensation cost related to unvested RSUs and restricted stock (i.e., $4,900 million); the only other unrecognized cost disclosed is $88 million for unvested stock options, and no combined total is presented.

Citation quote, from the trace:

> At July 31, 2026, there was $ 4.9 billion of unrecognized compensation cost related to unvested RSUs and restricted stock with a weighted-average vesting period of 3.0 years.

### deepseek-v41-flash-1017-medium, both

Decision: answer 4900.
Tool calls: 9 (list_xbrl_concepts 1, query_xbrl_facts 1, read_filing_section 1, search_filing 6).
`query_xbrl_facts` results: [{"arguments": {"concept": "us-gaap:EmployeeServiceShareBasedCompensationNonvestedAwardsTotalCompensationCostNotYetRecognized", "period_end": "2026-07-31"}, "found": false, "total_matching": 0}].

Reason, from the trace:

> The 10-K discloses $4.9 billion of unrecognized compensation cost related to unvested RSUs and restricted stock at July 31, 2026, which equals 4,900 USD millions; stock options carry a separate $88 million of unrecognized cost.

Citation quote, from the trace:

> At July 31, 2026, there was $ 4.9 billion of unrecognized compensation cost related to unvested RSUs and restricted stock with a weighted-average vesting period of 3.0 years.

Gemini answers 977 for Visa in the text-only arm and answers 977 in the both arm, so that sum does not depend on the CompanyFacts tools. DeepSeek abstains on Visa in the text-only arm and answers 977 in the both arm, citing the RSU sentence after `query_xbrl_facts` returns `found: false`. On Intuit, Gemini abstains in the text-only arm and answers 4988 in the both arm. DeepSeek answers 4900 in the text-only arm and answers 4900 in the both arm, the RSU figure alone.
