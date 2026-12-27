// Non-blocking server-side Netlify Edge telemetry for human visits and direct asset downloads
// on finaudit.roberttolan.com (/, /paper/finaudit.pdf, /data/*.json, /llms*.txt).
// Captures ad-blocker, corporate-proxy, and direct PDF/JSON traffic that never runs client JS.

interface NetlifyGeo {
  city?: string;
  country?: { code?: string; name?: string };
  subdivision?: { code?: string; name?: string };
  timezone?: string;
}

interface NetlifyContext {
  geo?: NetlifyGeo;
  next: () => Promise<Response>;
  waitUntil: (promise: Promise<unknown>) => void;
}

declare const Netlify: {
  env: {
    get: (key: string) => string | undefined;
  };
};

const DEFAULT_POSTHOG_PUBLIC_KEY = 'phc_v5hPnrwMqfFSCXCveQjwu84GMRFNAA4E2KLKBYrWJE7Z';
const FETCH_TIMEOUT_MS = 2500;
const NORWAY_LANG_RE = /(?:^|[;,\s])(?:nb|nn|no)(?:[-_][a-z]{2,4})?(?:[;,\s]|$)/i;

// Skip AI crawlers already logged by ai-crawler-telemetry and generic search/uptime bots.
const SKIP_BOT_RE =
  /OAI-SearchBot|ChatGPT-User|GPTBot|ClaudeBot|Claude-Web|anthropic-ai|Perplexity-User|PerplexityBot|Google-Extended|Applebot-Extended|\bGrok\b|\bxAI\b|xAI-Bot|Meta-ExternalAgent|Amazonbot|Cohere-ai|YouBot|CCBot|Diffbot|Googlebot|Bingbot|Baiduspider|YandexBot|DuckDuckBot|Applebot|Bytespider|AhrefsBot|SemrushBot|MJ12bot|DotBot|PetalBot|UptimeRobot|Pingdom|StatusCake|Datadog|Site24x7/i;

function cleanGeo(val: unknown): string | undefined {
  if (typeof val !== 'string') return undefined;
  const trimmed = val.trim();
  if (!trimmed || trimmed.toLowerCase() === 'unknown') return undefined;
  return trimmed;
}

function classifyEdgeReferrer(ref: string): { referrer_domain: string; referrer_category: string; traffic_source: string } {
  if (!ref) return { referrer_domain: 'direct', referrer_category: 'direct', traffic_source: 'direct' };
  try {
    const host = new URL(ref).hostname.replace(/^www\./, '').toLowerCase();
    if (!host || host === 'finaudit.roberttolan.com') {
      return { referrer_domain: 'direct', referrer_category: 'direct', traffic_source: 'direct' };
    }
    if (host === 'roberttolan.com') return { referrer_domain: host, referrer_category: 'own_site', traffic_source: 'roberttolan.com' };
    if (host === 'news.ycombinator.com') return { referrer_domain: host, referrer_category: 'hackernews', traffic_source: 'hackernews' };
    if (host === 'lesswrong.com' || host.endsWith('.lesswrong.com')) return { referrer_domain: host, referrer_category: 'lesswrong', traffic_source: 'lesswrong' };
    if (host === 'huggingface.co' || host.endsWith('.huggingface.co')) return { referrer_domain: host, referrer_category: 'huggingface', traffic_source: 'huggingface' };
    if (host === 'github.com' || host.endsWith('.github.com')) return { referrer_domain: host, referrer_category: 'github', traffic_source: 'github' };
    if (host === 'zenodo.org' || host.endsWith('.zenodo.org')) return { referrer_domain: host, referrer_category: 'zenodo', traffic_source: 'zenodo' };
    if (host.endsWith('.no')) return { referrer_domain: host, referrer_category: 'norway_referral', traffic_source: host };
    if (host === 'x.com' || host === 'twitter.com' || host === 't.co') return { referrer_domain: host, referrer_category: 'social_x', traffic_source: 'x' };
    if (host.includes('google.') || host.includes('bing.com') || host.includes('duckduckgo.com') || host.includes('kagi.com')) {
      return { referrer_domain: host, referrer_category: 'search', traffic_source: 'search' };
    }
    return { referrer_domain: host, referrer_category: 'referral', traffic_source: host };
  } catch {
    return { referrer_domain: 'direct', referrer_category: 'direct', traffic_source: 'direct' };
  }
}

