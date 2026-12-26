import { SITE } from '../config';
import type { CorpusFile } from '../lib/corpus';
import type { Step2TwinPairsFile } from '../lib/step2';
import type { ResultsFile } from '../types/finaudit';
import { Frontier } from './Frontier';
import { ExternalIcon } from './ui';

export function Hero({ results, corpus, step2 }: { results: ResultsFile; corpus: CorpusFile | null; step2?: Step2TwinPairsFile | null }) {
  const evaluatedTasks = results.models.length ? results.models[0]!.counts.n_tasks : 0;
  const pinnedEntries = corpus?.summary.n_tasks ?? 0;
  const pinnedFilings = 12;

  return (
    <div className="shell">
      <div className="lead">
        <section>
          <p className="kicker">Financial AI Evaluation</p>
          <h1>How often does AI <em>fail silently</em> on corporate filings?</h1>
          <p className="deck">
            A model can cite the right balance sheet and still miss debt buried in a footnote.{' '}
            This benchmark counts wrong answers given without warning.{' '}
            <span className="tnum">{step2?.models.length ?? 8}</span> models are evaluated on a{' '}
            <span className="tnum">{step2?.n_items ?? 60}</span>-item Twin-Pair Eval across SHA-256-pinned SEC filings, alongside a{' '}
            <span className="tnum">20</span>-task Adversarial Forensic Slice,{' '}
            <span className="tnum">{evaluatedTasks}</span> core tasks across{' '}
            <span className="tnum">{pinnedFilings}</span> filings, and{' '}
            <span className="tnum">{pinnedEntries}</span> pinned global filings below.
          </p>
          <p className="byline">
            By <a href="https://roberttolan.com"><strong>{SITE.author}</strong></a> <span>·</span> {SITE.host}
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-rule pt-3 text-xs font-medium text-pass">
            <a href={SITE.links.paper} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              Paper (PDF) <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.repo} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              GitHub <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.huggingface} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              Hugging Face <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.zenodo} className="inline-flex items-center gap-1 font-mono hover:underline underline-offset-3">
              DOI {SITE.doi} <ExternalIcon width={12} height={12} />
            </a>
          </div>
        </section>
        {(step2?.models.length || results.models.length) ? <Frontier results={results} step2={step2} /> : (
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
