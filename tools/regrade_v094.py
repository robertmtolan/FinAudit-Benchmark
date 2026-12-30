#!/usr/bin/env python3
"""Regrade the saved agent trajectories under the v0.9.4 labels and citation verifier (no new model runs).

Inputs
  results/v094_regrade/trajectory_outcomes.csv.gz  the v0.9.3 graded outcomes (3,480 rows) plus
                                                   citation_quote (the model's quote) and
                                                   citation_verified_v094 (tools/recheck_citations_v094.py)
  tasks/twin_pairs/admitted_v1_100.json            v0.9.4 labels (10 excluded unanswerable twins)

Output
  results/v094_regrade/v094_results.json with three states, so each change can be read on its own:
    v093         v0.9.3 labels (3 exclusions), citation verdicts as run   (= results/v093_regrade 'v093')
    v094_labels  v0.9.4 labels (10 exclusions), citation verdicts as run   (label effect)
    v094         v0.9.4 labels, v0.9.4 citation verifier                    (label + scorer effect)

Scoring code is shared with tools/regrade_v093.py. See docs/labels_audit.md.

    python tools/regrade_v094.py            # writes results/v094_regrade/v094_results.json
    python tools/regrade_v094.py --check    # fails if the committed JSON differs
"""
from __future__ import annotations

import argparse
import csv
import gzip
import importlib.util
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ROOT / "results/v094_regrade/trajectory_outcomes.csv.gz"
CORPUS = ROOT / "tasks/twin_pairs/admitted_v1_100.json"
OUT = ROOT / "results/v094_regrade/v094_results.json"

_spec = importlib.util.spec_from_file_location("regrade_v093", ROOT / "tools/regrade_v093.py")
v093 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v093)
SEEDS, MODELS, CONDS = v093.SEEDS, v093.MODELS, v093.CONDS
STATES = ("v093", "v094_labels", "v094")


def load_outcomes():
    with gzip.open(OUTCOMES, "rt") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["seed"] = int(r["seed"])
        for k in ("invalid_format", "abstained", "citation_verified", "citation_verified_v094", "xbrl_queried"):
            r[k] = r[k] == "1"
        for k in ("predicted_value", "ground_truth_value_as_run", "lure_value"):
            r[k] = v093.num(r[k])
        for k in ("tolerance_abs", "tolerance_rel", "steps", "latency_ms"):
            r[k] = float(r[k])
        r["n_tool_calls"] = int(r["n_tool_calls"])
    return rows


def load_labels():
    """Gold values (unchanged since v0.9.3) and exclusions by label version."""
    labels = {}
    for p in json.loads(CORPUS.read_text())["pairs"]:
        a, u = p["item_a"], p["item_u"]
        labels[a["item_id"]] = {"gold": [a["ground_truth_value"]] + list(a.get("accepted_values") or []), "excl": set()}
        versions = {r["version"] for r in p.get("label_revisions", []) if "excluded" in r.get("change", "")}
        if u.get("excluded"):
            assert versions & {"0.9.3", "0.9.4"}, u["item_id"]
        labels[u["item_id"]] = {"gold": [], "excl": versions}
    return labels


def apply_state(rows, labels, state):
    allowed = {"0.9.3"} if state == "v093" else {"0.9.3", "0.9.4"}
    out = []
    for r in rows:
        lab = labels[r["item_id"]]
        if r["twin_type"] == "unanswerable" and lab["excl"] & allowed:
            continue
        r2 = {k: v for k, v in r.items() if k != "_e"}
        r2["gold"] = lab["gold"]
        if state == "v094":
            r2["citation_verified"] = r["citation_verified_v094"]
        out.append(r2)
    return out


def step2_section(rows, labels):
    out, modes = {}, defaultdict(list)
    for tag in STATES:
        for m in sorted({r["model"] for r in rows}):
            rs = apply_state([r for r in rows if r["model"] == m], labels, tag)
            sm = v093.summarize(rs)
            sm["va_wilson"] = v093.wilson(sm["counts"]["va"], sm["n"])
            sm["pja_wilson"] = v093.wilson(sm["counts"]["pja"], sm["pja_complete_pairs"])
            sm["sfr_k"] = sm["counts"]["sf"]
            sm["tools"] = round(sum(r["n_tool_calls"] for r in rs) / len(rs), 2)
            sm["latency_s"] = round(sum(r["latency_ms"] for r in rs) / len(rs) / 1000, 1)
            out[f"{m}|{tag}"] = sm
            for key in ("failure_mode", "split", "all"):
                g = defaultdict(list)
                for r in rs:
                    g["All" if key == "all" else r[key]].append(r)
                for k, v in g.items():
                    modes[(tag, k)].append(v093.summarize(v))
    mode_out = {f"{t}|{k}": {m: round(statistics.mean(s[m] for s in v), 1) for m in ("va", "pja", "sfr", "ifr", "lar")}
                | {"pairs": v[0]["n_pairs"], "complete_pairs": v[0]["pja_complete_pairs"]} for (t, k), v in modes.items()}
    return out, mode_out


