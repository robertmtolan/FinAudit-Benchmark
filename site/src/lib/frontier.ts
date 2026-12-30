import type { Step2ModelRow } from './step2';
import type { FailureModeId, ModelResult } from '../types/finaudit';

export const SERIES = {
  frontier: 'Frontier',
  open_weights: 'Open-Weight',
  tiered_routed: 'Tiered Routed',
} as const;

export function seriesOf(model: ModelResult) {
  return model.routing_mode === 'tiered_routed' ? 'tiered_routed' : model.access;
}

export type Scope = 'all' | FailureModeId;
export type TwinPairScope = 'all' | string;

export interface TwinPairPoint {
  model: Step2ModelRow;
  tokensPerTask: number;
  accuracy: number;
  rate: number;
  va: number;
  pja: number;
  lar: number;
  coverage?: number;
  efficient: boolean;
}

export function plotPoints(models: ModelResult[], scope: Scope) {
  const points = models.flatMap((model) => {
    const cost = model.cost_per_1k_tasks_usd;
    if (cost === undefined) return [];
    const rate = (scope === 'all' ? model.metrics : model.by_failure_mode[scope]).silent_failure_rate;
    return [{ model, cost, rate }];
  });
  points.sort((a, b) => a.cost - b.cost || a.rate - b.rate);

  // Equal cost and rate share frontier status. A higher rate at the same cost is dominated.
  let bestRate = Infinity;
  let bestCost = Infinity;
  return points.map((point) => {
    if (point.rate < bestRate) {
      bestRate = point.rate;
      bestCost = point.cost;
    }
    return { ...point, efficient: point.rate === bestRate && point.cost === bestCost };
  });
}

// Upward Pareto frontier for (lower tokensPerTask, higher Verdict Accuracy).
// A point is efficient iff no other point has <= tokens and >= accuracy with at least one strict inequality.
export function twinPairPlotPoints(models: Step2ModelRow[], scope: TwinPairScope): TwinPairPoint[] {
  const points = models.flatMap((model) => {
    if (!model.n_items || model.total_tokens <= 0) return [];
    // total_tokens covers every run, including items later excluded from scoring.
    const tokensPerTask = model.total_tokens / (model.n_items_run ?? model.n_items);
    if (scope === 'all') {
      return [{
        model,
        tokensPerTask,
        accuracy: model.verified_accuracy,
        rate: model.silent_failure_rate,
        va: model.verified_accuracy,
        pja: model.pair_joint_accuracy,
        lar: model.lure_adoption_rate,
        coverage: model.coverage,
      }];
    }
    const mode = model.by_failure_mode[scope];
    if (!mode) return [];
    return [{
      model,
      tokensPerTask,
      accuracy: mode.verified_accuracy,
      rate: mode.sfr,
      va: mode.verified_accuracy,
      pja: mode.pair_joint_accuracy,
      lar: mode.lar,
      coverage: mode.coverage,
    }];
  });
  points.sort((a, b) => a.tokensPerTask - b.tokensPerTask || b.accuracy - a.accuracy);

  let bestAccuracy = -Infinity;
  let bestTokens = Infinity;
  return points.map((point) => {
    if (point.accuracy > bestAccuracy) {
      bestAccuracy = point.accuracy;
      bestTokens = point.tokensPerTask;
    }
    return {
      ...point,
      efficient: point.accuracy === bestAccuracy && point.tokensPerTask === bestTokens,
    };
  });
}

export function costTicks(max: number) {
  const unit = 10 ** Math.floor(Math.log10((max || 1) / 5));
  const step = ([1, 2, 2.5, 5, 10].find((scale) => scale * unit * 5 >= max) ?? 10) * unit;
  return Array.from({ length: Math.max(2, Math.ceil(max / step) + 1) }, (_, i) => i * step);
}

export function tokenTicks(maxTokens: number): number[] {
  const maxK = Math.max(10, Math.ceil(maxTokens / 1000));
  return costTicks(maxK).map((k) => k * 1000);
}

export function formatTokensAxis(tokens: number): string {
  if (tokens === 0) return '0';
  if (tokens >= 1_000_000) return `${(tokens / 1_000_000).toFixed(1)}M`;
  return `${Math.round(tokens / 1000)}k`;
}

export function formatTokensDetail(tokens: number): string {
  if (tokens >= 1_000_000) return `${(tokens / 1_000_000).toFixed(2)}M`;
  return `${(tokens / 1000).toFixed(1)}k`;
}

export function rateTicks(maxRate: number): number[] {
  const ceiling = Math.max(0.2, maxRate);
  if (ceiling <= 0.2001) return [0, 0.05, 0.1, 0.15, 0.2];
  if (ceiling <= 0.4001) return [0, 0.1, 0.2, 0.3, 0.4];
  const step = 0.2;
  const count = Math.min(5, Math.ceil(ceiling / step));
  return Array.from({ length: count + 1 }, (_, i) => Number((i * step).toFixed(2)));
}

export function accuracyTicks(minAccuracy: number): number[] {
  if (minAccuracy >= 0.5) return [0.5, 0.6, 0.7, 0.8, 0.9, 1];
  if (minAccuracy >= 0.4) return [0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1];
  if (minAccuracy >= 0.2) return [0.2, 0.4, 0.6, 0.8, 1];
  return [0, 0.25, 0.5, 0.75, 1];
}

export function shortModelLabel(displayName: string): string {
  return displayName.replace(/\s+Medium$/i, '');
}

type Marker = { x: number; y: number; name: string; priority?: boolean };

// Prefer direct labels. Place priority (Pareto-efficient) labels first so frontier models stay legible.
export function placeLabels(markers: Marker[], width: number, bottom: number) {
  const boxes = markers.map(({ x, y }) => ({ left: x - 7, right: x + 7, top: y - 7, bottom: y + 7 }));
  const order = markers
    .map((m, index) => ({ m, index }))
    .sort((a, b) => Number(Boolean(b.m.priority)) - Number(Boolean(a.m.priority)) || a.index - b.index);
  const placed: ({ dx: number; dy: number } | null)[] = Array(markers.length).fill(null);

  for (const { m: { x, y, name }, index } of order) {
    const size = name.length * 6.4;
    const offsets = [
      [10, 4],
      [-size - 10, 4],
      [-size / 2, -11],
      [-size / 2, 19],
      [-size + 4, -11],
      [-size + 4, 19],
      [10, -9],
      [-size - 10, -9],
      [10, 15],
      [-size - 10, 15],
      [-4, -11],
      [-4, 19],
      [-size + 4, -22],
      [-size + 4, 28],
    ] as const;
    for (const [dx, dy] of offsets) {
      const left = x + dx, right = left + size, top = y + dy - 11, base = y + dy + 3;
      if (left < 38 || right >= width - 4 || top < 2 || base > bottom - 2) continue;
      if (boxes.some((b) => b.right > left && b.left < right && b.bottom > top && b.top < base)) continue;
      boxes.push({ left, right, top, bottom: base });
      placed[index] = { dx, dy };
      break;
    }
  }
  return placed;
}