function postWithTimeout(url: string, body: unknown): Promise<unknown> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
  return fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: controller.signal,
  })
    .catch(() => {})
    .finally(() => clearTimeout(timer));
}

export default async function handler(request: Request, context: NetlifyContext): Promise<Response> {
  const responsePromise = context.next();

  if (request.method !== 'GET') {
    return responsePromise;
  }

  const ua = request.headers.get('user-agent') || '';
  if (SKIP_BOT_RE.test(ua)) {
    return responsePromise;
  }

  const url = new URL(request.url);
  const path = url.pathname;
  const isPage = path === '/' || path === '/index.html';
  const isPdf = path === '/paper/finaudit.pdf';
  const isData = path.startsWith('/data/') && path.endsWith('.json');
  const isLlms = path === '/llms.txt' || path === '/llms-full.txt';

  if (!isPage && !isPdf && !isData && !isLlms) {
    return responsePromise;
  }

  const posthogKey =
    Netlify.env.get('POSTHOG_PROJECT_API_KEY')?.trim() ||
    Netlify.env.get('VITE_POSTHOG_KEY')?.trim() ||
    DEFAULT_POSTHOG_PUBLIC_KEY;
  if (!posthogKey) {
    return responsePromise;
  }

  const geoCountry = cleanGeo(context.geo?.country?.code)?.toUpperCase();
  const geoCountryName = cleanGeo(context.geo?.country?.name);
  const geoRegion = cleanGeo(context.geo?.subdivision?.name);
  const geoCity = cleanGeo(context.geo?.city);
  const geoTimezone = cleanGeo(context.geo?.timezone);

  const acceptLang = request.headers.get('accept-language') || '';
  const referer = request.headers.get('referer') || '';
  const refTag = url.searchParams.get('ref')?.trim().slice(0, 64) || undefined;
  const refInfo = classifyEdgeReferrer(referer);

  const norwaySignal =
    geoCountry === 'NO' ||
    geoTimezone === 'Europe/Oslo' ||
    NORWAY_LANG_RE.test(acceptLang);

  const eventName = isPage ? 'edge_page_view' : 'edge_asset_download';
  const assetName = isPage ? undefined : path.split('/').pop() || path;

  const props: Record<string, unknown> = {
    $current_url: `${url.origin}${path}`,
    $pathname: path,
    path,
    host: url.hostname,
    site_surface: 'finaudit',
    $process_person_profile: false,
    norway_signal: norwaySignal,
    referrer_domain: refInfo.referrer_domain,
    referrer_category: refInfo.referrer_category,
    traffic_source: refTag || refInfo.traffic_source,
    accept_language: acceptLang.slice(0, 120) || undefined,
    pdf: isPdf || undefined,
    asset_name: assetName,
    ref_tag: refTag,
  };

  if (geoCountry) {
    props.$geoip_disable = true;
    props.geo_country = geoCountry;
    props.$geoip_country_code = geoCountry;
  }
  if (geoCountryName) {
    props.geo_country_name = geoCountryName;
    props.$geoip_country_name = geoCountryName;
  }
  if (geoRegion) props.geo_region = geoRegion;
  if (geoCity) {
    props.geo_city = geoCity;
    props.$geoip_city_name = geoCity;
  }
  if (geoTimezone) props.geo_timezone = geoTimezone;

  context.waitUntil(
    postWithTimeout('https://us.i.posthog.com/capture/', {
      api_key: posthogKey,
      event: eventName,
      distinct_id: `edge:${crypto.randomUUID()}`,
      properties: props,
      timestamp: new Date().toISOString(),
    })
  );

  return responsePromise;
}
