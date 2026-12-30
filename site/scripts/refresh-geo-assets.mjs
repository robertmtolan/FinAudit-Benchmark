import assert from 'node:assert/strict';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pending, publicDir, releaseData, root, site } from './release-data.mjs';

const { date: pinDate, pins, runs } = releaseData();
// Twin-pair release facts, copied into step2_twin_pairs.json from the repo artefacts.
const step2 = JSON.parse(readFileSync(resolve(publicDir, 'data/step2_twin_pairs.json'), 'utf8'));
const version = step2.benchmark_version;
assert.match(version, /^\d+\.\d+\.\d+$/, 'step2_twin_pairs.json needs benchmark_version');
const notesPath = resolve(root, `release-notes/v${version}.md`);
function parseReleaseDate(text) {
  const heading = text.split('\n')[0];
  const iso = text.match(/\((\d{4}-\d{2}-\d{2})\)/)?.[1];
  if (iso) return iso;
  const named = heading.match(/\(([A-Z][a-z]+) (\d{1,2}), (\d{4})\)/);
  if (!named) return undefined;
  const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const month = months.indexOf(named[1]);
  if (month < 0) return undefined;
  return named[3] + '-' + String(month + 1).padStart(2, '0') + '-' + named[2].padStart(2, '0');
}
const releaseDate = existsSync(notesPath) ? parseReleaseDate(readFileSync(notesPath, 'utf8')) : undefined;
const date = [pinDate, releaseDate].filter(Boolean).sort().at(-1);
const guides = ['llms.txt', 'llms-full.txt'];
const start = '<!-- finaudit:live:start -->';
const end = '<!-- finaudit:live:end -->';

const jurisdictions = [...new Set(pins.map((pin) => pin.jurisdiction ?? 'US'))].sort();
const reportYears = [...new Set(
  pins.map((pin) => Number((pin.report_date ?? pin.period_of_report ?? pin.filing_date).slice(0, 4))).filter(Number.isFinite),
)].sort((a, b) => a - b);
const yearSpan = reportYears.length > 1
  ? `FY${reportYears[0]}–FY${reportYears.at(-1)}`
  : (reportYears.length === 1 ? `FY${reportYears[0]}` : 'Year-agnostic');

const { corpus, xbrl_availability_audit: audit, multiseed } = step2;
const metadata = [
  start,
  `- Version: ${version}`,
  `- Twin pairs: ${corpus.n_pairs} (${corpus.n_items} items) from ${corpus.n_unique_ciks} SEC issuers on SHA-256-pinned filings, ${corpus.n_post_cutoff_2026h2} filed in 2026 H2; ${corpus.n_items_scored ?? corpus.n_items} items scored`,
  `- Answers in SEC CompanyFacts: ${audit.in_companyfacts} of ${audit.n_answerable}. Tagged only in the filing's own XBRL: ${audit.filing_xbrl_only}. Untagged: ${audit.untagged}`,
  `- Leaderboard: ${step2.models.length} models, one run each, ${step2.n_pairs} pairs (${step2.n_items_scored ?? step2.n_items} scored items), condition ${step2.condition}`,
  `- Five-draw check: ${multiseed.models.length} models, ${multiseed.conditions.length} tool conditions, ${multiseed.seeds.length} draws (${multiseed.trajectories_total} trajectories)`,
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
${['', 'paper/finaudit.pdf', ...guides].map((path) => `  <url>
    <loc>${site}${path}</loc>
    <lastmod>${date}</lastmod>
  </url>`).join('\n')}
</urlset>
`;

const forms = new Map();
for (const pin of pins) forms.set(pin.form_type, (forms.get(pin.form_type) ?? 0) + 1);
const breakdown = [...forms].sort().map(([form, count]) => `${count} × ${form}`).join(', ');
const filingYears = [...new Set(pins.map((pin) => pin.filing_date.slice(0, 4)))].sort().join(', ');
const evidence = `${pins.length} SHA-256-pinned primary filings (${breakdown}; ${jurisdictions.join(', ')}), filed in ${filingYears} (${yearSpan}).`;
const graded = runs.reduce((n, row) => n + row.counts.n_tasks, 0);
const failures = runs.reduce((n, row) => n + row.counts.silent_failure, 0);
const status = runs.length
  ? `${runs.length} verified live model run${runs.length === 1 ? '' : 's'}. Across all runs: ${failures} silent failures in ${graded} graded responses.`
  : `${pending}.`;
const thread = [
  '1/ When a number is missing from a corporate filing, will AI say so? I built FinAudit-Benchmark — a year-agnostic, global primary-filing eval — to test when models answer, abstain, or fail silently.',
  `2/ ${pins.length} SHA-256-pinned primary filings across ${jurisdictions.length} jurisdictions (${yearSpan}). Each pin records the registry identifier, document name and SHA-256 digest so you can verify the exact source behind every question.`,
  `3/ ${status} Explore the evidence and grading rules: ${site}`,
];
assert(thread.every((post) => post.length <= 280), 'Shorten the thread before release');
const brief = `# FinAudit-Benchmark | ${date}

## X thread

${thread.join('\n\n')}

## LinkedIn

A fluent answer can hide a bad number. I built FinAudit-Benchmark as a year-agnostic, multi-jurisdiction benchmark to check whether financial AI can reconcile primary regulatory filings (US GAAP, IFRS, J-GAAP, K-IFRS) and decline to answer when evidence is missing.

${evidence} Silent Failure Rate counts wrong or unsupported answers across all graded tasks. I track false refusals separately, because refusing every question would hide the problem.

${status} Read the methodology and check the source records: ${site}

## Hacker News

Show HN: FinAudit-Benchmark – Can AI tell when a corporate filing lacks an answer?

${site}

I’m Robert Tolan. I built a deterministic, year-agnostic benchmark for numerical answers and abstention on SHA-256-pinned global primary filings. ${evidence} ${status} I’d welcome feedback on which cross-border filing disclosures make the best tests of when to abstain.
`;

for (const [path, content] of guides.map(refreshGuide)) writeFileSync(path, content);
writeFileSync(resolve(publicDir, 'sitemap.xml'), sitemap);
mkdirSync(resolve(root, 'release-notes'), { recursive: true });
writeFileSync(resolve(root, 'release-notes/latest-social-brief.md'), brief);
console.log(`${date}: ${evidence} ${status}`);
