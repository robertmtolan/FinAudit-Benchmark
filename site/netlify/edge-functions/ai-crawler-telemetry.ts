// Non-blocking Netlify Edge Function for server-side AI & research crawler telemetry
// on finaudit.roberttolan.com (/, /llms.txt, /llms-full.txt, /data/results.json, /data/traces.json, etc.).
// Passes through immediately via context.next() and dispatches via context.waitUntil() with a 2.5s timeout.

interface NetlifyGeo {
  country?: { code?: string; name?: string };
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
const DEFAULT_GA4_MEASUREMENT_ID = 'G-XGRVMPLY74';
const FETCH_TIMEOUT_MS = 2500;

const BINARY_ASSET_EXT_RE =
  /\.(?:js|mjs|css|png|jpe?g|webp|gif|svg|ico|woff2?|ttf|eot|map|mp4|webm|mp3|wav)$/i;

const AI_CRAWLERS: ReadonlyArray<{ pattern: RegExp; name: string; org: string }> = [
  { pattern: /OAI-SearchBot/i, name: 'OAI-SearchBot', org: 'OpenAI' },
  { pattern: /ChatGPT-User/i, name: 'ChatGPT-User', org: 'OpenAI' },
  { pattern: /GPTBot/i, name: 'GPTBot', org: 'OpenAI' },
  { pattern: /ClaudeBot/i, name: 'ClaudeBot', org: 'Anthropic' },
  { pattern: /Claude-Web/i, name: 'Claude-Web', org: 'Anthropic' },
  { pattern: /anthropic-ai/i, name: 'anthropic-ai', org: 'Anthropic' },
  { pattern: /Perplexity-User/i, name: 'Perplexity-User', org: 'Perplexity' },
  { pattern: /PerplexityBot/i, name: 'PerplexityBot', org: 'Perplexity' },
  { pattern: /Google-Extended/i, name: 'Google-Extended', org: 'Google' },
  { pattern: /Applebot-Extended/i, name: 'Applebot-Extended', org: 'Apple' },
  { pattern: /\bGrok\b/i, name: 'Grok', org: 'xAI' },
  { pattern: /\bxAI\b|xAI-Bot/i, name: 'xAI', org: 'xAI' },
  { pattern: /Meta-ExternalAgent/i, name: 'Meta-ExternalAgent', org: 'Meta' },
  { pattern: /Amazonbot/i, name: 'Amazonbot', org: 'Amazon' },
  { pattern: /Cohere-ai/i, name: 'Cohere-ai', org: 'Cohere' },
  { pattern: /YouBot/i, name: 'YouBot', org: 'You.com' },
  { pattern: /CCBot/i, name: 'CCBot', org: 'Common Crawl' },
  { pattern: /Diffbot/i, name: 'Diffbot', org: 'Diffbot' },
];

function matchAiCrawler(ua: string): { crawler_name: string; crawler_org: string } | null {
  if (!ua) return null;
  for (const entry of AI_CRAWLERS) {
    if (entry.pattern.test(ua)) {
      return { crawler_name: entry.name, crawler_org: entry.org };
    }
  }
  return null;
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

  const url = new URL(request.url);
  if (BINARY_ASSET_EXT_RE.test(url.pathname)) {
    return responsePromise;
  }

  const ua = request.headers.get('user-agent') || '';
  const crawler = matchAiCrawler(ua);
  if (!crawler) {
    return responsePromise;
  }

  const posthogKey =
    Netlify.env.get('POSTHOG_PROJECT_API_KEY')?.trim() ||
    Netlify.env.get('VITE_POSTHOG_KEY')?.trim() ||
    DEFAULT_POSTHOG_PUBLIC_KEY;
  const gaMeasurementId =
    Netlify.env.get('GA4_MEASUREMENT_ID')?.trim() ||
    Netlify.env.get('VITE_GA_MEASUREMENT_ID')?.trim() ||
    DEFAULT_GA4_MEASUREMENT_ID;
  const gaApiSecret = Netlify.env.get('GA4_API_SECRET')?.trim() || '';

  const lowerPath = url.pathname.toLowerCase();
  const isLlmsTxt = lowerPath === '/llms.txt' || lowerPath === '/llms-full.txt';
  const isDataEndpoint = lowerPath.startsWith('/data/') || lowerPath.endsWith('.json') || lowerPath.endsWith('.xml');
  const country = context.geo?.country?.code || 'unknown';

  const crawlerProps = {
    crawler_name: crawler.crawler_name,
    crawler_org: crawler.crawler_org,
    user_agent: ua.slice(0, 240),
    path: url.pathname,
    host: url.hostname,
    country,
    is_llms_txt: isLlmsTxt,
    is_data_endpoint: isDataEndpoint,
    site_surface: 'finaudit',
  };

  const dispatches: Promise<unknown>[] = [];

  if (posthogKey) {
    dispatches.push(
      postWithTimeout('https://us.i.posthog.com/capture/', {
        api_key: posthogKey,
        event: 'ai_crawler_hit',
        distinct_id: `bot:${crawler.crawler_name}`,
        properties: {
          $current_url: `${url.origin}${url.pathname}`,
          $pathname: url.pathname,
          $process_person_profile: false,
          ...crawlerProps,
        },
        timestamp: new Date().toISOString(),
      })
    );
  }

  if (gaMeasurementId && gaApiSecret) {
    const mpUrl = `https://www.google-analytics.com/mp/collect?measurement_id=${encodeURIComponent(gaMeasurementId)}&api_secret=${encodeURIComponent(gaApiSecret)}`;
    dispatches.push(
      postWithTimeout(mpUrl, {
        client_id: `bot.${crawler.crawler_name}`,
        events: [
          {
            name: 'ai_crawler_hit',
            params: {
              page_location: `${url.origin}${url.pathname}`,
              page_path: url.pathname,
              engagement_time_msec: 1,
              ...crawlerProps,
            },
          },
        ],
      })
    );
  }

  if (dispatches.length > 0) {
    context.waitUntil(Promise.allSettled(dispatches));
  }

  return responsePromise;
}
