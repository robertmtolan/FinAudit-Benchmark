const REPO = 'https://github.com/robertmtolan/FinAudit-Benchmark';

export const SITE = {
  name: 'FinAudit-Benchmark',
  author: 'Robert Tolan',
  host: 'finaudit.roberttolan.com',
  license: 'MIT',
  doi: '10.5281/zenodo.25619828',
  links: {
    home: 'https://roberttolan.com',
    repo: REPO,
    license: `${REPO}/blob/main/LICENSE`,
    paper: '/paper/finaudit.pdf',
    huggingface: 'https://huggingface.co/datasets/robertmtolan/FinAudit-Benchmark',
    zenodo: 'https://doi.org/10.5281/zenodo.25619828',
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
  { label: 'Inspect AI', command: 'inspect eval finaudit --model <provider>/<model> --log-dir logs/' },
  {
    label: 'LM Eval',
    command: 'lm_eval --tasks finaudit --model hf \\\n  --model_args pretrained=<org>/<model> \\\n  --output_path results/ --log_samples',
  },
  { label: 'FinAudit-Benchmark CLI', command: 'finaudit verify\nfinaudit run --provider openai --model gpt-5 --routing-mode tiered_routed --extractor-model gpt-4.1-mini --out-dir logs/audit' },
] as const;

export const BIBTEX = `@dataset{tolan2026finaudit,
  author  = {Tolan, Robert},
  title   = {{FinAudit-Benchmark}: Measuring Silent Failure Rate,
             Selective Abstention, and Routing Efficiency on Pinned Global Primary Filings},
  year    = {2026},
  version = {0.9.0},
  doi     = {${SITE.doi}},
  url     = {https://${SITE.host}},
  note    = {${REPO}. MIT License}
}`;
