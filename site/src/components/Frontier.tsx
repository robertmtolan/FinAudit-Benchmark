import { useEffect, useRef, useState } from 'react';
import { formatPercent } from '../lib/format';
import {
  accuracyTicks,
  formatTokensAxis,
  formatTokensDetail,
  placeLabels,
  shortModelLabel,
  tokenTicks,
  twinPairPlotPoints,
  type TwinPairScope,
} from '../lib/frontier';
import type { Step2TwinPairsFile } from '../lib/step2';
import { ChevronIcon } from './ui';

export function TwinPairFrontier({ step2 }: { step2: Step2TwinPairsFile }) {
  const [scope, setScope] = useState<TwinPairScope>('all');
  const [active, setActive] = useState<string>();
  const [width, setWidth] = useState(500);
  const frame = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => {
      if (entry) setWidth(Math.floor(entry.contentRect.width));
    });
    observer.observe(frame.current!);
    return () => observer.disconnect();
  }, []);

  const points = twinPairPlotPoints(step2.models, scope);
  const xTicks = tokenTicks(points.at(-1)?.tokensPerTask ?? 200_000);
  const minPointAcc = points.length ? Math.min(...points.map((p) => p.accuracy)) : 0.5;
  const yTicks = accuracyTicks(minPointAcc);
  const maxTokens = xTicks.at(-1) ?? 200_000;
  const minAcc = yTicks[0] ?? 0.5;
  const maxAcc = yTicks.at(-1) ?? 1;

  const height = Math.min(256, Math.max(216, Math.round(width * 0.48)));
  const left = 40;
  const right = width - 18;
  const topPad = 16;
  const bottom = height - 26;

  const x = (tokens: number) => left + (tokens / maxTokens) * (right - left);
  const y = (acc: number) => bottom - ((acc - minAcc) / (maxAcc - minAcc)) * (bottom - topPad);

  const efficientPoints = points.filter((p) => p.efficient);
  const frontierPath = efficientPoints.map((p) => `${x(p.tokensPerTask)},${y(p.accuracy)}`).join(' ');
  const shadedPolygon = efficientPoints.length >= 2
    ? `${x(efficientPoints[0]!.tokensPerTask)},${bottom} ${frontierPath} ${x(efficientPoints.at(-1)!.tokensPerTask)},${bottom}`
    : '';

  const selected = points.find((p) => p.model.model_id === active);
  const labels = points.length > 12 ? [] : placeLabels(
    points.map((p) => ({
      x: x(p.tokensPerTask),
      y: y(p.accuracy),
      name: shortModelLabel(p.model.display_name),
      priority: p.efficient,
    })),
    width,
    bottom,
  );

  const modeLabel = scope === 'all'
    ? null
    : step2.failure_modes.find((m) => m.id === scope)?.label ?? scope;

  return (
    <figure id="frontier" className="plot min-w-0" aria-labelledby="plot-title">
      <figcaption className="flex items-center justify-between gap-2">
        <h2 id="plot-title" className="kicker">Cost-Accuracy Frontier</h2>
        <label className="pick">
          <select
            aria-label="Plot failure mode"
            value={scope}
            onChange={(event) => {
              setActive(undefined);
              setScope(event.target.value as TwinPairScope);
            }}
          >
            <option value="all">All tasks</option>
            {step2.failure_modes.map((mode) => (
              <option key={mode.id} value={mode.id}>{mode.label}</option>
            ))}
          </select>
          <ChevronIcon />
        </label>
      </figcaption>
      <div className="chart-key flex-wrap">
        <span><i aria-hidden="true" className="symbol frontier" />On frontier</span>
        <span><i aria-hidden="true" className="symbol open_weights" />Below frontier</span>
        <span>
          <i aria-hidden="true" className="inline-block w-5 border-t-2 border-dashed border-pass" />
          Pareto frontier
        </span>
      </div>
      <div ref={frame} className="relative">
        <div className="flex justify-between text-xs text-ink-muted">
          <span>Verified Accuracy</span>
          <span className="font-mono">Tokens / Task</span>
        </div>
        {points.length ? (
          <svg
            width="100%"
            height={height}
            role="group"
            aria-label={`Verified Accuracy versus mean tokens per task on the ${step2.n_items_scored ?? step2.n_items}-item twin-pair evaluation. Upper left is better.`}
            onKeyDown={(e) => { if (e.key === 'Escape') setActive(undefined); }}
          >
            {yTicks.map((tick, idx) => {
              const yy = Math.round(y(tick)) + 0.5;
              return (
                <g key={tick} transform={`translate(0 ${yy})`}>
                  <line x1={left} x2={right} stroke={idx > 0 ? 'var(--color-rule)' : 'currentColor'} />
                  <text x={left - 8} y="4" textAnchor="end">{Math.round(tick * 100)}%</text>
                </g>
              );
            })}
            {xTicks.map((tok) => (
              <g key={tok} transform={`translate(${x(tok)} ${bottom})`}>
                <path stroke="currentColor" d="M0 0v4" />
                <text y="18" textAnchor="middle">{formatTokensAxis(tok)}</text>
              </g>
            ))}
            {shadedPolygon && (
              <polygon points={shadedPolygon} fill="var(--color-pass)" fillOpacity="0.06" />
            )}
            {efficientPoints.length >= 2 && (
              <polyline
                points={frontierPath}
                fill="none"
                stroke="var(--color-pass)"
                strokeWidth="2"
                strokeDasharray="6 3"
              />
            )}
            {points.map((point, index) => {
              const { model, tokensPerTask, accuracy, efficient } = point;
              const label = labels[index];
              const shortName = shortModelLabel(model.display_name);
              const select = () => setActive(model.model_id);
              const cls = efficient ? 'frontier' : 'open_weights';
              return (
                <g
                  key={model.model_id}
                  transform={`translate(${x(tokensPerTask)} ${y(accuracy)})`}
                  role="button"
                  tabIndex={0}
                  className={`point ${cls}`}
                  aria-label={`${model.display_name}, ${formatTokensDetail(tokensPerTask)} tokens per task, ${formatPercent(accuracy)} verdict accuracy, ${formatPercent(point.rate)} silent failure${efficient ? ', on Pareto frontier' : ', below frontier'}`}
                  onPointerEnter={(e) => { if (e.pointerType === 'mouse') select(); }}
                  onPointerLeave={(e) => { if (e.pointerType === 'mouse') setActive(undefined); }}
                  onFocus={select}
                  onBlur={() => setActive(undefined)}
                  onClick={select}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      select();
                    }
                  }}
                >
                  <circle r="11" fill="transparent" stroke={active === model.model_id ? 'currentColor' : 'none'} />
                  {efficient ? (
                    <circle r="5.5" stroke="var(--color-paper)" strokeWidth="1.5" />
                  ) : (
                    <rect x="-5" y="-5" width="10" height="10" />
                  )}
                  {label && <text x={label.dx} y={label.dy}>{shortName}</text>}
                </g>
              );
            })}
          </svg>
        ) : (
          <p className="my-10 text-sm">No twin-pair runs available for this failure mode.</p>
        )}
        {selected && (
          <div
            className="plot-note"
            role="status"
            style={{
              left: Math.max(4, Math.min(width - 232, x(selected.tokensPerTask) - 116)),
              top: y(selected.accuracy) > 105 ? y(selected.accuracy) - 102 : y(selected.accuracy) + 24,
            }}
          >
            <div>
              <strong>{selected.model.display_name}</strong>
              <span className="opacity-75"> · {selected.model.organization}</span>
            </div>
            <div className="mt-1 tnum">
              VA {formatPercent(selected.va)} · PJA {formatPercent(selected.pja)} · SFR {formatPercent(selected.rate)}
            </div>
            <div className="tnum">
              {selected.coverage !== undefined ? `Cov ${formatPercent(selected.coverage)} · ` : ''}
              {formatTokensDetail(selected.tokensPerTask)} tok/task
            </div>
            <div className="mt-0.5 opacity-80">
              {selected.coverage !== undefined && selected.coverage < 0.4
                ? `Abstained on ${formatPercent(1 - selected.coverage)} of items`
                : selected.efficient
                  ? 'On the Pareto frontier'
                  : 'Below frontier'}
            </div>
          </div>
        )}
      </div>
      <p className="plot-caption flex-wrap">
        <span>
          Dashed line links the highest Verified Accuracy at each token budget · Upper left is better · Squares below use more tokens for equal or lower accuracy
          {modeLabel ? ` · ${modeLabel}` : ''}
        </span>
      </p>
    </figure>
  );
}
