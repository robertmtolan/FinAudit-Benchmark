import { SITE } from '../config';
import { ExternalIcon } from './ui';

const SECTIONS = [
  {
    num: '01',
    title: 'Motivation and Silent Failure',
    summary:
      'In equity research, credit underwriting, and audit work, a refusal is cheap and a confident wrong number is expensive. Standard accuracy tests reward guessing on unanswerable questions. FinAudit-Benchmark tracks Silent Failure Rate as its main score across four outcomes, correct answer, correct abstention, false refusal, and silent failure.',
  },
  {
    num: '02',
    title: 'Six Accounting Failure Modes',
    summary:
      'Tasks cover six recurring accounting traps, Restatements and Recasts, Footnote vs. Face Statement, Non-GAAP Bridges, Covenants and Off-Balance-Sheet, Selective Abstention, and Unit and Segment Shifts.',
  },
  {
    num: '03',
    title: 'Filing Provenance and SHA-256 Pinning',
    summary:
      'Every task pins an unedited filing by official registry accession number and the SHA-256 hash of its full submission file.',
  },
  {
    num: '04',
    title: 'Deterministic Grading and Wilson Intervals',
    summary:
      'The grader checks numeric tolerances, required abstention, and exact verbatim citations in code, with no LLM judge. Every rate carries a 95% Wilson interval, and silent failure carries an exact upper bound. Below 30 tasks the table does not rank models.',
  },
  {
    num: '05',
    title: 'Tiered Routing and Cost Frontier',
    summary:
      'Production filing pipelines split cheap document scanning from frontier audit reasoning. Each run logs token cost per 1,000 tasks alongside accuracy and silent failure across full-context, open-weight, and tiered-routed setups.',
  },
  {
    num: '06',
    title: 'Global Corpus and Sealed Holdout',
    summary:
      'Release v0.9.0 includes a 60-item Twin-Pair Eval across 8 models, a 20-task Adversarial Forensic Slice on full filings, a 12-task core with 13 runs, and 93 pinned global filings across 15 jurisdictions and 4 accounting standards. Twenty-four held-out filings stay sealed offline.',
  },
  {
    num: '07',
    title: 'Audit Trail and Withdrawals',
    summary:
      'Every revision or withdrawal is logged in data/withdrawal.json. Three early pilot runs covering six tasks were withdrawn on 24 December 2026 after pin checks caught a filing mismatch. All published v0.9.0 tasks pass pin and grading checks.',
  },
] as const;

export function TechnicalReport() {
  return (
    <section className="shell" id="paper" aria-label="Technical Report">
      <div className="section-bar">
        <h2>Technical summary</h2>
        <div className="tools">
          <a className="action" href={SITE.links.paper}>
            Read preprint PDF <ExternalIcon />
          </a>
        </div>
      </div>

      <div className="paper-lead">
        <div>
          <h3 className="font-serif text-2xl font-semibold leading-snug">
            FinAudit-Benchmark Measuring Silent Failure, Selective Abstention, and Routing Efficiency on Pinned Corporate Filings
          </h3>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            Language models now sit inside equity research, credit memos, and audit review. In that work, a refusal costs five minutes and a confident wrong number costs far more. This summary covers the six failure modes, SHA-256 filing pinning, deterministic grading with 95% Wilson intervals, tiered-routing cost, the 20-task Adversarial Forensic Slice, and the public withdrawal log.
          </p>
          <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs font-medium text-pass">
            <a href={SITE.links.paper} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              Preprint PDF <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.huggingface} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              Hugging Face Dataset <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.zenodo} className="inline-flex items-center gap-1 font-mono hover:underline underline-offset-3">
              Zenodo DOI {SITE.doi} <ExternalIcon width={12} height={12} />
            </a>
          </p>
        </div>
      </div>

      <div className="paper-sections">
        {SECTIONS.map((sec) => (
          <details key={sec.num} className="paper-item">
            <summary>
              <span className="font-mono text-xs text-ink-muted mr-3">{sec.num}</span>
              <span>{sec.title}</span>
            </summary>
            <p className="mt-2 pl-7 text-sm leading-relaxed text-ink-soft">{sec.summary}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
