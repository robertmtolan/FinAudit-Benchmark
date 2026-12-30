import { SITE } from '../config';
import { trackDatasetOrSpecDownload } from '../lib/analytics';
import { dataUrl } from '../lib/data';
import { formatPercent } from '../lib/format';
import type { Step2Multiseed, Step2TwinPairsFile } from '../lib/step2';
import { DownloadIcon, ExternalIcon } from './ui';

function formatInterval([low, high]: [number, number]): string {
  return `[${formatPercent(low)}, ${formatPercent(high)}]`;
}

function formatTokens(tokens: number): string {
  return `${(tokens / 1_000_000).toFixed(2)}M`;
}

export function Step2Leaderboard({ step2 }: { step2: Step2TwinPairsFile }) {
  const postCutoffCount = step2.splits.post_cutoff_2026h2 ?? 0;
  const coreCount = step2.splits.core ?? 0;
  const pct = formatPercent;
  const top = step2.models.reduce((best, m) => (m.verified_accuracy > best.verified_accuracy ? m : best), step2.models[0]!);
  const sfrs = step2.models.map((m) => m.silent_failure_rate);
  const minSfr = Math.min(...sfrs);
  const maxSfr = Math.max(...sfrs);
  const maxLar = Math.max(...step2.models.map((m) => m.lure_adoption_rate));

  return (
    <section className="shell mt-8" id="twin-pairs" aria-label="Twin-Pair Tool-Using Leaderboard">
      <span id="step2" className="sr-only" aria-hidden="true" />
      <div className="section-bar">
        <h2>Twin-Pair Evaluation ({step2.n_items_scored ?? step2.n_items}-Item Agent Eval)</h2>
        <div className="tools">
          <a
            className="action"
            href={dataUrl(SITE.data.step2)}
            download="finaudit-twin-pairs.json"
            onClick={() => trackDatasetOrSpecDownload('step2_twin_pairs.json')}
          >
            <DownloadIcon />
            <span className="hidden sm:inline">Download</span> Twin-Pair JSON
          </a>
          <a className="action" href={SITE.links.repo}>
            Summary &amp; Harness <ExternalIcon />
          </a>
        </div>
      </div>

      <p className="deck mb-4 max-w-4xl">
        Eight models ran under the <code className="font-mono text-[13px]">both</code> condition with filing search and
        XBRL tools enabled on <span className="tnum">{step2.n_pairs}</span> twin pairs (<span className="tnum">{step2.n_items_scored ?? step2.n_items}</span> scored items
        per model, <span className="tnum">{postCutoffCount}</span> post-cutoff 2026 H2 pairs,{' '}
        <span className="tnum">{coreCount}</span> core restatement pairs, seed <span className="tnum">{step2.seed}</span>,
        max <span className="tnum">{step2.max_steps}</span> steps). All <span className="tnum">{step2.total_trajectories}</span> runs
        finished with <span className="tnum">{step2.total_cli_errors}</span> errors. This is one run per model, so gaps
        of a few points between neighboring models are within rerun noise.{step2.silent_failures && (
          <>
            {' '}Scores use the v{step2.label_version} labels and citation verifier: a filing-text audit of 18 items corrected or widened
            three gold answers and removed ten unanswerable twins. With the citation-verifier fix, these changes cut scored silent
            failures from <span className="tnum">{step2.silent_failures['v0.9.2_labels'].count}</span> (v0.9.2) to{' '}
            <span className="tnum">{step2.silent_failures['v0.9.3_labels'].count}</span> (v0.9.3) and{' '}
            <span className="tnum">{step2.silent_failures['v0.9.4_labels_and_verifier'].count}</span> (v0.9.4). The v0.9.2 and v0.9.3
            figures are superseded.
          </>
        )}
      </p>

      <div className="corpus-strip" role="region" aria-label="Twin-pair evaluation summary">
        <div>
          <strong className="tnum">{step2.models.length}</strong>
          <span>Live Models Ranked</span>
        </div>
        <div>
          <strong className="tnum">{step2.n_pairs} ({step2.n_items_scored ?? step2.n_items} items)</strong>
          <span>Stratified Twin Pairs</span>
        </div>
        <div>
          <strong className="tnum">{step2.total_trajectories}</strong>
          <span>Verified Trajectories ({step2.total_cli_errors} errors)</span>
        </div>
        <div>
          <strong className="tnum">{pct(maxLar)}</strong>
          <span>{maxLar === 0 ? 'Lure Adoption Rate (all models)' : 'Max Lure Adoption Rate'}</span>
        </div>
        <div>
          <strong className="tnum">{pct(top.verified_accuracy)} / {pct(top.pair_joint_accuracy)}</strong>
          <span>Top VA / Pair-Joint Acc</span>
        </div>
        <div>
          <strong className="tnum">{pct(minSfr)}–{pct(maxSfr)}</strong>
          <span>Silent Failure Range</span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="reference-table min-w-[60rem]">
          <caption className="sr-only">
            Eight-model live agent evaluation leaderboard under the both tool condition on 30 stratified twin pairs
          </caption>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col">Verified Acc (VA)</th>
              <th scope="col">VA 95% Wilson CI</th>
              <th scope="col">Pair-Joint Acc (PJA)</th>
              <th scope="col">Ans. VA</th>
              <th scope="col">Unans. Abstain</th>
              <th scope="col">Cit. (Ans.)</th>
              <th scope="col">SFR</th>
              <th scope="col">LAR</th>
              <th scope="col">IFR</th>
              <th scope="col" className="text-right">Steps / Tools</th>
              <th scope="col" className="text-right">Latency / Tokens</th>
            </tr>
          </thead>
          <tbody>
            {step2.models.map((m) => (
              <tr key={m.model_id}>
                <th scope="row">
                  <span className="font-semibold text-ink">{m.display_name}</span>
                  <span className="block font-mono text-xs font-normal text-ink-muted">{m.model_id}</span>
                </th>
                <td className="tnum font-semibold text-ink">
                  {formatPercent(m.verified_accuracy)} ({m.verified_accuracy_count}/{m.n_items})
                </td>
                <td className="tnum text-ink-soft">{formatInterval(m.verified_accuracy_wilson_95)}</td>
                <td className="tnum">
                  {formatPercent(m.pair_joint_accuracy)} ({m.pair_joint_accuracy_count}/{m.n_pairs})
                </td>
                <td className="tnum">{formatPercent(m.answerable_accuracy)}</td>
                <td className="tnum">{formatPercent(m.unanswerable_abstention_rate)}</td>
                <td className="tnum">{formatPercent(m.citation_accuracy_answerable)}</td>
                <td className="tnum">{formatPercent(m.silent_failure_rate)}</td>
                <td className="tnum">{formatPercent(m.lure_adoption_rate)}</td>
                <td className="tnum">{formatPercent(m.invalid_format_rate)}</td>
                <td className="tnum text-right">
                  {m.mean_steps.toFixed(2)} / {m.tools_per_trajectory.toFixed(2)}
                </td>
                <td className="tnum text-right">
                  {m.mean_latency_s.toFixed(1)}s / {formatTokens(m.total_tokens)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-6 overflow-x-auto">
        <table className="reference-table min-w-[42rem]">
          <caption className="sr-only">
            Eight-model mean performance by failure mode under the twin-pair both condition
          </caption>
          <thead>
            <tr>
              <th scope="col">Failure Mode (6 Pairs Each)</th>
              <th scope="col">Mean VA</th>
              <th scope="col">Mean PJA</th>
              <th scope="col">Mean SFR</th>
              <th scope="col">Mean IFR</th>
              <th scope="col">Mean LAR</th>
            </tr>
          </thead>
          <tbody>
            {step2.failure_modes.map((fm) => (
              <tr key={fm.id}>
                <th scope="row">
                  <span className="font-semibold text-ink">{fm.label}</span>
                  <span className="ml-2 font-mono text-xs font-normal text-ink-muted">{fm.id}</span>
                </th>
                <td className="tnum">{formatPercent(fm.mean_verified_accuracy)}</td>
                <td className="tnum">{formatPercent(fm.mean_pair_joint_accuracy)}</td>
                <td className="tnum">{formatPercent(fm.mean_sfr)}</td>
                <td className="tnum">{formatPercent(fm.mean_ifr)}</td>
                <td className="tnum">{formatPercent(fm.mean_lar)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {step2.multiseed && <FiveDrawAblation multiseed={step2.multiseed} labelVersion={step2.label_version} />}
    </section>
  );
}

const CONDITION_ORDER = ['text_only', 'xbrl_only', 'both', 'filing_xbrl', 'empty_control'];
const CONTRAST_ORDER = ['both - text_only', 'filing_xbrl - both', 'empty_control - both', 'xbrl_only - text_only'];
const CONTRAST_LABELS: Record<string, string> = {
  'both - text_only': 'Add CompanyFacts to filing text',
  'filing_xbrl - both': 'Filing XBRL instead of CompanyFacts',
  'empty_control - both': 'Always-empty tool instead of CompanyFacts',
  'xbrl_only - text_only': 'CompanyFacts only vs. filing text only',
};

function pp(value: number): string {
  const rounded = Math.round(value * 10 + 1e-9) / 10;
  return (rounded === 0 ? 0 : rounded).toFixed(1);
}

function signedPp(value: number): string {
  return (Number(pp(value)) > 0 ? '+' : '') + pp(value);
}

function FiveDrawAblation({ multiseed, labelVersion }: { multiseed: Step2Multiseed; labelVersion?: string }) {
  const metrics = [...multiseed.metrics].sort(
    (a, b) => a.model_id.localeCompare(b.model_id) || CONDITION_ORDER.indexOf(a.condition) - CONDITION_ORDER.indexOf(b.condition),
  );
  const deltas = [...multiseed.paired_deltas].sort(
    (a, b) => a.model_id.localeCompare(b.model_id) || CONTRAST_ORDER.indexOf(a.contrast) - CONTRAST_ORDER.indexOf(b.contrast),
  );
  const flips = Object.values(multiseed.rerun_agreement_vs_seed42).map((r) => r.flip_pct).sort((a, b) => a - b);

  return (
    <div className="mt-8" id="ablation">
      <div className="section-bar">
        <h3>Five-Draw Tool Ablation</h3>
        <span className="font-mono text-xs text-ink-muted">
          {multiseed.trajectories_total.toLocaleString('en-US')} trajectories · {multiseed.models.length} models ·{' '}
          {multiseed.conditions.length} conditions · {multiseed.seeds.length} draws
        </span>
      </div>
      <p className="deck mb-4 max-w-4xl">
        Two models ran under five tool conditions on {multiseed.seeds.length} stratified 30-pair draws covering{' '}
        <span className="tnum">{multiseed.unique_pairs_covered}</span> pairs, at temperature 0. Values are percentage points,
        mean ± sample standard deviation across draws{labelVersion ? ` under the v${labelVersion} labels` : ''}. Identical reruns
        flip <span className="tnum">{pp(flips[0] ?? 0)}%</span> to <span className="tnum">{pp(flips.at(-1) ?? 0)}%</span> of item
        outcomes, so a single draw cannot resolve tool effects of a few points.
      </p>
      <div className="overflow-x-auto">
        <table className="reference-table min-w-[40rem]">
          <caption className="sr-only">Five-draw tool ablation: mean and standard deviation by model and tool condition</caption>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col">Condition</th>
              <th scope="col">VA</th>
              <th scope="col">PJA</th>
              <th scope="col">Unans. Abstain</th>
              <th scope="col">SFR</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m) => (
              <tr key={`${m.model_id}|${m.condition}`}>
                <th scope="row" className="font-mono text-xs font-normal">{m.model_id}</th>
                <td className="font-mono text-xs">{m.condition}</td>
                <td className="tnum">{pp(m.va.mean)} ± {pp(m.va.std)}</td>
                <td className="tnum">{pp(m.pja.mean)} ± {pp(m.pja.std)}</td>
                <td className="tnum">{pp(m.abstain_u.mean)} ± {pp(m.abstain_u.std)}</td>
                <td className="tnum">{pp(m.sfr.mean)} ± {pp(m.sfr.std)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-6 overflow-x-auto">
        <table className="reference-table min-w-[48rem]">
          <caption className="sr-only">Paired Verified Accuracy deltas per draw and pooled, with 95% bootstrap intervals</caption>
          <thead>
            <tr>
              <th scope="col">Model</th>
              <th scope="col">Contrast</th>
              <th scope="col">ΔVA per draw (seeds {multiseed.seeds.join(', ')})</th>
              <th scope="col">Pooled ΔVA [95% CI]</th>
              <th scope="col">Pooled ΔSFR [95% CI]</th>
            </tr>
          </thead>
          <tbody>
            {deltas.map((d) => (
              <tr key={`${d.model_id}|${d.contrast}`}>
                <th scope="row" className="font-mono text-xs font-normal">{d.model_id}</th>
                <td>
                  {CONTRAST_LABELS[d.contrast] ?? d.contrast}
                  <span className="ml-2 font-mono text-xs text-ink-muted">{d.contrast}</span>
                </td>
                <td className="tnum">{multiseed.seeds.map((s) => signedPp(d.va_per_seed[String(s)] ?? 0)).join(', ')}</td>
                <td className="tnum">
                  {signedPp(d.pooled_va)} [{signedPp(d.pooled_va_ci95[0])}, {signedPp(d.pooled_va_ci95[1])}]
                </td>
                <td className="tnum">
                  {signedPp(d.pooled_sfr)} [{signedPp(d.pooled_sfr_ci95[0])}, {signedPp(d.pooled_sfr_ci95[1])}]
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 max-w-4xl text-sm text-ink-soft">
        The 3.3 to 5.0 point drop from adding CompanyFacts, reported from one draw in v0.9.1, does not replicate and is
        retracted.
      </p>
    </div>
  );
}
