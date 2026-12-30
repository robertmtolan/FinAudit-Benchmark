import { SITE } from '../config';
import { trackDatasetOrSpecDownload } from '../lib/analytics';
import { dataUrl } from '../lib/data';
import { formatPercent } from '../lib/format';
import type { Step2TwinPairsFile } from '../lib/step2';
import { DownloadIcon, ExternalIcon } from './ui';

function formatInterval([low, high]: [number, number]): string {
  return `[${formatPercent(low)}, ${formatPercent(high)}]`;
}

function formatTokens(tokens: number): string {
  return `${(tokens / 1_000_000).toFixed(2)}M`;
}

function formatDeltaPp(delta: number): string {
  const pp = delta * 100;
  const sign = pp > 0 ? '+' : pp < 0 ? '' : '+';
  return `${sign}${pp.toFixed(1)}pp`;
}

function formatDeltaInterval([low, high]: [number, number]): string {
  return `[${formatDeltaPp(low)}, ${formatDeltaPp(high)}]`;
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
            {' '}Scores use the v{step2.label_version} labels: a filing-text audit corrected three gold answers and removed three
            unanswerable twins, which cut scored silent failures from{' '}
            <span className="tnum">{step2.silent_failures['v0.9.2_labels'].count}</span> to{' '}
            <span className="tnum">{step2.silent_failures['v0.9.3_labels'].count}</span>. The v0.9.2 figures are superseded.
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

      {step2.ablation_3cond && (
        <div className="mt-8" id="twin-pairs-ablation">
          <div className="section-bar">
            <h3>3-Condition Tool Ablation, Seed 42 (text_only vs. xbrl_only vs. both)</h3>
            <span className="font-mono text-xs text-ink-muted">
              {step2.ablation_3cond.total_trajectories} trajectories, {step2.ablation_3cond.total_schema_errors} errors,
              1,000-resample issuer-clustered 95% CI
            </span>
          </div>
          <p className="deck mb-4 max-w-4xl">
            Both models ran on the same <span className="tnum">{step2.ablation_3cond.n_pairs}</span> twin pairs over
            standard OpenAI-compatible API calls with a step counter and final-step JSON output. Under{' '}
            <code className="font-mono text-[13px]">xbrl_only</code>, both score <span className="tnum">0.0%</span>{' '}
            answerable Verified Accuracy and <span className="tnum">0.0%</span> Pair-Joint Accuracy because the answers
            live only in filing prose. This table is a single draw. Across five different 30-pair draws (3,000 runs), when
            the model could already read the filing text, adding XBRL CompanyFacts tools changed Verified Accuracy by
            less than rerun noise: the pooled change was <span className="tnum">0.0</span> and{' '}
            <span className="tnum">+1.7</span> points, and identical reruns flip <span className="tnum">2.3%</span> to{' '}
            <span className="tnum">9.4%</span> of item outcomes. The paper has the five-draw tables.
          </p>

          <div className="overflow-x-auto">
            <table className="reference-table min-w-[60rem]">
              <caption className="sr-only">
                Three-condition ablation metrics across text_only, xbrl_only, and both on 30 stratified twin pairs
              </caption>
              <thead>
                <tr>
                  <th scope="col">Model</th>
                  <th scope="col">Condition</th>
                  <th scope="col">VA [95% CI]</th>
                  <th scope="col">PJA [95% CI]</th>
                  <th scope="col">Ans. VA</th>
                  <th scope="col">Unans. Abstain</th>
                  <th scope="col">Cit. (Ans.)</th>
                  <th scope="col">SFR</th>
                  <th scope="col">LAR</th>
                  <th scope="col">IFR</th>
                  <th scope="col" className="text-right">Steps / XBRL Rate</th>
                </tr>
              </thead>
              <tbody>
                {step2.ablation_3cond.models.flatMap((m) =>
                  m.conditions.map((c) => (
                    <tr key={`${m.model_id}-${c.condition}`}>
                      <th scope="row">
                        <span className="font-semibold text-ink">{m.display_name}</span>
                        <span className="block font-mono text-xs font-normal text-ink-muted">{m.model_id}</span>
                      </th>
                      <td className="font-mono text-xs">{c.condition}</td>
                      <td className="tnum font-semibold text-ink">
                        {formatPercent(c.verified_accuracy)} {formatInterval(c.verified_accuracy_ci95)}
                      </td>
                      <td className="tnum">
                        {formatPercent(c.pair_joint_accuracy)} {formatInterval(c.pair_joint_accuracy_ci95)}
                      </td>
                      <td className="tnum">{formatPercent(c.answerable_accuracy)}</td>
                      <td className="tnum">{formatPercent(c.unanswerable_abstention_rate)}</td>
                      <td className="tnum">{formatPercent(c.citation_accuracy_answerable)}</td>
                      <td className="tnum">{formatPercent(c.silent_failure_rate)}</td>
                      <td className="tnum">{formatPercent(c.lure_adoption_rate)}</td>
                      <td className="tnum">{formatPercent(c.invalid_format_rate)}</td>
                      <td className="tnum text-right">
                        {c.mean_steps.toFixed(2)} / {formatPercent(c.xbrl_query_rate)}
                      </td>
                    </tr>
                  )),
                )}
              </tbody>
            </table>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="reference-table min-w-[46rem]">
              <caption className="sr-only">
                Paired causal deltas (both minus text_only) with 1,000-resample issuer-clustered 95% bootstrap intervals
              </caption>
              <thead>
                <tr>
                  <th scope="col">Model (both minus text_only)</th>
                  <th scope="col">Delta-LAR [95% CI]</th>
                  <th scope="col">Delta-VA [95% CI]</th>
                  <th scope="col">Delta-PJA [95% CI]</th>
                  <th scope="col">Delta-SFR [95% CI]</th>
                </tr>
              </thead>
              <tbody>
                {step2.ablation_3cond.models.map((m) => {
                  const d = m.deltas_both_minus_text_only;
                  return (
                    <tr key={`delta-${m.model_id}`}>
                      <th scope="row">
                        <span className="font-semibold text-ink">{m.display_name}</span>
                        <span className="ml-2 font-mono text-xs font-normal text-ink-muted">{m.model_id}</span>
                      </th>
                      <td className="tnum">
                        {formatDeltaPp(d.delta_lar)} {formatDeltaInterval(d.delta_lar_ci95)}
                      </td>
                      <td className="tnum">
                        {formatDeltaPp(d.delta_va)} {formatDeltaInterval(d.delta_va_ci95)}
                      </td>
                      <td className="tnum">
                        {formatDeltaPp(d.delta_pja)} {formatDeltaInterval(d.delta_pja_ci95)}
                      </td>
                      <td className="tnum">
                        {formatDeltaPp(d.delta_sfr)} {formatDeltaInterval(d.delta_sfr_ci95)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
