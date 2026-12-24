// Shared, offline release inputs. These checks reconcile the published pins;
// rehashing the original filing bytes remains the EDGAR pipeline's job.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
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
  const pins = new Map();
  const results = readJson('site/public/data/results.json');
  const traces = readJson('site/public/data/traces.json');
  const updated = [results.generated_at];
  for (const row of index.filings) {
    if (row.verified !== true) continue;
    const accession = row.accession_number;
    assert.match(accession, /^\d{10}-\d{2}-\d{6}$/);
    assert(!pins.has(accession), `Duplicate pin: ${accession}`);
    assert.match(row.manifest_file, /^data\/manifests\/[\w.-]+\.manifest\.json$/);
    const pin = readJson(row.manifest_file);
    for (const key of ['cik', 'accession_number', 'primary_document', 'filing_date',
      'form_type', 'byte_length', 'sha256', 'source_url']) {
      assert.equal(pin[key], row[key], `${accession}: ${key} differs from index`);
    }
    assert.match(pin.sha256, /^[a-f0-9]{64}$/);
    assert.match(pin.source_url, /^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\//);
    assert.match(pin.form_type, /^[A-Z0-9 /-]+$/);
    assert.match(pin.filing_date, /^\d{4}-\d{2}-\d{2}$/);
    assert(pin.byte_length > 0);
    pins.set(accession, pin);
    updated.push(pin.fetched_at_utc);
  }
  assert.equal(pins.size, index.n_pinned, 'Verified manifest count differs from index');
  assert(pins.size > 0, 'No verified SEC filing pins');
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
    const pin = pins.get(trace.filing.accession_number);
    assert(pin && pin.sha256 === trace.filing.sha256, 'Trace does not match a verified pin');
    assert(trace.task_id && !run.tasks.has(trace.task_id), 'Missing or repeated task ID');
    run.tasks.add(trace.task_id);
    if (trace.verdict.outcome === 'SILENT_FAILURE') run.failures++;
  }
  for (const { model, tasks, failures } of runs.values()) {
    assert.equal(tasks.size, model.counts.n_tasks, 'Incomplete run traces');
    assert.equal(failures, model.counts.silent_failure, 'Silent failure counts differ from traces');
  }
  return {
    date: new Date(Math.max(...updated.map(Date.parse))).toISOString().slice(0, 10),
    pins: [...pins.values()],
    runs: results.models,
  };
}
