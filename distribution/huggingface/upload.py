"""Prepare a verified public numeric subset; only --upload opens a Hub review PR."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from edgar_pipeline.hf_export import HuggingFaceExporter
from edgar_pipeline.verifier import load_tasks_from_path

ROOT = Path(__file__).resolve().parents[2]
REPO = "robertmtolan/FinAudit-Benchmark"


def prepare(tasks_path: Path, out: Path) -> list[str]:
    tasks = load_tasks_from_path(tasks_path)
    if len({task.task_id for task in tasks}) != len(tasks):
        raise ValueError("Duplicate task IDs")
    if any(task.split != "public_dev" or task.version != "1.0" for task in tasks):
        raise ValueError("This kit accepts only reviewed public_dev numeric tasks at version 1.0")

    export = HuggingFaceExporter(data_dir=ROOT / "data/filings").export(
        tasks, out, require_verification=True
    )
    index = json.loads((ROOT / "data/manifests/pilot_index.json").read_text(encoding="utf-8"))
    pins = {
        (row["cik"], row["accession_number"]): row["sha256"]
        for row in index["filings"] if row["verified"] is True
    }
    for line in export.jsonl_files["public_dev"].read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if not row["provenance_verified"] or pins.get(
            (row["cik"], row["accession_number"])
        ) != row["filing_sha256"]:
            raise ValueError(f"Unverified pilot filing for {row['task_id']}")

    # Retain generated front matter, split tables, canary and checksums. Describe
    # only this subset, without assuming XBRL was downloaded for every filing.
    card = export.dataset_card_path.read_text(encoding="utf-8")
    front, body = card.split("\n# FinAudit-Benchmark", 1)
    _, tables = body.split("## Dataset Splits", 1)
    readme = f"""{front}
# FinAudit-Benchmark: public numeric subset (v1.0)

By [Robert Tolan](https://roberttolan.com) · [Methodology](https://finaudit.roberttolan.com/llms-full.txt)

This release contains {len(tasks)} verified numeric tasks, not model results or the
full abstention benchmark. Use for evaluation, not training or investment advice.
Keep answer keys and formulas out of model inputs. The exporter checks cached
SEC document digests, evidence quotes, units and formulas; these checks cannot
establish that an interpretation is correct. XBRL checks apply to XBRL evidence.
MIT covers original benchmark material; review source filings separately.

## Dataset Splits{tables}"""
    (out / "README.md").write_text(readme, encoding="utf-8")
    return ["README.md", "dataset_info.json", "data/public_dev.jsonl", "data/public_dev.parquet"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    parser.add_argument("--upload", action="store_true", help="Submit the reviewed files to the Hub")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        out = Path(directory)
        files = prepare(args.tasks, out)
        print((out / "README.md").read_text(encoding="utf-8"))
        if args.upload:
            from huggingface_hub import HfApi

            result = HfApi().upload_folder(
                repo_id=REPO, repo_type="dataset", folder_path=out,
                allow_patterns=files, create_pr=True,
                commit_message="Review verified FinAudit-Benchmark public numeric tasks",
            )
            print(result.pr_url)


if __name__ == "__main__":
    main()
