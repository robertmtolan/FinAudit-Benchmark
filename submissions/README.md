# Leaderboard Submissions

Submit verified, reproducible model runs here via Pull Request.

Each submission folder `submissions/<org>_<model>_<YYYYMMDD>/` should contain:
- `results.json` — Validated against `site/public/data/schema.json` (`dataset_status: "live"`, `is_fixture: false`, including `cost_per_1k_tasks_usd` and `routing_mode`)
- `traces.json` — Full per-task audit traces (`is_fixture: false`)
- `run_command.txt` — Exact reproducible command (`inspect eval finaudit ...`, `lm_eval ...`, or `finaudit run ...`)

Note: The live site at `https://finaudit.roberttolan.com` enforces `site/scripts/check-no-fixtures.mjs` in CI/CD so illustrative fixtures can never be deployed to production.
