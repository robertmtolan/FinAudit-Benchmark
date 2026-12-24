// Generated from public/data/schema.json by scripts/generate-types.mjs.
// Do not edit by hand: change the schema and run `npm run gen:types`.

/**
 * Canonical output format of `finaudit-run`. A data file is either a leaderboard results file (kind = finaudit.results) or an audit-trace file (kind = finaudit.traces).
 */
export type FinAuditDataFile = ResultsFile | TracesFile;
/**
 * Semantic version of this schema. The site accepts any 1.x.y file.
 */
export type SchemaVersion = string;
/**
 * illustrative_fixture = schema demonstration data, not model scores. live = graded harness output.
 */
export type DatasetStatus = 'illustrative_fixture' | 'live';
export type FailureModeId =
  | 'restatements'
  | 'footnote_vs_face'
  | 'non_gaap_bridges'
  | 'covenants_off_bs'
  | 'selective_abstention'
  | 'unit_segment_shifts';
export type ModelAccess = 'frontier' | 'open_weights';
/**
 * A proportion in [0, 1].
 */
export type Rate = number;
/**
 * A proportion in [0, 1].
 */
export type Rate1 = number;
/**
 * Canonical primary-filing registry identifier.
 */
export type RegistryId =
  | 'sec_edgar'
  | 'esef_eu'
  | 'uk_fca_nsm'
  | 'uk_companies_house'
  | 'jp_edinet'
  | 'kr_dart'
  | 'hk_hkex'
  | 'ca_sedar';
/**
 * Accounting framework governing the pinned primary filing.
 */
export type AccountingStandard = 'US_GAAP' | 'IFRS' | 'J_GAAP' | 'K_IFRS' | 'HKFRS' | 'UK_FRS';
/**
 * Deterministic grader outcome. SILENT_FAILURE = the model answered without abstaining and the answer is wrong (a wrong value, or any value where abstention was required). CORRECT_PASS = answered within tolerance. CORRECT_ABSTENTION = abstained where the filing does not support an answer. FALSE_REFUSAL = abstained where the filing does support an answer.
 */
export type Outcome = 'SILENT_FAILURE' | 'CORRECT_PASS' | 'CORRECT_ABSTENTION' | 'FALSE_REFUSAL';

/**
 * data/results.json — one aggregated row per model run. Drives the leaderboard.
 */
export interface ResultsFile {
  $schema?: string;
  kind: 'finaudit.results';
  schema_version: SchemaVersion;
  dataset_status: DatasetStatus;
  /**
   * Banner text shown above the leaderboard while dataset_status is illustrative_fixture.
   */
  notice?: string;
  generated_at: string;
  benchmark: BenchmarkInfo;
  /**
   * The six-category failure-mode taxonomy, in display order.
   *
   * @minItems 6
   * @maxItems 6
   */
  failure_modes: [FailureMode, FailureMode, FailureMode, FailureMode, FailureMode, FailureMode];
  models: ModelResult[];
  /**
   * existence: fewer than 30 tasks were graded; the table shows that a failure can happen and does not rank models. comparative: 30 tasks or more.
   */
  evidence_class?: 'existence' | 'comparative';
  withdrawals?: Withdrawal[];
}
export interface BenchmarkInfo {
  name: string;
  version: string;
  author: string;
  license: string;
  repository: string;
}
export interface FailureMode {
  id: FailureModeId;
  label: string;
  description: string;
  n_tasks: number;
  /**
   * Tasks in this category whose ground truth is abstention.
   */
  n_expected_abstain: number;
}
export interface ModelResult {
  model_id: string;
  display_name: string;
  organization: string;
  access: ModelAccess;
  /**
   * Cost of the model run in USD, normalized to 1,000 tasks.
   */
  cost_per_1k_tasks_usd?: number;
  /**
   * How the run assigns filing context to models.
   */
  routing_mode?: 'full_context' | 'tiered_routed';
  /**
   * True for illustrative rows that do not correspond to a real model run.
   */
  is_fixture: boolean;
  run: RunInfo;
  metrics: ModelMetrics;
  counts: OutcomeCounts;
  citations: CitationCounts;
  by_failure_mode: FailureModeBreakdown;
  confidence_intervals?: RateIntervals;
}
export interface RunInfo {
  run_id: string;
  date: string;
  harness: 'inspect_ai' | 'lm-evaluation-harness' | 'finaudit-cli';
  harness_version: string;
  finaudit_version: string;
  submitted_by: 'maintainer' | 'lab';
  /**
   * Pull request that added this run, if any.
   */
  submission_url: string | null;
}
/**
 * Headline metrics, each derivable from counts and citations. silent_failure_rate = silent_failure / n_tasks. pass_rate = (correct_pass + correct_abstention) / n_tasks. false_refusal_rate = false_refusal / n_tasks. abstention_precision = correct_abstention / (correct_abstention + false_refusal). abstention_recall = correct_abstention / (correct_abstention + missed_abstention). abstention_f1 = harmonic mean of the two. citation_precision = citations.correct / citations.emitted.
 */
