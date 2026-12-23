import { describe, expect, it } from 'vitest';
import { results } from './fixtures.test-util';
import { costTicks, placeLabels, plotPoints, seriesOf } from './frontier';
import { sortModels, toCsv } from './leaderboard';

const model = results.models[0]!;
const run = (cost: number | undefined, rate: number) => ({
  ...model, cost_per_1k_tasks_usd: cost, metrics: { ...model.metrics, silent_failure_rate: rate },
});

describe('cost–safety frontier', () => {
  it('keeps exact ties but excludes dominated runs, including same-cost and same-rate runs', () => {
    const runs = [run(2, 0.2), run(2, 0.1), run(1, 0.2), run(2, 0.1), run(3, 0.1)];
    expect(plotPoints(runs, 'all').map((p) => [p.cost, p.rate, p.efficient])).toEqual([
      [1, 0.2, true], [2, 0.1, true], [2, 0.1, true], [2, 0.2, false], [3, 0.1, false],
    ]);
  });

  it('uses the category rate without changing the cost basis', () => {
    const [point] = plotPoints([run(20, 0.9)], 'footnote_vs_face');
    expect(point?.rate).toBe(model.by_failure_mode.footnote_vs_face.silent_failure_rate);
    expect(point?.cost).toBe(20);
  });

  it('distinguishes free from unreported cost and sorts missing values last', () => {
    const runs = [run(undefined, 0.1), run(0, 0.3), run(1, 0.2)];
    expect(plotPoints(runs, 'all').map((p) => p.cost)).toEqual([0, 1]);
    for (const direction of ['asc', 'desc'] as const) {
      expect(sortModels(runs, { key: 'cost', direction }).at(-1)).toBe(runs[0]);
    }
    expect(costTicks(0).at(-1)).toBeGreaterThan(0);
    expect(costTicks(224)).toEqual([0, 50, 100, 150, 200, 250]);
  });

  it('shows routed runs once and exports their underlying access and costs', () => {
    expect(seriesOf({ ...model, routing_mode: 'tiered_routed' })).toBe('tiered_routed');
    expect(seriesOf({ ...model, routing_mode: undefined })).toBe(model.access);
    const csv = toCsv({ ...results, models: [{ ...run(11, 0.1), routing_mode: 'tiered_routed' }] });
    expect(csv).toContain('access,routing_mode,cost_per_1k_tasks_usd');
    expect(csv).toContain(`${model.access},tiered_routed,11,`);
  });

  it('separates nearby labels and leaves oversized names to the tooltip', () => {
    const markers = [{ x: 50, y: 60, name: 'First' }, { x: 84, y: 67, name: 'Second' }];
    const [a, b] = placeLabels(markers, 330, 157);
    expect(a).toBeTruthy();
    expect(b).toBeTruthy();
    expect(a).not.toEqual(b);
    expect(placeLabels([{ x: 100, y: 50, name: 'X'.repeat(100) }], 330, 157)).toEqual([null]);
  });
});
