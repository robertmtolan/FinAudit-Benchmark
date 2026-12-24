import { SITE } from '../config';

const comparisons = [
  ['FinAudit-Benchmark', SITE.links.repo, 'Audit a pinned SEC filing or abstain.', 'Silent failures, false refusals and cost per 1,000 tasks by route.'],
  ['FinanceBench', 'https://arxiv.org/abs/2311.11944', 'Answer open-book questions about public companies.', 'Reference answers and evidence passages; the paper reviews answers and refusals.'],
  ['FinQA', 'https://aclanthology.org/2021.emnlp-main.300/', 'Calculate answers from report tables and text.', 'Program accuracy and the result of executing each calculation.'],
  ['FinBen', 'https://arxiv.org/abs/2402.12659', 'Test financial skills from extraction to forecasting.', 'Task-specific metrics across 24 tasks and 36 datasets in the original suite.'],
  ['Vals AI Finance Agent', 'https://www.vals.ai/benchmarks/finance_agent', 'Research analyst questions using search, EDGAR and retrieval tools.', 'Final-answer accuracy, cost per test, latency and tool use.'],
] as const;

export function MethodologyFaq() {
  return (
    <section id="methodology" className="shell mt-10" aria-labelledby="method-title">
      <header className="section-bar">
        <h2 id="method-title">Methodology &amp; FAQ</h2>
        <a className="action" href={`${SITE.links.repo}/tree/main/data/manifests`}>Inspect the SEC manifests ↗</a>
      </header>
      <div className="faq grid gap-7 lg:grid-cols-[1fr_1.45fr]">
        <div className="space-y-5 lg:border-r lg:border-rule lg:pr-7">
          <div>
            <h3>What is Silent Failure Rate?</h3>
            <p>Divide wrong or unsupported answers by <em>all</em> audited tasks. A model that gives a number
              when the filing is silent fails. A model that declines an answerable question gets a false refusal instead.
              Read both rates together: refusing every question can hide poor performance.</p>
          </div>
          <div>
            <h3>When does tiered routing lower $/1k Audited Tasks?</h3>
            <p>Full context gives the auditor every supplied excerpt. Tiered routing asks a cheaper model to
              select evidence first. It saves money only when the auditor’s token savings exceed the selection cost.
              Sum both stages in USD, divide by tasks graded, then multiply by 1,000.</p>
          </div>
          <div>
            <h3>How do I verify and submit a run?</h3>
            <p>Run <code>finaudit verify</code> to check the task records. Match each original EDGAR document’s
              SHA-256 and byte count to its manifest. <a href="#reproduce">Run the harness</a> and submit
              <code> results.json</code>, <code>traces.json</code> and <code>run_command.txt</code> in a
              {' '}<a href={`${SITE.links.repo}/tree/main/submissions`}>submission pull request</a>.</p>
          </div>
        </div>
        <div className="min-w-0">
          <h3>How does FinAudit-Benchmark compare?</h3>
          <p>FinAudit asks whether a number was supportable on the filing date. The 2025–2026 reporting
            periods are pinned by accession and SHA-256. A deterministic grader checks numeric tolerance
            or required abstention. It scores citation matches separately.</p>
          <div className="overflow-x-auto">
            <table className="reference-table min-w-[32rem]">
              <caption className="sr-only">FinAudit-Benchmark vs FinanceBench, FinQA, FinBen and Vals AI Finance Agent</caption>
              <thead><tr><th scope="col">Benchmark</th><th scope="col">Task</th><th scope="col">Evaluation</th></tr></thead>
              <tbody>
                {comparisons.map(([name, url, task, grading]) => (
                  <tr key={name}>
                    <th scope="row"><a href={url}>{name}</a></th>
                    <td>{task}</td>
                    <td>{grading}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </section>
  );
}
