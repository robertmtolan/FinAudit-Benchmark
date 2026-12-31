import { SITE } from '../config';
import type { Step2TwinPairsFile } from '../lib/step2';
import { ExternalIcon } from './ui';

const MODE_LABELS: Record<string, string> = {
  covenants_off_bs: 'covenants and off-balance-sheet items',
  non_gaap_bridges: 'non-GAAP bridges',
  footnote_vs_face: 'footnote vs. face-statement values',
  unit_segment_shifts: 'unit and segment shifts',
  restatements: 'restatements',
};

const pp = (value: number) => {
  const rounded = Math.round(value * 10 + 1e-9) / 10;
  return (rounded === 0 ? 0 : rounded).toFixed(1);
};
const signed = (value: number) => (Number(pp(value)) > 0 ? '+' : '') + pp(value);
const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
const count = (n: number) => WORDS[n] ?? String(n);

function sections(step2: Step2TwinPairsFile) {
  const { corpus, xbrl_availability_audit: audit, multiseed } = step2;
  const out: { title: string; summary: string }[] = [
    {
      title: 'Motivation',
      summary:
        'Agents that read SEC filings are often given XBRL lookup tools on the assumption that machine-readable tags make extraction safer. FinAudit-Benchmark tests where footnote answers actually live, and whether an agent answers with a quote it can verify or abstains when the filing does not contain the answer.',
    },
  ];
  if (corpus) {
    const modes = Object.entries(corpus.by_failure_mode)
      .sort((a, b) => b[1] - a[1])
      .map(([id, n]) => `${MODE_LABELS[id] ?? id} (${n})`)
      .join(', ');
    out.push(
      {
        title: 'Twin Pairs on Pinned SEC Filings',
        summary: `${corpus.n_pairs} twin pairs (${corpus.n_items} items, ${corpus.n_items_scored ?? corpus.n_items} scored) from ${corpus.n_unique_ciks} issuers, one pair per issuer, ${corpus.n_post_cutoff_2026h2} of them from filings made in the second half of 2026. Each answerable question is matched with an unanswerable twin on the same filing. Every filing is pinned by accession number and the SHA-256 digest of its as-filed bytes, and no text is edited.`,
      },
      { title: 'Five Failure Modes', summary: `Pairs by failure mode: ${modes}.` },
    );
  }
  if (audit) {
    out.push({
      title: 'Where the Answers Live',
      summary: `${audit.in_companyfacts} of ${audit.n_answerable} answers are in the flat SEC CompanyFacts API. ${audit.filing_xbrl_only} are tagged only in the filing's own XBRL instance (${audit.filing_xbrl_only_dimensional_std} dimensional standard tags, ${audit.filing_xbrl_only_extension_tag} company extensions), and ${audit.untagged} are not tagged at all. Whether an agent can reach an answer depends on which XBRL source it can query.`,
    });
  }
  const corrections = step2.label_corrections?.items;
  if (corrections?.length && step2.silent_failures) {
    const fixed = corrections.filter((c) => c.change === 'ground_truth').length;
    const dropped = corrections.filter((c) => c.change === 'excluded').length;
    out.push({
      title: `Label Audit (v${step2.label_version})`,
      summary: `A filing-text audit checked 18 items flagged by cross-model disagreement or a synonym scan. It corrected or widened ${count(fixed)} gold answers and removed ${count(dropped)} unanswerable twins (three whose filing states the answer, two whose answer is a sum of disclosed components, and five whose filing discloses a near-equivalent measure), leaving ${corpus?.n_items_scored ?? step2.n_items_scored} scored items. The v0.9.4 citation verifier also retries quotes after joining text split across inline HTML tags, changing 23 of 1,399 saved citation verdicts from fail to pass. Scored silent failures in the eight-model sweep fell from ${step2.silent_failures['v0.9.2_labels'].count} (v0.9.2) to ${step2.silent_failures['v0.9.3_labels'].count} (v0.9.3) and ${step2.silent_failures['v0.9.4_labels_and_verifier'].count} (v0.9.4). The evidence for each item is in docs/labels_audit.md.`,
    });
  }
  out.push({
    title: 'Deterministic Scoring',
    summary:
      'An answer counts only if the value matches after unit conversion and the cited quote appears verbatim in the pinned filing and contains that number. Verified Accuracy is the share of items solved, Pair-Joint Accuracy the share of pairs with both items right, and Silent Failure Rate the share of items with a confident wrong answer instead of an abstention. Proportions carry 95% Wilson intervals.',
  });
  if (multiseed) {
    const xbrlOnlyMaxPja = Math.max(...multiseed.metrics.filter((m) => m.condition === 'xbrl_only').map((m) => m.pja.max));
    const pooled = (contrast: string) =>
      multiseed.paired_deltas
        .filter((d) => d.contrast === contrast)
        .map((d) => `${signed(d.pooled_va)} [${signed(d.pooled_va_ci95[0])}, ${signed(d.pooled_va_ci95[1])}] (${d.model_id})`)
        .join(' and ');
    const flips = Object.entries(multiseed.rerun_agreement_vs_seed42)
      .map(([model, a]) => `${pp(a.flip_pct)}% (${model})`)
      .join(' and ');
    out.push({
      title: 'Five-Draw Tool Ablation',
      summary: `${multiseed.conditions.length} tool conditions, ${multiseed.models.length} models and ${multiseed.seeds.length} stratified 30-pair draws covering ${multiseed.unique_pairs_covered} pairs, ${multiseed.trajectories_total.toLocaleString('en-US')} trajectories at temperature 0. With CompanyFacts alone, Pair-Joint Accuracy is ${pp(xbrlOnlyMaxPja)}% on every draw. With filing text available, adding CompanyFacts changes Verified Accuracy by ${pooled('both - text_only')} points, pooled across draws. Filing-level XBRL changes it by ${pooled('filing_xbrl - both')}, and an always-empty tool by ${pooled('empty_control - both')}. Identical reruns flip ${flips} of item outcomes.`,
    });
  }
  out.push({
    title: 'Filing-Level Data Set Tools (not yet evaluated)',
    summary:
      'text_plus_secfsd and secfsd_only are implemented and have no model results, so they are not in the tables. They look up the accession under test in the SEC Financial Statement Data Sets through secfsdstools by Hansjoerg Wingeier, which keeps the filing-level number, presentation and submission link, including segments and company-specific tags. Those sets are face statements, not the notes data set and not CompanyFacts.',
  });
  out.push({
    title: 'Corrections and Withdrawals',
    summary:
      'The 3.3 to 5.0 point drop from adding CompanyFacts, reported from one draw in v0.9.1, does not replicate across five draws and is retracted. The v0.9.2 and v0.9.3 leaderboards are superseded. Three early pilot runs covering six tasks were withdrawn after their pinned digests failed to reproduce against the filings on EDGAR; they are listed in data/withdrawal.json.',
  });
  return out;
}

