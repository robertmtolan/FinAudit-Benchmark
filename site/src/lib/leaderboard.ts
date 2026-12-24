import { isExistenceEvidence } from './intervals.mjs';
import type { FailureMode, ModelAccess, ModelResult, ResultsFile } from '../types/finaudit';

export type SortKey = 'sfr' | 'pass' | 'abstention' | 'citation' | 'date' | 'model' | 'cost';
export type SortDirection = 'asc' | 'desc';
export type AccessFilter = 'all' | ModelAccess;

export interface SortState {
  key: SortKey;
  direction: SortDirection;
}

export interface MetricCI {
  low: number;
  high: number;
}

export type ModelResultWithCI = ModelResult & {
  confidence_intervals?: {
    silent_failure_rate?: MetricCI;
    pass_rate?: MetricCI;
    abstention_f1?: MetricCI;
    citation_precision?: MetricCI;
  };
};

/** The leaderboard opens sorted by Silent Failure Rate, lowest first. */
export const DEFAULT_SORT: SortState = { key: 'sfr', direction: 'asc' };

/** The direction that puts the best (or first) row on top for each column. */
export const NATURAL_DIRECTION: Record<SortKey, SortDirection> = {
  sfr: 'asc',
  pass: 'desc',
  abstention: 'desc',
  citation: 'desc',
  date: 'desc',
  model: 'asc',
  cost: 'asc',
};

function compareCostAsc(a: ModelResult, b: ModelResult): number {
  const aCost = a.cost_per_1k_tasks_usd ?? Number.POSITIVE_INFINITY;
  const bCost = b.cost_per_1k_tasks_usd ?? Number.POSITIVE_INFINITY;
  return aCost - bCost;
}

/** Deterministic ranking comparator: SFR ASC, Pass Rate DESC, Citation Precision DESC, Cost/1k ASC, Name ASC. */
function compareBySfr(a: ModelResult, b: ModelResult): number {
  return (
    a.metrics.silent_failure_rate - b.metrics.silent_failure_rate ||
    b.metrics.pass_rate - a.metrics.pass_rate ||
    b.metrics.citation_precision - a.metrics.citation_precision ||
    compareCostAsc(a, b) ||
    a.display_name.localeCompare(b.display_name)
  );
}

function sameRankingTuple(a: ModelResult, b: ModelResult): boolean {
  return (
    a.metrics.silent_failure_rate === b.metrics.silent_failure_rate &&
    a.metrics.pass_rate === b.metrics.pass_rate &&
    a.metrics.citation_precision === b.metrics.citation_precision &&
    (a.cost_per_1k_tasks_usd ?? Number.POSITIVE_INFINITY) === (b.cost_per_1k_tasks_usd ?? Number.POSITIVE_INFINITY)
  );
}

function compareByKey(key: SortKey, a: ModelResult, b: ModelResult): number {
  switch (key) {
    case 'sfr':
      return a.metrics.silent_failure_rate - b.metrics.silent_failure_rate;
    case 'pass':
      return a.metrics.pass_rate - b.metrics.pass_rate;
    case 'abstention':
      return a.metrics.abstention_f1 - b.metrics.abstention_f1;
    case 'citation':
      return a.metrics.citation_precision - b.metrics.citation_precision;
    case 'date':
      return a.run.date.localeCompare(b.run.date);
    case 'model':
      return a.display_name.localeCompare(b.display_name);
    case 'cost':
      return (a.cost_per_1k_tasks_usd ?? 0) - (b.cost_per_1k_tasks_usd ?? 0);
  }
}

/** Sorts a copy of the rows. Ties always fall back to deterministic SFR tie-break order. */
export function sortModels(models: readonly ModelResult[], sort: SortState): ModelResult[] {
  const sign = sort.direction === 'asc' ? 1 : -1;
  return [...models].sort((a, b) => {
    if (sort.key === 'cost') {
      const missing = Number(a.cost_per_1k_tasks_usd === undefined) - Number(b.cost_per_1k_tasks_usd === undefined);
      if (missing) return missing;
    }
    return sign * compareByKey(sort.key, a, b) || compareBySfr(a, b);
  });
}

