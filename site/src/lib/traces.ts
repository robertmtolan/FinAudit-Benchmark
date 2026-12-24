import type { AccountingStandard, FailureModeId, Filing, Outcome, RegistryId, Trace } from '../types/finaudit';

export interface TraceFilters {
  failureMode: FailureModeId | 'all';
  jurisdiction: string;
  accountingStandard: string;
  fiscalYear: string;
  company: string;
  form: string;
  modelId: string;
  outcome: Outcome | 'all';
}

export const ALL = 'all';

export const EMPTY_FILTERS: TraceFilters = {
  failureMode: ALL,
  jurisdiction: ALL,
  accountingStandard: ALL,
  fiscalYear: ALL,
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

const REGISTRY_LABELS: Record<RegistryId, string> = {
  sec_edgar: 'SEC EDGAR',
  esef_eu: 'EU / EEA ESEF',
  uk_fca_nsm: 'UK FCA NSM',
  uk_companies_house: 'UK Companies House',
  jp_edinet: 'Japan EDINET',
  kr_dart: 'Korea DART',
  hk_hkex: 'HKEXnews',
  ca_sedar: 'Canada SEDAR+',
};

const STANDARD_LABELS: Record<AccountingStandard, string> = {
  US_GAAP: 'US GAAP',
  IFRS: 'IFRS',
  J_GAAP: 'J-GAAP',
  K_IFRS: 'K-IFRS',
  HKFRS: 'HKFRS',
  UK_FRS: 'UK FRS',
};

export function filingJurisdiction(filing: Filing): string {
  return filing.jurisdiction ?? 'US';
}

export function filingStandard(filing: Filing): AccountingStandard {
  return filing.accounting_standard ?? 'US_GAAP';
}

export function filingStandardLabel(filing: Filing): string {
  return STANDARD_LABELS[filingStandard(filing)];
}

export function filingRegistry(filing: Filing): RegistryId {
  return filing.registry ?? 'sec_edgar';
}

export function filingRegistryLabel(filing: Filing): string {
  return REGISTRY_LABELS[filingRegistry(filing)];
}

export function filingFiscalYear(filing: Filing): number {
  return filing.fiscal_year ?? Number(filing.period_of_report.slice(0, 4));
}

export function filingCurrency(filing: Filing): string {
  return filing.reporting_currency ?? 'USD';
}

export function filingIdentifier(filing: Filing): string {
  return filing.filing_identifier ?? filing.accession_number ?? '—';
}

export function filingSourceUrl(filing: Filing): string {
  return filing.source_url ?? filing.edgar_url ?? '#';
}

export function filterTraces(traces: readonly Trace[], filters: TraceFilters): Trace[] {
  return traces.filter(
    (trace) =>
      (filters.failureMode === ALL || trace.failure_mode === filters.failureMode) &&
      (filters.jurisdiction === ALL || filingJurisdiction(trace.filing) === filters.jurisdiction) &&
      (filters.accountingStandard === ALL || filingStandard(trace.filing) === filters.accountingStandard) &&
      (filters.fiscalYear === ALL || String(filingFiscalYear(trace.filing)) === filters.fiscalYear) &&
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
