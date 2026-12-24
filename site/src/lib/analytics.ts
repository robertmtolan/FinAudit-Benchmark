// One anonymous PostHog pageview per document. No SDK, cookies or persistent ID.
export function initAnalytics() {
  const key = import.meta.env.VITE_POSTHOG_KEY?.trim();
  if (!key || !globalThis.crypto?.randomUUID || navigator.doNotTrack === '1') return;

  void fetch('/ingest/i/v0/e/', {
    method: 'POST',
    credentials: 'omit',
    mode: 'same-origin',
    redirect: 'error',
    referrerPolicy: 'no-referrer',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      api_key: key,
      event: '$pageview',
      distinct_id: crypto.randomUUID(),
      properties: {
        $current_url: location.origin + location.pathname,
        $process_person_profile: false,
        $geoip_disable: true,
      },
    }),
    keepalive: true,
  }).catch(() => {
    // Blocking analytics must not interrupt the benchmark.
  });
}