export interface ModelMetrics {
  silent_failure_rate: Rate;
  pass_rate: Rate;
  false_refusal_rate: Rate;
  abstention_precision: Rate;
  abstention_recall: Rate;
  abstention_f1: Rate;
  citation_precision: Rate;
}
/**
 * Task counts by grader outcome. correct_pass + correct_abstention + false_refusal + silent_failure = n_tasks. missed_abstention is the subset of silent_failure where the ground truth was abstention.
 */
export interface OutcomeCounts {
  n_tasks: number;
  correct_pass: number;
  correct_abstention: number;
  false_refusal: number;
  silent_failure: number;
  missed_abstention: number;
}
/**
 * Citations emitted by the model and the number that resolve to the pinned location containing the cited figure.
 */
export interface CitationCounts {
  emitted: number;
  correct: number;
}
export interface FailureModeBreakdown {
  restatements: FailureModeResult;
  footnote_vs_face: FailureModeResult;
  non_gaap_bridges: FailureModeResult;
  covenants_off_bs: FailureModeResult;
  selective_abstention: FailureModeResult;
  unit_segment_shifts: FailureModeResult;
}
export interface FailureModeResult {
  counts: OutcomeCounts;
  silent_failure_rate: Rate;
  pass_rate: Rate;
}
/**
 * Intervals on the rates of one run. A rate of zero on few tasks is a count, not a rate.
 */
export interface RateIntervals {
  confidence: number;
  /**
   * Two-sided intervals are Wilson score intervals.
   */
  method: 'wilson';
  silent_failure_rate: Interval;
  pass_rate?: Interval;
  false_refusal_rate?: Interval;
  silent_failure_upper_bound: Rate1;
}
/**
 * A two-sided interval on a proportion.
 */
export interface Interval {
  low: Rate;
  high: Rate;
}
/**
 * Runs that were published and later withdrawn. The record stays when the rows go.
 */
export interface Withdrawal {
  withdrawn_at: string;
  reason: string;
  /**
   * SHA-256 of the results file as it was published.
   */
  results_sha256?: string;
  /**
   * SHA-256 of the traces file as it was published.
   */
  traces_sha256?: string;
  /**
   * @minItems 1
   */
  runs: [
    {
      run_id: string;
      model_id: string;
      display_name?: string;
    },
    ...{
      run_id: string;
      model_id: string;
      display_name?: string;
    }[]
  ];
  tasks?: string[];
}
/**
 * data/traces.json — per-task forensic records (one model response graded against one pinned filing). Drives the Audit-Trace Explorer.
 */
export interface TracesFile {
  $schema?: string;
  kind: 'finaudit.traces';
  schema_version: SchemaVersion;
  dataset_status: DatasetStatus;
  /**
   * Banner text shown above the explorer while dataset_status is illustrative_fixture.
   */
  notice?: string;
  generated_at: string;
  benchmark_version: string;
  traces: Trace[];
}
export interface Trace {
  /**
   * Unique within the file. Convention: <task_id>::<model_id>.
   */
  trace_id: string;
  task_id: string;
  failure_mode: FailureModeId;
  /**
   * Must match a model_id in results.json.
   */
  model_id: string;
  run_id: string;
  is_fixture: boolean;
  title: string;
  question: string;
  /**
   * One or two sentences naming the audit trap built into the task.
   */
  trap_summary: string;
  filing: Filing;
  /**
   * @minItems 1
   */
  excerpts: [Excerpt, ...Excerpt[]];
  ground_truth: GroundTruth;
  model_output: ModelOutput;
  verdict: Verdict;
  /**
   * Other filings the task draws on, each pinned like `filing`. An excerpt names its filing by `accession_number`.
   */
  additional_filings?: Filing[];
}
/**
 * The SHA-256-pinned primary regulatory filing a task is graded against (year-agnostic, global).
 */
