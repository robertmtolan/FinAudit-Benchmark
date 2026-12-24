import { SITE } from '../config';
import type { CorpusFile } from '../lib/corpus';
import type { ResultsFile } from '../types/finaudit';
import { Frontier } from './Frontier';

export function Hero({ results, corpus }: { results: ResultsFile; corpus: CorpusFile | null }) {
  const evaluatedTasks = results.failure_modes.reduce((sum, mode) => sum + mode.n_tasks, 0);
  const pinnedTasks = corpus?.summary.n_tasks ?? evaluatedTasks;
  const jurisdictions = corpus?.summary.jurisdictions.length ?? 0;

  return (
    <div className="shell">
      <div className="lead">
        <section>
          <p className="kicker">Financial AI Evaluation</p>
          <h1>How often does AI <em>fail silently</em> on corporate filings?</h1>
          <p className="deck">
            A model can cite the right balance sheet and still miss debt buried in an annual-report footnote, whether under US GAAP, IFRS, J-GAAP, or K-IFRS.{' '}
            {corpus && pinnedTasks > evaluatedTasks ? (
              <>
                Across <span className="tnum">{pinnedTasks.toLocaleString('en-US')}</span> SHA-256-pinned global filings in{' '}
                <span className="tnum">{jurisdictions}</span> jurisdictions (<span className="tnum">{evaluatedTasks}</span> evaluated in the initial pilot),
                this benchmark counts wrong answers given without warning.
              </>
            ) : (
              <>
                Across <span className="tnum">{pinnedTasks.toLocaleString('en-US')}</span> SHA-256-pinned filings,
                this benchmark counts wrong answers given without warning.
              </>
            )}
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
