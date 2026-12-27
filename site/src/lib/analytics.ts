// Privacy-respecting first-party PostHog (/ingest) + GA4 instrumentation
// for finaudit.roberttolan.com. Supports session-scoped stitching, VPN-resilient
// Norway detection, ?ref= attribution, cross-domain linking with roberttolan.com,
// AI/research referrer attribution, and benchmark conversion & interaction events.

declare global {
  interface Window {
    dataLayer?: unknown[];
    gtag?: (...args: unknown[]) => void;
    __faGa4Initialized?: boolean;
  }
}

export const DEFAULT_GA4_MEASUREMENT_ID = 'G-XGRVMPLY74';
export const CROSS_DOMAIN_HOSTS = [
  'roberttolan.com',
  'www.roberttolan.com',
  'finaudit.roberttolan.com',
] as const;

export interface Ga4Dimensions {
  site_surface: 'finaudit';
  visitor_tz: string;
  visitor_tz_region: string;
  visitor_lang: string;
  visitor_langs: string;
  ai_referrer: string;
  referrer_category: string;
  referrer_domain: string;
  traffic_source: string;
  ref_tag?: string;
  norway_signal: boolean;
  viewport_class: 'mobile' | 'tablet' | 'desktop' | 'wide';
}

const SESSION_ID_KEY = 'fa_session_id_v1';
const REF_TAG_KEY = 'fa_ref_tag_v1';
const NORWAY_LANG_RE = /^(?:nb|nn|no)(?:[-_][a-z]{2,4})?$/i;

let activeGaId = '';
let activePostHogEnabled = false;
let delegatedBound = false;
let memorySessionId = '';
let memoryRefTag = '';

export function detectNorwaySignal(tz: string, langs: readonly string[]): boolean {
  if (tz === 'Europe/Oslo') return true;
  for (const lang of langs) {
    if (NORWAY_LANG_RE.test(String(lang || '').trim())) return true;
  }
  return false;
}

export function getOrCreateSessionId(): string {
  try {
    if (typeof sessionStorage !== 'undefined') {
      const existing = sessionStorage.getItem(SESSION_ID_KEY);
      if (existing) return existing;
    }
  } catch {
    // Ignore restricted storage
  }
  if (memorySessionId) return memorySessionId;
  const uuid =
    typeof globalThis.crypto?.randomUUID === 'function'
      ? globalThis.crypto.randomUUID().replace(/-/g, '').slice(0, 24)
      : `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`;
  const sid = `session:${uuid}`;
  memorySessionId = sid;
  try {
    if (typeof sessionStorage !== 'undefined') {
      sessionStorage.setItem(SESSION_ID_KEY, sid);
    }
  } catch {
    // Ignore restricted storage
  }
  return sid;
}

export function captureAndStripRefTag(): string {
  let tag = '';
  try {
    if (typeof location !== 'undefined' && location.search) {
      const params = new URLSearchParams(location.search);
      const raw = params.get('ref')?.trim();
      if (raw) {
        tag = raw.slice(0, 64);
        params.delete('ref');
        if (typeof history !== 'undefined' && typeof history.replaceState === 'function') {
          const qs = params.toString();
          const cleanUrl = `${location.pathname}${qs ? `?${qs}` : ''}${location.hash || ''}`;
          history.replaceState(history.state, '', cleanUrl);
        }
      }
    }
  } catch {
    // Ignore malformed URL or restricted history
  }

  if (tag) {
    memoryRefTag = tag;
    try {
      if (typeof sessionStorage !== 'undefined') {
        sessionStorage.setItem(REF_TAG_KEY, tag);
      }
    } catch {
      // Ignore restricted storage
    }
    return tag;
  }

  try {
    if (typeof sessionStorage !== 'undefined') {
      const stored = sessionStorage.getItem(REF_TAG_KEY);
      if (stored) return stored;
    }
  } catch {
    // Ignore restricted storage
  }
  return memoryRefTag;
}

