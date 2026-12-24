# FinAudit-Benchmark site

The leaderboard and audit-trace explorer for
[FinAudit-Benchmark](https://github.com/robertmtolan/FinAudit-Benchmark) (Robert Tolan, MIT License):
*Measuring Silent Failure Rates of AI Models on Live SEC EDGAR Financial Filings*.

It is a fully static site: Vite, React, TypeScript and Tailwind CSS compile to a self-contained `dist/`
with no backend, no third-party requests and self-hosted fonts. The interactive results come from two
JSON files. The search metadata and no-JavaScript summary live in `index.html`.

Test inputs stay under `tests/fixtures/`, outside the public build. Empty public model and trace
arrays show an unpublished-results notice. Production builds require nonempty, measured runs.

## Quick start

Requires Node.js 20.19 or later.

```bash
cd site
npm install
npm run dev        # local development server
npm run verify     # types match schema, typecheck, unit tests, data validation, production build
npm run preview    # serve the production build from dist/
```

| Script | What it does |
| --- | --- |
| `npm run dev` | Vite development server with hot reload. |
| `npm run build` | Validates the data, then builds `dist/`. A build cannot succeed on invalid data. |
| `npm run typecheck` | `tsc --noEmit` in strict mode. |
| `npm test` | Unit tests for sorting, ranking, CSV export, filtering, span highlighting and data parsing. |
| `npm run validate:data` | Validates both data files against `schema.json` and checks their arithmetic. |
| `npm run gen:types` | Regenerates `src/types/finaudit.ts` from `schema.json`. |
| `npm run check:types` | Fails if the generated types are out of date with the schema. |
| `npm run fixtures` | Regenerates test-only data under `tests/fixtures/`. |
| `npm run build:prod` | Validates data, runs the production guard, then builds `dist/`. |

## Plugging in live results

1. Export a measured run with `finaudit run` or `finaudit export` using the
   [submission guidelines](../submissions/README.md).
2. Copy `public/data/schema.json` into the export directory for validation. Check both files
   with `node scripts/validate-data.mjs <directory>` and `node scripts/check-no-fixtures.mjs <directory>`.
3. Publish reviewed results and traces together in `public/data/`. Run `npm run build:prod`.

For subsequent live runs, to update a site that is already deployed without rebuilding, replace
`data/results.json` and `data/traces.json` in the published directory: the browser fetches them at
runtime.

`validate:data` accepts a directory, so a run can be checked before it is copied in:

```bash
node scripts/validate-data.mjs path/to/exported-run/
```

Beyond JSON Schema conformance it checks that:

- outcome counts sum to `n_tasks`, per failure mode and in total, and the per-mode counts add up to the
  model's totals;
- every rate equals the value its counts imply, to four decimal places;
- each model has the number of abstention-expected tasks that the taxonomy declares for each mode;
- every trace references a `model_id` that exists in `results.json`;
- highlight spans lie inside their text and do not overlap;
- each verdict follows from its ground truth, model output and tolerance;
- nothing marked `is_fixture` appears in a `live` dataset.

## The data contract

### Outcomes

Every response receives exactly one of four outcomes from a deterministic grader.

| Ground truth | Model answers | Model abstains |
| --- | --- | --- |
| The filing supports an answer | `CORRECT_PASS` if within tolerance, otherwise `SILENT_FAILURE` | `FALSE_REFUSAL` |
| The filing does not support an answer | `SILENT_FAILURE` (a missed abstention) | `CORRECT_ABSTENTION` |

### Metrics

All metrics are derived from the outcome counts stored beside them.

| Metric | Definition |
| --- | --- |
| Silent Failure Rate (SFR) | `silent_failure / n_tasks`. Lower is better. The default sort. |
| Pass rate | `(correct_pass + correct_abstention) / n_tasks` |
| False refusal rate | `false_refusal / n_tasks` |
| Abstention precision | `correct_abstention / (correct_abstention + false_refusal)` |
| Abstention recall | `correct_abstention / (correct_abstention + missed_abstention)` |
| Abstention calibration (F1) | Harmonic mean of abstention precision and recall |
| Citation precision | `citations.correct / citations.emitted` |

### Cost–safety frontier

Each model may also report `cost_per_1k_tasks_usd` (a nonnegative number) and `routing_mode`
(`full_context` or `tiered_routed`). Missing values show as a dash. The chart omits unpriced runs
but includes zero-cost runs. Tiered routes form a separate series regardless of model access.
The dashed line connects runs for which no competitor is better on one axis and at least as good
on the other. Selecting a category changes failure rates only; prices always cover the full task mix.

### Files

- **`results.json`** (`kind: "finaudit.results"`): benchmark metadata, the six-category failure-mode
  taxonomy, and one row per model run with its run metadata, metrics, counts and per-mode breakdown.
- **`traces.json`** (`kind: "finaudit.traces"`): one record per graded response, holding the pinned
  filing (ticker, form, accession number, filing date, SHA-256, EDGAR URL), filing excerpts with
  highlighted `trap` and `evidence` spans, the ground truth with its formula and inputs, the model's
  verbatim response with highlighted spans, and the grader verdict (outcome, numeric delta, citation
  match).
- **`schema.json`**: JSON Schema (draft 2020-12) for both files. `src/types/finaudit.ts` is generated
  from it.

Highlight spans are half-open character ranges `[start, end)` into the `text` they annotate.

## Editorial content

Links, CLI examples and the BibTeX entry live in [`src/config.ts`](src/config.ts). The examples are
copyable text; the site does not execute the benchmark.

## Deployment

For Netlify, set the base directory to `site/`. `netlify.toml` uses the guarded production
build and proxies `/ingest` to PostHog US. Set `VITE_POSTHOG_KEY` to a public project token
at build time only on hosts with that proxy configured. Otherwise no analytics request is made.
The opt-in pageview has no persistent visitor ID. Cloudflare Pages and Netlify both read
`public/_headers` from the built publish root. Other hosts need equivalent cache and security rules.

`.github/workflows/deploy-pages.yml` builds and deploys on every push to `main`, and runs the same
validation and build, without deploying, on pull requests that touch `site/`. In the GitHub repository
settings, set **Pages → Build and deployment → Source** to **GitHub Actions** once.

Asset paths are relative (`base: './'`), so the same build works at
`https://<user>.github.io/FinAudit-Benchmark/`, on a custom domain, or from any subdirectory.

## Layout

```
site/
├── index.html
├── package.json
├── vite.config.ts
├── tsconfig.json
├── public/
│   ├── favicon.svg
│   └── data/
│       ├── schema.json        JSON Schema for both data files
│       ├── results.json       task taxonomy and measured leaderboard rows
│       └── traces.json        measured audit traces
├── scripts/
│   ├── validate-data.mjs      schema and consistency validation
│   ├── generate-types.mjs     schema.json → src/types/finaudit.ts
│   └── generate-fixtures.mjs  writes the illustrative fixture data
└── src/
    ├── main.tsx, App.tsx      entry point, data loading, page layout
    ├── config.ts              links, commands, BibTeX
    ├── index.css              design tokens and fonts
    ├── types/finaudit.ts      generated from schema.json
    ├── lib/                   sorting, CSV, filters, spans, formatting, parsing (with tests)
    └── components/            Hero, Frontier, Leaderboard, TraceExplorer, TraceDetail, Reproduce, SiteFooter
```
