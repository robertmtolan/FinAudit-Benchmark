import { execFileSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { inflateSync } from 'node:zlib';
import { afterEach, beforeEach, expect, test } from 'vitest';

let root: string;
const output = (path: string) => join(root, 'site/public', path);
const read = (path: string) => readFileSync(output(path), 'utf8');
const run = (script: string) =>
  execFileSync(process.execPath, [join(root, 'site/scripts', script)], { stdio: 'pipe' });

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), 'finaudit-release-'));
  cpSync('../data/manifests', join(root, 'data/manifests'), { recursive: true });
  cpSync('scripts', join(root, 'site/scripts'), { recursive: true });
  for (const [name, key] of [['results', 'models'], ['traces', 'traces']] as const) {
    const path = `data/${name}.json`;
    cpSync(`public/${path}`, output(path));
    writeFileSync(output(path), JSON.stringify({ ...JSON.parse(read(path)), [key]: [] }));
  }
  cpSync('public/data/step2_twin_pairs.json', output('data/step2_twin_pairs.json'));
  cpSync('../release-notes', join(root, 'release-notes'), { recursive: true });
  for (const guide of ['llms.txt', 'llms-full.txt']) {
    writeFileSync(output(guide), '# FinAudit-Benchmark\r\n\r\nKeep this prose.\r\n');
  }
});

afterEach(() => rmSync(root, { recursive: true, force: true }));

test('an empty live bundle gives repeatable previews but never passes the deploy gate', () => {
  expect(() => run('check-no-fixtures.mjs')).toThrow();
  run('refresh-geo-assets.mjs');
  const original = read('llms.txt');
  run('refresh-geo-assets.mjs');
  expect(read('llms.txt')).toBe(original);
  expect(read('llms-full.txt')).toBe(original);
  expect(original).toContain('- Version: 0.9.3');
  expect(original).toContain('Leaderboard: 8 models');
  expect(original).toContain('Answers in SEC CompanyFacts: 0 of 91');
  expect(original.endsWith('\r\n\r\nKeep this prose.\r\n')).toBe(true);
  expect(read('sitemap.xml').match(/<lastmod>/g)).toHaveLength(4);
  const brief = readFileSync(join(root, 'release-notes/latest-social-brief.md'), 'utf8');
  expect(brief.match(/Pending first verified live model runs/g)).toHaveLength(3);
  expect(brief).not.toContain('%');

  run('generate-og-card.mjs');
  expect(read('og-card.svg')).toContain('0 VERIFIED MODEL RUNS');
  const png = readFileSync(output('og-card.png'));
  expect(png.subarray(0, 8).toString('hex')).toBe('89504e470d0a1a0a');
  expect([png.readUInt32BE(16), png.readUInt32BE(20)]).toEqual([1200, 630]);
  expect(inflateSync(png.subarray(41, 41 + png.readUInt32BE(33))).length).toBe(630 * (1 + 1200 * 3));
});

test('neither generator promotes non-live data or inconsistent pins', () => {
  const original = read('data/results.json');
  const scripts = ['refresh-geo-assets.mjs', 'generate-og-card.mjs'];
  writeFileSync(output('data/results.json'), JSON.stringify({ ...JSON.parse(original), dataset_status: 'draft' }));
  for (const script of scripts) expect(() => run(script)).toThrow();
  writeFileSync(output('data/results.json'), original);
  const index = join(root, 'data/manifests/pilot_index.json');
  const pins = JSON.parse(readFileSync(index, 'utf8'));
  pins.filings[0].byte_length++;
  writeFileSync(index, JSON.stringify(pins));
  for (const script of scripts) expect(() => run(script)).toThrow(/differs from index/);
});