def multiseed_section(rows, labels):
    raw = {(s, m): [r for r in rows if r["seed"] == s and r["model"] == m] for s in SEEDS for m in MODELS}
    for k, v in raw.items():
        assert len(v) == 300, (k, len(v))
    ms = {}
    for tag in STATES:
        per = {}
        for (s, m), rs in raw.items():
            rs = apply_state(rs, labels, tag)
            for c in CONDS:
                cr = [r for r in rs if r["condition"] == c]
                per[(s, m, c)] = (v093.summarize(cr), cr)
        agg = {f"{m}|{c}": {k: {"mean": round(statistics.mean(per[(s, m, c)][0][k] for s in SEEDS), 1),
                                "std": round(statistics.stdev(per[(s, m, c)][0][k] for s in SEEDS), 1),
                                "min": min(per[(s, m, c)][0][k] for s in SEEDS), "max": max(per[(s, m, c)][0][k] for s in SEEDS)}
                            for k in ("va", "pja", "ans_va", "abstain_u", "sfr", "ifr")} for m in MODELS for c in CONDS}
        deltas = {}
        for m in MODELS:
            for t, b in [("both", "text_only"), ("filing_xbrl", "both"), ("empty_control", "both"), ("xbrl_only", "text_only")]:
                ps = [round(per[(s, m, t)][0]["va"] - per[(s, m, b)][0]["va"], 1) for s in SEEDS]
                pp = [round(per[(s, m, t)][0]["pja"] - per[(s, m, b)][0]["pja"], 1) for s in SEEDS]
                pf = [round(per[(s, m, t)][0]["sfr"] - per[(s, m, b)][0]["sfr"], 1) for s in SEEDS]
                point, boots, ci = v093.pooled_delta(per, m, t, b)
                deltas[f"{m}|{t} - {b}"] = {"per_seed_va": ps, "mean_va": round(statistics.mean(ps), 1), "std_va": round(statistics.stdev(ps), 1),
                                            "per_seed_pja": pp, "per_seed_sfr": pf, "mean_sfr": round(statistics.mean(pf), 1),
                                            "pooled_va": round(point[0], 1), "pooled_va_ci": ci(boots["va"]),
                                            "pooled_pja": round(point[1], 1), "pooled_pja_ci": ci(boots["pja"]),
                                            "pooled_sfr": round(point[2], 1), "pooled_sfr_ci": ci(boots["sfr"])}
        s42 = {}
        for m in MODELS:
            s42[m] = {c: {k: per[(42, m, c)][0][k] for k in ("va", "pja", "ans_va", "abstain_u", "cit_ans", "sfr", "ifr", "n")} for c in ("text_only", "xbrl_only", "both")}
            s42[m]["both-text_only"] = v093.seed42_bootstrap(per[(42, m, "text_only")][1], per[(42, m, "both")][1])
            for c in ("text_only", "xbrl_only", "both"):
                sm = per[(42, m, c)][0]
                s42[m][c]["va_wilson"] = v093.wilson(sm["counts"]["va"], sm["n"])
        agree = {}
        for m in MODELS:
            base = {(r["item_id"], r["condition"]): v093.evaluate(r)["ok"] for r in apply_state(raw[(42, m)], labels, tag)}
            tot = same = 0
            for s in SEEDS[1:]:
                for r in apply_state(raw[(s, m)], labels, tag):
                    k = (r["item_id"], r["condition"])
                    if k in base:
                        tot += 1; same += v093.evaluate(r)["ok"] == base[k]
            agree[m] = {"shared_item_runs": tot, "same": same, "agreement_pct": round(100 * same / tot, 1), "flip_pct": round(100 * (tot - same) / tot, 1)}
        items_per_draw = {s: len(apply_state(raw[(s, MODELS[0])], labels, tag)) // len(CONDS) for s in SEEDS}
        ms[tag] = {"aggregate": agg, "deltas": deltas, "seed42": s42, "rerun_agreement": agree, "items_per_draw": items_per_draw}
    pairs = {s: {r["pair_id"] for r in raw[(s, MODELS[0])]} for s in SEEDS}
    return ms, len(set().union(*pairs.values()))


def build():
    rows, labels = load_outcomes(), load_labels()
    step2, modes = step2_section([r for r in rows if r["run"] == "step2_30pairs"], labels)
    ms, uniq = multiseed_section([r for r in rows if r["run"] == "multiseed_5cond"], labels)
    for v in step2.values():
        v.pop("_e", None)
    flips = [{k: r[k] for k in ("run", "seed", "model", "condition", "item_id")} for r in rows
             if r["citation_verified"] != r["citation_verified_v094"]]
    corpus = json.loads(CORPUS.read_text())
    return {"label_version": corpus.get("label_version"), "n_scored_items": corpus.get("n_scored_items"),
            "excluded_items": {"0.9.3": sorted(k for k, v in labels.items() if "0.9.3" in v["excl"]),
                               "0.9.4": sorted(k for k, v in labels.items() if "0.9.4" in v["excl"])},
            "citation_verdict_changes": flips, "n_trajectories": len(rows), "step2": step2, "modes": modes,
            "multiseed_unique_pairs": uniq, "multiseed": ms}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.relative_to(ROOT)} is stale; rerun tools/regrade_v094.py", file=sys.stderr)
            return 1
        print("v0.9.4 regrade matches committed results")
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
