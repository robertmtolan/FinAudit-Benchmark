import { describe, expect, it } from 'vitest';
import { results } from './fixtures.test-util';
import {
  accuracyTicks,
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

  it('computes the twin-pair Pareto frontier on measured tokens per task vs Verdict Accuracy', () => {
    const runs = [
      twinRun('kimi', 3_544_000, 0.1333, 0.8667, 0.7667),
      twinRun('glm', 7_588_000, 0.15, 0.75, 0.5667),
      twinRun('grok', 8_439_000, 0.0833, 0.9167, 0.8667),
      twinRun('gemini', 10_400_000, 0.0833, 0.8167, 0.6667),
      twinRun('deepseek', 10_637_000, 0.0667, 0.9, 0.8333),
    ];
    const pts = twinPairPlotPoints(runs, 'all');
    expect(pts.map((p) => [p.model.model_id, p.efficient])).toEqual([
      ['kimi', true],
      ['glm', false],
      ['grok', true],
      ['gemini', false],
      ['deepseek', false],
    ]);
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

describe('twinPairPlotPoints upward Verdict Accuracy frontier', () => {
  function makeRow(overrides: Partial<Step2ModelRow> & { model_id: string; total_tokens: number; verified_accuracy: number }): Step2ModelRow {
    return {
      rank: 1,
      display_name: overrides.display_name ?? overrides.model_id,
      organization: 'Test',
      condition: 'both',
      is_fixture: false,
      n_items: 60,
      n_pairs: 30,
      verified_accuracy_count: 51,
      verified_accuracy_wilson_95: [0.74, 0.92],
      pair_joint_accuracy: 0.75,
      pair_joint_accuracy_count: 23,
      pair_joint_accuracy_wilson_95: [0.58, 0.88],
      coverage: 0.55,
      coverage_count: 33,
      answerable_accuracy: 0.85,
      answerable_accuracy_count: 26,
      unanswerable_abstention_rate: 0.85,
      unanswerable_abstention_count: 26,
      citation_accuracy_answerable: 0.9,
      citation_accuracy_count: 27,
      valid_parse_rate: 1,
      valid_parse_count: 60,
      silent_failure_rate: 0.1,
      silent_failure_count: 6,
      lure_adoption_rate: 0,
      lure_adoption_count: 0,
      invalid_format_rate: 0,
      invalid_format_count: 0,
      mean_steps: 3,
      tools_per_trajectory: 4,
      mean_latency_s: 120,
      xbrl_query_rate: 0.5,
      filing_search_rate: 1,
      by_failure_mode: {},
      by_split: {},
      ...overrides,
    };
  }

  it('computes the 3-model upward Pareto frontier on the 8 live models and places all 8 labels cleanly', () => {
    const models = [
      makeRow({ model_id: 'gpt-5.2', display_name: 'GPT-5.2', total_tokens: 3_081_420, verified_accuracy: 0.6333, silent_failure_rate: 0.0333, coverage: 0.2167 }),
      makeRow({ model_id: 'kimi-k3-low', display_name: 'Kimi K3 Low', total_tokens: 3_544_860, verified_accuracy: 0.8667, silent_failure_rate: 0.1333, coverage: 0.5833 }),
      makeRow({ model_id: 'claude-opus-5-low', display_name: 'Claude Opus 5 Low', total_tokens: 4_503_480, verified_accuracy: 0.8667, silent_failure_rate: 0.1167, coverage: 0.55 }),
      makeRow({ model_id: 'claude-sonnet-5-low', display_name: 'Claude Sonnet 5 Low', total_tokens: 5_285_220, verified_accuracy: 0.7833, silent_failure_rate: 0.1833, coverage: 0.5667 }),
      makeRow({ model_id: 'glm-5p3-flash-low', display_name: 'GLM 5.3 Flash Low', total_tokens: 7_588_380, verified_accuracy: 0.75, silent_failure_rate: 0.15, coverage: 0.5 }),
      makeRow({ model_id: 'grok-4.7-low', display_name: 'Grok 4.7 Low', total_tokens: 8_438_921, verified_accuracy: 0.9167, silent_failure_rate: 0.0833, coverage: 0.5333 }),
      makeRow({ model_id: 'gemini-3.5-flash', display_name: 'Gemini 3.5 Flash', total_tokens: 10_399_620, verified_accuracy: 0.8167, silent_failure_rate: 0.0833, coverage: 0.4833 }),
      makeRow({ model_id: 'deepseek-v41-flash-1017-medium', display_name: 'DeepSeek V4.1 Flash', total_tokens: 10_637_460, verified_accuracy: 0.9, silent_failure_rate: 0.0667, coverage: 0.5 }),
    ];

    const points = twinPairPlotPoints(models, 'all');
    expect(points).toHaveLength(8);
    expect(points.filter((p) => p.efficient).map((p) => p.model.model_id)).toEqual([
      'gpt-5.2',
      'kimi-k3-low',
      'grok-4.7-low',
    ]);
    expect(accuracyTicks(0.6333)).toEqual([0.5, 0.6, 0.7, 0.8, 0.9, 1]);
    expect(accuracyTicks(0.4167)).toEqual([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]);

    // Verify all 8 labels place cleanly at 500px desktop width
    const width = 500, height = 240, left = 40, right = width - 18, topPad = 16, bottom = height - 26;
    const x = (tok: number) => left + (tok / 200_000) * (right - left);
    const y = (acc: number) => bottom - ((acc - 0.5) / 0.5) * (bottom - topPad);
    const placed = placeLabels(
      points.map((p) => ({ x: x(p.tokensPerTask), y: y(p.accuracy), name: p.model.display_name, priority: p.efficient })),
      width,
      bottom,
    );
    expect(placed.every((p) => p !== null)).toBe(true);
  });
});
