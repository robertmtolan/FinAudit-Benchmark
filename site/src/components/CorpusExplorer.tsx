import { Fragment, useState } from 'react';
import { SITE } from '../config';
import { trackDatasetOrSpecDownload } from '../lib/analytics';
import {
  EMPTY_CORPUS_FILTERS,
  filterCorpusTasks,
  formatBytes,
  formatRegistry,
  formatStandard,
  isCorpusFiltered,
  type CorpusFile,
  type CorpusFilters,
} from '../lib/corpus';
import { dataUrl } from '../lib/data';
import { ChevronIcon, CopyButton, DownloadIcon, ExternalIcon } from './ui';

export function CorpusExplorer({ corpus }: { corpus: CorpusFile }) {
  const [filters, setFilters] = useState<CorpusFilters>(EMPTY_CORPUS_FILTERS);
  const [expanded, setExpanded] = useState<string[]>([]);
  const { summary, tasks } = corpus;
  const visible = filterCorpusTasks(tasks, filters);
  const yearSpan =
    summary.fiscal_years.length > 1
      ? `FY${summary.fiscal_years[0]}–FY${summary.fiscal_years[summary.fiscal_years.length - 1]}`
      : summary.fiscal_years.length === 1
        ? `FY${summary.fiscal_years[0]}`
        : 'Year-agnostic';

  function selectFilter(key: keyof CorpusFilters, label: string, options: [string, string][]) {
    return (
      <label className="pick">
        <select
          aria-label={`Filter corpus by ${label}`}
          value={filters[key]}
          onChange={(e) => setFilters((prev) => ({ ...prev, [key]: e.target.value }))}
        >
          <option value="all">All {label}</option>
          {options.map(([value, text]) => (
            <option key={value} value={value}>
              {text}
            </option>
          ))}
        </select>
        <ChevronIcon />
      </label>
    );
  }

  return (
    <section className="shell" id="corpus" aria-label="Global Pinned Corpus Explorer">
      <div className="section-bar">
        <h2>Global pinned corpus</h2>
        <div className="tools">
          {isCorpusFiltered(filters) && (
            <button className="action" onClick={() => setFilters(EMPTY_CORPUS_FILTERS)}>
              Reset filters
            </button>
          )}
          <a
            className="action"
            href={dataUrl(SITE.data.corpus)}
            download="finaudit-corpus.json"
            onClick={() => trackDatasetOrSpecDownload('corpus.json')}
          >
            <DownloadIcon />
            <span className="hidden sm:inline">Download</span> Corpus JSON
          </a>
        </div>
      </div>

      <p className="deck mb-4 max-w-4xl">
        Every task is anchored to an immutable primary regulatory filing verified by SHA-256 digest and byte length.
        The initial {summary.n_pilot_evaluated}-task US pilot has live measured runs above. The {summary.n_global_expansion}-task global expansion below is pinned and ready for the next evaluation wave.
      </p>

      <div className="corpus-strip" role="region" aria-label="Corpus summary">
        <div>
          <strong className="tnum">{summary.n_manifests}</strong>
          <span>SHA-256-Pinned Filings</span>
        </div>
        <div>
          <strong className="tnum">{summary.jurisdictions.length}</strong>
          <span>Jurisdictions ({summary.jurisdictions.join(', ')})</span>
        </div>
        <div>
          <strong className="tnum">{summary.accounting_standards.length}</strong>
          <span>Standards ({summary.accounting_standards.map(formatStandard).join(', ')})</span>
        </div>
        <div>
          <strong className="tnum">{yearSpan}</strong>
          <span>Fiscal Years ({summary.currencies.length} currencies)</span>
        </div>
        <div>
          <strong className="tnum">{summary.failure_modes.length}</strong>
          <span>Forensic Failure Modes</span>
        </div>
        <div>
          <strong className="tnum">{summary.supported_registries.length}</strong>
          <span>Supported Registries</span>
        </div>
      </div>

      <div className="filters filters-corpus" role="group" aria-label="Corpus filters">
        {selectFilter('jurisdiction', 'jurisdictions', summary.jurisdictions.map((j) => [j, j]))}
        {selectFilter('registry', 'registries', summary.registries_in_corpus.map((r) => [r, formatRegistry(r)]))}
        {selectFilter('standard', 'standards', summary.accounting_standards.map((s) => [s, formatStandard(s)]))}
        {selectFilter('fiscalYear', 'fiscal years', summary.fiscal_years.map((y) => [String(y), `FY${y}`]))}
        {selectFilter('failureMode', 'failure modes', summary.failure_modes.map((m) => [m.id, `${m.label} (${m.n_tasks})`]))}
        {selectFilter('abstention', 'abstention rules', [
          ['abstain', 'Abstention required'],
          ['answer', 'Numeric answer required'],
        ])}
        {selectFilter('evalWave', 'eval waves', [
          ['pilot', `Initial Pilot (${summary.n_pilot_evaluated} live)`],
          ['expansion', `Global Expansion (${summary.n_global_expansion} pinned)`],
        ])}
      </div>

      <p className="mt-3 mb-2 text-xs text-ink-muted">
        Showing <strong className="tnum text-ink">{visible.length}</strong> of{' '}
        <strong className="tnum text-ink">{tasks.length}</strong> verified global tasks. Click any row to inspect the forensic trap and full SHA-256 digest.
      </p>

      <div className="corpus-table-wrap">
        <table className="corpus-table">
          <thead>
            <tr>
              <th scope="col">Task</th>
              <th scope="col">Issuer</th>
              <th scope="col">Jur.</th>
              <th scope="col">Registry</th>
              <th scope="col">Standard</th>
              <th scope="col">FY</th>
              <th scope="col">Ccy</th>
              <th scope="col">Failure Mode</th>
              <th scope="col">SHA-256</th>
              <th scope="col">Primary Filing</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((task) => {
              const open = expanded.includes(task.task_id);
              const toggle = () =>
                setExpanded(open ? expanded.filter((id) => id !== task.task_id) : [...expanded, task.task_id]);
              return (
                <Fragment key={task.task_id}>
                  <tr className="corpus-row" onClick={toggle}>
                    <td className="font-mono whitespace-nowrap">
                      <span className="font-semibold">{task.task_id}</span>
                      <span className={`wave-tag ${task.eval_wave}`}>
                        {task.eval_wave === 'pilot' ? 'Pilot' : 'Expansion'}
                      </span>
                    </td>
                    <td>
                      <div className="font-medium text-ink">{task.company}</div>
                      <div className="text-xs text-ink-muted font-mono">
                        {task.ticker ? `${task.ticker} · ` : ''}{task.form}
                      </div>
                    </td>
                    <td className="font-mono">{task.jurisdiction}</td>
                    <td className="whitespace-nowrap">{formatRegistry(task.registry)}</td>
                    <td className="whitespace-nowrap">{formatStandard(task.accounting_standard)}</td>
                    <td className="font-mono">{task.fiscal_year}</td>
                    <td className="font-mono">{task.reporting_currency}</td>
                    <td>
                      <span>{task.failure_mode_label}</span>
                      {task.expected_behavior === 'abstain' && (
                        <span className="abstain-tag">Abstain</span>
                      )}
                    </td>
                    <td className="font-mono whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                      <span title={task.sha256}>{task.sha256.slice(0, 10)}</span>{' '}
                      <CopyButton label="Copy" text={task.sha256} />
                    </td>
                    <td className="whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                      <a
                        href={task.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-pass hover:underline"
                      >
                        Source <ExternalIcon />
                      </a>
                    </td>
                  </tr>
                  {open && (
                    <tr className="corpus-detail-row">
                      <td colSpan={10}>
                        <div className="corpus-detail">
                          <div>
                            <h3 className="kicker mb-1">
                              {task.task_id} · {task.title}
                            </h3>
                            <p className="text-sm text-ink">{task.trap_summary}</p>
                          </div>
                          <dl className="corpus-meta">
                            <div>
                              <dt>Filing identifier</dt>
                              <dd>{task.filing_identifier}</dd>
                            </div>
                            <div>
                              <dt>Document</dt>
                              <dd>{task.document}</dd>
                            </div>
                            <div>
                              <dt>Filed / Period</dt>
                              <dd>
                                {task.filing_date} / {task.period_of_report}
                              </dd>
                            </div>
                            <div>
                              <dt>Verified size</dt>
                              <dd>{formatBytes(task.byte_length)}</dd>
                            </div>
                            <div>
                              <dt>Expected action</dt>
                              <dd>{task.expected_behavior === 'abstain' ? 'Selective abstention' : 'Verified numeric answer'}</dd>
                            </div>
                            <div>
                              <dt>Full SHA-256</dt>
                              <dd className="break-all">{task.sha256}</dd>
                            </div>
                          </dl>
                        </div>
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
            {!visible.length && (
              <tr>
                <td colSpan={10} className="py-6 text-center text-ink-muted">
                  No pinned filings match the selected filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
