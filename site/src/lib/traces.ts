import type { FailureModeId, Outcome, Trace } from '../types/finaudit';

export interface TraceFilters {
  failureMode: FailureModeId | 'all';
  company: string;
  form: string;
  modelId: string;
  outcome: Outcome | 'all';
}

export const ALL = 'all';

export const EMPTY_FILTERS: TraceFilters = {
  failureMode: ALL,
  company: ALL,
  form: ALL,
  modelId: ALL,
  outcome: ALL,
};

export const OUTCOME_ORDER: readonly Outcome[] = [
  'SILENT_FAILURE',
  'CORRECT_PASS',
  'CORRECT_ABSTENTION',
  'FALSE_REFUSAL',
];

export function filterTraces(traces: readonly Trace[], filters: TraceFilters): Trace[] {
  return traces.filter(
    (trace) =>
      (filters.failureMode === ALL || trace.failure_mode === filters.failureMode) &&
      (filters.company === ALL || trace.filing.company === filters.company) &&
      (filters.form === ALL || trace.filing.form === filters.form) &&
      (filters.modelId === ALL || trace.model_id === filters.modelId) &&
      (filters.outcome === ALL || trace.verdict.outcome === filters.outcome),
  );
}

export function isFiltered(filters: TraceFilters): boolean {
  return Object.values(filters).some((value) => value !== ALL);
}

export function uniqueSorted(values: readonly string[]): string[] {
  return [...new Set(values)].sort((a, b) => a.localeCompare(b));
}

export function countByOutcome(traces: readonly Trace[]): Record<Outcome, number> {
  const counts: Record<Outcome, number> = {
    SILENT_FAILURE: 0,
    CORRECT_PASS: 0,
    CORRECT_ABSTENTION: 0,
    FALSE_REFUSAL: 0,
  };
  for (const trace of traces) counts[trace.verdict.outcome] += 1;
  return counts;
}

const HASH_PREFIX = '#trace=';

/** Deep links look like #trace=FA-RST-0001%3A%3Amodel-id. */
export function traceHash(traceId: string): string {
  return `${HASH_PREFIX}${encodeURIComponent(traceId)}`;
}

export function traceIdFromHash(hash: string): string | null {
  if (!hash.startsWith(HASH_PREFIX)) return null;
  try {
    return decodeURIComponent(hash.slice(HASH_PREFIX.length)) || null;
  } catch {
    return null;
  }
}
