import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const siteDir = resolve(here, '..');
const indexPath = resolve(siteDir, 'index.html');
const resultsPath = resolve(siteDir, 'public/data/results.json');
const advPath = resolve(siteDir, 'public/data/adversarial_pilot.json');

const START = '<!-- finaudit:leaderboard:start -->';
const END = '<!-- finaudit:leaderboard:end -->';

function esc(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function pct(value) {
  return `${(Number(value) * 100).toFixed(1)}%`;
}

function usd(value) {
  return `$${Number(value).toFixed(2)}`;
}

function routeLabel(mode) {
  if (mode === 'full_context') return 'Full context';
  if (mode === 'tiered_routed') return 'Tiered routed';
  return String(mode ?? '');
}

const results = JSON.parse(readFileSync(resultsPath, 'utf8'));
const models = (results.models ?? [])
  .filter((m) => !m.is_fixture)
  .sort((a, b) =>
    (a.metrics.silent_failure_rate - b.metrics.silent_failure_rate) ||
    (b.metrics.pass_rate - a.metrics.pass_rate) ||
    (b.metrics.abstention_f1 - a.metrics.abstention_f1) ||
    (b.metrics.citation_precision - a.metrics.citation_precision) ||
    (a.cost_per_1k_tasks_usd - b.cost_per_1k_tasks_usd) ||
    a.display_name.localeCompare(b.display_name),
  );

const trackARows = models.map((m) => {
  const passed = m.counts.correct_pass + m.counts.correct_abstention;
  const n = m.counts.n_tasks;
  const abstDetail = `${pct(m.metrics.abstention_f1)} (${m.counts.correct_abstention}/${m.counts.correct_abstention + m.counts.missed_abstention}, FR ${m.counts.false_refusal})`;
  const citeDetail = `${pct(m.metrics.citation_precision)} (${m.citations.correct}/${m.citations.emitted})`;
  return [
    '              <tr>',
    `<th scope="row">${esc(m.display_name)}</th>`,
    `<td>${esc(m.organization)}</td>`,
    `<td>${esc(routeLabel(m.routing_mode))}</td>`,
    `<td>${esc(pct(m.metrics.pass_rate))} (${passed}/${n})</td>`,
    `<td>${esc(pct(m.metrics.silent_failure_rate))} (${m.counts.silent_failure}/${n})</td>`,
    `<td>${esc(abstDetail)}</td>`,
    `<td>${esc(citeDetail)}</td>`,
    `<td>${esc(usd(m.cost_per_1k_tasks_usd))}</td>`,
    '</tr>',
  ].join('');
});

const sections = [
  `        ${START}`,
  '        <section aria-labelledby="verified-leaderboard-heading">',
  `          <h2 id="verified-leaderboard-heading" class="section-title">Verified model leaderboard (Track A Audited Core, ${models.length} live runs)</h2>`,
  `          <p>Pre-rendered at build time from <code>/data/results.json</code> (schema v${esc(results.schema_version ?? '1.1.0')}, generated ${esc(results.generated_at ?? '')}). Lower Silent Failure Rate is better; Abstention F1 reports selective abstention on unanswerable filings alongside false refusals (FR).</p>`,
  '          <div class="overflow-x-auto">',
  '            <table class="reference-table">',
  '              <thead><tr><th scope="col">Model</th><th scope="col">Lab</th><th scope="col">Route</th><th scope="col">Pass Rate</th><th scope="col">Silent Failure Rate</th><th scope="col">Selective Abstention (F1)</th><th scope="col">Citation Precision</th><th scope="col">$/1k Tasks</th></tr></thead>',
  '              <tbody>',
  ...trackARows,
  '              </tbody>',
  '            </table>',
  '          </div>',
  '        </section>',
];

if (existsSync(advPath)) {
  const adv = JSON.parse(readFileSync(advPath, 'utf8'));
  const advModels = (adv.models ?? []).slice().sort((a, b) =>
    (a.sfr - b.sfr) ||
    (b.accuracy - a.accuracy) ||
    (a.usd_per_1k_tasks - b.usd_per_1k_tasks) ||
    a.display_name.localeCompare(b.display_name),
  );
  if (advModels.length > 0) {
    const advRows = advModels.map((m) => [
      '              <tr>',
      `<th scope="row">${esc(m.display_name)}</th>`,
      `<td>${esc(m.arm_label ?? m.arm ?? '')}</td>`,
      `<td>${m.correct}/${m.n} (${esc(pct(m.accuracy))})</td>`,
      `<td>${esc(pct(m.sfr))} (${m.silent_failures}/${m.n})</td>`,
      `<td>${m.false_refusal}</td>`,
      `<td>${esc(usd(m.usd_per_1k_tasks))}</td>`,
      '</tr>',
    ].join(''));

    sections.push(
      '        <section aria-labelledby="adversarial-slice-heading">',
      `          <h2 id="adversarial-slice-heading" class="section-title">Adversarial Forensic Slice (${esc(adv.task_count ?? 20)} full-filing tasks)</h2>`,
      '          <p>Pre-rendered at build time from <code>/data/adversarial_pilot.json</code> across restatement/reclassification, off-balance-sheet VIE/covenant, GAAP/IFRS reconciliation, and adversarial abstention.</p>',
      '          <div class="overflow-x-auto">',
      '            <table class="reference-table">',
      '              <thead><tr><th scope="col">Model</th><th scope="col">Arm</th><th scope="col">Correct</th><th scope="col">Silent Failure Rate</th><th scope="col">False Refusals</th><th scope="col">$/1k Tasks</th></tr></thead>',
      '              <tbody>',
      ...advRows,
      '              </tbody>',
      '            </table>',
      '          </div>',
      '        </section>',
    );
  }
}

sections.push(`        ${END}`);

const html = readFileSync(indexPath, 'utf8');
const nl = html.includes('\r\n') ? '\r\n' : '\n';
const from = html.indexOf(START);
const to = html.indexOf(END);
assert(
  from >= 0 && to > from && from === html.lastIndexOf(START) && to === html.lastIndexOf(END),
  'Missing or duplicate leaderboard prerender markers in site/index.html',
);

const lineStart = html.lastIndexOf('\n', from) + 1;
const updated = html.slice(0, lineStart) + sections.join(nl) + html.slice(to + END.length);

// Validate embedded JSON-LD parses cleanly as JSON.
const ldMatch = updated.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/);
assert(ldMatch, 'Missing JSON-LD script block in site/index.html');
const ld = JSON.parse(ldMatch[1]);
assert(Array.isArray(ld['@graph']) && ld['@graph'].length >= 6, 'Expected at least 6 nodes in JSON-LD @graph');

writeFileSync(indexPath, updated);
console.log(`Prerendered ${models.length} Track A model rows into site/index.html (JSON-LD @graph: ${ld['@graph'].length} nodes)`);
