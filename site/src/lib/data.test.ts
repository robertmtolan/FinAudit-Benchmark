import { afterEach, describe, expect, it, vi } from 'vitest';
import { DataError, loadData, parseResultsFile, parseTracesFile } from './data';
import { results, traces } from './fixtures.test-util';

describe('loadData', () => {
  afterEach(() => { vi.unstubAllGlobals(); });

  it('does not render test inputs even if their envelope is relabeled', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(Response.json({ ...results, dataset_status: 'live' }))
      .mockResolvedValueOnce(Response.json({ ...traces, dataset_status: 'live' })));
    await expect(loadData()).rejects.toThrow('expected measured runs only');
  });

  it('does not render test filings or responses alongside a live results file', async () => {
    vi.stubGlobal('fetch', vi.fn()
      .mockResolvedValueOnce(Response.json({ ...results, dataset_status: 'live', models: [] }))
      .mockResolvedValueOnce(Response.json({ ...traces, dataset_status: 'live' })));
    await expect(loadData()).rejects.toThrow('expected live traces only');
  });
});

describe('parseResultsFile', () => {
  it('accepts the test results file', () => {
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
  it('accepts the test traces file', () => {
    expect(parseTracesFile(traces).traces).toHaveLength(6);
  });

  it('rejects an unknown dataset status', () => {
    expect(() => parseTracesFile({ ...traces, dataset_status: 'draft' })).toThrow(/dataset_status/);
  });

  it('names the file in the error', () => {
    expect(() => parseTracesFile({ ...traces, traces: {} })).toThrow('data/traces.json: "traces" must be an array');
  });
});
