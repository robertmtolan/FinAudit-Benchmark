import { SITE } from '../config';
import type { ResultsFile, TracesFile } from '../types/finaudit';

export interface FinAuditData {
  results: ResultsFile;
  traces: TracesFile;
}

export class DataError extends Error {
  readonly file: string;

  constructor(file: string, message: string) {
    super(`${file}: ${message}`);
    this.name = 'DataError';
    this.file = file;
  }
}

export function dataUrl(path: string): string {
  return `${import.meta.env.BASE_URL}${path}`;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

// The browser only checks the envelope so a malformed file fails with a clear
// message instead of a blank page. Full validation against schema.json runs in
// `npm run validate:data` and in the deploy workflow.
function checkEnvelope(file: string, value: unknown, kind: string): Record<string, unknown> {
  if (!isRecord(value)) throw new DataError(file, 'expected a JSON object');
  if (value.kind !== kind) {
    throw new DataError(file, `expected kind "${kind}", found ${JSON.stringify(value.kind)}`);
  }
  if (typeof value.schema_version !== 'string' || !/^1\.\d+\.\d+$/.test(value.schema_version)) {
    throw new DataError(file, `unsupported schema_version ${JSON.stringify(value.schema_version)}; this site reads 1.x`);
  }
  if (value.dataset_status !== 'illustrative_fixture' && value.dataset_status !== 'live') {
    throw new DataError(file, 'dataset_status must be "illustrative_fixture" or "live"');
  }
  return value;
}

export function parseResultsFile(value: unknown, file: string = SITE.data.results): ResultsFile {
  const envelope = checkEnvelope(file, value, 'finaudit.results');
  if (!Array.isArray(envelope.models)) throw new DataError(file, '"models" must be an array');
  if (!Array.isArray(envelope.failure_modes) || envelope.failure_modes.length !== 6) {
    throw new DataError(file, '"failure_modes" must list the six failure modes');
  }
  return value as ResultsFile;
}

export function parseTracesFile(value: unknown, file: string = SITE.data.traces): TracesFile {
  const envelope = checkEnvelope(file, value, 'finaudit.traces');
  if (!Array.isArray(envelope.traces)) throw new DataError(file, '"traces" must be an array');
  return value as TracesFile;
}

async function fetchJson(path: string): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(dataUrl(path));
  } catch {
    throw new DataError(path, 'could not be fetched');
  }
  if (!response.ok) throw new DataError(path, `HTTP ${response.status}`);
  try {
    return await response.json();
  } catch {
    throw new DataError(path, 'is not valid JSON');
  }
}

export async function loadData(): Promise<FinAuditData> {
  const [rawResults, rawTraces] = await Promise.all([fetchJson(SITE.data.results), fetchJson(SITE.data.traces)]);
  const results = parseResultsFile(rawResults);
  const traces = parseTracesFile(rawTraces);
  if (results.dataset_status !== 'live' || results.models.some((row) => row.is_fixture !== false)) {
    throw new DataError(SITE.data.results, 'expected measured runs only');
  }
  if (traces.dataset_status !== 'live' || traces.traces.some((t) => t.is_fixture !== false || t.filing.is_fixture !== false)) {
    throw new DataError(SITE.data.traces, 'expected live traces only');
  }
  return { results, traces };
}
