import { isExistenceResults } from '../lib/leaderboard';
import { useEffect, useRef, useState } from 'react';
import { dollars, formatPercent } from '../lib/format';
import { costTicks, placeLabels, plotPoints, SERIES, seriesOf, type Scope } from '../lib/frontier';
import type { ResultsFile } from '../types/finaudit';
import { ChevronIcon } from './ui';

export function Frontier({ results }: { results: ResultsFile }) {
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
  const byRate = [...points].sort((a, b) => a.rate - b.rate);
  const frontier = byRate.find((p) => seriesOf(p.model) === 'frontier');
  const cheaper = frontier && byRate.find((p) => p.cost < frontier.cost && seriesOf(p.model) !== 'frontier');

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
        {(() => {
          const pending = Object.entries(SERIES)
            .filter(([key]) => !points.some((p) => seriesOf(p.model) === key))
            .map(([, label]) => label);
          return pending.length > 0 ? (
            <span className="font-normal text-ink-muted">Pending verified runs: {pending.join(', ')}</span>
          ) : null;
        })()}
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
        <span> · Lower left is better</span>
        {results.dataset_status === 'illustrative_fixture' && <span className="ml-auto">Illustrative data</span>}
      </p>
      {scope !== 'all' && frontier && cheaper && (
        <p className="mt-3 border-t border-rule pt-2 text-[13px]" aria-live="polite">
          <strong>{results.failure_modes.find((m) => m.id === scope)?.label}.</strong>{' '}
          {cheaper.model.display_name} failed silently on <span className="tnum">{formatPercent(cheaper.rate)}</span> of tasks
          at <span className="tnum">{dollars(cheaper.cost)}/1k</span>, compared with{' '}
          <span className="tnum">{formatPercent(frontier.rate)}</span> for {frontier.model.display_name}
          {' '}at <span className="tnum">{dollars(frontier.cost)}/1k</span>. Costs reflect the full run.
        </p>
      )}
    </figure>
  );
}
