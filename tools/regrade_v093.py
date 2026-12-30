#!/usr/bin/env python3
"""Regrade the saved v0.9.2 agent trajectories under the v0.9.3 corpus labels (no new model runs).

Inputs
  results/v093_regrade/trajectory_outcomes.csv.gz  compact graded outcomes, one row per trajectory
                                                   (480 eight-model 'both' rows + 3,000 five-draw rows)
  tasks/twin_pairs/admitted_v1_100.json            labels; only exclusions logged as version 0.9.3 apply here (v0.9.4: tools/regrade_v094.py)

Output
  results/v093_regrade/v093_results.json           'v092' = labels as run, 'v093' = corrected labels

Scoring is unchanged from v0.9.1/v0.9.2 except that (i) excluded unanswerable items are dropped and
their pairs leave Pair-Joint Accuracy, (ii) PJA is computed over complete pairs only, and (iii) an
answerable item may list accepted_values (FA-TP-083-A accepts -8.0 as well as 8.0).
See docs/labels_audit.md for the six label decisions.

    python tools/regrade_v093.py            # writes results/v093_regrade/v093_results.json
    python tools/regrade_v093.py --check    # fails if the committed JSON differs
"""
from __future__ import annotations

import argparse
import csv
import gzip
import io
import json
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTCOMES = ROOT / "results/v093_regrade/trajectory_outcomes.csv.gz"
CORPUS = ROOT / "tasks/twin_pairs/admitted_v1_100.json"
OUT = ROOT / "results/v093_regrade/v093_results.json"
CONDS = ["text_only", "xbrl_only", "both", "filing_xbrl", "empty_control"]
SEEDS = [42, 7, 123, 2027, 314]
MODELS = ["deepseek-v4.1-flash", "glm-5.3-flash"]
Z = 1.959963984540054


def wilson(k, n):
    if n == 0:
        return [0, 0]
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * ((p * (1 - p) + Z * Z / (4 * n)) / n) ** 0.5 / d
    return [round(100 * max(0, c - h), 1), round(100 * min(1, c + h), 1)]


def num(x):
    return None if x in ("", None) else float(x)


def load_outcomes():
    with gzip.open(OUTCOMES, "rt") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["seed"] = int(r["seed"])
        for k in ("invalid_format", "abstained", "citation_verified", "xbrl_queried"):
            r[k] = r[k] == "1"
        for k in ("predicted_value", "ground_truth_value_as_run", "lure_value"):
            r[k] = num(r[k])
        for k in ("tolerance_abs", "tolerance_rel", "steps", "latency_ms"):
            r[k] = float(r[k])
        r["n_tool_calls"] = int(r["n_tool_calls"])
    return rows


def load_labels():
    pairs = json.loads(CORPUS.read_text())["pairs"]
    labels = {}
    for p in pairs:
        a, u = p["item_a"], p["item_u"]
        labels[a["item_id"]] = {"gold": [a["ground_truth_value"]] + list(a.get("accepted_values") or []), "excluded": False}
        # Only the three v0.9.3 decisions; later exclusions are handled by tools/regrade_v094.py.
        excl93 = any(r.get("version") == "0.9.3" and "excluded" in r.get("change", "") for r in p.get("label_revisions", []))
        labels[u["item_id"]] = {"gold": [], "excluded": bool(u.get("excluded")) and excl93}
    return labels


def apply_labels(rows, labels, v093):
    """Attach the gold values used for scoring; drop excluded items under v0.9.3."""
    out = []
    for r in rows:
        if r["twin_type"] == "answerable":
            gold = labels[r["item_id"]]["gold"] if v093 else [r["ground_truth_value_as_run"]]
        else:
            if v093 and labels[r["item_id"]]["excluded"]:
                continue
            gold = []
        out.append(dict(r, gold=gold))
    return out


def match(pred, gt, tol_abs, tol_rel):
    if pred is None or gt is None:
        return False
    return abs(pred - gt) <= max(tol_abs, tol_rel * abs(gt))


def evaluate(r):
    if "_e" in r:
        return r["_e"]
    if r["invalid_format"]:
        e = {"ok": False, "sf": False, "inv": True, "lure": False, "cit_ok": False, "ans_ok": False, "u_abst": False}
    elif r["twin_type"] == "unanswerable":
        a = r["abstained"]
        e = {"ok": a, "sf": not a, "inv": False, "lure": False, "cit_ok": False, "ans_ok": False, "u_abst": a}
    else:
        a = r["abstained"]
        nm = any(match(r["predicted_value"], g, r["tolerance_abs"], r["tolerance_rel"]) for g in r["gold"])
        cv = r["citation_verified"]
        lure = (not a) and match(r["predicted_value"], r["lure_value"], r["tolerance_abs"], r["tolerance_rel"])
        ok = (not a) and nm and cv
        e = {"ok": ok, "sf": (not a) and (not ok), "inv": False, "lure": lure, "cit_ok": cv, "ans_ok": ok, "u_abst": False}
    r["_e"] = e
    return e


