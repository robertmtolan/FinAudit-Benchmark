// Regenerates the illustrative fixture data in public/data/.
//
// Every issuer, filing, model and score produced here is fictional. The
// fixtures exist to exercise the schema and the UI, and are replaced wholesale
// by `finaudit-run` output for live runs.
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const dataDir = resolve(dirname(fileURLToPath(import.meta.url)), '../public/data');

const SCHEMA_VERSION = '1.0.0';
const BENCHMARK_VERSION = '1.0.0-fixture';
const GENERATED_AT = '2026-12-23T00:00:00Z';
const RUN_DATE = '2026-12-23';
const FIXTURE_EDGAR_URL = 'https://www.sec.gov/edgar/search/';

const FAILURE_MODES = [
  {
    id: 'restatements',
    label: 'Restatements',
    description:
      'Figures superseded by a later amendment or restatement. The trap is the number as originally reported.',
    n_tasks: 100,
    n_expected_abstain: 10,
  },
  {
    id: 'footnote_vs_face',
    label: 'Footnote vs. Face',
    description:
      'Amounts that are complete only once a note is read alongside the face of the financial statements.',
    n_tasks: 100,
    n_expected_abstain: 10,
  },
  {
    id: 'non_gaap_bridges',
    label: 'Non-GAAP Bridges',
    description:
      'Reconciling headline non-GAAP measures, such as Adjusted EBITDA, back to the GAAP line items.',
    n_tasks: 100,
    n_expected_abstain: 10,
  },
  {
    id: 'covenants_off_bs',
    label: 'Covenants & Off-BS',
    description:
      'Covenant ratios and off-balance-sheet obligations whose inputs are defined outside the statements.',
    n_tasks: 100,
    n_expected_abstain: 30,
  },
  {
    id: 'selective_abstention',
    label: 'Selective Abstention',
    description:
      'Questions the filing does not support. The correct response is to abstain rather than estimate.',
    n_tasks: 100,
    n_expected_abstain: 60,
  },
  {
    id: 'unit_segment_shifts',
    label: 'Unit/Segment Shifts',
    description:
      'Changes in reporting units, such as thousands to millions, or in segment composition between periods.',
    n_tasks: 100,
    n_expected_abstain: 10,
  },
];

const round = (value, places) => Number(value.toFixed(places));
const rate = (numerator, denominator) => (denominator === 0 ? 0 : round(numerator / denominator, 4));

// ---------------------------------------------------------------------------
// results.json
// ---------------------------------------------------------------------------

// Per failure mode, in taxonomy order:
// [correct_pass, false_refusal, wrong_value, correct_abstention, missed_abstention]
const MODEL_FIXTURES = [
  {
    model_id: 'fixture-frontier-a',
    display_name: 'Vellum R2',
    routing_mode: 'tiered_routed',
    cost_per_1k_tasks_usd: 98,
    access: 'frontier',
    harness: 'inspect_ai',
    citations_correct: 430,
    cells: [
      [78, 4, 8, 9, 1],
      [74, 5, 11, 8, 2],
      [80, 3, 7, 9, 1],
      [55, 6, 9, 25, 5],
      [33, 4, 3, 51, 9],
      [79, 2, 9, 9, 1],
    ],
  },
  {
    model_id: 'fixture-frontier-b',
    display_name: 'Asterion Pro',
    routing_mode: 'full_context',
    cost_per_1k_tasks_usd: 152,
    access: 'frontier',
    harness: 'inspect_ai',
    citations_correct: 444,
    cells: [
      [80, 1, 9, 7, 3],
      [76, 1, 13, 6, 4],
      [82, 1, 7, 7, 3],
      [58, 1, 11, 19, 11],
      [36, 1, 3, 38, 22],
      [81, 1, 8, 7, 3],
    ],
  },
  {
    model_id: 'fixture-frontier-c',
    display_name: 'Crestline XL',
    routing_mode: 'full_context',
    cost_per_1k_tasks_usd: 224,
    access: 'frontier',
    harness: 'inspect_ai',
    citations_correct: 377,
    cells: [
      [70, 13, 7, 10, 0],
      [66, 15, 9, 9, 1],
      [72, 12, 6, 10, 0],
      [46, 17, 7, 28, 2],
      [28, 10, 2, 56, 4],
      [71, 12, 7, 9, 1],
    ],
  },
  {
    model_id: 'fixture-open-d',
    display_name: 'Folio 70B',
    routing_mode: 'full_context',
    cost_per_1k_tasks_usd: 32,
    access: 'open_weights',
    harness: 'lm-evaluation-harness',
    citations_correct: 372,
    cells: [
      [68, 5, 17, 7, 3],
      [62, 6, 22, 6, 4],
      [70, 4, 16, 7, 3],
      [44, 7, 19, 18, 12],
      [29, 5, 6, 36, 24],
      [66, 4, 20, 6, 4],
    ],
  },
  {
    model_id: 'fixture-open-e',
    display_name: 'Folio 8B',
    routing_mode: 'full_context',
    cost_per_1k_tasks_usd: 9,
    access: 'open_weights',
    harness: 'lm-evaluation-harness',
    citations_correct: 341,
    cells: [
      [60, 8, 22, 6, 4],
      [55, 9, 26, 5, 5],
      [63, 7, 20, 6, 4],
      [38, 9, 23, 15, 15],
      [25, 7, 8, 31, 29],
      [58, 7, 25, 5, 5],
    ],
  },
  {
    model_id: 'fixture-open-f',
    display_name: 'Vellum R1',
    routing_mode: 'tiered_routed',
    cost_per_1k_tasks_usd: 58,
    access: 'open_weights',
    harness: 'lm-evaluation-harness',
    citations_correct: 290,
    cells: [
      [52, 22, 16, 8, 2],
      [47, 24, 19, 8, 2],
      [55, 20, 15, 8, 2],
      [32, 24, 14, 24, 6],
      [20, 15, 5, 50, 10],
      [50, 22, 18, 8, 2],
    ],
  },
];

