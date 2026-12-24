import { SITE } from '../config';
import { dataUrl, DataError } from './data';

export interface CorpusTask {
  task_id: string;
  title: string;
  failure_mode: string;
  failure_mode_label: string;
  expected_behavior: 'answer' | 'abstain';
  eval_wave: 'pilot' | 'expansion';
  company: string;
  ticker: string | null;
  jurisdiction: string;
  registry: string;
  accounting_standard: string;
  reporting_currency: string;
  fiscal_year: number;
  document_language: string;
  form: string;
  filing_date: string;
  period_of_report: string;
  filing_identifier: string;
  document: string;
  sha256: string;
  byte_length: number;
  source_url: string;
  trap_summary: string;
}

export interface CorpusSummary {
  n_tasks: number;
  n_manifests: number;
  n_pilot_evaluated: number;
  n_global_expansion: number;
  jurisdictions: string[];
  registries_in_corpus: string[];
  supported_registries: string[];
  accounting_standards: string[];
  currencies: string[];
  fiscal_years: number[];
  failure_modes: { id: string; label: string; n_tasks: number }[];
}

export interface CorpusFile {
  kind: 'finaudit.corpus';
  schema_version: string;
  dataset_status: 'live' | 'illustrative_fixture';
  generated_at: string;
  summary: CorpusSummary;
  tasks: CorpusTask[];
}

export interface CorpusFilters {
  jurisdiction: string;
  registry: string;
  standard: string;
  fiscalYear: string;
  failureMode: string;
  abstention: string;
  evalWave: string;
}

export const EMPTY_CORPUS_FILTERS: CorpusFilters = {
  jurisdiction: 'all',
  registry: 'all',
  standard: 'all',
  fiscalYear: 'all',
  failureMode: 'all',
  abstention: 'all',
  evalWave: 'all',
};

export const REGISTRY_LABELS: Record<string, string> = {
  sec_edgar: 'SEC EDGAR',
  esef_eu: 'EU/EEA ESEF',
  uk_fca_nsm: 'UK FCA NSM',
  uk_companies_house: 'UK Companies House',
  jp_edinet: 'Japan EDINET',
  kr_dart: 'Korea Open DART',
  hk_hkex: 'HKEXnews',
  ca_sedar: 'Canada SEDAR+',
};

export const STANDARD_LABELS: Record<string, string> = {
  US_GAAP: 'US GAAP',
  IFRS: 'IFRS',
  J_GAAP: 'J-GAAP',
  K_IFRS: 'K-IFRS',
  HKFRS: 'HKFRS',
  UK_FRS: 'UK FRS',
};

export function formatRegistry(registry: string): string {
  return REGISTRY_LABELS[registry] ?? registry;
}

export function formatStandard(standard: string): string {
  return STANDARD_LABELS[standard] ?? standard.replaceAll('_', ' ');
}

export function formatBytes(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${bytes} B`;
}

export function isCorpusFiltered(filters: CorpusFilters): boolean {
  return Object.values(filters).some((v) => v !== 'all');
}

export function filterCorpusTasks(tasks: readonly CorpusTask[], filters: CorpusFilters): CorpusTask[] {
  return tasks.filter((task) => {
    if (filters.jurisdiction !== 'all' && task.jurisdiction !== filters.jurisdiction) return false;
    if (filters.registry !== 'all' && task.registry !== filters.registry) return false;
    if (filters.standard !== 'all' && task.accounting_standard !== filters.standard) return false;
    if (filters.fiscalYear !== 'all' && String(task.fiscal_year) !== filters.fiscalYear) return false;
    if (filters.failureMode !== 'all' && task.failure_mode !== filters.failureMode) return false;
    if (filters.abstention === 'abstain' && task.expected_behavior !== 'abstain') return false;
    if (filters.abstention === 'answer' && task.expected_behavior !== 'answer') return false;
    if (filters.evalWave !== 'all' && task.eval_wave !== filters.evalWave) return false;
    return true;
  });
}

export function parseCorpusFile(raw: unknown): CorpusFile {
  const file = SITE.data.corpus;
  if (typeof raw !== 'object' || raw === null || Array.isArray(raw)) {
    throw new DataError(file, 'expected a JSON object');
  }
  const obj = raw as Record<string, unknown>;
  if (obj.kind !== 'finaudit.corpus') {
    throw new DataError(file, `expected kind "finaudit.corpus", found ${JSON.stringify(obj.kind)}`);
  }
  if (!Array.isArray(obj.tasks)) {
    throw new DataError(file, '"tasks" must be an array');
  }
  return raw as CorpusFile;
}

export async function loadCorpus(): Promise<CorpusFile | null> {
  try {
    const response = await fetch(dataUrl(SITE.data.corpus));
    if (!response.ok) return null;
    const raw: unknown = await response.json();
    return parseCorpusFile(raw);
  } catch {
    return null;
  }
}
