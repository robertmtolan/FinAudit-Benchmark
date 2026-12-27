import { afterEach, expect, it, vi } from 'vitest';
import {
  captureAndStripRefTag,
  classifyCopyType,
  classifyReadingQuality,
  classifyReferrerDetailed,
  detectNorwaySignal,
  getOrCreateSessionId,
  initAnalytics,
  trackDatasetOrSpecDownload,
  trackLeaderboardModelSelect,
  trackLeaderboardSort,
  trackMethodologyFaqExpand,
  trackReproduceCommandCopy,
  trackTraceExplorerFilter,
  trackTraceInspect,
} from './analytics';

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it.each(['off', 'false'])('does not initialize PostHog telemetry when explicitly disabled (%s)', (key) => {
  vi.stubEnv('VITE_POSTHOG_KEY', key);
  vi.stubGlobal('location', new URL('https://localhost:5173/'));
  vi.stubGlobal('fetch', vi.fn());
  initAnalytics();
  expect(fetch).not.toHaveBeenCalled();
});

it('sends first-party /ingest pageview with session-scoped distinct_id even when DNT=1', () => {
  vi.stubEnv('VITE_POSTHOG_KEY', ' project ');
  vi.stubGlobal('location', new URL('https://finaudit.roberttolan.com/?query=1#traces'));
  vi.stubGlobal('navigator', { doNotTrack: '1', language: 'en-US', languages: ['en-US'] });
  const send = vi.fn().mockResolvedValue({});
  vi.stubGlobal('fetch', send);
  initAnalytics();
  expect(send).toHaveBeenCalledExactlyOnceWith(
    '/ingest',
    expect.objectContaining({
      method: 'POST',
      credentials: 'omit',
      mode: 'same-origin',
      referrerPolicy: 'no-referrer',
    })
  );
  const body = JSON.parse(send.mock.calls[0]![1].body);
  expect(body).toMatchObject({
    event: '$pageview',
    properties: {
      $current_url: 'https://finaudit.roberttolan.com/',
      $process_person_profile: false,
      site_surface: 'finaudit',
    },
  });
  expect(body.distinct_id).toMatch(/^session:/);
  expect(getOrCreateSessionId()).toBe(body.distinct_id);
});

it('captures ?ref= tag into sessionStorage and strips ?ref= from visible URL', () => {
  const store = new Map<string, string>();
  const replaceState = vi.fn();
  vi.stubGlobal('sessionStorage', {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => { store.set(k, v); },
  });
  vi.stubGlobal('location', new URL('https://finaudit.roberttolan.com/?ref=hn&tab=1#traces'));
  vi.stubGlobal('history', { state: null, replaceState });

  expect(captureAndStripRefTag()).toBe('hn');
  expect(store.get('fa_ref_tag_v1')).toBe('hn');
  expect(replaceState).toHaveBeenCalledWith(null, '', '/?tab=1#traces');
});

it('detects VPN-resilient Norway signal from Europe/Oslo timezone or Norwegian language', () => {
  expect(detectNorwaySignal('Europe/Oslo', ['en-US'])).toBe(true);
  expect(detectNorwaySignal('America/New_York', ['nb-NO', 'en-US'])).toBe(true);
  expect(detectNorwaySignal('America/New_York', ['nn'])).toBe(true);
  expect(detectNorwaySignal('America/New_York', ['no'])).toBe(true);
  expect(detectNorwaySignal('America/New_York', ['en-US'])).toBe(false);
});

it('classifies AI assistants, research hubs, Norwegian domains, academic, institutional, social and direct referrers', () => {
  expect(classifyReferrerDetailed('')).toEqual({
    ai_referrer: 'none',
    referrer_category: 'direct',
    referrer_domain: 'direct',
  });
  expect(classifyReferrerDetailed('https://chatgpt.com/c/123')).toMatchObject({
    ai_referrer: 'chatgpt',
    referrer_category: 'ai_assistant',
  });
  expect(classifyReferrerDetailed('https://claude.ai/chat/abc')).toMatchObject({
    ai_referrer: 'claude',
    referrer_category: 'ai_assistant',
  });
  expect(classifyReferrerDetailed('https://www.perplexity.ai/search/foo')).toMatchObject({
    ai_referrer: 'perplexity',
    referrer_category: 'ai_assistant',
  });
  expect(classifyReferrerDetailed('https://www.lesswrong.com/posts/abc')).toMatchObject({
    referrer_category: 'lesswrong',
  });
  expect(classifyReferrerDetailed('https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark')).toMatchObject({
    referrer_category: 'huggingface',
  });
  expect(classifyReferrerDetailed('https://github.com/robertmtolan/FinAudit-Benchmark')).toMatchObject({
    referrer_category: 'github',
  });
  expect(classifyReferrerDetailed('https://zenodo.org/records/25619828')).toMatchObject({
    referrer_category: 'zenodo',
  });
  expect(classifyReferrerDetailed('https://www.dn.no/marked/')).toMatchObject({
    referrer_category: 'norway_referral',
  });
  expect(classifyReferrerDetailed('https://arxiv.org/abs/2501.00001')).toMatchObject({
    ai_referrer: 'none',
    referrer_category: 'academic_arxiv',
  });
  expect(classifyReferrerDetailed('https://www.imf.org/en/')).toMatchObject({
    ai_referrer: 'none',
    referrer_category: 'institutional',
  });
});

