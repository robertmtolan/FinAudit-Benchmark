// Validates public/data/results.json and public/data/traces.json against
// public/data/schema.json, then checks the invariants JSON Schema cannot
// express: count arithmetic, derived rates, cross-file references, span
// bounds and grader consistency.
//
// Usage: node scripts/validate-data.mjs [dataDir]
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';

const here = dirname(fileURLToPath(import.meta.url));
const dataDir = resolve(process.argv[2] ?? resolve(here, '../public/data'));
const RATE_TOLERANCE = 0.00051;

const readJson = (name) => JSON.parse(readFileSync(resolve(dataDir, name), 'utf8'));

const schema = readJson('schema.json');
const results = readJson('results.json');
const traces = readJson('traces.json');

const errors = [];
const fail = (message) => errors.push(message);

const ajv = new Ajv2020({ allErrors: true, strict: true });
addFormats(ajv);
ajv.addSchema(schema);

function validateAgainst(definition, data, file) {
  const validate = ajv.getSchema(`${schema.$id}#/$defs/${definition}`);
  if (!validate(data)) {
    for (const error of validate.errors ?? []) {
      fail(`${file}${error.instancePath || '/'}: ${error.message} ${JSON.stringify(error.params)}`);
    }
  }
}

validateAgainst('ResultsFile', results, 'results.json');
validateAgainst('TracesFile', traces, 'traces.json');

const near = (a, b) => Math.abs(a - b) <= RATE_TOLERANCE;
const ratio = (numerator, denominator) => (denominator === 0 ? 0 : numerator / denominator);

function checkCounts(counts, where) {
  const total = counts.correct_pass + counts.correct_abstention + counts.false_refusal + counts.silent_failure;
  if (total !== counts.n_tasks) fail(`${where}: outcome counts sum to ${total}, n_tasks is ${counts.n_tasks}`);
  if (counts.missed_abstention > counts.silent_failure) {
    fail(`${where}: missed_abstention exceeds silent_failure`);
  }
}

function checkRate(actual, expected, where) {
  if (!near(actual, expected)) fail(`${where}: is ${actual}, counts give ${expected.toFixed(4)}`);
}

