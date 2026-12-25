import { SITE } from '../config';
import { ExternalIcon } from './ui';

const SECTIONS = [
  {
    num: '01',
    title: 'Motivation and the Silent Failure Problem',
    summary:
      'In equity research, credit underwriting, and audit review, a refusal is cheap and a confident wrong number is expensive. Standard accuracy benchmarks reward guessing on unanswerable prompts. FinAudit-Benchmark isolates Silent Failure Rate as its primary metric across four disjoint outcomes covering correct answer, correct abstention, false refusal, and silent failure.',
  },
  {
    num: '02',
    title: 'Six-Category Forensic Taxonomy',
    summary:
      'Tasks span six recurring institutional accounting traps covering Restatements and Recasts, Footnote vs. Face Statement, Non-GAAP Bridges, Covenants and Off-Balance-Sheet, Selective Abstention, and Unit and Segment Shifts.',
  },
  {
    num: '03',
    title: 'Cryptographic Provenance and Submission Pinning',
    summary:
      'Every task pins a filing by official registry accession number and by the SHA-256 digest of its complete primary submission file.',
  },
  {
    num: '04',
    title: 'Deterministic Grading, Abstention F1, and Wilson 95% Intervals',
    summary:
      'Grading uses deterministic numeric tolerance checks, explicit abstention verification, and exact citation matching rather than an opaque LLM judge. Every rate is published with its 95% Wilson interval and, for the silent failure rate, an exact upper bound. Under 30 tasks the table does not rank.',
  },
  {
    num: '05',
    title: 'Tiered-Routing Cost-Safety Frontier',
    summary:
      'Production financial pipelines separate cheap document extraction from frontier audit reasoning. Every run logs token cost per 1,000 tasks alongside Silent Failure Rate to map the Cost-Safety Pareto Frontier across full-context frontier, open-weight, and tiered-routed architectures.',
  },
  {
    num: '06',
    title: 'Public Global Corpus and Sealed Held-Out Set',
    summary:
      'Release v0.9.0 comprises a 12-task audited core with 13 live model runs, a 76-task public global corpus spanning 15 jurisdictions and 4 accounting standards, and a 20-task Adversarial Forensic Slice over full filings. Twenty-four held-out targets remain sealed offline for contamination-resistant evaluation.',
  },
  {
    num: '07',
    title: 'Audit Trail and Errata Ledger',
    summary:
      'Every revision and withdrawal is logged permanently in data/withdrawal.json as part of the benchmark governance record. Three early pilot runs covering six tasks were withdrawn on 24 December 2026 after cryptographic pin verification caught a filing mismatch, and all published v0.9.0 tasks pass deterministic pin and grading checks.',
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
            Language models are entering equity research, credit underwriting, and audit review. In those workflows, a refusal is cheap and a confident wrong number is expensive.
            This summary outlines the six-category forensic taxonomy, SHA-256 submission pinning across global registries, deterministic grading with Wilson 95% intervals, tiered-routing cost accounting, the 20-task Adversarial Forensic Slice, and permanent errata governance.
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
