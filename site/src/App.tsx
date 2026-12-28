import { useEffect, useState, type ReactNode } from 'react';
import { AdversarialSlice } from './components/AdversarialSlice';
import { CorpusExplorer } from './components/CorpusExplorer';
import { FailureCard } from './components/FailureCard';
import { Hero } from './components/Hero';
import { Leaderboard } from './components/Leaderboard';
import { MethodologyFaq } from './components/MethodologyFaq';
import { Reproduce } from './components/Reproduce';
import { SiteFooter } from './components/SiteFooter';
import { SiteHeader } from './components/SiteHeader';
import { Step2Leaderboard } from './components/Step2Leaderboard';
import { TechnicalReport } from './components/TechnicalReport';
import { TraceExplorer } from './components/TraceExplorer';
import { SITE } from './config';
import { loadAdversarialPilot, type AdversarialPilotFile } from './lib/adversarial';
import { loadCorpus, type CorpusFile } from './lib/corpus';
import { loadData, type FinAuditData } from './lib/data';
import { loadStep2TwinPairs, type Step2TwinPairsFile } from './lib/step2';

type LoadState =
  | { status: 'loading' }
  | { status: 'ready'; data: FinAuditData; corpus: CorpusFile | null; adversarial: AdversarialPilotFile | null; step2: Step2TwinPairsFile | null }
  | { status: 'error'; message: string };

function StatusPage({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <>
      <SiteHeader />
      <main id="main" className="shell py-24">
        <h1 className="font-serif text-3xl font-semibold">{title}</h1>
        {children}
      </main>
    </>
  );
}

export default function App() {
  const [state, setState] = useState<LoadState>({ status: 'loading' });

  useEffect(() => {
    let cancelled = false;
    Promise.all([loadData(), loadCorpus(), loadAdversarialPilot(), loadStep2TwinPairs()]).then(
      ([data, corpus, adversarial, step2]) => {
        if (!cancelled) setState({ status: 'ready', data, corpus, adversarial, step2 });
      },
      (error: unknown) => {
        if (!cancelled) setState({ status: 'error', message: error instanceof Error ? error.message : String(error) });
      },
    );
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (state.status !== 'ready') return;
    const navigate = () => {
      const id = location.hash.slice(1);
      const target = document.getElementById(id.startsWith('trace=') ? 'traces' : id);
      if (target instanceof HTMLDetailsElement) target.open = true;
      target?.scrollIntoView();
    };
    navigate();
    window.addEventListener('hashchange', navigate);
    return () => window.removeEventListener('hashchange', navigate);
  }, [state.status]);

  if (state.status === 'loading') {
    return (
      <StatusPage title={SITE.name}>
        <p role="status" className="mt-3 text-ink-muted">
          Loading results…
        </p>
      </StatusPage>
    );
  }

  if (state.status === 'error') {
    return (
      <StatusPage title="The leaderboard data could not be loaded">
        <p role="alert" className="mt-4 max-w-2xl border border-claret/30 bg-claret-tint px-4 py-3 font-mono text-sm text-claret">
          {state.message}
        </p>
        <p className="mt-4 max-w-2xl text-ink-soft">
          The site reads <code className="font-mono text-[13px]">{SITE.data.results}</code> and{' '}
          <code className="font-mono text-[13px]">{SITE.data.traces}</code>. Run{' '}
          <code className="font-mono text-[13px]">npm run validate:data</code> in <code className="font-mono text-[13px]">site/</code>{' '}
          to check both files against the schema.
        </p>
      </StatusPage>
    );
  }

  const { results, traces } = state.data;
  const { corpus, adversarial, step2 } = state;
  return (
    <>
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-30 focus:bg-ink focus:px-3 focus:py-2 focus:text-paper"
      >
        Skip to content
      </a>
      <SiteHeader />
      <main id="main">
        <Hero results={results} corpus={corpus} step2={step2} />
        <FailureCard />
        {step2 && <Step2Leaderboard step2={step2} />}
        {adversarial && <AdversarialSlice pilot={adversarial} />}
        {results.models.length ? (
          <>
            <Leaderboard results={results} traces={traces} />
            {corpus && <CorpusExplorer corpus={corpus} />}
            <TraceExplorer results={results} traces={traces} />
          </>
        ) : (
          <>
            <section id="leaderboard" className="shell">
              <div className="section-bar" id="frontier">
                <h2 id="traces">Leaderboard &amp; audit traces</h2>
                <a className="action" href="#submit">Submit a measured run ↓</a>
              </div>
              <p className="deck">No verified runs have been published yet. The cost–safety chart and audit traces will appear with the first run.</p>
            </section>
            {corpus && <CorpusExplorer corpus={corpus} />}
          </>
        )}
        <TechnicalReport />
        <MethodologyFaq />
        <Reproduce />
      </main>
      <SiteFooter results={results} />
    </>
  );
}
