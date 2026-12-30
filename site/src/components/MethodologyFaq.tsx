import { SITE } from '../config';

const comparisons = [
  ['FinAudit-Benchmark', SITE.links.repo, 'Answer a footnote question from a SHA-256-pinned SEC filing with a verbatim numeric citation, or abstain on its unanswerable twin.', 'Verified Accuracy, Pair-Joint Accuracy and Silent Failure Rate, plus a five-draw tool ablation.'],
  ['FinanceBench', 'https://arxiv.org/abs/2311.11944', 'Answer open-book questions about public companies.', 'Reference answers and evidence passages, plus manual review of answers and refusals.'],
  ['FinQA', 'https://aclanthology.org/2021.emnlp-main.300/', 'Calculate answers from report tables and text.', 'Program accuracy and the result of executing each calculation.'],
  ['DocFinQA', 'https://aclanthology.org/2024.acl-short.42/', 'Answer FinQA-style questions over full financial documents.', 'Answer accuracy over long-document contexts.'],
  ['FinBen', 'https://arxiv.org/abs/2402.12659', 'Test financial skills from extraction to forecasting.', 'Task-specific metrics across 24 tasks and 36 datasets in the original suite.'],
  ['Vals AI Finance Agent', 'https://www.vals.ai/benchmarks/finance_agent', 'Research analyst questions using search, EDGAR and retrieval tools.', 'Final-answer accuracy, cost per test, latency and tool use.'],
] as const;

export function MethodologyFaq() {
  return (
    <section id="methodology" className="shell mt-10" aria-labelledby="method-title">
      <header className="section-bar">
        <h2 id="method-title">Methodology &amp; FAQ</h2>
        <a className="action" href={`${SITE.links.repo}/tree/main/tasks/twin_pairs`}>Inspect the twin pairs ↗</a>
      </header>
      <div className="faq grid gap-7 lg:grid-cols-[1fr_1.45fr]">
        <div className="space-y-5 lg:border-r lg:border-rule lg:pr-7">
          <div className="space-y-3">
            <h3>Why I built FinAudit-Benchmark</h3>
            <p>This benchmark tracks how fast agents are catching up to seasoned sector analysts. Sooner or later they will pass them.</p>
          <p>Reading filings is not a textbook exercise. Real credit and equity work breaks when a model trusts a superseded table, misses a debt basket in the footnotes, or states a wrong number with total confidence. Catching those traps is part of how machines become market wizards. Agents can learn GAAP and IFRS rules, yet they rarely have the judgment on statement interpretation you pick up in a sell-side or buy-side seat.</p>
          <p>My background covers both top-down and bottom-up investing. The gap between a model that sounds fluent on an earnings call and one you can trust with capital is still wide, and almost nobody measures it in public.</p>
          </div>
          <div>
            <h3>What is Silent Failure Rate?</h3>
            <p>The share of scored items where the agent gives a confident wrong answer instead of abstaining: a wrong
              value or a failed citation on an answerable item, or any answer on its unanswerable twin. A model can keep
              it low by abstaining often, so read it together with Verified Accuracy and Pair-Joint Accuracy.</p>
          </div>
          <div>
            <h3>What does Pair-Joint Accuracy add?</h3>
            <p>A pair counts only when both twins are right: the answerable item with a verified value and quote, and the
              unanswerable item with an abstention. Answering everything or abstaining on everything both score low.
              Three unanswerable twins were removed in v0.9.3, so PJA is reported on complete pairs only.</p>
          </div>
          <div>
            <h3>How do I verify and submit a run?</h3>
            <p>Run <code>finaudit verify</code> to check the pinned records. Each twin pair records the EDGAR URL and the
              SHA-256 of the as-filed document, so you can download the filing and compare digests.{' '}
              <code>python tools/regrade_v093.py</code> reproduces every v0.9.3 score from the saved trajectories. To add a
              run, follow the{' '}<a href={`${SITE.links.repo}/tree/main/submissions`}>submission guide</a>.</p>
          </div>
        </div>
        <div className="min-w-0">
          <h3>How does FinAudit-Benchmark compare?</h3>
          <p>FinAudit-Benchmark asks whether a number can be supported from the filing itself. Every pair pins an
            unedited SEC filing by accession number and the SHA-256 of its as-filed bytes. A deterministic grader checks
            the value after unit conversion and requires the cited quote to appear verbatim in the filing and contain that
            number. Unanswerable twins are correct only when the agent abstains.</p>
          <div className="overflow-x-auto">
            <table className="reference-table min-w-[32rem]">
              <caption className="sr-only">FinAudit-Benchmark vs FinanceBench, FinQA, DocFinQA, FinBen and Vals AI Finance Agent</caption>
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