export function nextSort(current: SortState, key: SortKey): SortState {
  if (current.key !== key) return { key, direction: NATURAL_DIRECTION[key] };
  return { key, direction: current.direction === 'asc' ? 'desc' : 'asc' };
}

export function filterByAccess(models: readonly ModelResult[], access: AccessFilter): ModelResult[] {
  return access === 'all' ? [...models] : models.filter((model) => model.access === access);
}

/**
 * Deterministic ranking by (SFR ASC, Pass Rate DESC, Citation Precision DESC, Cost/1k ASC).
 * Models share a rank only when all four metrics match.
 */
export function rankBySfr(models: readonly ModelResult[]): Map<string, number> {
  const ranks = new Map<string, number>();
  const ordered = [...models].sort(compareBySfr);
  ordered.forEach((model, index) => {
    const previous = ordered[index - 1];
    const tied = previous && sameRankingTuple(previous, model);
    ranks.set(model.model_id, tied ? (ranks.get(previous.model_id) ?? index + 1) : index + 1);
  });
  return ranks;
}

function csvCell(value: string | number | boolean): string {
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

/** Flattens the results file to one CSV row per model, in SFR rank order. */
export function isExistenceResults(results: ResultsFile): boolean {
  if (results.evidence_class === 'existence') return true;
  if (!results.models.length) return true;
  return results.models.some((m) => isExistenceEvidence(m.counts.n_tasks));
}

/** Flattens the results file to one CSV row per model. Omits sfr_rank under 30 tasks. */
export function toCsv(results: ResultsFile): string {
  const modes: readonly FailureMode[] = results.failure_modes;
  const existence = isExistenceResults(results);
  const header = [
    'dataset_status',
    ...(existence ? [] : ['sfr_rank']),
    'model_id',
    'display_name',
    'organization',
    'access',
    'routing_mode',
    'cost_per_1k_tasks_usd',
    'is_fixture',
    'run_id',
    'run_date',
    'harness',
    'harness_version',
    'finaudit_version',
    'n_tasks',
    'silent_failure_rate',
    'pass_rate',
    'false_refusal_rate',
    'abstention_f1',
    'abstention_precision',
    'abstention_recall',
    'citation_precision',
    'correct_pass',
    'correct_abstention',
    'false_refusal',
    'silent_failure',
    'missed_abstention',
    'citations_emitted',
    'citations_correct',
    ...modes.flatMap((mode) => [`${mode.id}_sfr`, `${mode.id}_pass_rate`]),
  ];
  const ranks = existence ? new Map<string, number>() : rankBySfr(results.models);
  const ordered = existence
    ? [...results.models].sort((a, b) => a.organization.localeCompare(b.organization) || a.display_name.localeCompare(b.display_name))
    : sortModels(results.models, DEFAULT_SORT);
  const rows = ordered.map((model) => [
    results.dataset_status,
    ...(existence ? [] : [ranks.get(model.model_id) ?? '']),
    model.model_id,
    model.display_name,
    model.organization,
    model.access,
    model.routing_mode ?? '',
    model.cost_per_1k_tasks_usd ?? '',
    model.is_fixture,
    model.run.run_id,
    model.run.date,
    model.run.harness,
    model.run.harness_version,
    model.run.finaudit_version,
    model.counts.n_tasks,
    model.metrics.silent_failure_rate,
    model.metrics.pass_rate,
    model.metrics.false_refusal_rate,
    model.metrics.abstention_f1,
    model.metrics.abstention_precision,
    model.metrics.abstention_recall,
    model.metrics.citation_precision,
    model.counts.correct_pass,
    model.counts.correct_abstention,
    model.counts.false_refusal,
    model.counts.silent_failure,
    model.counts.missed_abstention,
    model.citations.emitted,
    model.citations.correct,
    ...modes.flatMap((mode) => {
      const cell = model.by_failure_mode[mode.id];
      return [cell.silent_failure_rate, cell.pass_rate];
    }),
  ]);
  return [header, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n') + '\r\n';
}

export function csvFilename(results: ResultsFile): string {
  return results.dataset_status === 'illustrative_fixture'
    ? 'finaudit-results-illustrative-fixture.csv'
    : `finaudit-results-v${results.benchmark.version}.csv`;
}
