const REPO = 'https://github.com/robertmtolan/FinAudit-Benchmark';

export const SITE = {
  name: 'FinAudit-Benchmark',
  author: 'Robert Tolan',
  host: 'finaudit.roberttolan.com',
  license: 'MIT',
  version: '0.9.3',
  doi: '10.5281/zenodo.25619827',
  links: {
    home: 'https://roberttolan.com',
    repo: REPO,
    license: `${REPO}/blob/main/LICENSE`,
    paper: '/paper/finaudit.pdf',
    huggingface: 'https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark',
    zenodo: 'https://doi.org/10.5281/zenodo.25619827',
    newPullRequest: `${REPO}/compare`,
  },
  data: {
    results: 'data/results.json',
    traces: 'data/traces.json',
    corpus: 'data/corpus.json',
    step2: 'data/step2_twin_pairs.json',
    adversarial: 'data/adversarial_pilot.json',
    schema: 'data/schema.json',
  },
} as const;

export const COMMANDS = [
  { label: 'Reproduce v0.9.3', command: 'pip install -e .\npython tools/regrade_v093.py --check' },
  { label: 'Inspect AI (twin pairs)', command: 'pip install -e ".[inspect]"\ninspect eval finaudit/finaudit_twin_pairs --model openai/gpt-5' },
] as const;

export const BIBTEX = `@dataset{tolan2026finaudit,
  author  = {Tolan, Robert},
  title   = {{FinAudit-Benchmark}: Where Footnote Answers Live in {SEC} Filings,
             and What {XBRL} Tools Do to Financial Agents},
  year    = {2026},
  version = {0.9.3},
  doi     = {${SITE.doi}},
  url     = {https://${SITE.host}},
  note    = {${REPO}. MIT License}
}`;
