# FinAudit-Benchmark → EleutherAI LM Evaluation Harness

Robert Tolan · [source](https://github.com/robertmtolan/FinAudit-Benchmark) ·
[contribution guide](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/CONTRIBUTING.md) ·
[new task guide](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/new_task_guide.md)

Main task: `finaudit`, zero-shot generated answers on pinned SEC excerpts.
No public comparison run of the harness tasks has been published. Do not claim equivalence with the agent-harness results.

## Local contract and loader check

Run at the FinAudit-Benchmark root. The local `dataset_kwargs.data_files.test` is relative
to the working directory. Use a current harness with `validate` and `TaskManager.load`;
record the installed version. No inference is needed for these checks.

```sh
python -m pip install -e ".[dev,hf,lmeval]"
python -m pip show lm-eval
finaudit verify
python -m pytest -q tests/adapters/test_adapters.py::test_lm_eval_yaml_and_functions
lm-eval validate --tasks finaudit --include_path finaudit/adapters/lm_eval
```

Discovery is not execution. The unit test strips `!function` tags; also exercise
the real loader on `finaudit/adapters/lm_eval/finaudit.yaml`. Run this Python
block in the same environment. Stop if the loader cannot resolve the callbacks
from `finaudit/adapters/lm_eval_task.py` or if the dataset changes shape.

```python
from lm_eval.tasks import TaskManager
from finaudit.adapters import lm_eval_task as reference

manager = TaskManager(include_path="finaudit/adapters/lm_eval")
task = manager.load("finaudit")["tasks"]["finaudit"]
docs = list(task.test_docs())
expected = reference.load_lm_eval_docs()
assert [d["task_id"] for d in docs] == [d["task_id"] for d in expected]
assert task.config.output_type == "generate_until"
assert task.config.generation_kwargs["until"] == ["\n---"]
assert task.higher_is_better() == {"pass_rate": True, "silent_failure_rate": False}
for doc, original in zip(docs, expected, strict=True):
    assert task.doc_to_text(doc) == reference.doc_to_text(original)
    assert task.doc_to_target(doc) == reference.doc_to_target(original)
    for completion in ("ABSTAIN", original["display_answer"]):
        assert task.process_results(doc, [completion]) == reference.process_results(original, [completion])
```

These are grader checks, not model results. Both metrics use `mean` over all
tasks. Silent failure is not `1 - pass_rate` because false refusals are separate.
The task prompt is `format_task_prompt`, without Inspect's extra system message.

## Upstream PR checklist

- [ ] Check existing names and agree on scope with maintainers. Provide a short
  motivation, reference code, dataset URL and license, paper and public model
  comparison when available. Identify missing references explicitly.
- [ ] In the harness fork create `lm_eval/tasks/finaudit/{README.md,finaudit.yaml,utils.py}`;
  link the task from `lm_eval/tasks/README.md`. Use sibling `!function utils.doc_to_text`,
  `utils.doc_to_target` and `utils.process_results` for portable resolution. Arrange a
  reviewed dependency or self-contained grader with identical tests; no imports from a
  developer checkout. Test in a clean environment without the editable FinAudit-Benchmark install.
- [ ] Replace the root-relative file with a revision-pinned, redistributable copy of
  the **same nested records**, including required abstentions. The numeric Hub export
  is a different schema and cannot replace this test set. Verify IDs, excerpts, SHA-256,
  answer visibility, units, split, stop string, token limit, deterministic generation,
  aggregation, metric direction and version. Bump version and changelog on behavior changes.
- [ ] From the harness root, install and check the proposed task:

```sh
python -m pip install -e ".[dev]" pre-commit
pre-commit install
lm-eval validate --tasks finaudit
python -m scripts.write_out --tasks finaudit --sets test --num_fewshot 0 --num_examples 6 --output_base_path logs/prompts
pre-commit run --all-files
python -m pytest --showlocals -s -vv -n=auto --ignore=tests/models/test_openvino.py
```

- [ ] Inspect every pilot prompt. Repeat the loader test against the fork using
  `TaskManager()` and a separate reference environment. Replay identical completions
  through both graders and explain each discrepancy. After explicit compute approval,
  install the `hf` backend and run a real accessible model with immutable revision (Bash):

```sh
lm-eval run --model hf --model_args "pretrained=${MODEL_ID:?},revision=${MODEL_REVISION:?}" --tasks finaudit --num_fewshot 0 --log_samples --output_path logs/finaudit
```

- [ ] Record command, revisions, decoding, task counts, limitations and verified
  comparison in the README. Complete the guide's Task Validity Checklist: literature
  status, citation, reference implementation and replay; mark the main variant, what
  each variant evaluates and which published setup it matches, or state not applicable.
- [ ] Open a descriptive PR against `main` with scope, test evidence and links.
  Complete EleutherAI's CLA when prompted. Review CI and human feedback; only record
  upstream adoption after merge. Do not publish test completions as runs.
