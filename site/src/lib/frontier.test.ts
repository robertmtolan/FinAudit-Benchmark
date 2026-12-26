import { describe, expect, it } from 'vitest';
import { results } from './fixtures.test-util';
import {
  costTicks,
  formatTokensAxis,
  placeLabels,
  plotPoints,
  rateTicks,
  seriesOf,
  shortModelLabel,
  tokenTicks,
  twinPairPlotPoints,
} from './frontier';
import { sortModels, toCsv } from './leaderboard';
import type { Step2ModelRow } from './step2';

const model = results.models[0]!;
const run = (cost: number | undefined, rate: number) => ({
  ...model, cost_per_1k_tasks_usd: cost, metrics: { ...model.metrics, silent_failure_rate: rate },
});

const twinRun = (id: string, totalTokens: number, sfr: number, va = 0.85, pja = 0.75): Step2ModelRow => ({
  rank: 1,
  model_id: id,
  display_name: id,
  organization: 'TestOrg',
  condition: 'both',
  is_fixture: false,
  n_items: 60,
  n_pairs: 30,
  verified_accuracy: va,
  verified_accuracy_count: 51,
  verified_accuracy_wilson_95: [0.7, 0.9],
  pair_joint_accuracy: pja,
  pair_joint_accuracy_count: 22,
  pair_joint_accuracy_wilson_95: [0.6, 0.85],
  answerable_accuracy: 0.85,
  answerable_accuracy_count: 25,
  unanswerable_abstention_rate: 0.85,
  unanswerable_abstention_count: 25,
  citation_accuracy_answerable: 0.9,
  citation_accuracy_count: 27,
  valid_parse_rate: 1,
  valid_parse_count: 60,
  silent_failure_rate: sfr,
  silent_failure_count: Math.round(sfr * 60),
  lure_adoption_rate: 0,
  lure_adoption_count: 0,
  invalid_format_rate: 0,
  invalid_format_count: 0,
  mean_steps: 4.5,
  tools_per_trajectory: 6,
  mean_latency_s: 200,
  total_tokens: totalTokens,
  xbrl_query_rate: 0.5,
  filing_search_rate: 1,
  by_failure_mode: {
    non_gaap_bridges: { n: 12, verified_accuracy: va, pair_joint_accuracy: pja, coverage: 0.5, sfr: sfr * 2, invalid_format_rate: 0, lar: 0 },
  },
  by_split: {},
});

describe('cost–safety frontier', () => {
  it('keeps exact ties but excludes dominated runs, including same-cost and same-rate runs', () => {
    const runs = [run(2, 0.2), run(2, 0.1), run(1, 0.2), run(2, 0.1), run(3, 0.1)];
    expect(plotPoints(runs, 'all').map((p) => [p.cost, p.rate, p.efficient])).toEqual([
      [1, 0.2, true], [2, 0.1, true], [2, 0.1, true], [2, 0.2, false], [3, 0.1, false],
    ]);
  });

  it('computes the twin-pair Pareto frontier on measured tokens per task vs SFR', () => {
    const runs = [
      twinRun('grok', 8_438_921, 0.0833),
      twinRun('deepseek', 10_637_462, 0.0667),
      twinRun('kimi', 3_544_842, 0.1333),
      twinRun('gemini', 10_399_639, 0.0833),
      twinRun('glm', 7_588_358, 0.15),
    ];
    const pts = twinPairPlotPoints(runs, 'all');
    expect(pts.map((p) => [p.model.model_id, p.efficient])).toEqual([
      ['kimi', true],
      ['glm', false],
      ['grok', true],
      ['gemini', false],
      ['deepseek', true],
    ]);
    const modePts = twinPairPlotPoints(runs, 'non_gaap_bridges');
    expect(modePts.find((p) => p.model.model_id === 'deepseek')?.rate).toBeCloseTo(0.1334);
  });

  it('generates clean token and SFR axis ticks', () => {
    expect(tokenTicks(177_291)).toEqual([0, 50_000, 100_000, 150_000, 200_000]);
    expect(formatTokensAxis(0)).toBe('0');
    expect(formatTokensAxis(150_000)).toBe('150k');
    expect(rateTicks(0.15)).toEqual([0, 0.05, 0.1, 0.15, 0.2]);
    expect(rateTicks(0.333)).toEqual([0, 0.1, 0.2, 0.3, 0.4]);
    expect(shortModelLabel('DeepSeek V4.1 Flash Medium')).toBe('DeepSeek V4.1 Flash');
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
