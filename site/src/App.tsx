import { useEffect, useState, type ReactNode } from 'react';
import { Archive } from './components/Archive';
import { Hero } from './components/Hero';
import { MethodologyFaq } from './components/MethodologyFaq';
import { Reproduce } from './components/Reproduce';
import { SiteFooter } from './components/SiteFooter';
import { SiteHeader } from './components/SiteHeader';
import { Step2Leaderboard } from './components/Step2Leaderboard';
import { TechnicalReport } from './components/TechnicalReport';
import { SITE } from './config';
import { loadStep2TwinPairs, type Step2TwinPairsFile } from './lib/step2';

type LoadState =
  | { status: 'loading' }
  | { status: 'ready'; step2: Step2TwinPairsFile }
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
    loadStep2TwinPairs().then(
      (step2) => {
        if (cancelled) return;
        setState(step2 ? { status: 'ready', step2 } : { status: 'error', message: `${SITE.data.step2} could not be loaded` });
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
      const target = document.getElementById(location.hash.slice(1));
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
          The site reads <code className="font-mono text-[13px]">{SITE.data.step2}</code>.
        </p>
      </StatusPage>
    );
  }

  const { step2 } = state;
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
        <Hero step2={step2} />
        <Step2Leaderboard step2={step2} />
        <TechnicalReport step2={step2} />
        <MethodologyFaq />
        <Reproduce />
        <Archive />
      </main>
      <SiteFooter />
    </>
  );
}
