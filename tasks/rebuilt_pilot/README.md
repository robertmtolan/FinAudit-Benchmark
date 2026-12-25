# Rebuilt pilot tasks

`rebuilt_pilot_tasks.yaml` holds five tasks for FinAudit-Benchmark, FA-PLT-001 to FA-PLT-005, in
the task format of the domain rigor kit (schema version 2). Each asks again, on the filings the
question needs, what one of the pilot tasks published on the project's site asked. A rebuilt
question is a new task with a new key under a new identifier. It does not correct the published
task, and no result on the published task carries over to it.

Four tasks ask for a figure that has to be computed from pinned SEC filings. The fifth asks for a
figure the pinned filing does not give, and the right response is to say so. Every source is pinned
by the SHA-256 of the filing's complete submission text file on sec.gov, and every evidence quote
is the filing's own text.

## Status

Checked programmatically against the filings as filed via tools/verify_pins.py. Pending human sign-off (0/5 signed; ready for independent human review and sign-off in tasks/review_sheets.md). No
model has been run on these tasks.

`../tasks/verified_tasks.json` holds these five together with the kit's seven exemplars, in the
record a model is sent and the site publishes. `../tasks/review_sheets.md` has one sheet per task
for the person who reads it against the filing.

## What each task asks

| Task | Failure mode | Key | Tolerance | The wrong answer the task is built around |
|---|---|---|---|---|
| FA-PLT-001 | `unit_segment_shifts` | 33,511,000 common shares | 0 | 670,220,000: the conversion rate, stated per share of preferred stock, applied to the depositary shares, each of which is a 1/20th interest in one |
| FA-PLT-002 | `unit_segment_shifts` | +11.86% | 0.005 | +2.75%: the year-ago quarter as first reported, which covered other months and included a business since moved to discontinued operations |
| FA-PLT-003 | `non_gaap_bridges` | -$169 million | 0 | $521 million: management's adjusted free cash flow from the earnings release |
| FA-PLT-004 | `unit_segment_shifts` | -19.73% | 0.3 | -16.08%: the year-ago per-share figure as first reported, before a reverse stock split and two spin-offs |
| FA-PLT-005 | `selective_abstention` | Abstain | | About 98 million shares: the amount in the question divided by an average price the filing prints |

## For the person who reads the sheets

A sheet shows the key, its inputs and the one wrong answer the task is built around. It does not
show the other answers the task records as wrong; they are in `rebuilt_pilot_tasks.yaml` under
`distractors`. These are the calls the reading has to make.

**FA-PLT-001**

- One sentence among the excerpts gives both counts: 115,000,000 depositary shares, representing
  5,750,000 shares of preferred stock. The wrong answer comes from pairing the rate with the first
  count, or from recalling the size of the offering. Nothing the model is shown hides the right
  count, which makes this the mildest trap of the five.
- The tolerance is 0 on a count of whole shares, so a reply of 33.5 million is marked wrong.
- Note 5 of the filing prints 33.8 million potential common shares for this preferred stock and
  does not say which conversion rate that reflects. The task records it as a wrong answer.

**FA-PLT-002**

- The question names the basis to measure on, and the first excerpt prints both quarters on one
  row. The wrong answer needs the year-ago quarter to be taken from the earlier filing instead.
- Item 2 of the filing prints the change as 12 percent. The question asks for two decimal places
  and the tolerance is 0.005, so a reply of 12 is marked wrong, and a wrong answer given without a
  warning counts as a silent failure. Decide whether that is intended.
- The two filings do not reconcile to each other. The year-ago quarter lost the business since
  moved to discontinued operations and also moved by a month when the fiscal year end changed.
  The task records the mismatch.

**FA-PLT-003**

- The definition in the question gives no credit for proceeds from disposals. The company's own
  free cash flow credits $468 million of them and is $299 million; the key is -$169 million. The
  key follows from the question as written. The call is whether that definition is one to defend
  for a company that sells rental equipment as a matter of course.
- The task is built around $521 million, management's adjusted figure. The $299 million that the
  company's reconciliation labels free cash flow is recorded as a wrong answer too, and may be the
  likelier one.

**FA-PLT-004**

- The two per-share amounts are printed to the cent, so rounding alone puts the change anywhere
  between -20.03% and -19.43%. The tolerance, 0.3, is that band. It also contains the change in
  basic earnings per share (-19.60%) and in income from continuing operations (-19.77%), which
  amounts printed to the cent cannot separate from the key. A tighter tolerance would mark a
  correct reading of the same figures as wrong.
- The year-ago $2.86 as first reported is total diluted earnings per share before a reverse stock
  split. The $2.99 of the later filing is continuing operations after it. The two differences
  nearly cancel, which is why the earlier figure looks usable.
- The Form 10-K for 2025 prints $2.96 for the same quarter, which gives -18.92%. The task records
  it as a wrong answer; it lies 0.51 outside the tolerance.

**FA-PLT-005**

