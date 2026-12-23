import { describe, expect, it } from 'vitest';
import { DataError, parseResultsFile, parseTracesFile } from './data';
import { results, traces } from './fixtures.test-util';

describe('parseResultsFile', () => {
  it('accepts the shipped results file', () => {
    expect(parseResultsFile(results).models).toHaveLength(6);
  });

  it('rejects a traces file passed as results', () => {
    expect(() => parseResultsFile(traces)).toThrow(DataError);
    expect(() => parseResultsFile(traces)).toThrow(/expected kind "finaudit.results"/);
  });

  it('rejects an unsupported schema version', () => {
    expect(() => parseResultsFile({ ...results, schema_version: '2.0.0' })).toThrow(/unsupported schema_version "2.0.0"/);
  });

  it('rejects a file without the six failure modes', () => {
    expect(() => parseResultsFile({ ...results, failure_modes: results.failure_modes.slice(0, 5) })).toThrow(
      /six failure modes/,
    );
  });

  it('rejects non-objects', () => {
    expect(() => parseResultsFile([])).toThrow(/expected a JSON object/);
    expect(() => parseResultsFile(null)).toThrow(DataError);
  });
});

describe('parseTracesFile', () => {
  it('accepts the shipped traces file', () => {
    expect(parseTracesFile(traces).traces).toHaveLength(6);
  });

  it('rejects an unknown dataset status', () => {
    expect(() => parseTracesFile({ ...traces, dataset_status: 'draft' })).toThrow(/dataset_status/);
  });

  it('names the file in the error', () => {
    expect(() => parseTracesFile({ ...traces, traces: {} })).toThrow('data/traces.json: "traces" must be an array');
  });
});
