# FinAudit-Benchmark → Inspect Evals Register

Owner: [Robert Tolan](https://roberttolan.com). Status: unpublished; model evidence `[PENDING_VERIFIED_RUN]`.

Use the [Register guide](https://github.com/UKGovernmentBEIS/inspect_evals/blob/main/register/README.md).
Under the current [contribution policy](https://github.com/UKGovernmentBEIS/inspect_evals/blob/main/CONTRIBUTING.md),
new evaluations stay in the author's repository. Submit **one registration issue**;
after approval the bot opens the listing PR. Do not send a new implementation PR.

## Files and listing

```text
FinAudit-Benchmark/
  pyproject.toml                       # inspect extra and entry point
  finaudit/adapters/inspect_task.py    # finaudit(), scorer, sample construction
  finaudit/tasks/live_tasks.json        # versioned input and private-to-grader fields
  finaudit/grader.py
  data/manifests/pilot_index.json       # index plus adjacent accession manifests
  tests/adapters/test_adapters.py
inspect_evals/                         # separate repository
  register/finaudit/eval.yaml          # bot-generated listing; ID from directory
```

Review the generated `eval.yaml` against this template. Replace both angle-bracket
fields with published identifiers before validation; do not invent a paper link,
baseline or `evaluation_report`.

```yaml
full_title: "FinAudit-Benchmark: Silent Failures on SEC Filings"
common_title: FinAudit-Benchmark
description: Measures numerical accuracy and abstention on supplied SEC filing excerpts using deterministic scoring.
arxiv: "<versioned arXiv abstract URL>"
contributors: [robertmtolan]
tags: [finance, question-answering]
tasks:
  - name: finaudit
    task_path: finaudit/adapters/inspect_task.py
source:
  repository_url: https://github.com/robertmtolan/FinAudit-Benchmark
  repository_commit: "<full 40-character public commit SHA>"
  maintainers: [robertmtolan]
```

## Verify before submission

From the FinAudit-Benchmark root, use Python 3.11+ and a clean environment:

```sh
python -m pip install -e ".[dev,inspect,hf]"
finaudit verify
python -m pytest -q tests/adapters/test_adapters.py::test_inspect_records_and_scorer
python -c "from inspect_ai import Task; from finaudit.adapters.inspect_task import finaudit,build_inspect_records; t=finaudit(); assert isinstance(t, Task) and t.scorer and len(t.dataset)==len(build_inspect_records())>0"
uvx inspect-evals-lint --preset single-eval --all
```

The linter is advisory. Review findings against the [rule index](https://inspect-evals-lint.generality.org/CHECKS/);
the register owns the listing. The unit test alone can pass without Inspect installed.
Check the generated usage instructions in a fresh checkout: plain `uv sync` currently
omits the `inspect` extra. Require `uv sync --extra inspect` or agree on a dependency
change before listing. Confirm the bot recognizes the aliased `@inspect_task` decorator.

With cost approval, set `MODEL_A` and `MODEL_B` to distinct real Inspect provider/model
identifiers and configure credentials privately. Run both commands in Bash, without a limit:

```sh
inspect eval finaudit/adapters/inspect_task.py@finaudit --model "${MODEL_A:?}" --log-dir logs/register-a
inspect eval finaudit/adapters/inspect_task.py@finaudit --model "${MODEL_B:?}" --log-dir logs/register-b
```

## Registration and PR checklist

- [ ] Publish the paper on arXiv and pin the public source revision. Check for duplicate
  `finaudit` task and listing IDs. Verify the packaged task file and all accession digests.
- [ ] Review transcripts for every task: no targets in prompts, no sample errors,
  correct IDs, numeric tolerances, abstention and refusal outcomes. Reconcile metadata
  with `grade_prediction`. Inspect reports accuracy; silent failure is per-sample metadata.
  Use the default task set and full context: the scorer loads the default set, and the
  adapter's routing flag is metadata, not an extractor call.
- [ ] File the [Register Eval Submission](https://github.com/UKGovernmentBEIS/inspect_evals/issues/new?template=register-submission.yml)
  with the versioned arXiv link and `https://github.com/robertmtolan/FinAudit-Benchmark/blob/<SHA>/finaudit/adapters/inspect_task.py`.
  The submitter is automatically a maintainer. Add a line anchor if the file gains another task.
- [ ] Review the bot PR, pin, description, install instructions and lint report. From
  the `inspect_evals` checkout containing the listing, run `uv sync --group dev`, then
  `uv run python -c "from inspect_evals.metadata import load_listing; load_listing()"` and
  `make check`. Resolve failed checks with the maintainer.
- [ ] After review for secrets, personal paths and redistribution rights, manually
  upload both complete `.eval` logs to the store specified on the PR. Confirm receipt
  on the PR and wait for maintainer verification. Robert reviews generated work and
  personally answers human comments. Record the merged URL, not a submission as adoption.
- [ ] For later changes, record score-affecting revisions and request a new pin by issue
  unless pre-approved to update the register. Never reuse logs from another revision.
