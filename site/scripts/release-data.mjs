// Shared, offline release inputs. These checks reconcile the published pins;
// rehashing the original filing bytes remains the registry pipeline's job.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const root = fileURLToPath(new URL('../../', import.meta.url));
export const publicDir = resolve(root, 'site/public');
export const site = 'https://finaudit.roberttolan.com/';
export const pending = 'Pending first verified live model runs';

function readJson(path) {
  return JSON.parse(readFileSync(resolve(root, path), 'utf8'));
}

export function releaseData() {
  const index = readJson('data/manifests/pilot_index.json');
  const pinGateDigests = new Map();
  const pinGatePath = resolve(root, 'tasks/pin_gate_report.json');
  if (existsSync(pinGatePath)) {
    const pinGateReport = readJson('tasks/pin_gate_report.json');
    assert.equal(pinGateReport.summary.failed.length, 0, 'Pin gate report has failed tasks');
    assert.equal(pinGateReport.summary.unchecked.length, 0, 'Pin gate report has unchecked tasks');
    for (const task of pinGateReport.tasks) {
      for (const f of task.filings ?? []) {
        const set = pinGateDigests.get(f.accession_number) ?? new Set();
        for (const entry of Object.values(f.digests ?? {})) {
          if (entry?.sha256) set.add(entry.sha256);
        }
        pinGateDigests.set(f.accession_number, set);
      }
    }
  }
  const pins = new Map();
  const results = readJson('site/public/data/results.json');
  const traces = readJson('site/public/data/traces.json');
  const updated = [results.generated_at];
  for (const row of index.filings) {
    if (row.verified !== true) continue;
    const registry = row.registry ?? 'sec_edgar';
    const filingId = row.filing_identifier ?? row.accession_number;
    assert(typeof filingId === 'string' && filingId.length > 0, 'Missing filing identifier');
    if (registry === 'sec_edgar') {
      assert.match(filingId, /^\d{10}-\d{2}-\d{6}$/);
    }
    assert(!pins.has(filingId), `Duplicate pin: ${filingId}`);
    assert.match(row.manifest_file, /^data\/manifests\/[\w.-]+\.manifest\.json$/);
    const pin = readJson(row.manifest_file);
    const sharedKeys = ['primary_document', 'filing_date', 'form_type', 'byte_length', 'sha256', 'source_url'];
    if (registry === 'sec_edgar') sharedKeys.push('cik', 'accession_number');
    for (const key of sharedKeys) {
      assert.equal(pin[key], row[key], `${filingId}: ${key} differs from index`);
    }
    assert.match(pin.sha256, /^[a-f0-9]{64}$/);
    if (registry === 'sec_edgar') {
      assert.match(pin.source_url, /^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\//);
    } else {
      assert.match(pin.source_url, /^https:\/\//);
    }
    assert.match(pin.form_type, /^[A-Za-z0-9 /._-]+$/);
    assert.match(pin.filing_date, /^\d{4}-\d{2}-\d{2}$/);
    assert(pin.byte_length > 0);
    pins.set(filingId, {
      ...pin,
      registry: pin.registry ?? registry,
      jurisdiction: pin.jurisdiction ?? (registry === 'sec_edgar' ? 'US' : 'EU'),
      accounting_standard: pin.accounting_standard ?? (registry === 'sec_edgar' ? 'US_GAAP' : 'IFRS'),
      filing_identifier: pin.filing_identifier ?? filingId,
    });
    updated.push(pin.fetched_at_utc);
  }
  assert.equal(pins.size, index.n_pinned, 'Verified manifest count differs from index');
  assert(pins.size > 0, 'No verified primary filing pins');
  assert.equal(results.dataset_status, 'live');
  assert.equal(traces.dataset_status, 'live');
  assert(Array.isArray(results.models) && Array.isArray(traces.traces));

  // An empty live bundle can produce local previews, never a production build.
  if (results.models.length || traces.traces.length) {
    execFileSync(process.execPath, [resolve(root, 'site/scripts/check-no-fixtures.mjs')], { stdio: 'inherit' });
  }
  const runs = new Map();
  for (const model of results.models) {
    assert.equal(model.is_fixture, false);
    assert(model.model_id && model.run.run_id && model.counts.n_tasks > 0);
    assert(!runs.has(model.model_id), 'Duplicate result row');
    runs.set(model.model_id, { model, tasks: new Set(), failures: 0 });
  }
  for (const trace of traces.traces) {
    const run = runs.get(trace.model_id);
    assert(run && trace.run_id === run.model.run.run_id, 'Unmatched run trace');
    assert.equal(trace.is_fixture, false);
    assert.equal(trace.filing.is_fixture, false);
    const traceFilingId = trace.filing.filing_identifier ?? trace.filing.accession_number;
    const pin = pins.get(traceFilingId);
    const gateDigests = pinGateDigests.get(traceFilingId);
    const matchesPin = Boolean(
      (pin && pin.sha256 === trace.filing.sha256) ||
      (gateDigests && gateDigests.has(trace.filing.sha256)),
    );
    assert(matchesPin, 'Trace does not match a verified pin');
    assert(!run.tasks.has(trace.task_id), 'Duplicate task trace');
    run.tasks.add(trace.task_id);
    if (trace.verdict.outcome === 'SILENT_FAILURE') run.failures += 1;
  }
  for (const { model, tasks, failures } of runs.values()) {
    assert.equal(tasks.size, model.counts.n_tasks, 'Result task count differs from traces');
    assert.equal(failures, model.counts.silent_failure, 'Result silent failures differ from traces');
  }

  const dates = updated.map((value) => value.slice(0, 10));
  for (const date of dates) assert.match(date, /^\d{4}-\d{2}-\d{2}$/);
  return {
    date: dates.sort().at(-1),
    pins: [...pins.values()],
    runs: results.models,
    results,
    traces: traces.traces,
  };
}