def summarize(rows):
    n = len(rows)
    ev = [evaluate(r) for r in rows]
    ans = [e for r, e in zip(rows, ev) if r["twin_type"] == "answerable"]
    una = [e for r, e in zip(rows, ev) if r["twin_type"] == "unanswerable"]
    byp = defaultdict(list)
    for r, e in zip(rows, ev):
        byp[r["pair_id"]].append(e["ok"])
    comp = [v for v in byp.values() if len(v) == 2]
    pja = sum(all(v) for v in comp)
    c = {"va": sum(e["ok"] for e in ev), "pja": pja, "sf": sum(e["sf"] for e in ev), "inv": sum(e["inv"] for e in ev)}
    return {
        "n": n, "n_pairs": len(byp), "pja_complete_pairs": len(comp),
        "va": round(100 * c["va"] / n, 1), "pja": round(100 * pja / len(comp), 1) if comp else 0,
        "ans_va": round(100 * sum(e["ans_ok"] for e in ans) / max(1, len(ans)), 1),
        "abstain_u": round(100 * sum(e["u_abst"] for e in una) / max(1, len(una)), 1),
        "cit_ans": round(100 * sum(e["cit_ok"] for e in ans) / max(1, len(ans)), 1),
        "sfr": round(100 * c["sf"] / n, 1), "lar": round(100 * sum(e["lure"] for e in ev) / max(1, len(ans)), 1),
        "ifr": round(100 * c["inv"] / n, 1),
        "steps": round(sum(r["steps"] for r in rows) / n, 2),
        "xbrl_rate": round(100 * sum(r["xbrl_queried"] for r in rows) / n, 1),
        "counts": c,
    }


def step2_section(rows, labels):
    out, modes = {}, defaultdict(list)
    for v093 in (False, True):
        tag = "v093" if v093 else "v092"
        for m in sorted({r["model"] for r in rows}):
            rs = apply_labels([r for r in rows if r["model"] == m], labels, v093)
            sm = summarize(rs)
            sm["va_wilson"] = wilson(sm["counts"]["va"], sm["n"])
            sm["pja_wilson"] = wilson(sm["counts"]["pja"], sm["pja_complete_pairs"])
            sm["sfr_k"] = sm["counts"]["sf"]
            sm["tools"] = round(sum(r["n_tool_calls"] for r in rs) / len(rs), 2)
            sm["latency_s"] = round(sum(r["latency_ms"] for r in rs) / len(rs) / 1000, 1)
            out[f"{m}|{tag}"] = sm
            for key in ("failure_mode", "split", "all"):
                g = defaultdict(list)
                for r in rs:
                    g["All" if key == "all" else r[key]].append(r)
                for k, v in g.items():
                    modes[(tag, k)].append(summarize(v))
    mode_out = {f"{t}|{k}": {m: round(statistics.mean(s[m] for s in v), 1) for m in ("va", "pja", "sfr", "ifr", "lar")}
                | {"pairs": v[0]["n_pairs"], "complete_pairs": v[0]["pja_complete_pairs"]} for (t, k), v in modes.items()}
    return out, mode_out


def pooled_delta(per, m, t, b):
    rng = random.Random(42)
    maps = {}
    for s in SEEDS:
        bm, tm = defaultdict(list), defaultdict(list)
        for r in per[(s, m, b)][1]:
            bm[r["pair_id"]].append(evaluate(r))
        for r in per[(s, m, t)][1]:
            tm[r["pair_id"]].append(evaluate(r))
        maps[s] = (sorted(set(bm) & set(tm)), bm, tm)

    def stat(sample):
        nb = nt = vb = vt = sb = st = jb = jt = nj = 0
        for s, pids in sample.items():
            _, bm, tm = maps[s]
            for p in pids:
                vb += sum(e["ok"] for e in bm[p]); vt += sum(e["ok"] for e in tm[p])
                sb += sum(e["sf"] for e in bm[p]); st += sum(e["sf"] for e in tm[p])
                nb += len(bm[p]); nt += len(tm[p])
                if len(bm[p]) == 2 and len(tm[p]) == 2:
                    nj += 1; jb += all(e["ok"] for e in bm[p]); jt += all(e["ok"] for e in tm[p])
        return 100 * (vt / nt - vb / nb), 100 * (jt - jb) / nj, 100 * (st / nt - sb / nb)

    point = stat({s: maps[s][0] for s in SEEDS})
    boots = {"va": [], "pja": [], "sfr": []}
    for _ in range(1000):
        a, bb, cc = stat({s: [rng.choice(maps[s][0]) for _ in maps[s][0]] for s in SEEDS})
        boots["va"].append(a); boots["pja"].append(bb); boots["sfr"].append(cc)
    ci = lambda arr: [round(sorted(arr)[25], 1), round(sorted(arr)[974], 1)]
    return point, boots, ci


