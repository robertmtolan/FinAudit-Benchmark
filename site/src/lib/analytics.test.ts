import { afterEach, expect, it, vi } from 'vitest';
import { initAnalytics } from './analytics';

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
