import { describe, expect, it } from 'vitest';
import { results } from './fixtures.test-util';
import { DEFAULT_SORT, csvFilename, filterByAccess, nextSort, rankBySfr, sortModels, toCsv } from './leaderboard';

const { models } = results;

describe('sortModels', () => {
  it('opens on Silent Failure Rate, lowest first', () => {
    const rates = sortModels(models, DEFAULT_SORT).map((model) => model.metrics.silent_failure_rate);
    expect(rates).toEqual([...rates].sort((a, b) => a - b));
    expect(rates[0]).toBe(Math.min(...models.map((model) => model.metrics.silent_failure_rate)));
  });

  it('sorts pass rate highest first and does not mutate its input', () => {
    const before = models.map((model) => model.model_id);
    const rates = sortModels(models, { key: 'pass', direction: 'desc' }).map((model) => model.metrics.pass_rate);
    expect(rates).toEqual([...rates].sort((a, b) => b - a));
    expect(models.map((model) => model.model_id)).toEqual(before);
  });

  it('breaks ties by SFR', () => {
    const ids = sortModels(models, { key: 'date', direction: 'desc' }).map((model) => model.model_id);
    expect(ids).toEqual(sortModels(models, DEFAULT_SORT).map((model) => model.model_id));
  });
});

describe('nextSort', () => {
  it('starts a new column in its natural direction and toggles the active one', () => {
    expect(nextSort(DEFAULT_SORT, 'pass')).toEqual({ key: 'pass', direction: 'desc' });
    expect(nextSort(DEFAULT_SORT, 'sfr')).toEqual({ key: 'sfr', direction: 'desc' });
  });
});

describe('rankBySfr', () => {
  it('ranks every model from 1 in SFR order', () => {
    const ranks = rankBySfr(models);
    const ordered = sortModels(models, DEFAULT_SORT);
    expect(ordered.map((model) => ranks.get(model.model_id))).toEqual([1, 2, 3, 4, 5, 6]);
  });

  it('breaks equal SFR ties deterministically by pass rate, citation precision, and cost per 1k', () => {
    const [first] = models;
    const cheaper = { ...first!, model_id: 'cheaper', cost_per_1k_tasks_usd: 4.0 };
    const pricier = { ...first!, model_id: 'pricier', cost_per_1k_tasks_usd: 11.5 };
    const ranks = rankBySfr([pricier, cheaper]);
    expect(ranks.get('cheaper')).toBe(1);
    expect(ranks.get('pricier')).toBe(2);
  });

  it('shares a rank only when SFR, pass rate, citation precision, and cost are all identical', () => {
    const [first, second] = models;
    const identical = {
      ...second!,
      model_id: 'tied',
      metrics: { ...first!.metrics },
      cost_per_1k_tasks_usd: first!.cost_per_1k_tasks_usd,
    };
    const ranks = rankBySfr([first!, identical]);
    expect(ranks.get(first!.model_id)).toBe(1);
    expect(ranks.get('tied')).toBe(1);
  });
});

describe('filterByAccess', () => {
  it('separates frontier from open-weights models', () => {
    expect(filterByAccess(models, 'all')).toHaveLength(6);
    expect(filterByAccess(models, 'frontier').every((model) => model.access === 'frontier')).toBe(true);
    expect(filterByAccess(models, 'open_weights')).toHaveLength(3);
  });
});

describe('toCsv', () => {
  const lines = toCsv(results).trimEnd().split('\r\n');

  it('writes a header and one row per model in rank order', () => {
    expect(lines).toHaveLength(models.length + 1);
    expect(lines[0]).toContain('silent_failure_rate');
    expect(lines[0]).toContain('unit_segment_shifts_pass_rate');
    expect(lines[1]!.split(',').slice(0, 3)).toEqual(['illustrative_fixture', '1', 'fixture-frontier-c']);
  });

  it('gives every row the same number of cells', () => {
    const width = lines[0]!.split(',').length;
    expect(lines.every((line) => line.split(',').length === width)).toBe(true);
  });

  it('quotes cells that contain commas or quotes', () => {
    const [first] = models;
    const csv = toCsv({ ...results, models: [{ ...first!, display_name: 'Model "X", v2' }] });
    expect(csv).toContain('"Model ""X"", v2"');
  });

  it('labels fixture downloads in the file name', () => {
    expect(csvFilename(results)).toBe('finaudit-results-illustrative-fixture.csv');
    expect(csvFilename({ ...results, dataset_status: 'live', benchmark: { ...results.benchmark, version: '1.0.0' } })).toBe(
      'finaudit-results-v1.0.0.csv',
    );
  });
});