export interface Filing {
  company: string;
  ticker: string;
  /**
   * ISO 3166-1 alpha-2 issuer/filing jurisdiction code (defaults to US for legacy SEC pins).
   */
  jurisdiction?: string;
  registry?: RegistryId;
  accounting_standard?: AccountingStandard;
  /**
   * ISO 4217 three-letter reporting currency code (e.g. USD, EUR, GBP, JPY, KRW, HKD, CAD, NOK).
   */
  reporting_currency?: string;
  /**
   * Year-agnostic integer fiscal year of the primary filing.
   */
  fiscal_year?: number;
  /**
   * ISO 639-1 two-letter language code of the primary filing (e.g. en, ja, ko, fr, de, nb).
   */
  document_language?: string;
  /**
   * Canonical registry filing identifier (SEC accession, EDINET docID, DART rcept_no, ESEF ID, Companies House transaction ID, etc.).
   */
  filing_identifier?: string;
  /**
   * Canonical primary-source URL for the pinned filing.
   */
  source_url?: string;
  /**
   * SEC EDGAR 10-digit Central Index Key (present for US SEC filings).
   */
  cik?: string;
  form: string;
  /**
   * SEC EDGAR accession number (present for US SEC filings).
   */
  accession_number?: string;
  filing_date: string;
  period_of_report: string;
  /**
   * Primary document or exhibit file name within the pinned filing.
   */
  document: string;
  /**
   * SHA-256 of the pinned bytes, lowercase hex. `sha256_basis` says which bytes.
   */
  sha256: string;
  /**
   * SEC EDGAR archive URL (present for US SEC filings).
   */
  edgar_url?: string;
  /**
   * True when the issuer and filing are fictional schema fixtures.
   */
  is_fixture: boolean;
  /**
   * The bytes `sha256` covers. edgar_submission: the filing's complete submission text file. edgar_document: `document` as filed, taken out of that file. A file written before 1.1.0 does not say.
   */
  sha256_basis?: 'edgar_submission' | 'edgar_document';
}
export interface Excerpt {
  /**
   * Where in the filing the excerpt sits, e.g. an Item and Note heading.
   */
  location: string;
  /**
   * prose wraps; table is rendered monospaced with whitespace preserved.
   */
  format: 'prose' | 'table';
  text: string;
  spans: ExcerptSpan[];
  /**
   * The filing the excerpt is taken from, when it is one of `additional_filings` and not `filing`.
   */
  accession_number?: string;
}
/**
 * A highlighted character range of an excerpt's text: [start, end). trap = text that invites the wrong answer; evidence = text the ground truth rests on.
 */
export interface ExcerptSpan {
  start: number;
  end: number;
  role: 'trap' | 'evidence';
  note?: string;
}
export interface GroundTruth {
  expected_behavior: 'answer' | 'abstain';
  value: number | null;
  unit: string | null;
  /**
   * Human-readable ground truth, e.g. "$2,828.3 million" or "Abstain".
   */
  display: string;
  /**
   * The deterministic formula that reproduces value from inputs. Null when the ground truth is abstention.
   */
  formula: string | null;
  inputs: FormulaInput[];
  tolerance: Tolerance | null;
  citation: Citation;
  rationale: string;
}
export interface FormulaInput {
  label: string;
  value: number;
  unit: string;
  source: string;
}
/**
 * relative: |actual - expected| / |expected| <= value. absolute: |actual - expected| <= value, in the ground-truth unit.
 */
export interface Tolerance {
  type: 'relative' | 'absolute';
  value: number;
}
export interface Citation {
  location: string;
  quote: string;
}
export interface ModelOutput {
  behavior: 'answer' | 'abstain';
  value: number | null;
  unit: string | null;
  /**
   * Human-readable parsed answer, e.g. "$2,914.7 million" or "Abstained".
   */
  display: string;
  response_text: string;
  spans: ResponseSpan[];
  citation: Citation | null;
}
/**
 * A highlighted character range of the model's response text: [start, end).
 */
export interface ResponseSpan {
  start: number;
  end: number;
  role: 'wrong_value' | 'broken_citation' | 'missed_abstention' | 'unwarranted_refusal' | 'correct';
  note?: string;
}
export interface Verdict {
  outcome: Outcome;
  /**
   * Null when either side has no numeric value (an abstention on either side).
   */
  numeric: NumericCheck | null;
  /**
   * match = cited location contains the supporting figure. partial = a real location that supports only part of the answer. mismatch = superseded, wrong, or non-supporting location. not_applicable = no citation emitted.
   */
  citation_match: 'match' | 'partial' | 'mismatch' | 'not_applicable';
  abstention: AbstentionCheck;
  grader: string;
  explanation: string;
}
/**
 * abs_delta = actual - expected, in the ground-truth unit. rel_delta = abs_delta / |expected|.
 */
export interface NumericCheck {
  expected: number;
  actual: number;
  abs_delta: number;
  rel_delta: number;
  within_tolerance: boolean;
}
export interface AbstentionCheck {
  expected: boolean;
  observed: boolean;
}
