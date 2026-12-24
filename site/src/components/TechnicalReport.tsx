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
      'Tasks span six recurring institutional accounting traps: Restatements and Recasts, Footnote vs. Face Statement, Non-GAAP Bridges, Covenants and Off-Balance-Sheet, Selective Abstention, and Unit and Segment Shifts.',
  },
  {
    num: '03',
    title: 'Cryptographic Provenance and Submission Pinning',
    summary:
      'Every task pins a filing on SEC EDGAR by accession number and by the SHA-256 of its complete submission text file.',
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
    title: 'Public Tasks and Planned Sealed Set',
    summary:
      'The public tasks are published in full: question, key, excerpts and pins. A sealed held-out set is planned for version 1.0; its commitment will be published before any result on the set.',
  },
  {
    num: '07',
    title: 'Pilot Withdrawal and Roadmap to v1.0',
    summary:
      'Three pilot runs were withdrawn on 24 December 2026: their six tasks did not match the pinned filings. 12 tasks are published with a question, a key and excerpts, and pass both checks. 93 further entries are listed as candidates. Version 1.0 will hold 100 public tasks and a sealed set of 24.',
  },
] as const;

export function TechnicalReport() {
  return (
    <section className="shell" id="paper" aria-label="Technical Report">
      <div className="section-bar">
        <h2>Technical summary</h2>
      </div>

      <div className="paper-lead">
        <div>
          <h3 className="font-serif text-2xl font-semibold leading-snug">
            FinAudit-Benchmark: Measuring Silent Failure, Selective Abstention, and Routing Efficiency on Pinned Corporate Filings
          </h3>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            Language models are entering equity research, credit underwriting, and audit review. In those workflows, a refusal is cheap and a confident wrong number is expensive.
            This summary outlines the six-category forensic taxonomy, SHA-256 submission pinning on SEC EDGAR, deterministic grading with Wilson 95% intervals, tiered-routing cost accounting, and the roadmap to version 1.0.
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
