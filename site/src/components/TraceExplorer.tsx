import { useEffect, useState } from 'react';
import { trackTraceExplorerFilter, trackTraceInspect } from '../lib/analytics';
import { OUTCOMES } from '../lib/outcomes';
import {
  ALL, countByOutcome, EMPTY_FILTERS, filingFiscalYear, filingJurisdiction, filingStandard,
  filingStandardLabel, filterTraces, isFiltered, OUTCOME_ORDER, traceHash, traceIdFromHash,
  uniqueSorted, type TraceFilters,
} from '../lib/traces';
import type { ResultsFile, Trace, TracesFile } from '../types/finaudit';
import { TraceDetail } from './TraceDetail';
import { ChevronIcon, CopyButton } from './ui';

export function TraceExplorer({ results, traces: file }: { results: ResultsFile; traces: TracesFile }) {
  const { traces } = file;
  const [filters, setFilters] = useState<TraceFilters>(EMPTY_FILTERS);
  const [selected, setSelected] = useState(() => traceIdFromHash(location.hash)
    ?? traces.find((t) => t.failure_mode === 'footnote_vs_face')?.trace_id);
  useEffect(() => {
    const navigate = () => {
      const id = traceIdFromHash(location.hash);
      if (id) {
        setFilters(EMPTY_FILTERS);
        setSelected(id);
      }
    };
    window.addEventListener('hashchange', navigate);
    return () => window.removeEventListener('hashchange', navigate);
  }, []);

  const visible = filterTraces(traces, filters);
  const index = Math.max(0, visible.findIndex((t) => t.trace_id === selected));
  const current = visible[index];
  const counts = countByOutcome(filterTraces(traces, { ...filters, outcome: ALL }));
  const modelName = (id: string) => results.models.find((m) => m.model_id === id)?.display_name ?? id;

  function select(id?: string) {
    setSelected(id);
    history.replaceState(null, '', id ? traceHash(id) : '#traces');
    if (id) {
      const picked = traces.find((t) => t.trace_id === id);
      if (picked) {
        trackTraceInspect({
          task_id: picked.task_id,
          model_id: picked.model_id,
          jurisdiction: filingJurisdiction(picked.filing),
          failure_mode: picked.failure_mode,
          verdict: picked.verdict.outcome,
        });
      }
    }
  }

  function update(next: TraceFilters) {
    setFilters(next);
    trackTraceExplorerFilter({
      jurisdiction: next.jurisdiction,
      accounting_standard: next.accountingStandard,
      fiscal_year: next.fiscalYear,
      failure_mode: next.failureMode,
      search_used: false,
    });
    const matches = filterTraces(traces, next);
    select(matches.find((t) => t.trace_id === selected)?.trace_id ?? matches[0]?.trace_id);
  }

  function filter(key: keyof TraceFilters, label: string, options: [string, string][]) {
    return (
      <label className="pick">
        <select aria-label={label} value={filters[key]} onChange={(e) => update({ ...filters, [key]: e.target.value })}>
          <option value={ALL}>All {label}</option>
          {options.map(([value, name]) => <option key={value} value={value}>{name}</option>)}
        </select>
        <ChevronIcon />
      </label>
    );
  }

  return (
    <section id="traces" className="shell mt-10" aria-label="Audit-Trace Explorer">
      <header className="section-bar">
        <div>
          <p className="kicker mb-1">Audit-Trace Workpaper</p>
          <h2>Audit-Trace Explorer</h2>
        </div>
        {file.dataset_status === 'illustrative_fixture' && <p className="text-xs text-ink-muted">Fixture data · Fictional issuers, filings and responses</p>}
      </header>
      <div className="filters">
        {filter('failureMode', 'failure modes', results.failure_modes.map((m) => [m.id, m.label]))}
        {filter('jurisdiction', 'jurisdictions', uniqueSorted(traces.map((t) => filingJurisdiction(t.filing))).map((code) => [code, code]))}
        {filter('accountingStandard', 'standards', uniqueSorted(traces.map((t) => filingStandard(t.filing))).map((std) => [std, filingStandardLabel({ accounting_standard: std } as Trace['filing'])]))}
        {filter('fiscalYear', 'fiscal years', uniqueSorted(traces.map((t) => String(filingFiscalYear(t.filing)))).reverse().map((fy) => [fy, `FY${fy}`]))}
        {filter('company', 'issuers', uniqueSorted(traces.map((t) => t.filing.company)).map((name) => [name, name]))}
        {filter('form', 'forms', uniqueSorted(traces.map((t) => t.filing.form)).map((form) => [form, form]))}
        {filter('modelId', 'models', uniqueSorted(traces.map((t) => t.model_id)).map((id) => [id, modelName(id)]))}
        {filter('outcome', 'verdicts', OUTCOME_ORDER.map((outcome) => [outcome, `${OUTCOMES[outcome].label} (${counts[outcome]})`]))}
        <button className="action justify-center disabled:text-ink-muted" disabled={!isFiltered(filters)}
          onClick={() => update(EMPTY_FILTERS)}>Reset</button>
      </div>
      {current ? (
        <>
          <div className="trace-nav">
            <div className="flex items-center gap-3">
              <button aria-label="Previous trace" disabled={!index} onClick={() => select(visible[index - 1]?.trace_id)}>←</button>
              <span className="tnum" aria-live="polite">{index + 1} / {visible.length}</span>
              <button aria-label="Next trace" disabled={index === visible.length - 1} onClick={() => select(visible[index + 1]?.trace_id)}>→</button>
            </div>
            <label className="pick">
              <select aria-label="Select trace" value={current.trace_id} onChange={(e) => select(e.target.value)}>
                {visible.map((t) => (
                  <option key={t.trace_id} value={t.trace_id}>{t.task_id} · {t.title} · {modelName(t.model_id)}</option>
                ))}
              </select>
              <ChevronIcon />
            </label>
            <CopyButton key={current.trace_id} label="Copy trace link" text={`${location.origin}${location.pathname}${traceHash(current.trace_id)}`} />
          </div>
          <TraceDetail key={current.trace_id} trace={current} model={modelName(current.model_id)} />
        </>
      ) : <p role="status" className="py-6">No traces match these filters.</p>}
    </section>
  );
}