export function TechnicalReport({ step2 }: { step2: Step2TwinPairsFile }) {
  const version = step2.benchmark_version ?? SITE.version;
  return (
    <section className="shell" id="paper" aria-label="Technical Report">
      <div className="section-bar">
        <h2>Technical summary</h2>
        <div className="tools">
          <a className="action" href={SITE.links.paper}>
            Read the paper (PDF) <ExternalIcon />
          </a>
        </div>
      </div>

      <div className="paper-lead">
        <div>
          <p className="font-mono text-xs text-ink-muted">Paper v{version}</p>
          <h3 className="font-serif text-2xl font-semibold leading-snug">{step2.paper?.title ?? SITE.name}</h3>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            This summary covers the twin-pair corpus, where the answers sit in XBRL, the v{step2.label_version ?? version} label audit,
            how answers are scored, and the five-draw tool ablation.
          </p>
          <p className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs font-medium text-pass">
            <a href={SITE.links.paper} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              Paper PDF <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.huggingface} className="inline-flex items-center gap-1 hover:underline underline-offset-3">
              Hugging Face Dataset <ExternalIcon width={12} height={12} />
            </a>
            <span className="text-rule" aria-hidden="true">·</span>
            <a href={SITE.links.zenodo} className="inline-flex items-center gap-1 font-mono hover:underline underline-offset-3">
              Zenodo DOI {SITE.doi} <ExternalIcon width={12} height={12} />
            </a>
          </p>
        </div>
      </div>

      <div className="paper-sections">
        {sections(step2).map((sec, i) => (
          <details key={sec.title} className="paper-item">
            <summary>
              <span className="font-mono text-xs text-ink-muted mr-3">{String(i + 1).padStart(2, '0')}</span>
              <span>{sec.title}</span>
            </summary>
            <p className="mt-2 pl-7 text-sm leading-relaxed text-ink-soft">{sec.summary}</p>
          </details>
        ))}
      </div>
    </section>
  );
}
