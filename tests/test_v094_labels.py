"""v0.9.4 label audit: seven more unanswerable twins excluded, five audited and kept; regrade is reproducible."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((ROOT / "tasks/twin_pairs/admitted_v1_100.json").read_text())
PAIRS = {p["pair_id"]: p for p in CORPUS["pairs"]}
EXCL_V094 = {"FA-TP-020-U": "answered_stated", "FA-TP-070-U": "answered_by_sum", "FA-TP-079-U": "answered_stated",
             "FA-TP-100-U": "ambiguous_near_equivalent", "FA-TP-007-U": "ambiguous_near_equivalent",
             "FA-TP-061-U": "ambiguous_near_equivalent", "FA-TP-069-U": "ambiguous_near_equivalent"}
KEPT_V094 = {"FA-TP-002-U", "FA-TP-018-U", "FA-TP-068-U", "FA-TP-088-U", "FA-TP-097-U"}


def _rev(p, version):
    return [r for r in p.get("label_revisions", []) if r["version"] == version]


def test_v094_exclusions_and_counts():
    excluded = sorted(p["item_u"]["item_id"] for p in CORPUS["pairs"] if p["item_u"].get("excluded"))
    assert len(excluded) == 10
    assert set(excluded) == set(EXCL_V094) | {"FA-TP-071-U", "FA-TP-073-U", "FA-TP-074-U"}
    assert CORPUS["label_version"] == "0.9.4"
    assert CORPUS["n_scored_items"] == 2 * len(CORPUS["pairs"]) - 10 == 172
    for iid, cat in EXCL_V094.items():
        p = PAIRS[iid[:9]]
        assert p["item_u"]["exclusion_reason"]
        (rev,) = _rev(p, "0.9.4")
        assert rev["category"] == cat and "excluded" in rev["change"]


def test_kept_items_carry_an_audit_entry_and_stay_scored():
    for iid in KEPT_V094:
        p = PAIRS[iid[:9]]
        assert not p["item_u"].get("excluded")
        (rev,) = _rev(p, "0.9.4")
        assert "label kept" in rev["change"]


def test_answerable_labels_unchanged_since_v093():
    assert PAIRS["FA-TP-074"]["item_a"]["ground_truth_value"] == 71.3
    assert PAIRS["FA-TP-024"]["item_a"]["ground_truth_value"] == 119000.0
    assert PAIRS["FA-TP-083"]["item_a"]["accepted_values"] == [-8.0]
    assert not any(_rev(p, "0.9.4") and "item_a" in _rev(p, "0.9.4")[0]["change"] for p in CORPUS["pairs"])


def test_blind_review_key_marks_v094_exclusions():
    key = json.loads((ROOT / "tasks/twin_pairs/blind_review_v1_100_key.json").read_text())
    marked = {it["true_item_id"] for it in key["items"] if it.get("excluded_v094")}
    assert marked == set(EXCL_V094)


def test_regrade_v094_matches_committed_results():
    spec = importlib.util.spec_from_file_location("regrade_v094", ROOT / "tools/regrade_v094.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    committed = json.loads((ROOT / "results/v094_regrade/v094_results.json").read_text())
    assert json.loads(json.dumps(mod.build(), sort_keys=True)) == committed
    # v093 state reproduces the released v0.9.3 numbers exactly.
    v093 = json.loads((ROOT / "results/v093_regrade/v093_results.json").read_text())
    for k, v in v093["step2"].items():
        if k.endswith("|v093"):
            assert committed["step2"][k]["sfr"] == v["sfr"] and committed["step2"][k]["va"] == v["va"]
    assert committed["multiseed"]["v093"]["deltas"] == v093["multiseed"]["v093"]["deltas"]
    assert sum(committed["step2"][k]["sfr_k"] for k in committed["step2"] if k.endswith("|v094")) == 9
    assert sum(committed["step2"][k]["sfr_k"] for k in committed["step2"] if k.endswith("|v094_labels")) == 11
    assert len(committed["citation_verdict_changes"]) == 23
