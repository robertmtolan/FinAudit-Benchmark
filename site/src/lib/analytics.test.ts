import { afterEach, expect, it, vi } from 'vitest';
import {
  classifyCopyType,
  classifyReadingQuality,
  classifyReferrerDetailed,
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

it.each([undefined, '', '   '])('does not initialize telemetry with key %s', (key) => {
  vi.stubEnv('VITE_POSTHOG_KEY', key);
  const randomUUID = vi.fn();
  vi.stubGlobal('crypto', { randomUUID });
  vi.stubGlobal('fetch', vi.fn());
  initAnalytics();
  expect(fetch).not.toHaveBeenCalled();
  expect(randomUUID).not.toHaveBeenCalled();
});

it('sends only a first-party pageview without a query string, trace hash or cookies', () => {
  vi.stubEnv('VITE_POSTHOG_KEY', ' project ');
  vi.stubGlobal('location', new URL('https://finaudit.roberttolan.com/?query#traces'));
  vi.stubGlobal('navigator', { doNotTrack: '0' });
  const send = vi.fn().mockResolvedValue({});
  vi.stubGlobal('fetch', send);
  initAnalytics();
  expect(send).toHaveBeenCalledExactlyOnceWith('/ingest/i/v0/e/', expect.objectContaining({
    credentials: 'omit', mode: 'same-origin', referrerPolicy: 'no-referrer',
  }));
  expect(JSON.parse(send.mock.calls[0]![1].body)).toMatchObject({
    api_key: 'project', event: '$pageview',
    properties: { $current_url: 'https://finaudit.roberttolan.com/', $process_person_profile: false },
  });
});

it('classifies AI assistants, academic, institutional, social and direct referrers', () => {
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
  expect(classifyReferrerDetailed('https://arxiv.org/abs/2501.00001')).toMatchObject({
    ai_referrer: 'none',
    referrer_category: 'academic_arxiv',
  });
  expect(classifyReferrerDetailed('https://www.imf.org/en/')).toMatchObject({
    ai_referrer: 'none',
    referrer_category: 'institutional',
  });
});

it('initializes GA4 with cross-domain linker and emits benchmark custom events', () => {
  const gtag = vi.fn();
  const appendChild = vi.fn();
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

  const events = gtag.mock.calls.filter((c) => c[0] === 'event').map((c) => c[1]);
  expect(events).toEqual([
    'page_view',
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
  expect(classifyCopyType(null, 'Silent Failure Rate measures uncaught errors in primary filings.')).toBe('prose');
});
