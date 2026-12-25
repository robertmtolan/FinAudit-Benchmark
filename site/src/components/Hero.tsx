import { SITE } from '../config';
import type { CorpusFile } from '../lib/corpus';
import type { ResultsFile } from '../types/finaudit';
import { Frontier } from './Frontier';

export function Hero({ results, corpus }: { results: ResultsFile; corpus: CorpusFile | null }) {
  const evaluatedTasks = results.models.length ? results.models[0]!.counts.n_tasks : 0;
  const candidateEntries = corpus?.summary.n_tasks ?? 0;
  const pinnedFilings = 12;

  return (
    <div className="shell">
      <div className="lead">
        <section>
          <p className="kicker">Financial AI Evaluation</p>
          <h1>How often does AI <em>fail silently</em> on corporate filings?</h1>
          <p className="deck">
            A model can cite the right balance sheet and still miss debt buried in an annual-report footnote.{' '}
            This benchmark counts wrong answers given without warning.{' '}
            <span className="tnum">{evaluatedTasks}</span> verified tasks across{' '}
            <span className="tnum">{pinnedFilings}</span> SHA-256-pinned filings have live model runs, with{' '}
            <span className="tnum">{candidateEntries}</span> candidate entries in the corpus below.
          </p>
          <p className="byline">
            By <a href="https://roberttolan.com"><strong>{SITE.author}</strong></a> <span>·</span> {SITE.host}
          </p>
        </section>
        {results.models.length ? <Frontier results={results} /> : (
          <aside className="plot">
            <h2 className="kicker mb-3">Six failure modes</h2>
            <dl className="divide-y divide-rule">
              {results.failure_modes.map((mode) => (
                <div className="grid gap-1 py-2 sm:grid-cols-[2fr_3fr] sm:gap-4" key={mode.id}>
                  <dt className="text-sm font-semibold">{mode.label}</dt>
                  <dd className="font-serif text-base leading-snug text-ink-muted">{mode.description}</dd>
                </div>
              ))}
            </dl>
          </aside>
        )}
      </div>
    </div>
  );
}