export function classifyReferrerDetailed(ref: string): {
  ai_referrer: string;
  referrer_category: string;
  referrer_domain: string;
} {
  if (!ref) {
    return { ai_referrer: 'none', referrer_category: 'direct', referrer_domain: 'direct' };
  }
  try {
    const host = new URL(ref).hostname.replace(/^www\./, '').toLowerCase();
    if (!host || host === 'finaudit.roberttolan.com') {
      return { ai_referrer: 'none', referrer_category: 'direct', referrer_domain: 'direct' };
    }
    if (host === 'roberttolan.com') {
      return { ai_referrer: 'none', referrer_category: 'own_site', referrer_domain: host };
    }
    if (host.includes('chatgpt.com') || host.includes('chat.openai.com') || host.includes('openai.com')) {
      return { ai_referrer: 'chatgpt', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host.includes('claude.ai') || host.includes('anthropic.com')) {
      return { ai_referrer: 'claude', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host.includes('perplexity.ai')) {
      return { ai_referrer: 'perplexity', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host.includes('grok.com') || host.includes('x.ai')) {
      return { ai_referrer: 'grok', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host.includes('gemini.google.com') || host.includes('bard.google.com')) {
      return { ai_referrer: 'gemini', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host.includes('copilot.microsoft.com')) {
      return { ai_referrer: 'copilot', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host.includes('phind.com')) {
      return { ai_referrer: 'phind', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host === 'you.com' || host.endsWith('.you.com')) {
      return { ai_referrer: 'you', referrer_category: 'ai_assistant', referrer_domain: host };
    }
    if (host === 'x.com' || host === 'twitter.com' || host === 't.co') {
      return { ai_referrer: 'none', referrer_category: 'social_x', referrer_domain: host };
    }
    if (host === 'news.ycombinator.com') {
      return { ai_referrer: 'none', referrer_category: 'hackernews', referrer_domain: host };
    }
    if (host === 'lesswrong.com' || host.endsWith('.lesswrong.com')) {
      return { ai_referrer: 'none', referrer_category: 'lesswrong', referrer_domain: host };
    }
    if (host === 'huggingface.co' || host.endsWith('.huggingface.co')) {
      return { ai_referrer: 'none', referrer_category: 'huggingface', referrer_domain: host };
    }
    if (host === 'github.com' || host.endsWith('.github.com')) {
      return { ai_referrer: 'none', referrer_category: 'github', referrer_domain: host };
    }
    if (host === 'zenodo.org' || host.endsWith('.zenodo.org')) {
      return { ai_referrer: 'none', referrer_category: 'zenodo', referrer_domain: host };
    }
    if (host.endsWith('.no')) {
      return { ai_referrer: 'none', referrer_category: 'norway_referral', referrer_domain: host };
    }
    if (host.includes('substack.com')) {
      return { ai_referrer: 'none', referrer_category: 'substack', referrer_domain: host };
    }
    if (
      host.includes('arxiv.org') ||
      host.includes('scholar.google.') ||
      host.includes('semanticscholar.org') ||
      host.includes('ssrn.com') ||
      host.endsWith('.edu') ||
      host.endsWith('.ac.uk')
    ) {
      return { ai_referrer: 'none', referrer_category: 'academic_arxiv', referrer_domain: host };
    }
    if (
      host.includes('bloomberg.com') ||
      host.includes('ft.com') ||
      host.includes('economist.com') ||
      host.includes('wsj.com') ||
      host.includes('imf.org') ||
      host.includes('bis.org') ||
      host.includes('sec.gov') ||
      host.includes('linkedin.com') ||
      host === 'lnkd.in'
    ) {
      return { ai_referrer: 'none', referrer_category: 'institutional', referrer_domain: host };
    }
    if (
      host.includes('google.') ||
      host.includes('bing.com') ||
      host.includes('duckduckgo.com') ||
      host.includes('kagi.com') ||
      host.includes('search.brave.com')
    ) {
      return { ai_referrer: 'none', referrer_category: 'search', referrer_domain: host };
    }
    return { ai_referrer: 'none', referrer_category: 'referral', referrer_domain: host };
  } catch {
    return { ai_referrer: 'none', referrer_category: 'direct', referrer_domain: 'unknown' };
  }
}

function getViewportClass(): 'mobile' | 'tablet' | 'desktop' | 'wide' {
  const w = typeof window !== 'undefined' ? window.innerWidth : 1280;
  if (w < 640) return 'mobile';
  if (w < 1024) return 'tablet';
  if (w < 1536) return 'desktop';
  return 'wide';
}

export function getGa4Dimensions(): Ga4Dimensions {
  let visitorTz = 'unknown';
  try {
    visitorTz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'unknown';
  } catch {
    visitorTz = 'unknown';
  }
  const visitorTzRegion = visitorTz.includes('/') ? visitorTz.split('/')[0]! : 'unknown';
  const rawLang = (typeof navigator !== 'undefined' && navigator.language ? navigator.language : '')
    .trim()
    .toLowerCase();
  const visitorLang = rawLang || 'unknown';
  const rawLangList =
    typeof navigator !== 'undefined' && Array.isArray(navigator.languages) && navigator.languages.length > 0
      ? navigator.languages
      : rawLang
        ? [rawLang]
        : [];
  const normalizedLangs = rawLangList.map((l) => String(l || '').trim().toLowerCase()).filter(Boolean);
  const visitorLangs = normalizedLangs.slice(0, 4).join(',') || visitorLang;

  const { ai_referrer, referrer_category, referrer_domain } = classifyReferrerDetailed(
    typeof document !== 'undefined' ? document.referrer : ''
  );

  const refTag = captureAndStripRefTag();
  const utm = captureUtmParams();
  const trafficSource =
    utm.utm_source ||
    refTag ||
    (referrer_category !== 'direct' ? referrer_domain : 'direct');

  return {
    site_surface: 'finaudit',
    visitor_tz: visitorTz,
    visitor_tz_region: visitorTzRegion,
    visitor_lang: visitorLang,
    visitor_langs: visitorLangs,
    ai_referrer,
    referrer_category,
    referrer_domain,
    traffic_source: trafficSource,
    ...(refTag ? { ref_tag: refTag } : {}),
    norway_signal: detectNorwaySignal(visitorTz, normalizedLangs),
    viewport_class: getViewportClass(),
  };
}

function captureUtmParams(): Record<string, string> {
  const utm: Record<string, string> = {};
  if (typeof location === 'undefined') return utm;
  try {
    const params = new URLSearchParams(location.search);
    for (const k of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content']) {
      const v = params.get(k);
      if (v) utm[k] = v.slice(0, 100);
    }
  } catch {
    // Ignore malformed query
  }
  return utm;
}

function sanitizeParams(params: Record<string, unknown>): Record<string, string | number | boolean> {
  const clean: Record<string, string | number | boolean> = {};
  for (const [k, v] of Object.entries(params)) {
    if (v === undefined || v === null) continue;
    if (typeof v === 'string') clean[k] = v.slice(0, 180);
    else if (typeof v === 'number' && Number.isFinite(v)) clean[k] = v;
    else if (typeof v === 'boolean') clean[k] = v;
  }
  return clean;
}

function resolveGa4MeasurementId(): string {
  if (typeof window === 'undefined' || typeof document === 'undefined') return '';

  const envId = import.meta.env.VITE_GA_MEASUREMENT_ID?.trim() || '';
  if (envId.toLowerCase() === 'off' || envId.toLowerCase() === 'false') return '';
  if (envId) return envId;

  const host = (typeof location !== 'undefined' ? location.hostname : '').toLowerCase();
  if (host === 'finaudit.roberttolan.com' || host.endsWith('.roberttolan.com')) {
    return DEFAULT_GA4_MEASUREMENT_ID;
  }
  return '';
}

function shouldEnableFirstPartyPostHog(): boolean {
  const envKey = import.meta.env.VITE_POSTHOG_KEY?.trim() || '';
  if (envKey.toLowerCase() === 'off' || envKey.toLowerCase() === 'false') return false;
  if (envKey) return true;

  const host = (typeof location !== 'undefined' ? location.hostname : '').toLowerCase();
  return host === 'finaudit.roberttolan.com' || host.endsWith('.roberttolan.com');
}

function sendPostHogEvent(event: string, properties: Record<string, unknown> = {}): void {
  if (!activePostHogEnabled || typeof fetch !== 'function') return;
  const dims = getGa4Dimensions();
  const utm = captureUtmParams();
  const pathname = typeof location !== 'undefined' ? location.pathname || '/' : '/';
  const currentUrl = typeof location !== 'undefined' ? location.origin + pathname : '';

  const payload = JSON.stringify({
    event,
    distinct_id: getOrCreateSessionId(),
    properties: sanitizeParams({
      $current_url: currentUrl,
      $pathname: pathname,
      landing_path: pathname,
      $process_person_profile: false,
      ...dims,
      ...utm,
      ...properties,
    }),
  });

  try {
    if (typeof navigator !== 'undefined' && typeof navigator.sendBeacon === 'function') {
      const blob = new Blob([payload], { type: 'application/json' });
      if (navigator.sendBeacon('/ingest', blob)) return;
    }
    void fetch('/ingest', {
      method: 'POST',
      credentials: 'omit',
      mode: 'same-origin',
      redirect: 'error',
      referrerPolicy: 'no-referrer',
      headers: { 'Content-Type': 'application/json' },
      body: payload,
      keepalive: true,
    }).catch(() => {});
  } catch {
    // Never impact UX
  }
}

export function trackGa4Event(eventName: string, properties: Record<string, unknown> = {}): void {
  if (!activeGaId || typeof window === 'undefined' || typeof window.gtag !== 'function') return;
  try {
    const dims = getGa4Dimensions();
    const utm = captureUtmParams();
    window.gtag(
      'event',
      eventName,
      sanitizeParams({
        page_path: typeof location !== 'undefined' ? location.pathname : '/',
        ...dims,
        ...utm,
        ...properties,
      })
    );
  } catch {
    // Never impact UX
  }
}

function emitDualEvent(eventName: string, properties: Record<string, unknown> = {}): void {
  trackGa4Event(eventName, properties);
  sendPostHogEvent(eventName, properties);
}

export function trackLeaderboardSort(sort_column: string, sort_dir: 'asc' | 'desc'): void {
  emitDualEvent('leaderboard_sort', { sort_column, sort_dir });
}

export function trackLeaderboardModelSelect(model_id: string): void {
  emitDualEvent('leaderboard_model_select', { model_id });
}

export function trackTraceExplorerFilter(params: {
  jurisdiction: string;
  accounting_standard: string;
  currency?: string;
  fiscal_year: string;
  failure_mode: string;
  search_used: boolean;
}): void {
  emitDualEvent('trace_explorer_filter', params);
}

export function trackTraceInspect(params: {
  task_id: string;
  model_id: string;
  jurisdiction: string;
  failure_mode: string;
  verdict: string;
}): void {
  emitDualEvent('trace_inspect', params);
}

export function trackReproduceCommandCopy(
  command_type: 'pip' | 'cli_run' | 'inspect_ai' | 'lm_eval' | 'bibtex_cite'
): void {
  emitDualEvent('reproduce_command_copy', { command_type });
}

export function trackDatasetOrSpecDownload(asset_name: string): void {
  emitDualEvent('dataset_or_spec_download', { asset_name });
}

export function trackMethodologyFaqExpand(question_id: string): void {
  emitDualEvent('methodology_faq_expand', { question_id });
}

function classifyAssetHref(rawHref: string): { asset_name: string; category: string; isPdf: boolean } | null {
  const lower = rawHref.toLowerCase();
  if (lower.includes('/paper/finaudit.pdf') || lower.endsWith('.pdf')) {
    return { asset_name: 'finaudit.pdf', category: 'paper', isPdf: true };
  }
  if (lower.includes('results.json')) return { asset_name: 'results.json', category: 'data', isPdf: false };
  if (lower.includes('traces.json')) return { asset_name: 'traces.json', category: 'data', isPdf: false };
  if (lower.includes('corpus.json')) return { asset_name: 'corpus.json', category: 'data', isPdf: false };
  if (lower.includes('step2_twin_pairs.json')) return { asset_name: 'step2_twin_pairs.json', category: 'data', isPdf: false };
  if (lower.includes('adversarial_pilot.json')) return { asset_name: 'adversarial_pilot.json', category: 'data', isPdf: false };
  if (lower.includes('schema.json')) return { asset_name: 'schema.json', category: 'data', isPdf: false };
  if (lower.includes('llms-full.txt')) return { asset_name: 'llms-full.txt', category: 'spec', isPdf: false };
  if (lower.includes('llms.txt')) return { asset_name: 'llms.txt', category: 'spec', isPdf: false };
  return null;
}

function classifyOutboundHref(rawHref: string): { category: string; destination_host: string } | null {
  if (!rawHref.startsWith('http')) return null;
  try {
    const parsed = new URL(rawHref);
    const host = parsed.hostname.replace(/^www\./, '').toLowerCase();
    if (typeof location !== 'undefined' && parsed.origin === location.origin) return null;
    if (host === 'github.com' || host.endsWith('.github.com')) return { category: 'github_repo', destination_host: host };
    if (host === 'huggingface.co' || host.endsWith('.huggingface.co')) return { category: 'huggingface', destination_host: host };
    if (host === 'doi.org' || host === 'zenodo.org' || host.endsWith('.zenodo.org')) return { category: 'zenodo_doi', destination_host: host };
    if (host === 'roberttolan.com') return { category: 'personal_site', destination_host: host };
    return { category: 'external', destination_host: host };
  } catch {
    return null;
  }
}

function bindDelegatedAssetTracking(): void {
  if (delegatedBound || typeof document === 'undefined') return;
  delegatedBound = true;
  document.addEventListener('click', (e) => {
    const anchor = (e.target as Element | null)?.closest<HTMLAnchorElement>('a[href]');
    if (!anchor) return;
    const rawHref = anchor.getAttribute('href') || '';
    const asset = classifyAssetHref(rawHref);
    if (asset) {
      trackDatasetOrSpecDownload(asset.asset_name);
      emitDualEvent('download_click', {
        asset_name: asset.asset_name,
        category: asset.category,
        pdf: asset.isPdf,
      });
      if (asset.isPdf) {
        emitDualEvent('pdf_download', { asset_name: asset.asset_name, category: 'paper', pdf: true });
      }
    }

    const outbound = classifyOutboundHref(rawHref);
    if (outbound) {
      pageOutboundClicks += 1;
      if (outbound.category === 'github_repo') {
        trackDatasetOrSpecDownload('github_repo');
      }
      emitDualEvent('outbound_click', {
        category: outbound.category,
        destination_host: outbound.destination_host,
        destination_url: rawHref.slice(0, 180),
      });
    }
  });
}

// --- Passage-copy tracking (passage_copied) + Reading quality & return cadence (reading_quality) ---

export type CopyType = 'bibtex' | 'table' | 'code' | 'quote' | 'prose';
export type ReadingClass = 'deep_reader' | 'engaged_reader' | 'skimmer' | 'bounce';

interface VisitCadence {
  visit_count: number;
  days_since_first_visit: number;
  is_returning_visitor: boolean;
  visited_domains_count: number;
}

const CADENCE_STORAGE_KEY = 'rt_visit_cadence_v1';
const CADENCE_SESSION_MARK = 'rt_visit_counted_v1';
let pageOutboundClicks = 0;
let engagementBound = false;

export function classifyCopyType(node: Node | null, text: string): CopyType {
  const trimmed = text.trim();
  if (/^@(?:misc|article|inproceedings|book|techreport|dataset)\s*\{/i.test(trimmed)) return 'bibtex';
  const el =
    typeof Element !== 'undefined' && node instanceof Element
      ? node
      : (node as { parentElement?: Element | null } | null)?.parentElement ?? null;
  if (el?.closest?.('#cite, .bibtex, [data-copy-type="bibtex"]')) return 'bibtex';
  if (el?.closest?.('table, thead, tbody, tr, td, th')) return 'table';
  if (el?.closest?.('pre, code')) return 'code';
  if (el?.closest?.('blockquote, q')) return 'quote';
  return 'prose';
}

export function classifyReadingQuality(activeSeconds: number, maxScrollPct: number): ReadingClass {
  if ((activeSeconds >= 45 && maxScrollPct >= 50) || activeSeconds >= 90) return 'deep_reader';
  if (activeSeconds >= 15 && maxScrollPct >= 25) return 'engaged_reader';
  if (maxScrollPct >= 50 && activeSeconds < 15) return 'skimmer';
  return 'bounce';
}

function recordVisitCadence(): VisitCadence {
  const fallback: VisitCadence = {
    visit_count: 1,
    days_since_first_visit: 0,
    is_returning_visitor: false,
    visited_domains_count: 1,
  };
  if (typeof window === 'undefined' || typeof localStorage === 'undefined') return fallback;
  try {
    const now = Date.now();
    const raw = localStorage.getItem(CADENCE_STORAGE_KEY);
    const parsed = raw
      ? (JSON.parse(raw) as { first_ms?: number; count?: number; domains?: string[] })
      : {};
    const firstMs = typeof parsed.first_ms === 'number' && parsed.first_ms > 0 ? parsed.first_ms : now;
    let count = typeof parsed.count === 'number' && parsed.count > 0 ? parsed.count : 0;
    const domains = new Set<string>(Array.isArray(parsed.domains) ? parsed.domains : []);
    const host = (typeof location !== 'undefined' ? location.hostname : '').replace(/^www\./, '').toLowerCase();
    if (host) domains.add(host);
    if (typeof document !== 'undefined' && document.referrer) {
      try {
        const refHost = new URL(document.referrer).hostname.replace(/^www\./, '').toLowerCase();
        if (refHost === 'roberttolan.com' || refHost === 'finaudit.roberttolan.com') {
          domains.add(refHost);
        }
      } catch {
        // Ignore malformed referrer
      }
    }
    if (typeof sessionStorage !== 'undefined' && !sessionStorage.getItem(CADENCE_SESSION_MARK)) {
      count += 1;
      sessionStorage.setItem(CADENCE_SESSION_MARK, '1');
    } else if (count === 0) {
      count = 1;
    }
    localStorage.setItem(
      CADENCE_STORAGE_KEY,
      JSON.stringify({ first_ms: firstMs, count, domains: Array.from(domains) })
    );
    const daysSinceFirst = Math.max(0, Math.floor((now - firstMs) / (1000 * 60 * 60 * 24)));
    return {
      visit_count: count,
      days_since_first_visit: daysSinceFirst,
      is_returning_visitor: count > 1,
      visited_domains_count: Math.max(1, domains.size),
    };
  } catch {
    return fallback;
  }
}

function findNearestHeading(node: Node | null): string {
  if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return '';
  try {
    const headings = Array.from(document.querySelectorAll<HTMLElement>('h1, h2, h3'));
    if (!headings.length) return (document.title || '').slice(0, 100);
    const el = node instanceof Element ? node : node?.parentElement || null;
    if (!el) return (headings[0]?.textContent || document.title || '').trim().replace(/\s+/g, ' ').slice(0, 100);
    let nearest = headings[0];
    for (const h of headings) {
      const pos = h.compareDocumentPosition(el);
      if (pos & Node.DOCUMENT_POSITION_FOLLOWING || h.contains(el)) {
        nearest = h;
      } else {
        break;
      }
    }
    return (nearest?.textContent || document.title || '').trim().replace(/\s+/g, ' ').slice(0, 100);
  } catch {
    return (document.title || '').slice(0, 100);
  }
}

function bindEngagementTrackers(): void {
  if (engagementBound || typeof window === 'undefined' || typeof document === 'undefined') return;
  if (typeof window.addEventListener !== 'function' || typeof document.addEventListener !== 'function') return;
  engagementBound = true;

  const cadence = recordVisitCadence();

  // 1. Passage-copy tracking
  let copiesThisPage = 0;
  let lastCopied = '';
  let lastCopyTs = 0;
  document.addEventListener('copy', () => {
    if (copiesThisPage >= 5) return;
    const active = document.activeElement as HTMLElement | null;
    if (active) {
      const tag = active.tagName?.toLowerCase();
      if (tag === 'input' || tag === 'textarea' || active.isContentEditable) return;
      if (active.getAttribute?.('type')?.toLowerCase() === 'password') return;
    }
    const sel = window.getSelection?.();
    if (!sel || sel.isCollapsed) return;
    const normalized = sel.toString().replace(/\s+/g, ' ').trim();
    if (normalized.length < 12) return;

    const now = Date.now();
    if (normalized === lastCopied && now - lastCopyTs < 2000) return;
    lastCopied = normalized;
    lastCopyTs = now;
    copiesThisPage += 1;

    const words = normalized.split(/\s+/).filter(Boolean).length;
    emitDualEvent('passage_copied', {
      copied_text: normalized.slice(0, 180),
      char_count: normalized.length,
      word_count: words,
      copy_type: classifyCopyType(sel.anchorNode, normalized),
      nearest_heading: findNearestHeading(sel.anchorNode),
      page_path: typeof location !== 'undefined' ? location.pathname : '/',
    });
  });

  // 2. Reading quality & return cadence
  let activeMs = 0;
  let visibleSince = document.visibilityState === 'visible' ? Date.now() : 0;
  let maxScrollPct = 0;
  let emitted = false;
  let lastScrollY = window.scrollY || 0;
  let lastScrollTs = Date.now();
  let velocitySum = 0;
  let velocitySamples = 0;

  const contentRoot = document.querySelector?.<HTMLElement>('main, article') || document.body;
  const pageWordCount = ((contentRoot?.textContent || '').trim().match(/\S+/g) || []).length;

  const updateScroll = () => {
    const docEl = document.documentElement;
    if (!docEl) return;
    const docHeight = docEl.scrollHeight - window.innerHeight;
    const pct = docHeight > 0 ? Math.min(100, Math.max(0, Math.round((window.scrollY / docHeight) * 100))) : 100;
    if (pct > maxScrollPct) maxScrollPct = pct;

    const now = Date.now();
    const dtSec = (now - lastScrollTs) / 1000;
    const dy = Math.abs((window.scrollY || 0) - lastScrollY);
    if (dtSec > 0.05 && dtSec < 5 && dy > 0) {
      velocitySum += dy / dtSec;
      velocitySamples += 1;
    }
    lastScrollY = window.scrollY || 0;
    lastScrollTs = now;
  };

  const flushReadingQuality = () => {
    if (emitted) return;
    updateScroll();
    const extra = visibleSince > 0 ? Date.now() - visibleSince : 0;
    const activeSeconds = Math.round((activeMs + extra) / 1000);
    if (activeSeconds < 3) return;
    emitted = true;

    const readingClass = classifyReadingQuality(activeSeconds, maxScrollPct);
    const wordsRead = Math.round((pageWordCount * Math.max(10, maxScrollPct)) / 100);
    const estimatedWpm = activeSeconds > 0 ? Math.min(2500, Math.round((wordsRead / activeSeconds) * 60)) : 0;
    const avgVelocity = velocitySamples > 0 ? Math.round(velocitySum / velocitySamples) : 0;

    emitDualEvent('reading_quality', {
      reading_class: readingClass,
      active_seconds: activeSeconds,
      max_scroll_pct: maxScrollPct,
      estimated_wpm: estimatedWpm,
      avg_scroll_velocity_px_s: avgVelocity,
      outbound_clicks: pageOutboundClicks,
      visit_count: cadence.visit_count,
      days_since_first_visit: cadence.days_since_first_visit,
      is_returning_visitor: cadence.is_returning_visitor,
      visited_domains_count: cadence.visited_domains_count,
      page_path: typeof location !== 'undefined' ? location.pathname : '/',
    });
  };

  window.addEventListener('scroll', updateScroll, { passive: true });
  window.addEventListener('pagehide', flushReadingQuality);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      visibleSince = Date.now();
    } else {
      if (visibleSince > 0) {
        activeMs += Date.now() - visibleSince;
        visibleSince = 0;
      }
      flushReadingQuality();
    }
  });
}

function initGa4(): void {
  const measurementId = resolveGa4MeasurementId();
  activeGaId = measurementId;
  if (!measurementId) return;

  window.dataLayer = window.dataLayer || [];
  if (typeof window.gtag !== 'function') {
    window.gtag = function gtag(...args: unknown[]) {
      window.dataLayer!.push(args);
    };
  }

  const dims = getGa4Dimensions();
  if (!window.__faGa4Initialized) {
    window.__faGa4Initialized = true;
    const existing = document.querySelector('script[src*="googletagmanager.com/gtag/js"]');
    if (!existing) {
      const script = document.createElement('script');
      script.async = true;
      script.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(measurementId)}`;
      document.head.appendChild(script);
      window.gtag('js', new Date());
    }

    window.gtag('config', measurementId, {
      anonymize_ip: true,
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      send_page_view: false,
      cookie_flags: 'SameSite=Lax;Secure',
      linker: {
        domains: [...CROSS_DOMAIN_HOSTS],
        accept_incoming: true,
      },
    });

    window.gtag('set', 'user_properties', {
      user_ai_referrer: dims.ai_referrer,
      user_referrer_category: dims.referrer_category,
    });
  }

  trackGa4Event('page_view', {
    page_title: typeof document !== 'undefined' ? document.title : 'FinAudit-Benchmark',
    page_location: typeof location !== 'undefined' ? location.origin + location.pathname : '',
  });
}

export function initAnalytics(): void {
  captureAndStripRefTag();
  activePostHogEnabled = shouldEnableFirstPartyPostHog();

  initGa4();
  bindDelegatedAssetTracking();
  bindEngagementTrackers();

  if (!activePostHogEnabled) return;

  sendPostHogEvent('$pageview', {
    page_title: typeof document !== 'undefined' ? document.title : 'FinAudit-Benchmark',
  });
}
