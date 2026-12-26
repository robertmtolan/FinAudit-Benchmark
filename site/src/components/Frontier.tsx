import { useEffect, useRef, useState } from 'react';
import { dollars, formatPercent } from '../lib/format';
import {
  accuracyTicks,
  costTicks,
  formatTokensAxis,
  formatTokensDetail,
  placeLabels,
  plotPoints,
  SERIES,
  seriesOf,
  shortModelLabel,
  tokenTicks,
  twinPairPlotPoints,
  type Scope,
  type TwinPairScope,
} from '../lib/frontier';
import { isExistenceResults } from '../lib/leaderboard';
import type { Step2TwinPairsFile } from '../lib/step2';
import type { ResultsFile } from '../types/finaudit';
import { ChevronIcon } from './ui';

function TwinPairFrontier({ step2 }: { step2: Step2TwinPairsFile }) {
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
          <span>Verdict Accuracy</span>
          <span className="font-mono">Tokens / Task</span>
        </div>
        {points.length ? (
          <svg
            width="100%"
            height={height}
            role="group"
            aria-label="Verdict Accuracy versus mean tokens per task on the 60-item twin-pair evaluation. Upper left is better."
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
          Dashed line links the highest Verdict Accuracy at each token budget · Upper left is better · Squares below use more tokens for equal or lower accuracy
          {modeLabel ? ` · ${modeLabel}` : ''}
        </span>
      </p>
    </figure>
  );
}

function CoreResultsFrontier({ results }: { results: ResultsFile }) {
  const existence = isExistenceResults(results);
  const [scope, setScope] = useState<Scope>('all');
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

  const points = plotPoints(results.models, scope);
  const ticks = costTicks(points.at(-1)?.cost ?? 0);
  const top = Math.max(1, ...points.map((p) => Math.ceil(p.rate * 10)));
  const height = Math.min(232, Math.max(182, Math.round(width * 0.42)));
  const left = 37, right = width - 20, bottom = height - 25;
  const x = (cost: number) => left + cost / ticks.at(-1)! * (right - left);
  const y = (rate: number) => bottom - rate * 10 / top * (bottom - 12);
  const path = points.filter((p) => p.efficient).map((p) => `${x(p.cost)},${y(p.rate)}`).join(' ');
  const selected = points.find((p) => p.model.model_id === active);
  const labels = points.length > 12 ? [] : placeLabels(
    points.map((p) => ({ x: x(p.cost), y: y(p.rate), name: p.model.display_name })), width, bottom,
  );

  return (
    <figure id="frontier" className="plot min-w-0" aria-labelledby="plot-title">
      <figcaption className="flex items-center justify-between gap-2">
        <h2 id="plot-title" className="kicker">Cost–Safety Frontier</h2>
        <label className="pick">
          <select aria-label="Plot failure mode" value={scope} onChange={(event) => {
            setActive(undefined);
            setScope(event.target.value as Scope);
          }}>
            <option value="all">All tasks</option>
            {results.failure_modes.map((mode) => <option key={mode.id} value={mode.id}>{mode.label}</option>)}
          </select>
          <ChevronIcon />
        </label>
      </figcaption>
      <div className="chart-key flex-wrap">
        {Object.entries(SERIES)
          .filter(([key]) => points.some((p) => seriesOf(p.model) === key))
          .map(([key, label]) => (
            <span key={key}><i aria-hidden="true" className={`symbol ${key}`} />{label}</span>
          ))}
      </div>
      <div ref={frame} className="relative">
        <div className="flex justify-between text-xs text-ink-muted">
          <span>Silent Failure Rate</span><span className="font-mono">$/1k Tasks</span>
        </div>
        {points.length ? (
          <svg width="100%" height={height} role="group" aria-label="Silent failure rate versus cost per thousand tasks. Lower left is better."
            onKeyDown={(e) => { if (e.key === 'Escape') setActive(undefined); }}>
            {Array.from({ length: top + 1 }, (_, i) => (
              <g key={i} transform={`translate(0 ${Math.round(y(i / 10)) + 0.5})`}>
                <line x1={left} x2={right} stroke={i ? 'var(--color-rule)' : 'currentColor'} />
                <text x={left - 8} y="4" textAnchor="end">{i * 10}%</text>
              </g>
            ))}
            {ticks.map((cost) => (
              <g key={cost} transform={`translate(${x(cost)} ${bottom})`}>
                <path stroke="currentColor" d="M0 0v4" />
                <text y="18" textAnchor="middle">{dollars(cost)}</text>
              </g>
            ))}
            {!existence && <polyline points={path} fill="none" stroke="var(--color-pass)" strokeWidth="1.6" strokeDasharray="5 3" />}
            {points.map(({ cost, rate, model, efficient }, index) => {
              const key = seriesOf(model);
              const label = labels[index];
              const select = () => setActive(model.model_id);
              return (
                <g key={model.model_id} transform={`translate(${x(cost)} ${y(rate)})`}
                  role="button" tabIndex={0} className={`point ${key}`}
                  aria-label={`${model.display_name}, ${SERIES[key]}, ${dollars(cost)} per 1k tasks, ${formatPercent(rate)} silent failure${!existence && efficient ? ', Pareto efficient' : ''}`}
                  onPointerEnter={(e) => { if (e.pointerType === 'mouse') select(); }}
                  onPointerLeave={(e) => { if (e.pointerType === 'mouse') setActive(undefined); }}
                  onFocus={select} onBlur={() => setActive(undefined)} onClick={select}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); select(); } }}>
                  <circle r="11" fill="transparent" stroke={active === model.model_id ? 'currentColor' : 'none'} />
                  {key === 'frontier' ? <circle r="5.5" /> : <rect x="-5" y="-5" width="10" height="10"
                    transform={key === 'tiered_routed' ? 'rotate(45)' : undefined} />}
                  {label && <text x={label.dx} y={label.dy}>{model.display_name}</text>}
                </g>
              );
            })}
          </svg>
        ) : <p className="my-10 text-sm">No runs report a cost per thousand tasks.</p>}
        {selected && (
          <div className="plot-note" role="status" style={{
            left: Math.max(0, Math.min(width - 200, x(selected.cost) - 100)),
            top: y(selected.rate) > 85 ? y(selected.rate) - 68 : y(selected.rate) + 34,
          }}>
            <strong>{selected.model.display_name}</strong> · <span className="tnum">{dollars(selected.cost)}/1k</span>
            <div><span className="tnum">{formatPercent(selected.rate)}</span> silent failures</div>
            {!existence && (selected.efficient ? 'On the Pareto frontier' : 'Outperformed at lower or equal cost')}
          </div>
        )}
      </div>
      <p className="plot-caption">
        {!existence && (<><span className="inline-block w-6 border-t-2 border-dashed border-pass align-middle" /> Pareto frontier</>)}
        <span> · Normalized API list-price equivalent · Lower left is better</span>
      </p>
    </figure>
  );
}

export function Frontier({ results, step2 }: { results: ResultsFile; step2?: Step2TwinPairsFile | null }) {
  if (step2 && step2.models.length > 0) {
    return <TwinPairFrontier step2={step2} />;
  }
  return <CoreResultsFrontier results={results} />;
}
