import { Fragment, useState } from 'react';
import { SITE } from '../config';
import { trackDatasetOrSpecDownload, trackLeaderboardModelSelect, trackLeaderboardSort } from '../lib/analytics';
import { dataUrl } from '../lib/data';
import { downloadText } from '../lib/download';
import { dollars, formatDate, formatPercent, formatScore } from '../lib/format';
import { SERIES, seriesOf } from '../lib/frontier';
import { describeRate, existenceStatement } from '../lib/intervals.mjs';
import {
  csvFilename,
  DEFAULT_SORT,
  isExistenceResults,
  nextSort,
  rankBySfr,
  sortModels,
  toCsv,
  type MetricCI,
  type ModelResultWithCI,
  type SortKey,
} from '../lib/leaderboard';
import { traceHash } from '../lib/traces';
import type { ModelResult, ResultsFile, TracesFile } from '../types/finaudit';
import { ChevronIcon, DownloadIcon } from './ui';

const routing = (model: ModelResult) => model.routing_mode === 'tiered_routed' ? 'Tiered Routed'
  : model.routing_mode === 'full_context' ? 'Full-Context' : '-';

function formatCiPercent(ci?: MetricCI): string | null {
  if (!ci) return null;
  return `[${formatPercent(ci.low)}, ${formatPercent(ci.high)}]`;
}

function Redline({ rate, scale, ci }: { rate: number; scale: number; ci?: MetricCI }) {
  const ciText = formatCiPercent(ci);
  return (
    <span className="redline" title={ciText ? `95% interval (Wilson): ${ciText}` : undefined}>
      <span>
        {formatPercent(rate)}
        {ciText && <small className="block font-mono text-[10px] font-normal text-ink-muted">{ciText}</small>}
      </span>
      <span aria-hidden="true"><i style={{ width: `${100 * rate / scale}%` }} /></span>
    </span>
  );
}

function Ledger({ model, results, traces, scale }: { model: ModelResult; results: ResultsFile; traces: TracesFile; scale: number }) {
  const { counts, metrics, run, citations } = model;
  const cases = traces.traces.filter((t) => t.model_id === model.model_id && t.run_id === run.run_id);
  return (
    <div className="ledger">
      <div>
        <h3 className="kicker">Failure-Mode Ledger</h3>
        <div className="ledger-grid">
          <span>Category</span><span>Silent failure</span><span>Pass</span>
          {results.failure_modes.map((mode) => {
            const cell = model.by_failure_mode[mode.id];
            return (
              <Fragment key={mode.id}>
                <span title={mode.description}>{mode.label}</span>
                <Redline rate={cell.silent_failure_rate} scale={scale} />
                <span className="tnum">{formatPercent(cell.pass_rate)}</span>
              </Fragment>
            );
          })}
        </div>
      </div>
      <div>
        <h3 className="kicker">{model.display_name} · Run detail</h3>
        <dl>
          <div><dt>Access / routing</dt><dd>{SERIES[model.access]} / {routing(model)}</dd></div>
          <div><dt>Pass rate</dt><dd>{formatPercent(metrics.pass_rate)}</dd></div>
          <div><dt>Silent failures / tasks</dt><dd>{counts.silent_failure} / {counts.n_tasks}</dd></div>
          <div><dt>Missed abstentions</dt><dd>{counts.missed_abstention}</dd></div>
          <div><dt>False refusals</dt><dd>{formatPercent(metrics.false_refusal_rate)}</dd></div>
          <div><dt>Abstention F1 (P / R)</dt><dd>{formatScore(metrics.abstention_f1)} ({formatScore(metrics.abstention_precision)} / {formatScore(metrics.abstention_recall)})</dd></div>
          <div><dt>Citation precision</dt><dd>{citations.emitted > 0 ? `${formatPercent(metrics.citation_precision)} (${citations.correct}/${citations.emitted})` : '-'}</dd></div>
        </dl>
        <p className="mt-2 text-xs text-ink-muted" title={run.run_id}>{formatDate(run.date)} · {run.harness} · v{run.finaudit_version}</p>
        {cases.map((trace) => (
          <a className="action mt-2" key={trace.trace_id} href={traceHash(trace.trace_id)}>View trace · {trace.task_id} ↓</a>
        ))}
      </div>
    </div>
  );
}