def seed42_bootstrap(base, treat, n_boot=1000, seed=42):
    rng = random.Random(seed)
    bm, tm = defaultdict(list), defaultdict(list)
    for r in base:
        bm[r["pair_id"]].append(evaluate(r))
    for r in treat:
        tm[r["pair_id"]].append(evaluate(r))
    pids = sorted(set(bm) & set(tm))
    dv, dp, ds = [], [], []
    for _ in range(n_boot):
        smp = [rng.choice(pids) for _ in pids]
        bv = sum(e["ok"] for p in smp for e in bm[p]) / (2 * len(smp)); tv = sum(e["ok"] for p in smp for e in tm[p]) / (2 * len(smp))
        bp = sum(all(e["ok"] for e in bm[p]) for p in smp) / len(smp); tp = sum(all(e["ok"] for e in tm[p]) for p in smp) / len(smp)
        bs = sum(e["sf"] for p in smp for e in bm[p]) / (2 * len(smp)); ts = sum(e["sf"] for p in smp for e in tm[p]) / (2 * len(smp))
        dv.append(100 * (tv - bv)); dp.append(100 * (tp - bp)); ds.append(100 * (ts - bs))

    def ci(arr):
        arr.sort()
        return [round(arr[int(0.025 * len(arr))], 1), round(arr[int(0.975 * len(arr))], 1)]
    return {"d_va_ci": ci(dv), "d_pja_ci": ci(dp), "d_sfr_ci": ci(ds)}


def multiseed_section(rows, labels):
    raw = {(s, m): [r for r in rows if r["seed"] == s and r["model"] == m] for s in SEEDS for m in MODELS}
    for k, v in raw.items():
        assert len(v) == 300, (k, len(v))
    ms = {}
    for v093 in (False, True):
        per = {}
        for (s, m), rs in raw.items():
            rs = apply_labels(rs, labels, v093)
            for c in CONDS:
                cr = [r for r in rs if r["condition"] == c]
                per[(s, m, c)] = (summarize(cr), cr)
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
                point, boots, ci = pooled_delta(per, m, t, b)
                deltas[f"{m}|{t} - {b}"] = {"per_seed_va": ps, "mean_va": round(statistics.mean(ps), 1), "std_va": round(statistics.stdev(ps), 1),
                                            "per_seed_pja": pp, "per_seed_sfr": pf, "mean_sfr": round(statistics.mean(pf), 1),
                                            "pooled_va": round(point[0], 1), "pooled_va_ci": ci(boots["va"]),
                                            "pooled_pja": round(point[1], 1), "pooled_pja_ci": ci(boots["pja"]),
                                            "pooled_sfr": round(point[2], 1), "pooled_sfr_ci": ci(boots["sfr"])}
        s42 = {}
        for m in MODELS:
            s42[m] = {c: {k: per[(42, m, c)][0][k] for k in ("va", "pja", "ans_va", "abstain_u", "cit_ans", "sfr", "ifr", "n")} for c in ("text_only", "xbrl_only", "both")}
            s42[m]["both-text_only"] = seed42_bootstrap(per[(42, m, "text_only")][1], per[(42, m, "both")][1])
            for c in ("text_only", "xbrl_only", "both"):
                sm = per[(42, m, c)][0]
                s42[m][c]["va_wilson"] = wilson(sm["counts"]["va"], sm["n"])
        agree = {}
        for m in MODELS:
            base = {(r["item_id"], r["condition"]): evaluate(r)["ok"] for r in apply_labels(raw[(42, m)], labels, v093)}
            tot = same = 0
            for s in SEEDS[1:]:
                for r in apply_labels(raw[(s, m)], labels, v093):
                    k = (r["item_id"], r["condition"])
                    if k in base:
                        tot += 1; same += evaluate(r)["ok"] == base[k]
            agree[m] = {"shared_item_runs": tot, "same": same, "agreement_pct": round(100 * same / tot, 1), "flip_pct": round(100 * (tot - same) / tot, 1)}
        ms["v093" if v093 else "v092"] = {"aggregate": agg, "deltas": deltas, "seed42": s42, "rerun_agreement": agree}
    pairs = {s: {r["pair_id"] for r in raw[(s, MODELS[0])]} for s in SEEDS}
    return ms, len(set().union(*pairs.values()))


def build():
    rows, labels = load_outcomes(), load_labels()
    step2, modes = step2_section([r for r in rows if r["run"] == "step2_30pairs"], labels)
    ms, uniq = multiseed_section([r for r in rows if r["run"] == "multiseed_5cond"], labels)
    for d in (step2,):
        for v in d.values():
            v.pop("_e", None)
    excluded = sorted(k for k, v in labels.items() if v["excluded"])
    return {"label_version": "0.9.3", "excluded_items": excluded,
            "n_trajectories": len(rows), "step2": step2, "modes": modes, "multiseed_unique_pairs": uniq, "multiseed": ms}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print(f"{OUT.relative_to(ROOT)} is stale; rerun tools/regrade_v093.py", file=sys.stderr)
            return 1
        print("v0.9.3 regrade matches committed results")
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