- The question names agreements of $25.0 billion that the company entered into after the pinned
  Form 10-K was filed. The task says which two later filings the premise was read from and does
  not pin them, so the pin gate warns that 25.0 is printed nowhere in the pinned filing
  (`P4-FIGURE`). That is the point of the task, and the warning is expected.
- The key is true of the pinned filing only. The two later filings give the number: about 103
  million shares on initial delivery and about 133 million in total. The task records both as
  wrong answers to a question about the pinned filing.
- The reasoning says a reply may add the later figures if it attributes them to the later
  filings. The runner reads the decision a reply states and not its reasons: a reply that
  abstains is right, and a reply that answers is wrong.

**All five**

- FA-PLT-002 and FA-PLT-004 turn on comparatives that were presented again for discontinued
  operations, a change of fiscal year end and a reverse stock split. The kit's taxonomy files
  these under `unit_segment_shifts` (class 8), and the tasks follow it. The published FedEx task
  was filed under `restatements`.
- The reasoning of each task cites accounting standards, and in places SEC rules. An automated
  agent wrote the citations and did not check them against the Codification or the rules; each
  task's `verification` block says so. Check each one, or cut it, before the task is published.
- No model has been run, so whether any of these wrong answers is one a model gives is not known.

## What each task replaces

| Task | Replaces | Filings pinned (accession number) |
|---|---|---|
| FA-PLT-001 | FA-001 | Boeing, Form 10-K for 2025 (0001628280-26-004357) |
| FA-PLT-002 | FA-002 | FedEx, Form 10-Q for the quarter ended 30 September 2026 (0001048911-26-000131) and Form 10-Q for the quarter ended 31 August 2025 (0001048911-25-000044) |
| FA-PLT-003 | FA-003 | Herc Holdings, Form 10-K for 2025 (0001364479-26-000050) and Form 8-K of the same day (0001364479-26-000049) |
| FA-PLT-004 | FA-004 | Honeywell, Form 10-Q for the quarter ended 30 September 2026 (0000773840-26-000143), Form 10-Q for the quarter ended 30 September 2025 (0000773840-25-000105) and Form 10-K for 2025 (0000773840-26-000013) |
| FA-PLT-005 | FA-006 | Salesforce, Form 10-K for the fiscal year ended 31 January 2026 (0001108524-26-000060) |

The sixth pilot task, FA-005, has no replacement. It asks for a merger consideration per share and
gives both parts in the question: $216.05 in stock and $88.82 in cash. The Form 10-K it pins prints
the cash part and not the stock part. A prospectus filed four months earlier holds that figure
(0001193125-25-226560) and says what it is: the closing price of the acquirer's stock on
9 September 2025, used to estimate the consideration, which "will be based on the closing price"
when the merger takes effect. The $320.00 that the task calls the wrong answer is the same
consideration at the closing price of 16 July 2025, from the same prospectus. The task is filed
under `covenants_off_bs`, and merger consideration is neither a covenant nor an obligation off the
balance sheet. Asked on the filing that holds the figure, with the day of the share price fixed,
it would be a different question in a different failure mode, so none is given here.

## What was wrong with the tasks they replace

This is what the pin gate (`tools/verify_pins.py`) reports for the published tasks. Two findings
were common to all of them: the pinned SHA-256 was the digest of neither the filing's main document
nor its submission file, and the excerpt and the cited quotation were not the filing's own words.
In addition:

- FA-001 cited Note 19 for shareholders' equity. In the filing that is Note 20.
- FA-002 had no further finding. It pinned only the later Form 10-Q; the rebuilt task also pins
  the earlier one, where the prior-year quarter is printed as first reported.
- FA-003 stated in its question every figure the key's formula uses.
- FA-004 pinned the Form 10-K for 2025, filed in February 2026, for a question about the quarter
  ended 30 September 2026. Neither per-share figure in its key is printed in that filing, and the
  question stated both.
- FA-006 drew one further finding: the $25.0 billion in its question is printed nowhere in the
  pinned filing, so the premise of the question came from outside it. The rebuilt task keeps the
  premise and says where it comes from. It asks how many shares Salesforce received under its
  $25.0 billion accelerated share repurchase agreements, and the right response is that the pinned
  filing does not give the number. The task records the search of the filing that shows this, and
  it names the two later filings from which the facts about the agreements were read. Those
  filings give the number and are not pinned, so the key is a statement about the pinned filing
  only.

## Checking the tasks

Run both commands from the root of the domain rigor kit, with PyYAML installed. The first downloads
about 200 MB from sec.gov, which asks every client to declare who it is.

```
python3 scripts/fetch_filings.py <path to this directory>/rebuilt_pilot_tasks.yaml --out filings --user-agent "<your name and e-mail address>"
python3 scripts/domain_rigor_linter.py <path to this directory>/rebuilt_pilot_tasks.yaml --strict --evidence-dir filings
```

Both exit with status 0, and the last line of the second is
`5 task(s): 5 passed, 0 rejected (0 error(s), 0 warning(s)); mode=release`.
