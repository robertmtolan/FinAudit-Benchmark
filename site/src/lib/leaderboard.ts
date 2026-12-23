import type { FailureMode, ModelAccess, ModelResult, ResultsFile } from '../types/finaudit';

export type SortKey = 'sfr' | 'pass' | 'abstention' | 'citation' | 'date' | 'model' | 'cost';
export type SortDirection = 'asc' | 'desc';
export type AccessFilter = 'all' | ModelAccess;

export interface SortState {
  key: SortKey;
  direction: SortDirection;
}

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

function compareBySfr(a: ModelResult, b: ModelResult): number {
  return (
    a.metrics.silent_failure_rate - b.metrics.silent_failure_rate ||
    b.metrics.pass_rate - a.metrics.pass_rate ||
    a.display_name.localeCompare(b.display_name)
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

/** Sorts a copy of the rows. Ties always fall back to SFR order. */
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

/** Competition ranking by SFR across every model: equal SFR shares a rank. */
export function rankBySfr(models: readonly ModelResult[]): Map<string, number> {
  const ranks = new Map<string, number>();
  const ordered = [...models].sort(compareBySfr);
  ordered.forEach((model, index) => {
    const previous = ordered[index - 1];
    const tied = previous && previous.metrics.silent_failure_rate === model.metrics.silent_failure_rate;
    ranks.set(model.model_id, tied ? (ranks.get(previous.model_id) ?? index + 1) : index + 1);
  });
  return ranks;
}

function csvCell(value: string | number | boolean): string {
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

/** Flattens the results file to one CSV row per model, in SFR rank order. */
export function toCsv(results: ResultsFile): string {
  const modes: readonly FailureMode[] = results.failure_modes;
  const header = [
    'dataset_status',
    'sfr_rank',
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
    ...modes.flatMap((mode) => [`${mode.id}_silent_failure_rate`, `${mode.id}_pass_rate`]),
  ];

  const ranks = rankBySfr(results.models);
  const rows = sortModels(results.models, DEFAULT_SORT).map((model) => [
    results.dataset_status,
    ranks.get(model.model_id) ?? '',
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
    ...modes.flatMap((mode) => {
      const cell = model.by_failure_mode[mode.id];
      return [cell.silent_failure_rate, cell.pass_rate];
    }),
  ]);

  return `${[header, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n')}\r\n`;
}

export function csvFilename(results: ResultsFile): string {
  if (results.dataset_status === 'illustrative_fixture') return 'finaudit-results-illustrative-fixture.csv';
  return `finaudit-results-v${results.benchmark.version}.csv`;
}
