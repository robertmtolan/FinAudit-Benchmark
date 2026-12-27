// First-party cookieless PostHog ingest endpoint for finaudit.roberttolan.com.
// Enriches client beacons server-side with Netlify Edge context.geo and VPN-resilient Norway detection.

interface NetlifyGeo {
  city?: string;
  country?: { code?: string; name?: string };
  subdivision?: { code?: string; name?: string };
  timezone?: string;
}

interface NetlifyContext {
  geo?: NetlifyGeo;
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

function cleanGeo(val: unknown): string | undefined {
  if (typeof val !== 'string') return undefined;
  const trimmed = val.trim();
  if (!trimmed || trimmed.toLowerCase() === 'unknown') return undefined;
  return trimmed;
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
  if (request.method === 'OPTIONS' || request.method === 'HEAD') {
    return new Response(null, { status: 204 });
  }
  if (request.method !== 'POST') {
    return new Response(null, { status: 405 });
  }

  let body: { event?: unknown; distinct_id?: unknown; properties?: Record<string, unknown> } | null = null;
  try {
    body = (await request.json()) as { event?: unknown; distinct_id?: unknown; properties?: Record<string, unknown> };
  } catch {
    return new Response(null, { status: 400 });
  }

  const eventName = typeof body?.event === 'string' ? body.event.trim().slice(0, 80) : '';
  if (!eventName) {
    return new Response(null, { status: 400 });
  }

  const distinctId =
    typeof body?.distinct_id === 'string' && body.distinct_id.trim()
      ? body.distinct_id.trim().slice(0, 120)
      : `session:${crypto.randomUUID()}`;

  const clientProps =
    body?.properties && typeof body.properties === 'object' && !Array.isArray(body.properties)
      ? body.properties
      : {};

  const posthogKey =
    Netlify.env.get('POSTHOG_PROJECT_API_KEY')?.trim() ||
    Netlify.env.get('VITE_POSTHOG_KEY')?.trim() ||
    DEFAULT_POSTHOG_PUBLIC_KEY;

  const geoCountry = cleanGeo(context.geo?.country?.code)?.toUpperCase();
  const geoCountryName = cleanGeo(context.geo?.country?.name);
  const geoRegion = cleanGeo(context.geo?.subdivision?.name);
  const geoCity = cleanGeo(context.geo?.city);
  const geoTimezone = cleanGeo(context.geo?.timezone);

  const acceptLang = request.headers.get('accept-language') || '';
  const clientTz = typeof clientProps.visitor_tz === 'string' ? clientProps.visitor_tz : '';
  const clientLangs = typeof clientProps.visitor_langs === 'string' ? clientProps.visitor_langs : '';
  const norwaySignal =
    clientProps.norway_signal === true ||
    geoCountry === 'NO' ||
    geoTimezone === 'Europe/Oslo' ||
    clientTz === 'Europe/Oslo' ||
    NORWAY_LANG_RE.test(acceptLang) ||
    NORWAY_LANG_RE.test(clientLangs);

  const enrichedProps: Record<string, unknown> = {
    ...clientProps,
    site_surface: 'finaudit',
    $process_person_profile: false,
    norway_signal: norwaySignal,
  };

  // Only disable PostHog GeoIP when Netlify Edge provided a valid country code,
  // so missing edge geo falls back cleanly instead of producing "Unknown".
  if (geoCountry) {
    enrichedProps.$geoip_disable = true;
    enrichedProps.geo_country = geoCountry;
    enrichedProps.$geoip_country_code = geoCountry;
  } else {
    delete enrichedProps.$geoip_disable;
  }
  if (geoCountryName) {
    enrichedProps.geo_country_name = geoCountryName;
    enrichedProps.$geoip_country_name = geoCountryName;
  }
  if (geoRegion) enrichedProps.geo_region = geoRegion;
  if (geoCity) {
    enrichedProps.geo_city = geoCity;
    enrichedProps.$geoip_city_name = geoCity;
  }
  if (geoTimezone) enrichedProps.geo_timezone = geoTimezone;

  if (posthogKey) {
    context.waitUntil(
      postWithTimeout('https://us.i.posthog.com/capture/', {
        api_key: posthogKey,
        event: eventName,
        distinct_id: distinctId,
        properties: enrichedProps,
        timestamp: new Date().toISOString(),
      })
    );
  }

  return new Response(null, {
    status: 204,
    headers: { 'Cache-Control': 'no-store' },
  });
}
