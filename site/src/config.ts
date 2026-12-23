const REPO = 'https://github.com/robertmtolan/FinAudit-Benchmark';

export const SITE = {
  name: 'FinAudit-Benchmark',
  author: 'Robert Tolan',
  host: 'finaudit.roberttolan.com',
  license: 'MIT',
  links: {
    repo: REPO,
    license: `${REPO}/blob/main/LICENSE`,
    newPullRequest: `${REPO}/compare`,
  },
  data: {
    results: 'data/results.json',
    traces: 'data/traces.json',
    schema: 'data/schema.json',
  },
} as const;

export const COMMANDS = [
  { label: 'Inspect AI', command: 'inspect eval finaudit --model <provider>/<model> --log-dir logs/' },
  {
    label: 'LM Eval',
    command: 'lm_eval --tasks finaudit --model hf \\\n  --model_args pretrained=<org>/<model> \\\n  --output_path results/ --log_samples',
  },
  { label: 'FinAudit CLI', command: 'finaudit run' },
] as const;

export const BIBTEX = `@misc{tolan2027finaudit,
  author = {Tolan, Robert},
  title  = {{FinAudit-Benchmark}: Measuring Silent Failure Rates
            of {AI} Models on Live {SEC} {EDGAR} Financial Filings},
  year   = {2027},
  url    = {https://${SITE.host}},
  note   = {${REPO}. MIT License}
}`;
