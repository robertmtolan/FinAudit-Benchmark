import { SITE } from '../config';
import type { ResultsFile } from '../types/finaudit';
import { Frontier } from './Frontier';

export function Hero({ results }: { results: ResultsFile }) {
  const tasks = results.failure_modes.reduce((sum, mode) => sum + mode.n_tasks, 0);
  return (
    <div className="shell">
      <div className="lead">
        <section>
          <p className="kicker">Financial AI Evaluation</p>
          <h1>How often does AI <em>fail silently</em> on SEC filings?</h1>
          <p className="deck">
            A model can cite the right balance sheet and still miss debt buried in a 10-K footnote.
            Across <span className="tnum">{tasks.toLocaleString('en-US')}</span> tasks, this benchmark counts wrong answers given without warning.
          </p>
          <p className="byline">
            By <strong>{SITE.author}</strong> <span>·</span> <a href={`https://${SITE.host}`}>{SITE.host}</a>
          </p>
        </section>
        <Frontier results={results} />
      </div>
    </div>
  );
}