it('initializes GA4 with cross-domain linker and emits benchmark custom events to both GA4 and /ingest', () => {
  const gtag = vi.fn();
  const appendChild = vi.fn();
  const send = vi.fn().mockResolvedValue({});
  const mockWin = { dataLayer: [] as unknown[], gtag, innerWidth: 1440, __faGa4Initialized: false };
  const mockDoc = {
    title: 'FinAudit-Benchmark',
    referrer: 'https://perplexity.ai/search?q=finaudit',
    head: { appendChild },
    querySelector: vi.fn().mockReturnValue(null),
    createElement: vi.fn().mockReturnValue({ async: false, src: '' }),
    addEventListener: vi.fn(),
  };

  vi.stubEnv('VITE_GA_MEASUREMENT_ID', 'G-XGRVMPLY74');
  vi.stubEnv('VITE_POSTHOG_KEY', 'phc_test');
  vi.stubGlobal('fetch', send);
  vi.stubGlobal('window', mockWin);
  vi.stubGlobal('document', mockDoc);
  vi.stubGlobal('location', new URL('https://finaudit.roberttolan.com/'));
  vi.stubGlobal('navigator', { doNotTrack: '0', language: 'en-US', languages: ['en-US'] });

  initAnalytics();

  expect(gtag).toHaveBeenCalledWith(
    'config',
    'G-XGRVMPLY74',
    expect.objectContaining({
      anonymize_ip: true,
      allow_google_signals: false,
      send_page_view: false,
      linker: expect.objectContaining({
        domains: ['roberttolan.com', 'www.roberttolan.com', 'finaudit.roberttolan.com'],
        accept_incoming: true,
      }),
    })
  );

  trackLeaderboardSort('sfr', 'asc');
  trackLeaderboardModelSelect('claude-sonnet');
  trackTraceExplorerFilter({
    jurisdiction: 'JP',
    accounting_standard: 'J_GAAP',
    fiscal_year: '2025',
    failure_mode: 'unit_segment_shifts',
    search_used: false,
  });
  trackTraceInspect({
    task_id: 'FA-007',
    model_id: 'claude-sonnet',
    jurisdiction: 'JP',
    failure_mode: 'unit_segment_shifts',
    verdict: 'pass',
  });
  trackReproduceCommandCopy('bibtex_cite');
  trackDatasetOrSpecDownload('results.json');
  trackMethodologyFaqExpand('submit');

  const gaEvents = gtag.mock.calls.filter((c) => c[0] === 'event').map((c) => c[1]);
  expect(gaEvents).toEqual([
    'page_view',
    'leaderboard_sort',
    'leaderboard_model_select',
    'trace_explorer_filter',
    'trace_inspect',
    'reproduce_command_copy',
    'dataset_or_spec_download',
    'methodology_faq_expand',
  ]);

  const phEvents = send.mock.calls.map((c) => JSON.parse(c[1].body).event);
  expect(phEvents).toEqual([
    '$pageview',
    'leaderboard_sort',
    'leaderboard_model_select',
    'trace_explorer_filter',
    'trace_inspect',
    'reproduce_command_copy',
    'dataset_or_spec_download',
    'methodology_faq_expand',
  ]);
});

it('classifies reading quality tiers accurately', () => {
  expect(classifyReadingQuality(95, 20)).toBe('deep_reader');
  expect(classifyReadingQuality(50, 55)).toBe('deep_reader');
  expect(classifyReadingQuality(20, 30)).toBe('engaged_reader');
  expect(classifyReadingQuality(8, 65)).toBe('skimmer');
  expect(classifyReadingQuality(5, 10)).toBe('bounce');
});

it('classifies copied passage types (bibtex vs prose)', () => {
  expect(classifyCopyType(null, '@misc{tolan2026finaudit, title={FinAudit-Benchmark}}')).toBe('bibtex');
  expect(classifyCopyType(null, '@dataset{tolan2026finaudit, title={FinAudit-Benchmark}}')).toBe('bibtex');
  expect(classifyCopyType(null, 'Silent Failure Rate measures uncaught errors in primary filings.')).toBe('prose');
});
