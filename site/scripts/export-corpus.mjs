import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { publicDir, releaseData, root } from './release-data.mjs';

const SUPPORTED_REGISTRIES = [
  'sec_edgar',
  'esef_eu',
  'uk_fca_nsm',
  'uk_companies_house',
  'jp_edinet',
  'kr_dart',
  'hk_hkex',
  'ca_sedar',
];

function readJson(relPath) {
  return JSON.parse(readFileSync(resolve(root, relPath), 'utf8'));
}

export function buildCorpus() {
  const { date, pins } = releaseData();
  const tasks = readJson('finaudit/tasks/live_tasks.json');
  const tracesDoc = readJson('site/public/data/traces.json');
  const resultsDoc = readJson('site/public/data/results.json');

  assert(Array.isArray(tasks) && tasks.length > 0, 'live_tasks.json must be a non-empty array');

  const evaluatedTaskIds = new Set(tracesDoc.traces.map((t) => t.task_id));
  const pinBySha = new Map();
  for (const pin of pins) {
    pinBySha.set(pin.sha256, pin);
  }

  const modeMeta = new Map(resultsDoc.failure_modes.map((m) => [m.id, m]));

  const rows = tasks.map((task) => {
    const f = task.filing;
    assert(f && f.is_fixture === false, `Task ${task.task_id} must reference a verified live filing`);
    const pin = pinBySha.get(f.sha256);
    assert(pin, `Task ${task.task_id} SHA-256 ${f.sha256} not found in verified manifests`);

    const registry = f.registry ?? pin.registry ?? 'sec_edgar';
    const jurisdiction = f.jurisdiction ?? pin.jurisdiction ?? 'US';
    const accountingStandard = f.accounting_standard ?? pin.accounting_standard ?? 'US_GAAP';
    const currency = f.reporting_currency ?? pin.reporting_currency ?? 'USD';
    const period = f.period_of_report ?? pin.report_date ?? f.filing_date;
    const fiscalYear = Number(f.fiscal_year ?? pin.fiscal_year ?? String(period).slice(0, 4));
    assert(Number.isFinite(fiscalYear), `Task ${task.task_id} missing valid fiscal_year`);

    const filingId = f.filing_identifier ?? f.accession_number ?? pin.filing_identifier ?? pin.accession_number;
    const sourceUrl = f.source_url ?? f.edgar_url ?? pin.source_url;
    assert(typeof sourceUrl === 'string' && sourceUrl.startsWith('https://'), `Task ${task.task_id} missing https source_url`);

    return {
      task_id: task.task_id,
      title: task.title,
      failure_mode: task.failure_mode,
      failure_mode_label: modeMeta.get(task.failure_mode)?.label ?? task.failure_mode,
      expected_behavior: task.expected_behavior,
      eval_wave: evaluatedTaskIds.has(task.task_id) ? 'pilot' : 'expansion',
      company: f.company,
      ticker: f.ticker ?? null,
      jurisdiction,
      registry,
      accounting_standard: accountingStandard,
      reporting_currency: currency,
      fiscal_year: fiscalYear,
      document_language: f.document_language ?? pin.document_language ?? 'en',
      form: f.form,
      filing_date: f.filing_date,
      period_of_report: period,
      filing_identifier: filingId,
      document: f.document,
      sha256: f.sha256,
      byte_length: pin.byte_length,
      source_url: sourceUrl,
      trap_summary: task.trap_summary,
    };
  });

  const uniqueSorted = (arr) => [...new Set(arr)].sort();
  const uniqueYears = [...new Set(rows.map((r) => r.fiscal_year))].sort((a, b) => a - b);

  return {
    kind: 'finaudit.corpus',
    schema_version: '1.0.0',
    dataset_status: 'live',
    notice: 'Pinned global filing corpus from release v0.9.0. Not part of the v0.9.2 preprint, which uses 91 SEC twin pairs. The v0.9.2 leaderboard and multi-seed check are in /data/step2_twin_pairs.json.',
    generated_at: `${date}T00:00:00Z`,
    summary: {
      n_tasks: rows.length,
      n_manifests: pins.length,
      n_pilot_evaluated: rows.filter((r) => r.eval_wave === 'pilot').length,
      n_global_expansion: rows.filter((r) => r.eval_wave === 'expansion').length,
      jurisdictions: uniqueSorted(rows.map((r) => r.jurisdiction)),
      registries_in_corpus: uniqueSorted(rows.map((r) => r.registry)),
      supported_registries: SUPPORTED_REGISTRIES,
      accounting_standards: uniqueSorted(rows.map((r) => r.accounting_standard)),
      currencies: uniqueSorted(rows.map((r) => r.reporting_currency)),
      fiscal_years: uniqueYears,
      failure_modes: resultsDoc.failure_modes.map((m) => ({
        id: m.id,
        label: m.label,
        n_tasks: rows.filter((r) => r.failure_mode === m.id).length,
      })),
    },
    tasks: rows,
  };
}

const isMain = process.argv[1] && resolve(process.argv[1]) === resolve(root, 'site/scripts/export-corpus.mjs');
if (isMain) {
  const corpus = buildCorpus();
  const outPath = resolve(publicDir, 'data/corpus.json');
  writeFileSync(outPath, `${JSON.stringify(corpus, null, 2)}\n`);
  console.log(`Exported ${corpus.summary.n_tasks} verified global tasks (${corpus.summary.n_pilot_evaluated} pilot, ${corpus.summary.n_global_expansion} expansion) to ${outPath}`);
}
