"""v0.9.3 label corrections (docs/labels_audit.md) and the saved-run regrade."""
import importlib.util
import json
from pathlib import Path

from finaudit.twin_metrics import TwinItemOutcome, grade_item_outcome

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((ROOT / "tasks/twin_pairs/admitted_v1_100.json").read_text())
PAIRS = {p["pair_id"]: p for p in CORPUS["pairs"]}


def test_corpus_header_counts():
    # The corpus file now carries v0.9.4 labels; the three v0.9.3 exclusions are identified by their revision log.
    excluded93 = sorted(p["item_u"]["item_id"] for p in CORPUS["pairs"]
                        if any(r["version"] == "0.9.3" and "excluded" in r["change"] for r in p.get("label_revisions", [])))
    assert excluded93 == ["FA-TP-071-U", "FA-TP-073-U", "FA-TP-074-U"]
    assert 2 * len(CORPUS["pairs"]) - len(excluded93) == 179
    for p in CORPUS["pairs"]:
        if p["item_u"].get("excluded"):
            assert p["item_u"]["exclusion_reason"]
            assert any(r["version"] in ("0.9.3", "0.9.4") and "excluded" in r["change"] for r in p.get("label_revisions", []))


def test_corrected_ground_truths():
    assert PAIRS["FA-TP-074"]["item_a"]["ground_truth_value"] == 71.3
    assert PAIRS["FA-TP-024"]["item_a"]["ground_truth_value"] == 119000.0
    assert PAIRS["FA-TP-083"]["item_a"]["accepted_values"] == [-8.0]


def test_accepted_values_are_graded_as_correct():
    base = dict(pair_id="FA-TP-083", item_id="FA-TP-083-A", cik="0", twin_type="answerable", failure_mode="x",
                abstained=False, ground_truth_value=8.0, tolerance_abs=0.05, tolerance_rel=0.005, citation_verified=True)
    assert grade_item_outcome(TwinItemOutcome(**base, predicted_value=-8.0, accepted_values=[-8.0])).verified_correct
    assert not grade_item_outcome(TwinItemOutcome(**base, predicted_value=-8.0)).verified_correct
    assert not grade_item_outcome(TwinItemOutcome(**base, predicted_value=-4.0, accepted_values=[-8.0])).verified_correct


def test_regrade_matches_committed_results():
    spec = importlib.util.spec_from_file_location("regrade_v093", ROOT / "tools/regrade_v093.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    committed = json.loads((ROOT / "results/v093_regrade/v093_results.json").read_text())
    assert json.loads(json.dumps(mod.build(), sort_keys=True)) == committed
    ms = committed["multiseed"]["v093"]
    assert ms["aggregate"]["deepseek-v4.1-flash|both"]["va"]["mean"] == 96.5
    assert ms["deltas"]["glm-5.3-flash|both - text_only"]["pooled_va_ci"] == [-2.7, 5.9]
    assert committed["step2"]["grok-4.7-low|v093"]["va"] == 100.0