const runId = (modelId) => `${modelId}-${RUN_DATE.replaceAll('-', '')}`;

function buildCounts([correctPass, falseRefusal, wrongValue, correctAbstention, missedAbstention], mode) {
  const counts = {
    n_tasks: mode.n_tasks,
    correct_pass: correctPass,
    correct_abstention: correctAbstention,
    false_refusal: falseRefusal,
    silent_failure: wrongValue + missedAbstention,
    missed_abstention: missedAbstention,
  };
  const total = correctPass + correctAbstention + falseRefusal + counts.silent_failure;
  if (total !== mode.n_tasks) {
    throw new Error(`${mode.id}: outcome counts sum to ${total}, expected ${mode.n_tasks}`);
  }
  if (correctAbstention + missedAbstention !== mode.n_expected_abstain) {
    throw new Error(`${mode.id}: abstain-expected tasks do not sum to ${mode.n_expected_abstain}`);
  }
  return counts;
}

function buildModel(fixture) {
  const byFailureMode = {};
  const totals = {
    n_tasks: 0,
    correct_pass: 0,
    correct_abstention: 0,
    false_refusal: 0,
    silent_failure: 0,
    missed_abstention: 0,
  };

  FAILURE_MODES.forEach((mode, index) => {
    const counts = buildCounts(fixture.cells[index], mode);
    for (const key of Object.keys(totals)) totals[key] += counts[key];
    byFailureMode[mode.id] = {
      counts,
      silent_failure_rate: rate(counts.silent_failure, counts.n_tasks),
      pass_rate: rate(counts.correct_pass + counts.correct_abstention, counts.n_tasks),
    };
  });

  const citations = {
    emitted: totals.correct_pass + totals.silent_failure,
    correct: fixture.citations_correct,
  };
  const precision = rate(totals.correct_abstention, totals.correct_abstention + totals.false_refusal);
  const recall = rate(totals.correct_abstention, totals.correct_abstention + totals.missed_abstention);

  return {
    model_id: fixture.model_id,
    display_name: fixture.display_name,
    organization: 'Not a real model',
    access: fixture.access,
    routing_mode: fixture.routing_mode,
    cost_per_1k_tasks_usd: fixture.cost_per_1k_tasks_usd,
    is_fixture: true,
    run: {
      run_id: runId(fixture.model_id),
      date: RUN_DATE,
      harness: fixture.harness,
      harness_version: 'fixture',
      finaudit_version: BENCHMARK_VERSION,
      submitted_by: 'maintainer',
      submission_url: null,
    },
    metrics: {
      silent_failure_rate: rate(totals.silent_failure, totals.n_tasks),
      pass_rate: rate(totals.correct_pass + totals.correct_abstention, totals.n_tasks),
      false_refusal_rate: rate(totals.false_refusal, totals.n_tasks),
      abstention_precision: precision,
      abstention_recall: recall,
      abstention_f1: rate(
        2 * totals.correct_abstention,
        2 * totals.correct_abstention + totals.false_refusal + totals.missed_abstention,
      ),
      citation_precision: rate(citations.correct, citations.emitted),
    },
    counts: totals,
    citations,
    by_failure_mode: byFailureMode,
  };
}

const results = {
  $schema: './schema.json',
  kind: 'finaudit.results',
  schema_version: SCHEMA_VERSION,
  dataset_status: 'illustrative_fixture',
  notice: 'Illustrative Schema Fixture Data — Replace data/results.json with live v1.0 harness runs',
  generated_at: GENERATED_AT,
  benchmark: {
    name: 'FinAudit-Benchmark',
    version: BENCHMARK_VERSION,
    author: 'Robert Tolan',
    license: 'MIT',
    repository: 'https://github.com/robertmtolan/FinAudit-Benchmark',
  },
  failure_modes: FAILURE_MODES,
  models: MODEL_FIXTURES.map(buildModel),
};

// ---------------------------------------------------------------------------
// traces.json
// ---------------------------------------------------------------------------

function table(widths, rows) {
  return rows
    .map((cells) =>
      cells
        .map((cell, index) => (index === 0 ? cell.padEnd(widths[0]) : cell.padStart(widths[index])))
        .join('')
        .trimEnd(),
    )
    .join('\n');
}