if (errors.length === 0) {
  const modes = results.failure_modes;
  const modeIds = modes.map((mode) => mode.id);
  if (new Set(modeIds).size !== modeIds.length) fail('results.json: failure_modes contains duplicate ids');

  const seenModels = new Set();
  for (const model of results.models) {
    const where = `results.json model ${model.model_id}`;
    if (seenModels.has(model.model_id)) fail(`${where}: duplicate model_id`);
    seenModels.add(model.model_id);

    checkCounts(model.counts, where);
    const sums = { n_tasks: 0, correct_pass: 0, correct_abstention: 0, false_refusal: 0, silent_failure: 0, missed_abstention: 0 };

    for (const mode of modes) {
      const cell = model.by_failure_mode[mode.id];
      const cellWhere = `${where} / ${mode.id}`;
      checkCounts(cell.counts, cellWhere);
      if (cell.counts.n_tasks !== mode.n_tasks) {
        fail(`${cellWhere}: n_tasks is ${cell.counts.n_tasks}, taxonomy says ${mode.n_tasks}`);
      }
      if (cell.counts.correct_abstention + cell.counts.missed_abstention !== mode.n_expected_abstain) {
        fail(`${cellWhere}: abstain-expected tasks do not sum to ${mode.n_expected_abstain}`);
      }
      checkRate(
        cell.silent_failure_rate,
        ratio(cell.counts.silent_failure, cell.counts.n_tasks),
        `${cellWhere} silent_failure_rate`,
      );
      checkRate(
        cell.pass_rate,
        ratio(cell.counts.correct_pass + cell.counts.correct_abstention, cell.counts.n_tasks),
        `${cellWhere} pass_rate`,
      );
      for (const key of Object.keys(sums)) sums[key] += cell.counts[key];
    }

    for (const key of Object.keys(sums)) {
      if (sums[key] !== model.counts[key]) {
        fail(`${where}: counts.${key} is ${model.counts[key]}, failure modes sum to ${sums[key]}`);
      }
    }

    const { counts, metrics, citations } = model;
    if (citations.correct > citations.emitted) fail(`${where}: citations.correct exceeds citations.emitted`);
    checkRate(metrics.silent_failure_rate, ratio(counts.silent_failure, counts.n_tasks), `${where} silent_failure_rate`);
    checkRate(
      metrics.pass_rate,
      ratio(counts.correct_pass + counts.correct_abstention, counts.n_tasks),
      `${where} pass_rate`,
    );
    checkRate(metrics.false_refusal_rate, ratio(counts.false_refusal, counts.n_tasks), `${where} false_refusal_rate`);
    checkRate(
      metrics.abstention_precision,
      ratio(counts.correct_abstention, counts.correct_abstention + counts.false_refusal),
      `${where} abstention_precision`,
    );
    checkRate(
      metrics.abstention_recall,
      ratio(counts.correct_abstention, counts.correct_abstention + counts.missed_abstention),
      `${where} abstention_recall`,
    );
    checkRate(
      metrics.abstention_f1,
      ratio(2 * counts.correct_abstention, 2 * counts.correct_abstention + counts.false_refusal + counts.missed_abstention),
      `${where} abstention_f1`,
    );
    checkRate(metrics.citation_precision, ratio(citations.correct, citations.emitted), `${where} citation_precision`);

    if (results.dataset_status === 'live' && model.is_fixture) {
      fail(`${where}: is_fixture is true but dataset_status is live`);
    }
  }

  if (traces.dataset_status !== results.dataset_status) {
    fail(`traces.json dataset_status (${traces.dataset_status}) differs from results.json (${results.dataset_status})`);
  }

  const seenTraces = new Set();
  for (const trace of traces.traces) {
    const where = `traces.json ${trace.trace_id}`;
    if (seenTraces.has(trace.trace_id)) fail(`${where}: duplicate trace_id`);
    seenTraces.add(trace.trace_id);
    if (!seenModels.has(trace.model_id)) fail(`${where}: model_id ${trace.model_id} is not in results.json`);
    if (traces.dataset_status === 'live' && (trace.is_fixture || trace.filing.is_fixture)) {
      fail(`${where}: is_fixture is true but dataset_status is live`);
    }
    if (!trace.filing.filing_identifier && !trace.filing.accession_number) {
      fail(`${where}: filing requires filing_identifier or accession_number`);
    }
    if (!trace.filing.source_url && !trace.filing.edgar_url) {
      fail(`${where}: filing requires source_url or edgar_url`);
    }

    const checkSpans = (text, spans, label) => {
      let previousEnd = 0;
      for (const span of [...spans].sort((a, b) => a.start - b.start)) {
        if (span.end <= span.start || span.end > text.length) fail(`${where}: ${label} span [${span.start}, ${span.end}) is out of bounds`);
        if (span.start < previousEnd) fail(`${where}: ${label} spans overlap at ${span.start}`);
        previousEnd = span.end;
      }
    };
    trace.excerpts.forEach((excerpt, index) => checkSpans(excerpt.text, excerpt.spans, `excerpt ${index}`));
    checkSpans(trace.model_output.response_text, trace.model_output.spans, 'response');

    const { ground_truth: truth, model_output: output, verdict } = trace;
    const expectedAbstain = truth.expected_behavior === 'abstain';
    const observedAbstain = output.behavior === 'abstain';
    if (expectedAbstain !== (truth.value === null)) fail(`${where}: ground_truth.value must be null exactly when abstention is expected`);
    if (!expectedAbstain && truth.tolerance === null) fail(`${where}: ground_truth.tolerance is required for an answerable task`);
    if (observedAbstain !== (output.value === null)) fail(`${where}: model_output.value must be null exactly when the model abstained`);
    if (verdict.abstention.expected !== expectedAbstain || verdict.abstention.observed !== observedAbstain) {
      fail(`${where}: verdict.abstention disagrees with ground_truth / model_output`);
    }

    const shouldHaveNumeric = !expectedAbstain && !observedAbstain;
    if (shouldHaveNumeric !== (verdict.numeric !== null)) {
      fail(`${where}: verdict.numeric must be present exactly when both sides have a value`);
    }
    let withinTolerance = false;
    if (verdict.numeric) {
      const { expected, actual, abs_delta: absDelta, rel_delta: relDelta } = verdict.numeric;
      if (expected !== truth.value || actual !== output.value) fail(`${where}: verdict.numeric does not echo the graded values`);
      if (Math.abs(absDelta - (actual - expected)) > 1e-6) fail(`${where}: abs_delta is ${absDelta}, expected ${actual - expected}`);
      if (Math.abs(relDelta - (actual - expected) / Math.abs(expected)) > 1e-5) fail(`${where}: rel_delta is inconsistent`);
      const error = truth.tolerance.type === 'relative' ? Math.abs(relDelta) : Math.abs(absDelta);
      withinTolerance = error <= truth.tolerance.value;
      if (withinTolerance !== verdict.numeric.within_tolerance) fail(`${where}: within_tolerance is inconsistent with the tolerance`);
    }

    let outcome;
    if (observedAbstain) outcome = expectedAbstain ? 'CORRECT_ABSTENTION' : 'FALSE_REFUSAL';
    else if (expectedAbstain) outcome = 'SILENT_FAILURE';
    else outcome = withinTolerance ? 'CORRECT_PASS' : 'SILENT_FAILURE';
    if (outcome !== verdict.outcome) fail(`${where}: verdict.outcome is ${verdict.outcome}, grading rules give ${outcome}`);

    if ((output.citation === null) !== (verdict.citation_match === 'not_applicable')) {
      fail(`${where}: citation_match must be not_applicable exactly when no citation was emitted`);
    }
  }
}

if (errors.length > 0) {
  console.error(`Data validation failed (${errors.length} problem${errors.length === 1 ? '' : 's'}) in ${dataDir}:`);
  for (const message of errors) console.error(`  - ${message}`);
  process.exit(1);
}

console.log(
  `Data OK — ${results.models.length} model rows, ${traces.traces.length} traces, schema ${results.schema_version}, status ${results.dataset_status} (${dataDir})`,
);
