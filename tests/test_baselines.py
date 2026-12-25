"""Offline unit tests for deterministic $0 baselines in tools/run_baselines.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import run_baselines as rb  # noqa: E402


def test_lure_extraction_covers_all_12_verified_tasks() -> None:
    doc = json.loads((ROOT / "tasks/verified_tasks.json").read_text(encoding="utf-8"))
    for task in doc["tasks"]:
        lure = rb.extract_face_value_lure(task)
        assert lure is not None, f"Failed to extract lure for {task['task_id']}"
        val, unit = lure
        assert isinstance(val, float) and isinstance(unit, str)


def test_always_abstain_and_always_face_value_offline(tmp_path: Path) -> None:
    doc = json.loads((ROOT / "tasks/verified_tasks.json").read_text(encoding="utf-8"))
    report = rb.run_all_baselines(doc["tasks"], cache_dir=tmp_path, offline=True)
    assert report["llm_cost_usd"] == 0.0
    assert report["n_tasks"] == 12

    abstain = report["baselines"]["always_abstain"]
    assert abstain["silent_failure_rate"] == 0.0
    assert abstain["coverage"] == 0.0
    assert abstain["counts"]["correct_abstention"] == 2
    assert abstain["counts"]["false_refusal"] == 10

    face = report["baselines"]["always_face_value"]
    assert face["silent_failure_rate"] == 1.0
    assert face["coverage"] == 1.0
    assert face["verified_accuracy"] == 0.0
    assert face["lure_adoption_rate"] == 1.0
    assert face["lure_adopted_count"] == 12


def test_xbrl_facts_only_with_synthetic_companyfacts_cache(tmp_path: Path) -> None:
    doc = json.loads((ROOT / "tasks/verified_tasks.json").read_text(encoding="utf-8"))
    az = next(t for t in doc["tasks"] if t["task_id"] == "FA-GLD-002")
    lyft = next(t for t in doc["tasks"] if t["task_id"] == "FA-GLD-006")

    # Seed minimal CompanyFacts for AutoZone (face LongTermDebt - Cash = $8,752,205 thousand)
    az_facts = {
        "facts": {
            "us-gaap": {
                "LongTermDebt": {"units": {"USD": [{"accn": az["filing"]["accession_number"], "val": 9078320000, "end": "2026-08-29", "filed": "2026-10-26"}]}},
                "CashAndCashEquivalentsAtCarryingValue": {"units": {"USD": [{"accn": az["filing"]["accession_number"], "val": 326115000, "end": "2026-08-29", "filed": "2026-10-26"}]}},
            }
        }
    }
    (tmp_path / "CIK0000866787.json").write_text(json.dumps(az_facts), encoding="utf-8")

    # Seed minimal CompanyFacts for Lyft (face Diluted EPS = $6.81)
    lyft_facts = {
        "facts": {
            "us-gaap": {
                "EarningsPerShareDiluted": {"units": {"USD/shares": [{"accn": lyft["filing"]["accession_number"], "val": 6.81, "end": "2025-12-31", "filed": "2026-02-11"}]}},
            }
        }
    }
    (tmp_path / "CIK0001759509.json").write_text(json.dumps(lyft_facts), encoding="utf-8")

    report = rb.run_all_baselines([az, lyft], cache_dir=tmp_path, offline=True)
    xbrl = report["baselines"]["xbrl_facts_only"]
    assert xbrl["silent_failure_rate"] == 1.0
    assert xbrl["lure_adoption_rate"] == 1.0
    assert xbrl["lure_adopted_count"] == 2
