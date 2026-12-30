import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const siteDir = resolve(here, '..');
const indexPath = resolve(siteDir, 'index.html');
const step2Path = resolve(siteDir, 'public/data/step2_twin_pairs.json');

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

function ci(pair) {
  return `[${(pair[0] * 100).toFixed(1)}, ${(pair[1] * 100).toFixed(1)}]`;
}

// The paper's leaderboard: one run per model under the `both` condition.
const step2 = JSON.parse(readFileSync(step2Path, 'utf8'));
assert.equal(step2.kind, 'finaudit.step2_twin_pairs');
const models = (step2.models ?? []).filter((m) => !m.is_fixture).sort((a, b) => a.rank - b.rank);
assert(models.length > 0, 'No leaderboard rows in step2_twin_pairs.json');
const flips = Object.values(step2.multiseed?.rerun_agreement_vs_seed42 ?? {}).map((r) => r.flip_pct).sort((x, y) => x - y);
assert(flips.length > 0, 'No rerun agreement in step2_twin_pairs.json');
const flipRange = flips.length > 1 ? `${flips[0].toFixed(1)}% to ${flips.at(-1).toFixed(1)}%` : `${flips[0].toFixed(1)}%`;

const rows = models.map((m) => [
  '              <tr>',
  `<th scope="row">${esc(m.display_name)}</th>`,
  `<td>${esc(m.organization)}</td>`,
  `<td>${esc(pct(m.verified_accuracy))} ${esc(ci(m.verified_accuracy_wilson_95))}</td>`,
  `<td>${esc(pct(m.pair_joint_accuracy))} ${esc(ci(m.pair_joint_accuracy_wilson_95))}</td>`,
  `<td>${esc(pct(m.unanswerable_abstention_rate))}</td>`,
  `<td>${esc(pct(m.silent_failure_rate))} (${m.silent_failure_count}/${m.n_items})</td>`,
  `<td>${esc(pct(m.invalid_format_rate))}</td>`,
  '</tr>',
].join(''));

const sections = [
  `        ${START}`,
  '        <section aria-labelledby="verified-leaderboard-heading">',
  `          <h2 id="verified-leaderboard-heading" class="section-title">Model leaderboard (v${esc(step2.benchmark_version)}, ${models.length} models)</h2>`,
  `          <p>Pre-rendered at build time from <code>/data/step2_twin_pairs.json</code>. Condition <code>${esc(step2.condition)}</code>, ${step2.n_pairs} stratified twin pairs (${step2.n_items_scored ?? step2.n_items} scored items per model under the v${esc(step2.label_version ?? step2.benchmark_version)} labels), seed ${step2.seed}, one run per model. Brackets are 95% Wilson intervals. Identical reruns flip ${flipRange} of item outcomes, so small gaps between neighbouring models are not a firm ranking.</p>`,
  '          <div class="overflow-x-auto">',
  '            <table class="reference-table">',
  '              <thead><tr><th scope="col">Model</th><th scope="col">Lab</th><th scope="col">Verified Accuracy</th><th scope="col">Pair-Joint Accuracy</th><th scope="col">Abstention on unanswerable</th><th scope="col">Silent Failure Rate</th><th scope="col">Invalid Format Rate</th></tr></thead>',
  '              <tbody>',
  ...rows,
  '              </tbody>',
  '            </table>',
  '          </div>',
  ...(step2.silent_failures ? [`          <p>Scores use the v${esc(step2.label_version)} labels and citation verifier. A filing-text audit of 18 items corrected or widened three gold answers and removed ten unanswerable twins. With the citation-verifier fix, these changes cut scored silent failures from ${step2.silent_failures['v0.9.2_labels'].count} (v0.9.2) to ${step2.silent_failures['v0.9.3_labels'].count} (v0.9.3) and ${step2.silent_failures['v0.9.4_labels_and_verifier'].count} (v0.9.4). The v0.9.2 and v0.9.3 leaderboard figures are superseded.</p>`] : []),
  `          <p>Earlier release v0.9.0 data (Track A core, adversarial pilot, global corpus) is still published under <code>/data/</code> but is not part of the v${esc(step2.benchmark_version)} paper.</p>`,
  '        </section>',
  `        ${END}`,
];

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
console.log(`Prerendered ${models.length} v${step2.benchmark_version} leaderboard rows into site/index.html (JSON-LD @graph: ${ld['@graph'].length} nodes)`);
