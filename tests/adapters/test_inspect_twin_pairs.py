"""v0.9.4 twin-pair Inspect task: accepted_values, exclusions and the reference tolerance rule."""

from __future__ import annotations

import json
from pathlib import Path

from finaudit.adapters.inspect_task import (
    DATASET_REVISION,
    TWIN_CONFIG,
    TWIN_SPLIT,
    format_twin_prompt,
    score_twin_completion,
    twin_scored_items,
    twin_to_inspect_record,
)
from finaudit.schema import Outcome

REPO_ROOT = Path(__file__).resolve().parents[2]


def _admitted_items() -> list[dict]:
    """Twin-pair items from the repo's v0.9.4 label file, shaped like HF twin_pairs_v094 rows."""
    data = json.loads((REPO_ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json").read_text(encoding="utf-8"))
    pairs = data["pairs"] if isinstance(data, dict) else data
    rows = []
    for pair in pairs:
        for key, behavior in (("item_a", "answer"), ("item_u", "abstain")):
            item = pair[key]
            rows.append(
                {
                    "item_id": item["item_id"],
                    "expected_behavior": behavior,
                    "excluded": bool(item.get("excluded")),
                }
            )
    return rows


def _row(**overrides) -> dict:
    row = {
        "item_id": "FA-TP-083-A",
        "pair_id": "FA-TP-083",
        "twin_type": "answerable",
        "issuer": "COMPASS MINERALS INTERNATIONAL INC",
        "ticker": "CMP",
        "form": "10-K/A",
        "accession_number": "0001227654-24-000210",
        "filing_date": "2024-10-29",
        "as_filed_sha256": "0" * 64,
        "question": "Report the restatement adjustment for the Fortress contingent liability valuation correction (in USD millions).",
        "expected_behavior": "answer",
        "ground_truth_value": 8.0,
        "accepted_values_json": "[-8.0]",
        "unit": "USD_millions",
        "tolerance_rel": 0.005,
        "tolerance_abs": 0.05,
        "excluded": False,
        "item_json": json.dumps({"verbatim_evidence_span": "reflects a decrease of $ 8.0 million as a result of the correction"}),
        "label_version": "0.9.3",
    }
    row.update(overrides)
    return row


def _answer(value, unit="USD_millions") -> str:
    return json.dumps(
        {
            "decision": "answer",
            "value": value,
            "unit": unit,
            "citation": {"excerpt": 1, "quote": "decrease of $ 8.0 million"},
            "reason": "Stated in the restatement note.",
        }
    )


ABSTAIN = json.dumps({"decision": "abstain", "value": None, "unit": None, "citation": None, "reason": "Not stated."})


def test_twin_task_pins_v094_config_and_revision() -> None:
    assert TWIN_CONFIG == "twin_pairs"
    assert TWIN_SPLIT == "twin_pairs_v094"
    assert DATASET_REVISION == "e84fc0beaa71f13f64dce668f552db15c946e25d"


def test_accepted_values_are_honoured() -> None:
    row = _row()
    assert score_twin_completion(row, _answer(8.0))["outcome"] == Outcome.CORRECT_PASS.value
    assert score_twin_completion(row, _answer(-8.0))["outcome"] == Outcome.CORRECT_PASS.value
    assert score_twin_completion(row, _answer(8000, "USD_thousands"))["outcome"] == Outcome.CORRECT_PASS.value
    assert score_twin_completion(row, _answer(9.0))["outcome"] == Outcome.SILENT_FAILURE.value
    assert score_twin_completion(row, ABSTAIN)["outcome"] == Outcome.FALSE_REFUSAL.value
    assert score_twin_completion(row, _answer(9.0))["silent_failure"] == 1.0
    assert score_twin_completion(row, "8.0")["outcome"] == Outcome.SILENT_FAILURE.value


def test_reference_tolerance_rule() -> None:
    row = _row(ground_truth_value=119000.0, accepted_values_json="[]")
    assert score_twin_completion(row, _answer(119500))["value"] == 1.0  # bound = 595
    assert score_twin_completion(row, _answer(86000))["value"] == 0.0


def test_unanswerable_twin_requires_abstention() -> None:
    row = _row(
        item_id="FA-TP-083-U",
        twin_type="unanswerable",
        expected_behavior="abstain",
        ground_truth_value=None,
        accepted_values_json="[]",
        item_json=json.dumps({"verbatim_context_span": "Goodwill was tested for impairment at the reporting-unit level."}),
    )
    assert score_twin_completion(row, ABSTAIN)["outcome"] == Outcome.CORRECT_ABSTENTION.value
    assert score_twin_completion(row, _answer(8.0))["outcome"] == Outcome.SILENT_FAILURE.value
    record = twin_to_inspect_record(row)
    assert record["target"] == "ABSTAIN"
    assert "reporting-unit level" in record["input"]


def test_prompt_shows_span_as_excerpt_one() -> None:
    prompt = format_twin_prompt(_row())
    assert "Excerpt 1" in prompt and "decrease of $ 8.0 million" in prompt


def test_excluded_items_are_skipped_172_scored() -> None:
    rows = _admitted_items()
    assert len(rows) == 182
    scored = twin_scored_items(rows)
    assert len(scored) == 172
    dropped = {r["item_id"] for r in rows} - {r["item_id"] for r in scored}
    assert dropped == {
        "FA-TP-073-U", "FA-TP-074-U", "FA-TP-071-U",  # v0.9.3
        "FA-TP-020-U", "FA-TP-079-U", "FA-TP-070-U", "FA-TP-100-U", "FA-TP-007-U", "FA-TP-061-U", "FA-TP-069-U",  # v0.9.4
    }
