import { SITE } from '../config';
import type { AdversarialPilotFile } from '../lib/adversarial';
import { trackDatasetOrSpecDownload } from '../lib/analytics';
import { dataUrl } from '../lib/data';
import { formatPercent } from '../lib/format';
import { DownloadIcon, ExternalIcon } from './ui';

function formatInterval([low, high]: [number, number]): string {
  return `[${formatPercent(low)}, ${formatPercent(high)}]`;
}

export function AdversarialSlice({ pilot }: { pilot: AdversarialPilotFile }) {
  const { stage1_scanner_diagnostics: s1, cost_reduction_pct_range: savings, pre_registered_traps: traps } = pilot;

  return (
    <section className="shell mt-8" id="adversarial" aria-label="Adversarial Forensic Slice">
      <div className="section-bar">
        <h2>Adversarial Forensic Slice</h2>
        <div className="tools">
          <a
            className="action"
            href={dataUrl(SITE.data.adversarial)}
            download="finaudit-adversarial-pilot.json"
            onClick={() => trackDatasetOrSpecDownload('adversarial_pilot.json')}
          >
            <DownloadIcon />
            <span className="hidden sm:inline">Download</span> Slice JSON
          </a>
          <a className="action" href={SITE.links.paper}>
            Paper PDF <ExternalIcon />
          </a>
        </div>
      </div>

      <p className="deck mb-4 max-w-4xl">
        While the 12-task core is saturated across frontier models, the 20-task Adversarial Forensic Slice
        (<span className="tnum">FA-ADV-001</span> to <span className="tnum">FA-ADV-020</span>) runs over full corporate
        filings under the {pilot.harness_version} hardened harness across <span className="tnum">{pilot.total_cli_calls}</span> local
        calls with <span className="tnum">{pilot.total_cli_errors}</span> errors. Tiered routing cuts normalized cost by{' '}
        <span className="tnum">{savings[0]}%</span> to <span className="tnum">{savings[1]}%</span> versus 1M full context
        while holding Claude Opus 5.6 and GPT-6.3 Astra at <span className="tnum">0.0%</span> silent failure.
      </p>

      <div className="corpus-strip" role="region" aria-label="Adversarial slice summary">
        <div>
          <strong className="tnum">{pilot.task_count}</strong>
          <span>Full-Filing Tasks</span>
        </div>
        <div>
          <strong className="tnum">{s1.verified_spans_passed}/{s1.raw_spans_extracted}</strong>
          <span>Verbatim Spans ({formatPercent(s1.quote_verification_pass_rate)})</span>
        </div>
        <div>
          <strong className="tnum">{s1.rejected_numeric_mismatch}</strong>
          <span>Numeric Mutations ({s1.rejected_non_verbatim_only} non-verbatim rejected)</span>
        </div>
        <div>
          <strong className="tnum">{savings[0]}%–{savings[1]}%</strong>
          <span>Tiered Cost Reduction vs 1M Context</span>
        </div>
        <div>
          <strong className="tnum">{traps.hit}/{traps.total}</strong>
          <span>Pre-Registered Naive Traps Hit</span>
        </div>
        <div>
          <strong className="tnum">{pilot.total_cli_calls}</strong>
          <span>Measured Calls ({pilot.total_cli_errors} errors)</span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="reference-table min-w-[42rem]">
          <caption className="sr-only">
            20-task Adversarial Forensic Slice results across four frontier models
          </caption>
          <thead>
            <tr>
              <th scope="col">Arm &amp; Model</th>
              <th scope="col">Accuracy</th>
              <th scope="col">95% Wilson CI</th>
              <th scope="col">Silent Failure Rate</th>
              <th scope="col">False Refusals</th>
              <th scope="col" className="text-right">Normalized $/1k Tasks</th>
            </tr>
          </thead>
          <tbody>
            {pilot.models.map((m) => (
              <tr key={m.model_id}>
                <th scope="row">
                  <span className="font-semibold text-ink">{m.display_name}</span>
                  <span className="ml-2 font-mono text-xs font-normal text-ink-muted">{m.arm_label}</span>
                </th>
                <td className="tnum">
                  {m.correct}/{m.n} ({formatPercent(m.accuracy)})
                </td>
                <td className="tnum text-ink-muted">{formatInterval(m.accuracy_ci95)}</td>
                <td className={m.silent_failures > 0 ? 'tnum font-semibold text-claret' : 'tnum text-routed'}>
                  {formatPercent(m.sfr)} ({m.silent_failures}/{m.n})
                </td>
                <td className="tnum">{m.false_refusal}</td>
                <td className="tnum text-right">${m.usd_per_1k_tasks.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-7">
        <p className="kicker">Four-Category Breakdown</p>
        <div className="overflow-x-auto">
          <table className="reference-table min-w-[40rem]">
            <caption className="sr-only">Accuracy by forensic category across the four models</caption>
            <thead>
              <tr>
                <th scope="col">Category</th>
                {pilot.models.map((m) => (
                  <th key={m.model_id} scope="col">{m.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {pilot.categories.map((cat) => (
                <tr key={cat.id}>
                  <th scope="row">{cat.label}</th>
                  {pilot.models.map((m) => {
                    const stat = m.by_category[cat.id];
                    if (!stat) return <td key={m.model_id} className="tnum">-</td>;
                    return (
                      <td key={m.model_id} className="tnum">
                        <span>{stat.correct}/{stat.n}</span>
                        {stat.silent_failures > 0 && (
                          <span className="ml-1.5 text-xs font-semibold text-claret">
                            ({stat.silent_failures} SF)
                          </span>
                        )}
                        {stat.false_refusal > 0 && (
                          <span className="ml-1.5 text-xs text-ink-muted">
                            ({stat.false_refusal} FR)
                          </span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="mt-8">
        <p className="kicker">Forensic Case Studies</p>
        <div className="mt-3 grid gap-6 md:grid-cols-3">
          {pilot.case_studies.map((cs) => (
            <article key={cs.task_id} className="border-t-2 border-line pt-3">
              <p className="font-mono text-xs text-ink-muted">
                {cs.task_id} · {cs.company} · {cs.slice_label}
              </p>
              <h3 className="mt-1 font-serif text-lg font-semibold leading-snug text-ink">
                {cs.title}
              </h3>
              <p className="mt-1 font-mono text-xs font-medium text-claret">{cs.finding}</p>
              <p className="mt-2 font-serif text-[15px] leading-relaxed text-ink-soft">{cs.summary}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