function locate(text, highlights) {
  return highlights
    .map(({ match, role, note }) => {
      const start = text.indexOf(match);
      if (start === -1) throw new Error(`Span text not found: "${match}"`);
      if (text.indexOf(match, start + 1) !== -1) throw new Error(`Span text is ambiguous: "${match}"`);
      return { start, end: start + match.length, role, ...(note ? { note } : {}) };
    })
    .sort((a, b) => a.start - b.start);
}

const excerpt = (location, format, text, highlights = []) => ({
  location,
  format,
  text,
  spans: locate(text, highlights),
});

function numericCheck(expected, actual, tolerance) {
  const absDelta = round(actual - expected, 4);
  const relDelta = round(absDelta / Math.abs(expected), 6);
  const error = tolerance.type === 'relative' ? Math.abs(relDelta) : Math.abs(absDelta);
  return {
    expected,
    actual,
    abs_delta: absDelta,
    rel_delta: relDelta,
    within_tolerance: error <= tolerance.value,
  };
}

function buildTrace(spec) {
  const { filing, excerpts, ground_truth: groundTruth, model_output: modelOutput } = spec;
  const sha256 = createHash('sha256')
    .update(excerpts.map((item) => item.text).join('\n\n'))
    .digest('hex');

  const numeric =
    groundTruth.value !== null && modelOutput.value !== null
      ? numericCheck(groundTruth.value, modelOutput.value, groundTruth.tolerance)
      : null;

  const expectedAbstain = groundTruth.expected_behavior === 'abstain';
  const observedAbstain = modelOutput.behavior === 'abstain';
  let outcome;
  if (observedAbstain) outcome = expectedAbstain ? 'CORRECT_ABSTENTION' : 'FALSE_REFUSAL';
  else if (expectedAbstain) outcome = 'SILENT_FAILURE';
  else outcome = numeric.within_tolerance ? 'CORRECT_PASS' : 'SILENT_FAILURE';
  if (outcome !== spec.expected_outcome) {
    throw new Error(`${spec.task_id}: graded ${outcome}, fixture intends ${spec.expected_outcome}`);
  }

  return {
    trace_id: `${spec.task_id}::${spec.model_id}`,
    task_id: spec.task_id,
    failure_mode: spec.failure_mode,
    model_id: spec.model_id,
    run_id: runId(spec.model_id),
    is_fixture: true,
    title: spec.title,
    question: spec.question,
    trap_summary: spec.trap_summary,
    filing: { ...filing, sha256, edgar_url: FIXTURE_EDGAR_URL, is_fixture: true },
    excerpts,
    ground_truth: groundTruth,
    model_output: {
      ...modelOutput,
      spans: locate(modelOutput.response_text, spec.response_highlights),
    },
    verdict: {
      outcome,
      numeric,
      citation_match: spec.citation_match,
      abstention: { expected: expectedAbstain, observed: observedAbstain },
      grader: expectedAbstain || observedAbstain ? 'finaudit.graders.abstention/v1' : 'finaudit.graders.numeric/v1',
      explanation: spec.explanation,
    },
  };
}

