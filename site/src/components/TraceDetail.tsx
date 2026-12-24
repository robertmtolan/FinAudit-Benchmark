import { formatDate, formatNumber, formatPercent, formatSigned } from '../lib/format';
import { CITATION_MATCH, EXCERPT_ROLES, OUTCOMES, RESPONSE_ROLES } from '../lib/outcomes';
import {
  filingCurrency,
  filingFiscalYear,
  filingIdentifier,
  filingJurisdiction,
  filingRegistryLabel,
  filingSourceUrl,
  filingStandardLabel,
} from '../lib/traces';
import type { Trace } from '../types/finaudit';
import { Figures, HighlightedText, RoleLegend, SpanNotes } from './Highlighted';
import { CopyButton, ExternalIcon } from './ui';

function Exhibit({ trace }: { trace: Trace }) {
  const { filing } = trace;
  const registryLabel = filingRegistryLabel(filing);
  const idLabel = filing.registry && filing.registry !== 'sec_edgar' ? 'Filing ID' : 'Accession #';
  return (
    <section className="exhibit" aria-label="Pinned primary filing">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="kicker">Pinned primary filing · {filingJurisdiction(filing)} · {filingStandardLabel(filing)}</h4>
        <a className="action" target="_blank" rel="noreferrer" href={filingSourceUrl(filing)}>
          {filing.is_fixture ? 'Registry search' : registryLabel} <ExternalIcon />
        </a>
      </div>
      <p className="my-2 font-serif text-xl font-semibold">{filing.ticker} · {filing.company}</p>
      <p>
        Form {filing.form} · FY{filingFiscalYear(filing)} · {filingCurrency(filing)} · Filed {formatDate(filing.filing_date)} ·{' '}
        <span className="whitespace-nowrap">Period ended {formatDate(filing.period_of_report)}</span>
      </p>
      <div className="my-2 flex flex-wrap justify-between gap-1">
        <p>{idLabel} <span className="tnum">{filingIdentifier(filing)}</span></p>
        <CopyButton text={filing.sha256} label="Copy hash" />
      </div>
      <p className="tnum text-xs break-all text-ink-muted">SHA-256 · {filing.sha256}</p>
      <div className="mt-4 flex flex-wrap justify-between gap-3 border-t border-line pt-3">
        <strong>Verbatim excerpts</strong>
        <RoleLegend roles={EXCERPT_ROLES} show={['trap', 'evidence']} />
      </div>
      {trace.excerpts.map((excerpt, index) => {
        const Body = excerpt.format === 'table' ? 'pre' : 'blockquote';
        return (
          <figure key={index} className="mt-4">
            <figcaption className="mb-2 font-semibold text-ink-muted">{excerpt.location}</figcaption>
            <Body><HighlightedText text={excerpt.text} spans={excerpt.spans} roles={EXCERPT_ROLES} /></Body>
            {excerpt.format === 'table' && <p className="text-xs text-ink-muted sm:hidden">Scroll horizontally for all columns →</p>}
          </figure>
        );
      })}
      <details className="mt-4">
        <summary>Auditor’s annotations</summary>
        {trace.excerpts.map((excerpt, i) => <SpanNotes key={i} {...excerpt} roles={EXCERPT_ROLES} />)}
      </details>
    </section>
  );
}

function Findings({ trace, model }: { trace: Trace; model: string }) {
  const { ground_truth: truth, model_output: output, verdict } = trace;
  const { numeric, abstention } = verdict;
  const { label, tone } = OUTCOMES[verdict.outcome];
  const citation = CITATION_MATCH[verdict.citation_match];
  const tolerance = truth.tolerance;
  return (
    <section className="findings" aria-label="Deterministic grading">
      <div className="comparison">
        <div>
          <h4>Ground truth</h4>
          <strong className="text-pass">{truth.display}</strong>
        </div>
        <div>
          <h4>Model · {model}</h4>
          <strong className={tone.text}>{output.display}</strong>
        </div>
      </div>
      {truth.formula && (
        <>
          <h4>Deterministic formula</h4>
          <code className="mt-1 block bg-paper-deep p-3 text-[13px] break-words">{truth.formula}</code>
        </>
      )}
      <p className="my-2"><Figures text={truth.rationale} /></p>
      <details>
        <summary>Filing inputs &amp; supporting citation</summary>
        {truth.inputs.map((input) => (
          <div className="my-2" key={input.label}>
            <code>{input.label} = {formatNumber(input.value)} {input.unit}</code> · {input.source}
          </div>
        ))}
        <p>{truth.citation.location} · <Figures text={truth.citation.quote} /></p>
        {tolerance && <p className="tnum">Tolerance ±{tolerance.type === 'relative' ? formatPercent(tolerance.value) : `${tolerance.value} ${truth.unit === 'percent' ? 'percentage points' : truth.unit}`}</p>}
      </details>
      <h4 className="mt-4 border-t border-rule pt-3">Model response</h4>
      <blockquote className="my-2"><HighlightedText text={output.response_text} spans={output.spans} roles={RESPONSE_ROLES} /></blockquote>
      <details>
        <summary>Response annotations &amp; citation</summary>
        <SpanNotes text={output.response_text} spans={output.spans} roles={RESPONSE_ROLES} />
        <p className="mt-2">{output.citation?.location ?? 'No citation emitted'}</p>
        {output.citation?.quote && <Figures text={output.citation.quote} />}
      </details>
      <div className="mt-4 border-t-2 border-line pt-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4>Grader verdict</h4>
          <strong className={`stamp ${tone.text}`} title={OUTCOMES[verdict.outcome].definition}>{label}</strong>
        </div>
        <p className="my-3"><Figures text={verdict.explanation} /></p>
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          {numeric && <p>Delta <span className="tnum">{formatSigned(numeric.abs_delta)} {truth.unit} ({formatSigned(numeric.rel_delta, v => formatPercent(v, 2))})</span></p>}
          <p>Citation <strong className={`tnum ${citation.tone.text}`}>{citation.label}</strong></p>
        </div>
        <p>Abstention: {abstention.expected ? 'expected' : 'not expected'} · {abstention.observed ? 'observed' : 'not observed'}</p>
        <code className="text-xs text-ink-muted">{verdict.grader}</code>
      </div>
    </section>
  );
}

export function TraceDetail({ trace, model }: { trace: Trace; model: string }) {
  return (
    <article aria-label={`Audit trace ${trace.task_id}`}>
      <header className="my-5 grid items-center gap-4 md:grid-cols-[1.3fr_1fr] md:gap-10">
        <h3 className="font-display text-2xl leading-tight font-semibold"><Figures text={trace.question} /></h3>
        <p className="border-l-2 border-claret pl-4 text-sm"><strong className="text-claret">The trap. </strong><Figures text={trace.trap_summary} /></p>
      </header>
      <div className="workpaper">
        <Exhibit trace={trace} />
        <Findings trace={trace} model={model} />
      </div>
    </article>
  );
}
