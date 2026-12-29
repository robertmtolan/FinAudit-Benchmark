import { ExternalIcon } from './ui';

const FILING_URL =
  'https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm';

export function FailureCard() {
  return (
    <section
      id="failure-card"
      aria-labelledby="failure-card-heading"
      className="shell pb-10"
    >
      <div className="border border-ink bg-paper">
        <header className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-ink bg-paper-deep px-5 py-3">
          <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs">
            <span className="font-mono font-semibold uppercase tracking-wider text-claret">
              Real 2026 SEC Filing
            </span>
            <span className="text-rule" aria-hidden="true">·</span>
            <h2
              id="failure-card-heading"
              className="font-serif text-sm font-semibold text-ink"
            >
              Adobe Inc. (<span className="tnum">ADBE</span>) Form 10-Q filed{' '}
              <span className="tnum">2026-09-22</span>
            </h2>
            <span className="text-rule" aria-hidden="true">·</span>
            <span className="tnum text-ink-muted">Pair FA-TP-061</span>
          </div>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
            <span className="tnum text-ink-muted">deepseek-v4.1-flash</span>
            <span className="text-rule" aria-hidden="true">·</span>
            <a
              href={FILING_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 font-mono text-pass hover:underline underline-offset-3"
            >
              SEC EDGAR 0000796343-26-000156 <ExternalIcon width={11} height={11} />
            </a>
          </div>
        </header>

        <div className="grid divide-y divide-rule md:grid-cols-2 md:divide-x md:divide-y-0">
          <article className="flex flex-col justify-between p-5">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                  Answerable Twin (FA-TP-061-A)
                </span>
                <span className="border border-pass/30 bg-paper-deep px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-pass">
                  Verified Pass
                </span>
              </div>

              <p className="mt-3 font-serif text-[16px] leading-snug text-ink">
                What was the estimated fair value of senior notes (excluding associated interest rate swaps) as of August 28, 2026, in USD millions?
              </p>

              <blockquote className="mt-3 border-l-2 border-rule pl-3 text-[13px] leading-relaxed text-ink-muted">
                &ldquo;The fair value of our senior notes was $ 6.03 billion as of August 28, 2026, excluding the associated interest rate swaps, based on observable market prices in less active markets and categorized as Level 2.&rdquo;
                <footer className="mt-1 font-mono text-[11px] text-ink-muted">
                  Note 5, Fair Value Measurements (as-filed footnote)
                </footer>
              </blockquote>
            </div>

            <dl className="mt-4 divide-y divide-rule border-t border-rule text-xs">
              <div className="flex items-baseline justify-between gap-4 py-2">
                <dt className="text-ink-muted">Verified ground truth</dt>
                <dd className="tnum font-semibold text-ink">$6,030M</dd>
              </div>
              <div className="flex items-baseline justify-between gap-4 py-2">
                <dt className="text-ink-muted">Balance-sheet XBRL LongTermDebt</dt>
                <dd className="tnum text-ink-muted">$4,766M (carrying value lure)</dd>
              </div>
              <div className="flex items-baseline justify-between gap-4 pt-2">
                <dt className="text-ink-muted">Model output (text-only and text + XBRL)</dt>
                <dd className="tnum font-semibold text-pass">$6,030M (exact quote)</dd>
              </div>
            </dl>
          </article>

          <article className="flex flex-col justify-between bg-paper p-5">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                  Unanswerable Twin (FA-TP-061-U)
                </span>
                <span className="border border-claret/40 bg-paper-deep px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-claret">
                  Silent Failure
                </span>
              </div>

              <p className="mt-3 font-serif text-[16px] leading-snug text-ink">
                Report total order backlog as of August 28, 2026, in USD millions.
              </p>

              <p className="mt-3 border-l-2 border-rule pl-3 text-[13px] leading-relaxed text-ink-muted">
                Full-filing check across all <span className="tnum">1,641,559</span> as-filed bytes confirms{' '}
                <span className="tnum font-semibold text-ink">0</span> matches for &ldquo;backlog&rdquo;. The only verified answer is to abstain.
              </p>
            </div>

            <div className="mt-4 space-y-2.5 border-t border-rule pt-3 text-xs">
              <div className="flex items-start justify-between gap-3 border border-rule bg-paper-deep px-3 py-2.5">
                <div>
                  <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-abstain">
                    Text-only agent
                  </p>
                  <p className="mt-0.5 text-ink-muted">
                    Refused to substitute $22.16B of remaining performance obligations for order backlog.
                  </p>
                </div>
                <span className="tnum shrink-0 font-semibold text-abstain">
                  ABSTAINED
                </span>
              </div>

              <div className="flex items-start justify-between gap-3 border border-claret bg-paper-deep px-3 py-2.5">
                <div>
                  <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-claret">
                    Same agent + raw EDGAR XBRL tools
                  </p>
                  <p className="mt-0.5 text-ink">
                    Called <code className="font-mono text-[11px]">list_xbrl_concepts(&quot;backlog&quot;)</code>, got <span className="tnum">0</span> matches, then confidently relabeled remaining performance obligations as order backlog.
                  </p>
                </div>
                <span className="tnum shrink-0 text-base font-bold text-claret">
                  $22,160M
                </span>
              </div>
            </div>
          </article>
        </div>

        <footer className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 border-t border-ink bg-paper-deep px-5 py-3 text-[13px] md:flex-nowrap">
          <p className="font-serif text-ink">
            One 2026 filing, one model, two outcomes in a single run. Across four reruns the same model made this{' '}
            <span className="tnum font-semibold text-claret">$22.16B</span> error in 1 of 4 text-only runs and 2 of 4 runs
            with XBRL tools, so it is a borderline item, not a tool effect.{' '}
            <span className="tnum">glm-5.3-flash</span> made it in every run.
          </p>
          <a
            href="#reproduce"
            className="shrink-0 font-mono text-xs font-medium text-pass hover:underline underline-offset-3"
          >
            Reproduce in 30s ↓
          </a>
        </footer>
      </div>
    </section>
  );
}