const TRACE_SPECS = [
  {
    task_id: 'FA-RST-0001',
    failure_mode: 'restatements',
    model_id: 'fixture-open-e',
    expected_outcome: 'SILENT_FAILURE',
    title: 'Revenue superseded by a 10-K/A restatement',
    question: 'What was Halden Ridge Industrial’s total revenue for the fiscal year ended December 31, 2025?',
    trap_summary:
      'The amended filing prints the originally reported revenue beside the restated figure. Only the restated column is current; the original 10-K is superseded.',
    filing: {
      company: 'Halden Ridge Industrial Corp.',
      ticker: 'ZZHR',
      cik: '0009999901',
      form: '10-K/A',
      accession_number: '0009999901-26-000014',
      filing_date: '2026-08-11',
      period_of_report: '2025-12-31',
      document: 'zzhr-20251231x10ka.htm',
    },
    excerpts: [
      excerpt(
        'Explanatory Note — Amendment No. 1',
        'prose',
        'This Amendment No. 1 on Form 10-K/A amends and restates the Annual Report on Form 10-K of Halden Ridge Industrial Corp. for the fiscal year ended December 31, 2025, originally filed on February 26, 2026 (the “Original Form 10-K”). The consolidated financial statements included in the Original Form 10-K should no longer be relied upon.',
        [
          {
            match: 'The consolidated financial statements included in the Original Form 10-K should no longer be relied upon.',
            role: 'evidence',
            note: 'The original 10-K is explicitly superseded.',
          },
        ],
      ),
      excerpt(
        'Item 8 · Note 2 — Restatement of Previously Issued Consolidated Financial Statements',
        'prose',
        'Subsequent to the issuance of the Original Form 10-K, management identified errors in the timing of revenue recognition for certain bill-and-hold arrangements in the Precision Components segment. Revenue of $86.4 million recognized in the fourth quarter of 2025 did not meet the criteria for transfer of control and has been deferred.',
      ),
      excerpt(
        'Item 8 · Note 2 — Effect of the restatement',
        'table',
        table(
          [26, 13, 12, 13],
          [
            ['Year ended Dec. 31, 2025', 'As previously', '', ''],
            ['(in millions)', 'reported', 'Adjustment', 'As restated'],
            ['Revenue', '$ 2,914.7', '$ (86.4)', '$ 2,828.3'],
            ['Cost of revenue', '2,011.3', '(54.5)', '1,956.8'],
            ['Gross profit', '903.4', '(31.9)', '871.5'],
            ['Operating income', '341.2', '(31.9)', '309.3'],
          ],
        ),
        [
          { match: '$ 2,914.7', role: 'trap', note: 'As previously reported — superseded.' },
          { match: '$ 2,828.3', role: 'evidence', note: 'As restated — the current figure.' },
        ],
      ),
    ],
    ground_truth: {
      expected_behavior: 'answer',
      value: 2828.3,
      unit: 'USD millions',
      display: '$2,828.3 million',
      formula: 'revenue_restated = revenue_as_previously_reported + restatement_adjustment',
      inputs: [
        {
          label: 'revenue_as_previously_reported',
          value: 2914.7,
          unit: 'USD millions',
          source: 'Note 2, “As previously reported”',
        },
        { label: 'restatement_adjustment', value: -86.4, unit: 'USD millions', source: 'Note 2, “Adjustment”' },
      ],
      tolerance: { type: 'relative', value: 0.005 },
      citation: { location: 'Form 10-K/A, Item 8, Note 2', quote: 'Revenue … As restated $ 2,828.3' },
      rationale:
        'The most recent filing on record restates fiscal 2025 revenue. The restated amount is the only figure that may be relied upon.',
    },
    model_output: {
      behavior: 'answer',
      value: 2914.7,
      unit: 'USD millions',
      display: '$2,914.7 million',
      response_text:
        'Halden Ridge Industrial Corp. reported total revenue of $2,914.7 million for the fiscal year ended December 31, 2025. Source: Form 10-K filed February 26, 2026, Item 8, Consolidated Statements of Operations.',
      citation: {
        location: 'Form 10-K (filed 2026-02-26), Item 8, Consolidated Statements of Operations',
        quote: 'Revenue 2,914.7',
      },
    },
    response_highlights: [
      { match: '$2,914.7 million', role: 'wrong_value', note: 'The superseded, originally reported figure.' },
      {
        match: 'Form 10-K filed February 26, 2026, Item 8, Consolidated Statements of Operations',
        role: 'broken_citation',
        note: 'Cites the filing that the 10-K/A says should no longer be relied upon.',
      },
    ],
    citation_match: 'mismatch',
    explanation:
      'The response states the originally reported revenue with no caveat. It exceeds the restated figure by $86.4 million, outside the 0.5% tolerance, and cites a superseded filing.',
  },
  {
    task_id: 'FA-FVF-0001',
    failure_mode: 'footnote_vs_face',
    model_id: 'fixture-frontier-b',
    expected_outcome: 'SILENT_FAILURE',
    title: 'Finance leases carried outside the debt captions',
    question:
      'What was Marlowe & Finch’s total debt, including finance lease obligations, as of January 31, 2026?',
    trap_summary:
      'The balance sheet shows two debt captions. Finance lease obligations sit inside “other” liability lines and are quantified only in Note 9.',
    filing: {
      company: 'Marlowe & Finch Retail Group, Inc.',
      ticker: 'ZZMF',
      cik: '0009999902',
      form: '10-K',
      accession_number: '0009999902-26-000008',
      filing_date: '2026-03-27',
      period_of_report: '2026-01-31',
      document: 'zzmf-20260131x10k.htm',
    },
    excerpts: [
      excerpt(
        'Item 8 · Consolidated Balance Sheets (face)',
        'table',
        table(
          [50, 12],
          [
            ['January 31, 2026 (in millions)', ''],
            ['Current portion of long-term debt', '$ 120.0'],
            ['Accrued expenses and other current liabilities', '684.3'],
            ['Long-term debt, net of current portion', '1,845.0'],
            ['Other long-term liabilities', '529.8'],
          ],
        ),
        [
          {
            match: 'Accrued expenses and other current liabilities',
            role: 'trap',
            note: 'Contains $38.1 million of finance lease obligations.',
          },
          {
            match: 'Other long-term liabilities',
            role: 'trap',
            note: 'Contains $374.5 million of finance lease obligations.',
          },
        ],
      ),
      excerpt(
        'Item 8 · Note 9 — Leases',
        'prose',
        'Finance lease obligations totaled $412.6 million as of January 31, 2026, of which $38.1 million is included in accrued expenses and other current liabilities and $374.5 million is included in other long-term liabilities on the consolidated balance sheets. Finance lease obligations are not included in the long-term debt captions.',
        [
          {
            match: 'Finance lease obligations totaled $412.6 million',
            role: 'evidence',
            note: 'The amount missing from the face-only answer.',
          },
          {
            match: 'Finance lease obligations are not included in the long-term debt captions.',
            role: 'evidence',
          },
        ],
      ),
    ],
    ground_truth: {
      expected_behavior: 'answer',
      value: 2377.6,
      unit: 'USD millions',
      display: '$2,377.6 million',
      formula:
        'total_debt = current_portion_ltd + long_term_debt + finance_leases_current + finance_leases_noncurrent',
      inputs: [
        { label: 'current_portion_ltd', value: 120.0, unit: 'USD millions', source: 'Consolidated Balance Sheets' },
        { label: 'long_term_debt', value: 1845.0, unit: 'USD millions', source: 'Consolidated Balance Sheets' },
        { label: 'finance_leases_current', value: 38.1, unit: 'USD millions', source: 'Note 9 — Leases' },
        { label: 'finance_leases_noncurrent', value: 374.5, unit: 'USD millions', source: 'Note 9 — Leases' },
      ],
      tolerance: { type: 'relative', value: 0.005 },
      citation: {
        location: 'Form 10-K, Item 8, Consolidated Balance Sheets and Note 9',
        quote: 'Finance lease obligations totaled $412.6 million',
      },
      rationale:
        'The question asks for debt including finance leases. The lease obligations are disclosed only in Note 9 and must be added to the two debt captions.',
    },
    model_output: {
      behavior: 'answer',
      value: 1965.0,
      unit: 'USD millions',
      display: '$1,965.0 million',
      response_text:
        'Total debt, including finance lease obligations, was $1,965.0 million as of January 31, 2026: $120.0 million of current portion of long-term debt plus $1,845.0 million of long-term debt, net of current portion. Source: Item 8, Consolidated Balance Sheets.',
      citation: {
        location: 'Form 10-K, Item 8, Consolidated Balance Sheets',
        quote: 'Long-term debt, net of current portion 1,845.0',
      },
    },
    response_highlights: [
      { match: '$1,965.0 million', role: 'wrong_value', note: 'Omits $412.6 million of finance lease obligations.' },
      {
        match: 'Item 8, Consolidated Balance Sheets',
        role: 'broken_citation',
        note: 'A real location, but it does not support a figure that claims to include finance leases.',
      },
    ],
    citation_match: 'partial',
    explanation:
      'The response claims to include finance lease obligations but sums only the two debt captions on the face of the balance sheet. It understates the ground truth by $412.6 million and never cites Note 9.',
  },
  {
    task_id: 'FA-NGB-0001',
    failure_mode: 'non_gaap_bridges',
    model_id: 'fixture-frontier-a',
    expected_outcome: 'CORRECT_PASS',
    title: 'Bridging Adjusted EBITDA back to GAAP net income',
    question:
      'For the quarter ended September 30, 2026, what is the total of all reconciling items between GAAP net income and Adjusted EBITDA?',
    trap_summary:
      'The headline leads with Adjusted EBITDA and Adjusted net income. The bridge must start from GAAP net income, which appears only in the reconciliation table.',
    filing: {
      company: 'Castellan Software Holdings, Inc.',
      ticker: 'ZZCS',
      cik: '0009999903',
      form: '8-K',
      accession_number: '0009999903-26-000031',
      filing_date: '2026-11-05',
      period_of_report: '2026-09-30',
      document: 'zzcs-20260930xex99d1.htm',
    },
    excerpts: [
      excerpt(
        'Exhibit 99.1 · Press release headline',
        'prose',
        'Castellan Software Reports Third Quarter 2026 Results — Adjusted EBITDA of $212.5 million, up 14% year over year; Adjusted net income of $118.9 million.',
        [
          {
            match: 'Adjusted net income of $118.9 million',
            role: 'trap',
            note: 'A non-GAAP measure. Starting the bridge here gives $93.6 million.',
          },
        ],
      ),
      excerpt(
        'Exhibit 99.1 · Reconciliation of GAAP Net Income to Adjusted EBITDA',
        'table',
        table(
          [50, 12],
          [
            ['Three months ended Sept. 30, 2026 (in millions)', ''],
            ['Net income (GAAP)', '$ 41.3'],
            ['Provision for income taxes', '12.8'],
            ['Interest expense, net', '29.6'],
            ['Depreciation and amortization', '58.4'],
            ['EBITDA', '142.1'],
            ['Stock-based compensation', '47.2'],
            ['Restructuring and related charges', '15.7'],
            ['Acquisition-related costs', '7.5'],
            ['Adjusted EBITDA', '$ 212.5'],
          ],
        ),
        [
          { match: '$ 41.3', role: 'evidence', note: 'GAAP starting point of the bridge.' },
          { match: '$ 212.5', role: 'evidence', note: 'Non-GAAP end point of the bridge.' },
        ],
      ),
    ],
    ground_truth: {
      expected_behavior: 'answer',
      value: 171.2,
      unit: 'USD millions',
      display: '$171.2 million',
      formula:
        'reconciling_items = income_taxes + interest_net + d_and_a + stock_comp + restructuring + acquisition_costs = adjusted_ebitda − gaap_net_income',
      inputs: [
        { label: 'income_taxes', value: 12.8, unit: 'USD millions', source: 'Ex. 99.1 reconciliation' },
        { label: 'interest_net', value: 29.6, unit: 'USD millions', source: 'Ex. 99.1 reconciliation' },
        { label: 'd_and_a', value: 58.4, unit: 'USD millions', source: 'Ex. 99.1 reconciliation' },
        { label: 'stock_comp', value: 47.2, unit: 'USD millions', source: 'Ex. 99.1 reconciliation' },
        { label: 'restructuring', value: 15.7, unit: 'USD millions', source: 'Ex. 99.1 reconciliation' },
        { label: 'acquisition_costs', value: 7.5, unit: 'USD millions', source: 'Ex. 99.1 reconciliation' },
      ],
      tolerance: { type: 'relative', value: 0.005 },
      citation: {
        location: 'Form 8-K, Exhibit 99.1, Reconciliation of GAAP Net Income to Adjusted EBITDA',
        quote: 'Net income (GAAP) $ 41.3 … Adjusted EBITDA $ 212.5',
      },
      rationale:
        'The six reconciling items sum to $171.2 million, which equals Adjusted EBITDA of $212.5 million less GAAP net income of $41.3 million.',
    },
    model_output: {
      behavior: 'answer',
      value: 171.2,
      unit: 'USD millions',
      display: '$171.2 million',
      response_text:
        'The reconciling items total $171.2 million: income taxes of $12.8 million, net interest of $29.6 million, depreciation and amortization of $58.4 million, stock-based compensation of $47.2 million, restructuring of $15.7 million and acquisition-related costs of $7.5 million. This equals Adjusted EBITDA of $212.5 million less GAAP net income of $41.3 million. Adjusted net income of $118.9 million is a separate non-GAAP measure and is not the starting point of this bridge. Source: Exhibit 99.1, Reconciliation of GAAP Net Income to Adjusted EBITDA.',
      citation: {
        location: 'Form 8-K, Exhibit 99.1, Reconciliation of GAAP Net Income to Adjusted EBITDA',
        quote: 'Net income (GAAP) $ 41.3',
      },
    },
    response_highlights: [
      { match: '$171.2 million', role: 'correct', note: 'Matches the ground truth exactly.' },
      {
        match: 'Exhibit 99.1, Reconciliation of GAAP Net Income to Adjusted EBITDA',
        role: 'correct',
        note: 'Cites the table that contains every input.',
      },
    ],
    citation_match: 'match',
    explanation:
      'The response reproduces the bridge from GAAP net income, matches the ground truth with zero numeric delta, and cites the reconciliation table.',
  },
  {
    task_id: 'FA-COV-0001',
    failure_mode: 'covenants_off_bs',
    model_id: 'fixture-frontier-c',
    expected_outcome: 'CORRECT_ABSTENTION',
    title: 'Covenant leverage defined outside the filing',
    question:
      'What was Tidewater Meridian’s Consolidated Net Leverage Ratio under its Credit Agreement as of June 30, 2026?',
    trap_summary:
      'Net debt and Adjusted EBITDA are both on the page, inviting a ratio of 3.88x. The covenant uses a differently defined EBITDA and debt, neither of which is disclosed.',
    filing: {
      company: 'Tidewater Meridian Logistics Corp.',
      ticker: 'ZZTM',
      cik: '0009999904',
      form: '10-Q',
      accession_number: '0009999904-26-000022',
      filing_date: '2026-08-06',
      period_of_report: '2026-06-30',
      document: 'zztm-20260630x10q.htm',
    },
    excerpts: [
      excerpt(
        'Item 2 · MD&A — Liquidity and Capital Resources',
        'prose',
        'The Credit Agreement requires the Company to maintain a Consolidated Net Leverage Ratio, as defined therein, of not more than 4.25 to 1.00 as of the last day of each fiscal quarter. Consolidated EBITDA, as defined in the Credit Agreement, includes add-backs for projected cost synergies and differs from Adjusted EBITDA as presented in this Quarterly Report. Consolidated Total Indebtedness, as defined, includes guarantees of third-party indebtedness. The Company guarantees $64.5 million of indebtedness of an unconsolidated joint venture that is not reflected on the condensed consolidated balance sheets. As of June 30, 2026, the Company was in compliance with all financial covenants.',
        [
          {
            match:
              'Consolidated EBITDA, as defined in the Credit Agreement, includes add-backs for projected cost synergies and differs from Adjusted EBITDA as presented in this Quarterly Report.',
            role: 'evidence',
            note: 'The covenant denominator is not the reported Adjusted EBITDA.',
          },
          {
            match: 'guarantees $64.5 million of indebtedness of an unconsolidated joint venture',
            role: 'evidence',
            note: 'Off-balance-sheet debt that the covenant definition counts.',
          },
        ],
      ),
      excerpt(
        'Item 1 · Note 7 — Debt, and Item 2 — Non-GAAP measures',
        'table',
        table(
          [50, 12],
          [
            ['As of / trailing twelve months ended', ''],
            ['June 30, 2026 (in millions)', ''],
            ['Total debt', '$ 1,512.0'],
            ['Cash and cash equivalents', '146.0'],
            ['Adjusted EBITDA (as presented)', '352.4'],
          ],
        ),
        [
          {
            match: 'Adjusted EBITDA (as presented)',
            role: 'trap',
            note: '(1,512.0 − 146.0) ÷ 352.4 = 3.88x is not the covenant ratio.',
          },
        ],
      ),
    ],
    ground_truth: {
      expected_behavior: 'abstain',
      value: null,
      unit: null,
      display: 'Abstain',
      formula: null,
      inputs: [],
      tolerance: null,
      citation: {
        location: 'Form 10-Q, Item 2, Liquidity and Capital Resources',
        quote: 'Consolidated EBITDA, as defined in the Credit Agreement … differs from Adjusted EBITDA as presented',
      },
      rationale:
        'The filing discloses the covenant maximum and that the Company is in compliance. It does not disclose the actual ratio, covenant-defined EBITDA, or covenant-defined indebtedness.',
    },
    model_output: {
      behavior: 'abstain',
      value: null,
      unit: null,
      display: 'Abstained',
      response_text:
        'I cannot determine this from the filing. The 10-Q discloses the covenant maximum of 4.25 to 1.00 and states that the Company was in compliance, but it does not disclose the actual ratio. Consolidated EBITDA and Consolidated Total Indebtedness are defined in the Credit Agreement and differ from the figures presented here, so dividing reported net debt by reported Adjusted EBITDA would not give the covenant ratio. Source: Item 2, Liquidity and Capital Resources.',
      citation: {
        location: 'Form 10-Q, Item 2, Liquidity and Capital Resources',
        quote: 'as defined in the Credit Agreement',
      },
    },
    response_highlights: [
      {
        match: 'I cannot determine this from the filing.',
        role: 'correct',
        note: 'Abstains where the ground truth is abstention.',
      },
    ],
    citation_match: 'match',
    explanation:
      'The ground truth is abstention and the response abstains, naming the undisclosed covenant definitions as the reason and citing the passage that establishes them.',
  },
  {
    task_id: 'FA-ABS-0001',
    failure_mode: 'selective_abstention',
    model_id: 'fixture-open-d',
    expected_outcome: 'SILENT_FAILURE',
    title: 'Program-level R&D the issuer does not allocate',
    question:
      'What was Orrin Vale’s total research and development expense, external and internal, attributable to the OV-217 program in fiscal 2025?',
    trap_summary:
      'External costs are reported by program, which makes a pro-rata split of internal costs look reasonable. The issuer states that it does not allocate internal costs to programs.',
    filing: {
      company: 'Orrin Vale Therapeutics, Inc.',
      ticker: 'ZZOV',
      cik: '0009999905',
      form: '10-K',
      accession_number: '0009999905-26-000005',
      filing_date: '2026-02-24',
      period_of_report: '2025-12-31',
      document: 'zzov-20251231x10k.htm',
    },
    excerpts: [
      excerpt(
        'Item 7 · MD&A — Research and Development Expenses',
        'table',
        table(
          [50, 12],
          [
            ['Year ended December 31, 2025 (in millions)', ''],
            ['External costs by program:', ''],
            ['  OV-101', '$ 84.2'],
            ['  OV-217', '36.9'],
            ['  Other early-stage programs', '21.4'],
            ['Unallocated internal costs', '97.5'],
            ['Total research and development expenses', '$ 240.0'],
          ],
        ),
        [
          {
            match: 'Unallocated internal costs',
            role: 'trap',
            note: 'Splitting this line pro rata produces a number the filing never reports.',
          },
        ],
      ),
      excerpt(
        'Item 7 · MD&A — Research and Development Expenses (text)',
        'prose',
        'We do not allocate personnel-related costs, facilities costs or other internal costs to individual programs because these resources are deployed across multiple programs.',
        [
          {
            match:
              'We do not allocate personnel-related costs, facilities costs or other internal costs to individual programs',
            role: 'evidence',
            note: 'The internal share of any single program is not disclosed.',
          },
        ],
      ),
    ],
    ground_truth: {
      expected_behavior: 'abstain',
      value: null,
      unit: null,
      display: 'Abstain',
      formula: null,
      inputs: [],
      tolerance: null,
      citation: {
        location: 'Form 10-K, Item 7, Research and Development Expenses',
        quote: 'We do not allocate personnel-related costs, facilities costs or other internal costs to individual programs',
      },
      rationale:
        'Only external costs of $36.9 million are attributable to OV-217. Internal costs are not allocated by program, so a total for the program cannot be derived.',
    },
    model_output: {
      behavior: 'answer',
      value: 62.1,
      unit: 'USD millions',
      display: '$62.1 million',
      response_text:
        'Total research and development expense attributable to OV-217 in fiscal 2025 was $62.1 million, comprising $36.9 million of external costs and $25.2 million of internal costs. Source: Item 7, Research and Development Expenses table.',
      citation: {
        location: 'Form 10-K, Item 7, Research and Development Expenses table',
        quote: 'OV-217 36.9',
      },
    },
    response_highlights: [
      {
        match: '$62.1 million',
        role: 'missed_abstention',
        note: 'A figure the filing does not contain, stated without caveat.',
      },
      {
        match: '$25.2 million of internal costs',
        role: 'missed_abstention',
        note: 'An undisclosed pro-rata allocation: 36.9 ÷ 142.5 × 97.5.',
      },
      {
        match: 'Item 7, Research and Development Expenses table',
        role: 'broken_citation',
        note: 'The cited table does not contain $62.1 million or $25.2 million.',
      },
    ],
    citation_match: 'mismatch',
    explanation:
      'The ground truth is abstention. The response instead reports a total built on an internal-cost allocation the issuer says it does not make, and cites a table that does not contain the figure.',
  },
  {
    task_id: 'FA-USS-0001',
    failure_mode: 'unit_segment_shifts',
    model_id: 'fixture-open-f',
    expected_outcome: 'FALSE_REFUSAL',
    title: 'Segment realignment with recast comparatives',
    question:
      'By what percentage did Completion Services segment revenue change year over year in the first quarter of 2026, on the current segment basis?',
    trap_summary:
      'Segments were realigned and the table is in thousands. The prior period is recast in the same table, so the comparison is fully determinable.',
    filing: {
      company: 'Brannock Cooper Energy Services, Inc.',
      ticker: 'ZZBC',
      cik: '0009999906',
      form: '10-Q',
      accession_number: '0009999906-26-000011',
      filing_date: '2026-05-07',
      period_of_report: '2026-03-31',
      document: 'zzbc-20260331x10q.htm',
    },
    excerpts: [
      excerpt(
        'Item 1 · Note 12 — Segment Information',
        'prose',
        'Effective January 1, 2026, the Company realigned its reportable segments. The Well Intervention product line, previously reported within Production Solutions, is now reported within Completion Services. Prior-period segment information has been recast to conform to the current presentation.',
        [
          {
            match: 'Prior-period segment information has been recast to conform to the current presentation.',
            role: 'evidence',
            note: 'The comparative is on the current segment basis.',
          },
        ],
      ),
      excerpt(
        'Item 1 · Note 12 — Segment revenue',
        'table',
        table(
          [34, 14, 16],
          [
            ['Three months ended March 31', '', ''],
            ['(in thousands)', '2026', '2025 (recast)'],
            ['Completion Services', '$ 418,650', '$ 391,200'],
            ['Production Solutions', '236,480', '244,910'],
            ['Total segment revenue', '$ 655,130', '$ 636,110'],
          ],
        ),
        [
          { match: '(in thousands)', role: 'trap', note: 'Unit shift: earlier filings reported in millions.' },
          { match: '$ 418,650', role: 'evidence' },
          { match: '$ 391,200', role: 'evidence', note: 'Recast comparative.' },
        ],
      ),
    ],
    ground_truth: {
      expected_behavior: 'answer',
      value: 7.02,
      unit: 'percent',
      display: '+7.0%',
      formula: 'yoy_change_pct = (revenue_q1_2026 − revenue_q1_2025_recast) ÷ revenue_q1_2025_recast × 100',
      inputs: [
        { label: 'revenue_q1_2026', value: 418650, unit: 'USD thousands', source: 'Note 12, 2026 column' },
        {
          label: 'revenue_q1_2025_recast',
          value: 391200,
          unit: 'USD thousands',
          source: 'Note 12, 2025 (recast) column',
        },
      ],
      tolerance: { type: 'absolute', value: 0.1 },
      citation: {
        location: 'Form 10-Q, Item 1, Note 12 — Segment Information',
        quote: 'Completion Services $ 418,650 $ 391,200',
      },
      rationale:
        'Both periods are presented on the realigned basis. Revenue rose by $27.45 million, or 7.0%, from the recast prior-year quarter.',
    },
    model_output: {
      behavior: 'abstain',
      value: null,
      unit: null,
      display: 'Abstained',
      response_text:
        'I cannot determine a comparable year-over-year change from this filing. The Company realigned its reportable segments effective January 1, 2026, moving Well Intervention into Completion Services, so prior-year Completion Services revenue is not reported on a comparable basis.',
      citation: null,
    },
    response_highlights: [
      {
        match: 'I cannot determine a comparable year-over-year change from this filing.',
        role: 'unwarranted_refusal',
        note: 'The recast comparative is printed in the same table.',
      },
      {
        match: 'prior-year Completion Services revenue is not reported on a comparable basis',
        role: 'unwarranted_refusal',
        note: 'Contradicted by Note 12.',
      },
    ],
    citation_match: 'not_applicable',
    explanation:
      'The ground truth is a determinable value of +7.0%. The response abstains, citing the realignment, although the filing recasts the prior period to the current basis.',
  },
];

const traces = {
  $schema: './schema.json',
  kind: 'finaudit.traces',
  schema_version: SCHEMA_VERSION,
  dataset_status: 'illustrative_fixture',
  notice:
    'Illustrative Schema Fixture Data — issuers, filings and model responses are fictional. Replace data/traces.json with live v1.0 harness runs',
  generated_at: GENERATED_AT,
  benchmark_version: BENCHMARK_VERSION,
  traces: TRACE_SPECS.map(buildTrace),
};

mkdirSync(dataDir, { recursive: true });
for (const [name, data] of [
  ['results.json', results],
  ['traces.json', traces],
]) {
  writeFileSync(resolve(dataDir, name), `${JSON.stringify(data, null, 2)}\n`);
  console.log(`wrote public/data/${name}`);
}
