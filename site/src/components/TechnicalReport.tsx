import { BIBTEX, SITE } from '../config';
import { trackDatasetOrSpecDownload } from '../lib/analytics';
import { CopyButton, ExternalIcon } from './ui';

const SECTIONS = [
  {
    num: '01',
    title: 'Motivation and the Silent Failure Problem',
    summary:
      'In equity research, credit underwriting, and audit review, a refusal is cheap and a confident wrong number is expensive. Standard accuracy benchmarks reward guessing on unanswerable prompts. FinAudit-Benchmark isolates Silent Failure Rate as its primary metric across four disjoint outcomes: correct answer, correct abstention, false refusal, and silent failure.',
  },
  {
    num: '02',
    title: 'Six-Category Forensic Taxonomy',
    summary:
      'Tasks span six recurring institutional accounting traps across US GAAP, IFRS, J-GAAP, and K-IFRS: Restatements and Recasts (FedEx, Philips, Sanofi, Meta), Footnote vs. Face Statement (Boeing, Toyota, Hyundai, RELX), Non-GAAP Bridges (SAP, Shell, RBC), Covenants and Off-Balance-Sheet (SK hynix, Unilever, Microsoft), Selective Abstention (Nintendo, Novo Nordisk, Exxon Mobil), and Unit and Segment Shifts (Shin-Etsu, Samsung, Amazon).',
  },
  {
    num: '03',
    title: 'Cryptographic Provenance and Multi-Jurisdiction Pinning',
    summary:
      'Every task pins an immutable primary regulatory filing by 64-character SHA-256 digest and byte length. The harness supports 8 official registries (SEC EDGAR, EU/EEA ESEF, UK FCA NSM, UK Companies House, Japan EDINET, Korea Open DART, HKEXnews, Canada SEDAR+) with year-agnostic fiscal_year and reporting_currency metadata and a zero-fixture deploy guard.',
  },
  {
    num: '04',
    title: 'Deterministic Grading, Abstention F1, and Bootstrap 95% CIs',
    summary:
      'Grading uses deterministic numeric tolerance checks, explicit abstention verification, and exact citation matching rather than an opaque LLM judge. Models rank deterministically by Silent Failure Rate ascending, Pass Rate descending, Citation Precision descending, and Cost per 1k tasks ascending. The schema supports 10,000-resample bootstrap 95% confidence intervals.',
  },
  {
    num: '05',
    title: 'Tiered-Routing Cost-Safety Frontier',
    summary:
      'Production financial pipelines separate cheap document extraction from frontier audit reasoning. Every run logs token cost per 1,000 tasks alongside Silent Failure Rate to map the Cost-Safety Pareto Frontier across full-context frontier, open-weight, and tiered-routed architectures.',
  },
  {
    num: '06',
    title: 'Anti-Contamination Protocol',
    summary:
      'The benchmark pairs an MIT-licensed 100-task public verified split (51 SHA-256-pinned primary filings across 9 jurisdictions for open inspection and local reproduction via Inspect AI, LM Eval, and FinAudit CLI) with a sealed 24-task private held-out split across 24 disjoint filings (15 jurisdictions and 9 currencies combined across US GAAP, IFRS, J-GAAP, and K-IFRS).',
  },
  {
    num: '07',
    title: 'Initial 3-Model Pilot and Roadmap to v1.0',
    summary:
      'On the initial 6-task US excerpt pilot, GPT-5.4 Mini ($4.13/1k), Gemini 3 Flash ($6.02/1k), and Claude 4.6 Sonnet ($11.49/1k) all posted 0.0% Silent Failure Rate. That saturation confirms short US snippets are too easy. The corpus is now scaled to 100 live public long-context tasks (plus 24 sealed held-out tasks across 15 jurisdictions and 4 accounting standards), ready for full frontier, open-weight, and tiered-routed sweeps.',
  },
] as const;

export function TechnicalReport() {
  return (
    <section className="shell" id="paper" aria-label="Technical Report">
      <div className="section-bar">
        <h2>Technical report</h2>
        <div className="tools">
          <a
            className="action"
            href={SITE.links.paper}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => trackDatasetOrSpecDownload('TECHNICAL_REPORT.md')}
          >
            Read full paper on GitHub <ExternalIcon />
          </a>
        </div>
      </div>

      <div className="paper-lead">
        <div>
          <p className="kicker mb-2">Working Paper · 2026 · {SITE.author}</p>
          <h3 className="font-serif text-2xl font-semibold leading-snug">
            FinAudit-Benchmark: Measuring Silent Failure, Selective Abstention, and Routing Efficiency on Pinned Global Corporate Filings
          </h3>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            Language models are entering equity research, credit underwriting, and audit review. In those workflows, a refusal is cheap and a confident wrong number is expensive.
            This working paper specifies the six-category forensic taxonomy, SHA-256 primary-filing provenance across eight national registries, deterministic grading and bootstrap confidence intervals, tiered-routing cost accounting, and the two-split anti-contamination protocol.
          </p>
        </div>
        <aside className="paper-cite">
          <div className="flex items-center justify-between gap-2 mb-2">
            <span className="kicker">Cite this working paper</span>
            <CopyButton label="Copy BibTeX" text={BIBTEX} />
          </div>
          <pre className="paper-bibtex">{BIBTEX}</pre>
        </aside>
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
