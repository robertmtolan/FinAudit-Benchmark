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
  { label: 'FinAudit CLI', command: 'finaudit verify\nfinaudit run --provider openai --model gpt-5 --routing-mode tiered_routed --extractor-model gpt-4.1-mini --out-dir logs/audit' },
] as const;

export const BIBTEX = `@software{tolan2026finaudit,
  author = {Tolan, Robert},
  title  = {{FinAudit-Benchmark}: Measuring Silent Failure Rate,
            Selective Abstention, and Routing Efficiency on Pinned {SEC} {EDGAR} Filings},
  year   = {2026},
  url    = {https://${SITE.host}},
  note   = {${REPO}. MIT License}
}`;
