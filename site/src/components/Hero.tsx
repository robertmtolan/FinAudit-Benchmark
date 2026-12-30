import { SITE } from '../config';
import type { Step2TwinPairsFile } from '../lib/step2';
import { TwinPairFrontier } from './Frontier';
import { ExternalIcon } from './ui';

export function Hero({ step2 }: { step2: Step2TwinPairsFile }) {
  const corpus = step2.corpus;
  const audit = step2.xbrl_availability_audit;

  return (
    <div className="shell">
      <div className="lead">
        <section>
          <p className="kicker">Financial AI Evaluation</p>
          <h1>How often does AI <em>fail silently</em> on corporate filings?</h1>
          <p className="deck">
            A model can cite the right balance sheet and still miss a number buried in a footnote. This benchmark pairs
            each answerable footnote question with an unanswerable twin on the same SEC filing and counts confident
            wrong answers.{' '}
            {corpus && (
              <>
                The corpus has <span className="tnum">{corpus.n_pairs}</span> twin pairs from{' '}
                <span className="tnum">{corpus.n_unique_ciks}</span> issuers on SHA-256-pinned filings.{' '}
              </>
            )}
            {audit && (
              <>
                <span className="tnum">{audit.in_companyfacts}</span> of the <span className="tnum">{audit.n_answerable}</span>{' '}
                answers are in the SEC CompanyFacts API.{' '}
              </>
            )}
            <span className="tnum">{step2.models.length}</span> models are ranked below on{' '}
            <span className="tnum">{step2.n_items_scored ?? step2.n_items}</span> scored items each.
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
        <TwinPairFrontier step2={step2} />
      </div>
    </div>
  );
}
