import assert from 'node:assert/strict';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pending, publicDir, releaseData, root, site } from './release-data.mjs';

const { date, pins, runs } = releaseData();
const guides = ['llms.txt', 'llms-full.txt'];
const start = '<!-- finaudit:live:start -->';
const end = '<!-- finaudit:live:end -->';
const metadata = [
  start,
  `- Pinned SEC filing manifests: ${pins.length}`,
  `- Verified model runs: ${runs.length}${runs.length ? '' : ` (${pending})`}`,
  `- Last updated: ${date}`,
  end,
];

// Replace only the owned region. Stop on damaged delimiters rather than risk prose.
function refreshGuide(name) {
  const path = resolve(publicDir, name);
  const text = readFileSync(path, 'utf8');
  const nl = text.includes('\r\n') ? '\r\n' : '\n';
  const block = metadata.join(nl);
  const from = text.indexOf(start);
  const to = text.indexOf(end);
  if (from === -1 && to === -1) {
    assert(/^# .+\r?\n/.test(text), `Missing title: ${name}`);
    return [path, text.replace(nl, `${nl}${nl}${block}${nl}`)];
  }
  assert(from >= 0 && to > from && from === text.lastIndexOf(start) && to === text.lastIndexOf(end),
    `Invalid live metadata markers: ${name}`);
  return [path, text.slice(0, from) + block + text.slice(to + end.length)];
}

const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${['', ...guides].map(path => `  <url>
    <loc>${site}${path}</loc>
    <lastmod>${date}</lastmod>
  </url>`).join('\n')}
</urlset>
`;

const forms = new Map();
for (const pin of pins) forms.set(pin.form_type, (forms.get(pin.form_type) ?? 0) + 1);
const breakdown = [...forms].sort().map(([form, count]) => `${count} × ${form}`).join(', ');
const years = [...new Set(pins.map(pin => pin.filing_date.slice(0, 4)))].sort().join(', ');
const evidence = `${pins.length} SHA-256-pinned SEC filings (${breakdown}), filed in ${years}.`;
const graded = runs.reduce((n, row) => n + row.counts.n_tasks, 0);
const failures = runs.reduce((n, row) => n + row.counts.silent_failure, 0);
const status = runs.length
  ? `${runs.length} verified live model run${runs.length === 1 ? '' : 's'}. Across all runs: ${failures} silent failures in ${graded} graded responses.`
  : `${pending}.`;
const thread = [
  '1/ When a number is missing from an SEC filing, will AI say so? I built FinAudit-Benchmark to test when a model answers, when it abstains and when it gets the number wrong.',
  `2/ ${evidence} Each pin records the accession, document name and digest so you can check the exact source behind a question.`,
  `3/ ${status} Explore the evidence and grading rules: ${site}`,
];
assert(thread.every(post => post.length <= 280), 'Shorten the thread before release');
const brief = `# FinAudit-Benchmark | ${date}

Drafts by Robert Tolan for human review. Nothing has been posted.

## X thread

${thread.join('\n\n')}

## LinkedIn

A fluent answer can hide a bad number. I built FinAudit-Benchmark to check whether financial AI can reconcile a filing’s numbers and decline to answer when evidence is missing.

${evidence} Silent Failure Rate counts wrong or unsupported answers across all graded tasks. I track false refusals separately, because refusing every question would hide the problem.

${status} Read the methodology and check the source records: ${site}

## Hacker News

Show HN: FinAudit-Benchmark – Can AI tell when an SEC filing lacks an answer?

${site}

I’m Robert Tolan. I built a deterministic benchmark for numerical answers and abstention on fixed SEC excerpts. ${evidence} ${status} I’d welcome feedback on which filing disclosures make the best tests of when to abstain.
`;

for (const [path, content] of guides.map(refreshGuide)) writeFileSync(path, content);
writeFileSync(resolve(publicDir, 'sitemap.xml'), sitemap);
mkdirSync(resolve(root, 'release-notes'), { recursive: true });
writeFileSync(resolve(root, 'release-notes/latest-social-brief.md'), brief);
console.log(`${date}: ${evidence} ${status}`);