export function Leaderboard({ results, traces }: { results: ResultsFile; traces: TracesFile }) {
  const [series, setSeries] = useState('all');
  const [sort, setSort] = useState(DEFAULT_SORT);
  const [expanded, setExpanded] = useState<string[]>([]);
  const { models } = results;
  const existence = isExistenceResults(results);
  const minTasks = models.length ? Math.min(...models.map((m) => m.counts.n_tasks)) : 0;
  const statement = models.length && existence ? existenceStatement(minTasks) : null;
  const ranks = existence ? new Map<string, number>() : rankBySfr(models);
  const filtered = models.filter((m) => series === 'all' || seriesOf(m) === series);
  const rows = existence
    ? [...filtered].sort((a, b) => a.organization.localeCompare(b.organization) || a.display_name.localeCompare(b.display_name))
    : sortModels(filtered, sort);
  const scale = Math.max(0.2, ...models.map((m) => m.metrics.silent_failure_rate));
  const ledgerScale = Math.max(0.2, ...models.flatMap((m) => Object.values(m.by_failure_mode).map((v) => v.silent_failure_rate)));
  const allOpen = rows.length > 0 && rows.every((m) => expanded.includes(m.model_id));
  const colSpan = existence ? 8 : 9;

  function column(key: SortKey, label: string, className = '') {
    if (existence) {
      return <th scope="col" className={className}>{label}</th>;
    }
    const active = sort.key === key;
    return (
      <th scope="col" className={className} aria-sort={!active ? 'none' : sort.direction === 'asc' ? 'ascending' : 'descending'}>
        <button onClick={() => { const next = nextSort(sort, key); setSort(next); trackLeaderboardSort(next.key, next.direction); }}>
          {label}{active && <span aria-hidden="true"> {sort.direction === 'asc' ? '↑' : '↓'}</span>}
        </button>
      </th>
    );
  }

  return (
    <section className="shell" id="leaderboard" aria-label={existence ? 'Audit table' : 'Ranked audit table'}>
      <div className="section-bar">
        <h2>{existence ? 'Measured runs' : 'Model leaderboard'}</h2>
        <div className="tools">
          <label className="pick">
            <select aria-label="Model series" value={series} onChange={(e) => setSeries(e.target.value)}>
              <option value="all">All models</option>
              {Object.entries(SERIES).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
            </select>
            <ChevronIcon />
          </label>
          <button className="action" aria-pressed={allOpen} disabled={!rows.length}
            onClick={() => setExpanded(allOpen ? [] : rows.map((m) => m.model_id))}>
            <span aria-hidden="true" className="text-lg leading-none">{allOpen ? '−' : '+'}</span>
            {allOpen ? 'Collapse all' : 'Expand all'}
          </button>
          <button className="action" onClick={() => { trackDatasetOrSpecDownload('leaderboard.csv'); downloadText(csvFilename(results), toCsv(results), 'text/csv;charset=utf-8'); }}>
            <DownloadIcon /><span className="hidden sm:inline">Download</span> CSV
          </button>
        </div>
      </div>
      {!models.length && (
        <p className="mb-4 border-l-2 border-claret bg-paper-deep px-4 py-3 text-sm leading-relaxed text-ink-soft">
          Three pilot runs published on 24 December 2026 were withdrawn the same day because their six tasks did not match the pinned filings. The record is at{' '}
          <a className="action" href={dataUrl('data/withdrawal.json')}>data/withdrawal.json</a>. Runs on verified tasks will replace them.
        </p>
      )}
      {statement && (
        <p className="mb-4 border-l-2 border-rule bg-paper-deep px-4 py-3 text-sm leading-relaxed text-ink-soft">
          {statement}
        </p>
      )}
      <table className="ranking">
        <thead>
          <tr>
            {!existence && (
              <th scope="col" className="rank" title="Deterministic rank: Silent Failure Rate ASC, Pass Rate DESC, Citation Precision DESC, Cost per 1k tasks ASC">#</th>
            )}
            {column('model', 'Model', 'model-name')}
            <th scope="col" className="route">Routing Mode</th>
            {column('sfr', 'Silent Failure Rate', 'sfr')}
            {column('pass', 'Pass Rate', 'pass')}
            {column('abstention', 'Abstention F1', 'extra')}
            {column('citation', 'Citation Precision', 'extra')}
            {column('cost', '$/1k Tasks', 'cost')}
            <th scope="col" className="expand"><span className="sr-only">Failure-mode ledger</span></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((model) => {
            const { model_id: id, metrics, counts } = model;
            const ci = (model as ModelResultWithCI).confidence_intervals;
            const passCi = formatCiPercent(ci?.pass_rate);
            const sfrDesc = existence ? describeRate(counts.silent_failure, counts.n_tasks) : null;
            const passDesc = existence ? describeRate(counts.correct_pass + counts.correct_abstention, counts.n_tasks) : null;
            const open = expanded.includes(id);
            return (
              <Fragment key={id}>
                <tr className="model-row" onClick={() => { if (!open) trackLeaderboardModelSelect(id); setExpanded(open ? expanded.filter((v) => v !== id) : [...expanded, id]); }}>
                  {!existence && <td className="rank">#{ranks.get(id)}</td>}
                  <th scope="row" className="model-name">
                    <span><i className={`symbol ${seriesOf(model)}`} title={SERIES[seriesOf(model)]} />{model.display_name}</span>
                  </th>
                  <td className="route">{routing(model)}</td>
                  <td className="sfr">
                    {sfrDesc ? (
                      <span>
                        <strong className="tnum">{sfrDesc.label}</strong>
                        <small className="block font-mono text-[10px] font-normal text-ink-muted">{sfrDesc.detail}</small>
                      </span>
                    ) : (
                      <Redline rate={metrics.silent_failure_rate} scale={scale} ci={ci?.silent_failure_rate} />
                    )}
                  </td>
                  <td className="pass" title={!existence && passCi ? `95% interval (Wilson): ${passCi}` : undefined}>
                    {passDesc ? (
                      <span>
                        <strong className="tnum">{passDesc.label}</strong>
                        <small className="block font-mono text-[10px] font-normal text-ink-muted">{passDesc.detail}</small>
                      </span>
                    ) : (
                      <>
                        {formatPercent(metrics.pass_rate)}
                        {passCi && <small className="block font-mono text-[10px] font-normal text-ink-muted">{passCi}</small>}
                      </>
                    )}
                  </td>
                  <td className="extra">{formatScore(metrics.abstention_f1)}</td>
                  <td className="extra">{model.citations.emitted > 0 ? formatPercent(metrics.citation_precision) : '-'}</td>
                  <td className="cost">{dollars(model.cost_per_1k_tasks_usd)}</td>
                  <td className="expand">
                    <button aria-expanded={open} aria-label={`Failure-mode ledger for ${model.display_name}`}>{open ? '−' : '+'}</button>
                  </td>
                </tr>
                {open && <tr><td colSpan={colSpan}><Ledger model={model} results={results} traces={traces} scale={ledgerScale} /></td></tr>}
              </Fragment>
            );
          })}
          {!rows.length && <tr><td colSpan={colSpan} className="py-6 text-center">No verified runs have been published yet.</td></tr>}
        </tbody>
      </table>
      <div className="source-line">
        <p>
          {existence
            ? 'Under 30 tasks, runs are listed by organization and model name with 95% Wilson intervals and exact upper bounds rather than ranked.'
            : (<>Ranked by <strong className="text-claret">Silent Failure Rate</strong> (lowest first). Ties break deterministically by Pass Rate, Citation Precision, and Cost per 1k tasks. Select a row for the six-category ledger.</>)}
        </p>
        {results.dataset_status === 'illustrative_fixture' && <p>Fixture data · Fictional models, scores and costs</p>}
      </div>
      <details id="metrics" className="method">
        <summary>Metric definitions</summary>
        <dl>
          <div><dt>Silent Failure Rate</dt><dd>Wrong or unsupported answers divided by all tasks. Refusing an answerable question counts as a false refusal instead.</dd></div>
          <div><dt>Pass Rate</dt><dd>Answers within the numeric tolerance plus correct abstentions, divided by all tasks.</dd></div>
          <div><dt>Abstention F1</dt><dd>The harmonic mean of abstention precision and recall. False refusals reduce precision; missed abstentions reduce recall.</dd></div>
          <div><dt>Citation Precision</dt><dd>The share of citations that point to the correct evidence in the pinned filing.</dd></div>
          <div><dt>Cost–Safety Frontier</dt><dd>No other plotted run is cheaper with equal or lower failure, or safer at the same cost. Category views use the overall run cost. Runs without cost are omitted.</dd></div>
          <div><dt>Routing Mode</dt><dd>Full context uses one model. A tiered run separates evidence selection from audit reasoning and takes precedence over access type in the chart key.</dd></div>
        </dl>
        <a className="action" href={dataUrl(SITE.data.results)} download>Download results.json <DownloadIcon /></a>
      </details>
    </section>
  );
}
