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

export function costTicks(max: number) {
  const unit = 10 ** Math.floor(Math.log10((max || 1) / 5));
  const step = ([1, 2, 2.5, 5, 10].find((scale) => scale * unit * 5 >= max) ?? 10) * unit;
  return Array.from({ length: Math.max(2, Math.ceil(max / step) + 1) }, (_, i) => i * step);
}

type Marker = { x: number; y: number; name: string };

// Prefer direct labels. For crowded plots leave the name in the focus/hover readout.
export function placeLabels(markers: Marker[], width: number, bottom: number) {
  const boxes = markers.map(({ x, y }) => ({ left: x - 9, right: x + 9, top: y - 9, bottom: y + 9 }));
  return markers.map(({ x, y, name }) => {
    const size = name.length * 7;
    const offsets = [
      [12, -3], [12, -7], [12, -12], [-size - 12, 16], [-size / 2, 22],
      [-size / 2, -14], [-size - 12, -3], [12, 4], [10, 18], [-size - 10, -13],
    ] as const;
    for (const [dx, dy] of offsets) {
      const left = x + dx, right = left + size, top = y + dy - 13, base = y + dy + 4;
      if (left < 33 || right >= width || top < 0 || base > bottom) continue;
      if (boxes.some((b) => b.right > left && b.left < right && b.bottom > top && b.top < base)) continue;
      boxes.push({ left, right, top, bottom: base });
      return { dx, dy };
    }
    return null;
  });
}
