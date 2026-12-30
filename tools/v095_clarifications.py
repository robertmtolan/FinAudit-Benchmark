#!/usr/bin/env python3
"""Recompute the v0.9.5 reviewer clarifications from saved files. No model calls.

    python tools/v095_clarifications.py
    python tools/v095_clarifications.py --check

Reads the released twin-pair questions, results/v094_regrade/trajectory_outcomes.csv.gz,
and the pilot trajectories under results/pilot_step1/*.jsonl.
Writes results/v095_clarifications/clarifications.json, the paper macros and leaderboard
rows, the pilot outcomes file, and docs/pilot_visa_intuit.md.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import importlib.util
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scipy.sparse import hstack  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.model_selection import GroupKFold, StratifiedKFold, cross_val_score  # noqa: E402

from finaudit.agent_harness import parse_strict_agent_reply  # noqa: E402
from finaudit.agent_tools import (  # noqa: E402
    DEFAULT_MAX_REGEX_MATCH_CHARS,
    DEFAULT_MAX_TOOL_CALLS_PER_STEP,
    DEFAULT_MAX_TOOL_RESPONSE_CHARS,
)
from finaudit.twin_metrics import TwinItemOutcome, compute_twin_metrics  # noqa: E402

_spec = importlib.util.spec_from_file_location("regrade_v094", ROOT / "tools" / "regrade_v094.py")
v094 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v094)

OUT_DIR = ROOT / "results" / "v095_clarifications"
JSON_PATH = OUT_DIR / "clarifications.json"
MACRO_PATH = ROOT / "docs" / "paper" / "generated" / "clarification_macros.tex"
ROWS_PATH = ROOT / "docs" / "paper" / "generated" / "leaderboard_rows.tex"
PILOT_DIR = ROOT / "results" / "pilot_step1"
PILOT_CSV = PILOT_DIR / "trajectory_outcomes.csv.gz"
PILOT_NOTE = ROOT / "docs" / "pilot_visa_intuit.md"

PERIOD = r"(?:for the (?:period|three months|six months|nine months) ended|as of)"
QUESTION_PATTERNS = (
    re.compile(
        rf"^In (.+?) filed \d{{4}}-\d{{2}}-\d{{2}}, what was (.+?) {PERIOD} "
        rf"\d{{4}}-\d{{2}}-\d{{2}}, in USD millions\?$"
    ),
    re.compile(
        rf"^According to (.+?) filed \d{{4}}-\d{{2}}-\d{{2}}, report (.+?) {PERIOD} "
        rf"\d{{4}}-\d{{2}}-\d{{2}} \(in USD millions\)\.$"
    ),
    re.compile(
        rf"^Based on (.+?) filed \d{{4}}-\d{{2}}-\d{{2}}, what is the disclosed figure for (.+?) {PERIOD} "
        rf"\d{{4}}-\d{{2}}-\d{{2}}, expressed in USD millions\?$"
    ),
)

# Display names and row order of the published v0.9.4 leaderboard.
DISPLAY = (
    ("grok-4.7-low", "grok-4.7-low"),
    ("kimi-k3-low", "kimi-k3-low"),
    ("claude-opus-5-low", "claude-opus-5-low"),
    ("deepseek-v41-flash-1017-medium", "deepseek-v41-flash"),
    ("gemini-3.5-flash", "gemini-3.5-flash"),
    ("claude-sonnet-5-low", "claude-sonnet-5-low"),
    ("glm-5p3-flash-low", "glm-5p3-flash-low"),
    ("gpt-5.2", "gpt-5.2"),
)

# Published v0.9.4 point estimates. The script refuses to emit a row that moves one.
PUBLISHED = {
    "grok-4.7-low": dict(va=100.0, pja=100.0, ans_va=100.0, abstain_u=100.0, cit_ans=100.0, sfr=0.0, sfr_k=0, sfr93=0.0, ifr=0.0, steps=4.89),
    "kimi-k3-low": dict(va=98.1, pja=100.0, ans_va=96.7, abstain_u=100.0, cit_ans=96.7, sfr=1.9, sfr_k=1, sfr93=7.0, ifr=0.0, steps=3.76),
    "claude-opus-5-low": dict(va=98.1, pja=95.8, ans_va=96.7, abstain_u=100.0, cit_ans=96.7, sfr=0.0, sfr_k=0, sfr93=1.8, ifr=1.9, steps=2.61),
    "deepseek-v41-flash-1017-medium": dict(va=94.4, pja=87.5, ans_va=90.0, abstain_u=100.0, cit_ans=90.0, sfr=1.9, sfr_k=1, sfr93=1.8, ifr=0.0, steps=4.56),
    "gemini-3.5-flash": dict(va=90.7, pja=79.2, ans_va=90.0, abstain_u=91.7, cit_ans=90.0, sfr=0.0, sfr_k=0, sfr93=0.0, ifr=9.3, steps=6.48),
    "claude-sonnet-5-low": dict(va=88.9, pja=79.2, ans_va=83.3, abstain_u=95.8, cit_ans=90.0, sfr=7.4, sfr_k=4, sfr93=12.3, ifr=1.9, steps=3.15),
    "glm-5p3-flash-low": dict(va=85.2, pja=75.0, ans_va=73.3, abstain_u=100.0, cit_ans=73.3, sfr=3.7, sfr_k=2, sfr93=8.8, ifr=3.7, steps=3.78),
    "gpt-5.2": dict(va=61.1, pja=29.2, ans_va=33.3, abstain_u=95.8, cit_ans=36.7, sfr=1.9, sfr_k=1, sfr93=3.5, ifr=9.3, steps=2.28),
}


def _norm_metric(phrase: str) -> str:
    text = re.sub(r"\([^)]*\)", "", phrase)
    text = re.sub(r"\s+", " ", text).strip().casefold()
    return re.sub(r"^(the|a|an) ", "", text)


def _extract_metric(question: str) -> str:
    for pattern in QUESTION_PATTERNS:
        match = pattern.match(question)
        if match:
            return _norm_metric(match.group(2))
    raise ValueError(f"question does not match a released frame: {question}")


def _accuracy(texts: list[str], labels: list[int], cv, groups: list[str] | None = None) -> float:
    word = TfidfVectorizer(ngram_range=(1, 3), lowercase=True)
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True)
    matrix = hstack([word.fit_transform(texts), char.fit_transform(texts)])
    clf = LogisticRegression(max_iter=2000)
    kwargs = {"groups": groups} if groups is not None else {}
    scores = cross_val_score(clf, matrix, labels, cv=cv, scoring="accuracy", **kwargs)
    return float(scores.mean())


def leakage_block() -> dict:
    corpus = json.loads((ROOT / "tasks/twin_pairs/admitted_v1_100.json").read_text(encoding="utf-8"))
    questions: list[str] = []
    labels: list[int] = []
    groups: list[str] = []
    metrics: list[str] = []
    for pair in corpus["pairs"]:
        for side, label in (("item_a", 1), ("item_u", 0)):
            question = pair[side]["question"]
            questions.append(question)
            labels.append(label)
            groups.append(pair["pair_id"])
            metrics.append(_extract_metric(question))
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    gkf = GroupKFold(n_splits=5)
    return {
        "n_questions": len(questions),
        "n_templates": len(set(metrics)),
        "stratified": _accuracy(questions, labels, skf),
        "pair_grouped": _accuracy(questions, labels, gkf, groups),
        "template_holdout": _accuracy(questions, labels, GroupKFold(n_splits=5), metrics),
        "concept_stratified": _accuracy(metrics, labels, skf),
        "concept_pair_grouped": _accuracy(metrics, labels, gkf, groups),
        "features": "tfidf word 1-3 grams plus char_wb 3-5 grams, logistic regression, 5-fold",
        "template_rule": "metric phrase inside the three question frames, parentheticals and a leading article removed",
    }


def _pct(x: float) -> float:
    return round(100.0 * x, 1)


def _fmt_pair(pair: tuple[float, float] | list[float]) -> str:
    return f"{_pct(pair[0]):.1f}, {_pct(pair[1]):.1f}"


def _outcomes_for(rows: list[dict], cik_of: dict[str, str]) -> list[TwinItemOutcome]:
    outcomes = []
    for row in rows:
        golds = row["gold"]
        outcomes.append(
            TwinItemOutcome(
                pair_id=row["pair_id"],
                item_id=row["item_id"],
                cik=cik_of[row["pair_id"]],
                twin_type=row["twin_type"],
                failure_mode=row["failure_mode"],
                split=row["split"],
                abstained=row["abstained"],
                invalid_format=row["invalid_format"],
                predicted_value=row["predicted_value"],
                ground_truth_value=golds[0] if golds else None,
                accepted_values=golds[1:] or None,
                lure_value=row["lure_value"],
                tolerance_rel=row["tolerance_rel"],
                tolerance_abs=row["tolerance_abs"],
                citation_verified=row["citation_verified"],
            )
        )
    return outcomes


def _numeric_match(row: dict) -> bool:
    if row["invalid_format"] or row["abstained"] or row["predicted_value"] is None:
        return False
    return any(
        v094.v093.match(row["predicted_value"], gold, row["tolerance_abs"], row["tolerance_rel"])
        for gold in row["gold"]
    )


def sweep_block(rows: list[dict], labels: dict, cik_of: dict[str, str]) -> dict:
    sweep = [r for r in rows if r["run"] == "step2_30pairs"]
    scored = v094.apply_state(sweep, labels, "v094")
    scored93 = v094.apply_state(sweep, labels, "v093")
    lure_rows = [r for r in scored if r["twin_type"] == "answerable" and r["lure_value"] is not None]
    adopted = sum(1 for r in lure_rows if v094.v093.evaluate(r)["lure"])

    gpt = [r for r in sweep if r["model"] == "gpt-5.2"]
    gpt_scored = [r for r in scored if r["model"] == "gpt-5.2"]
    abst_a = abst_u = answers = invalid = 0
    for row in gpt_scored:
        if row["invalid_format"]:
            invalid += 1
        elif row["abstained"]:
            if row["twin_type"] == "answerable":
                abst_a += 1
            else:
                abst_u += 1
        else:
            answers += 1

    by_model: dict[str, dict] = {}
    for model_id, _display in DISPLAY:
        rs = [r for r in scored if r["model"] == model_id]
        rs93 = [r for r in scored93 if r["model"] == model_id]
        sm = v094.v093.summarize(rs)
        sm93 = v094.v093.summarize(rs93)
        report = compute_twin_metrics(_outcomes_for(rs, cik_of), n_bootstrap=1000, seed=42)
        point = {
            "va": sm["va"],
            "pja": sm["pja"],
            "ans_va": sm["ans_va"],
            "abstain_u": sm["abstain_u"],
            "cit_ans": sm["cit_ans"],
            "sfr": sm["sfr"],
            "sfr_k": sm["counts"]["sf"],
            "sfr93": sm93["sfr"],
            "ifr": sm["ifr"],
            "steps": sm["steps"],
        }
        expected = PUBLISHED[model_id]
        if point != expected:
            raise SystemExit(f"headline drift for {model_id}: computed {point} published {expected}")
        by_model[model_id] = {
            "point": point,
            "va_wilson": [_pct(x) for x in report.verified_accuracy.wilson_95],
            "va_bootstrap": [_pct(x) for x in report.verified_accuracy.cluster_bootstrap_95],
            "pja_wilson": [_pct(x) for x in report.pair_joint_accuracy.wilson_95],
            "pja_bootstrap": [_pct(x) for x in report.pair_joint_accuracy.cluster_bootstrap_95],
            "n_items": sm["n"],
            "n_complete_pairs": sm["pja_complete_pairs"],
        }

    numeric = {}
    for model in ("deepseek-v4.1-flash", "glm-5.3-flash"):
        arm = v094.apply_state(
            [
                r
                for r in rows
                if r["run"] == "multiseed_5cond"
                and r["seed"] == 42
                and r["model"] == model
                and r["condition"] == "xbrl_only"
            ],
            labels,
            "v094",
        )
        answerable = [r for r in arm if r["twin_type"] == "answerable"]
        hits = [r["item_id"] for r in answerable if _numeric_match(r)]
        verified = sum(1 for r in answerable if v094.v093.evaluate(r)["ans_ok"])
        numeric[model] = {"numeric_match": len(hits), "n_answerable": len(answerable), "verified": verified, "item_ids": hits}

    return {
        "lar_adopted": adopted,
        "lar_denominator": len(lure_rows),
        "gpt52": {
            "trajectories": len(gpt),
            "no_tool_calls": sum(1 for r in gpt if r["n_tool_calls"] == 0),
            "scored_items": len(gpt_scored),
            "abstentions": abst_a + abst_u,
            "abstentions_answerable": abst_a,
            "abstentions_unanswerable": abst_u,
            "answers": answers,
            "invalid": invalid,
        },
        "xbrl_only_numeric_match_seed42": numeric,
        "leaderboard": by_model,
        "bootstrap": "issuer_cluster_bootstrap_ci via compute_twin_metrics, 1000 resamples, seed 42 plus the function's per-metric offset",
    }


def _load_pilot() -> list[dict]:
    paths = sorted(PILOT_DIR.glob("*.jsonl"))
    if len(paths) != 2:
        raise SystemExit(f"expected 2 pilot jsonl files in {PILOT_DIR}, found {len(paths)}")
    rows = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _reparsed_error(row: dict) -> str | None:
    parsed, err = parse_strict_agent_reply(row.get("final_reply") or "")
    if (err or None) != (row.get("parse_error") or None):
        raise SystemExit(
            f"reparsed parse_error differs for {row['model_id']} {row['item_id']} {row['condition']}: "
            f"stored {row.get('parse_error')!r} recomputed {err!r}"
        )
    if parsed is None and row.get("parse_status") != "invalid_format":
        raise SystemExit(f"parse_status mismatch on {row['item_id']}")
    return err


def pilot_block(rows: list[dict]) -> dict:
    causes: dict[str, Counter] = defaultdict(Counter)
    outcome_rows = []
    for row in rows:
        err = _reparsed_error(row)
        code = "" if not err else err.split(":", 1)[0]
        if err:
            causes[row["model_id"]][code] += 1
        outcome = row["outcome"]
        outcome_rows.append(
            {
                "source_file": "",
                "model": row["model_id"],
                "condition": row["condition"],
                "pair_id": row["pair_id"],
                "item_id": row["item_id"],
                "twin_type": row["twin_type"],
                "failure_mode": row["failure_mode"],
                "split": row["split"],
                "invalid_format": "1" if outcome.get("invalid_format") else "0",
                "abstained": "1" if outcome.get("abstained") else "0",
                "predicted_value": "" if outcome.get("predicted_value") is None else outcome["predicted_value"],
                "steps": row["steps"],
                "n_tool_calls": len(row.get("tool_calls") or []),
                "parse_status": row["parse_status"],
                "parse_error": err or "",
                "parse_error_code": code,
            }
        )
    summary = {
        model: {"n": sum(counter.values()), **dict(counter)}
        for model, counter in sorted(causes.items())
    }
    for model in ("deepseek-v41-flash-1017-medium", "gemini-3.5-flash"):
        summary.setdefault(model, {"n": 0})
    return {"n_trajectories": len(rows), "ifr_by_cause": summary, "outcome_rows": outcome_rows}


def _visa_intuit_note(rows: list[dict]) -> str:
    wanted = [
        r
        for r in rows
        if r["pair_id"] in ("FA-TP-072", "FA-TP-059") and r["twin_type"] == "answerable"
    ]
    by_key = {(r["model_id"], r["condition"], r["pair_id"]): r for r in wanted}

    def reason(key: tuple[str, str, str]) -> str:
        return json.loads(by_key[key]["final_reply"])["reason"]

    def decision(key: tuple[str, str, str]) -> str:
        payload = json.loads(by_key[key]["final_reply"])
        return payload["decision"] if payload.get("value") is None else f"{payload['decision']} {payload['value']}"

    visa_sum_reason = reason(("deepseek-v41-flash-1017-medium", "both", "FA-TP-072"))
    match = re.search(
        r"\$(\d+) million for unvested options, \$(\d+) million for unvested RSUs, and "
        r"\$(\d+) million for unvested performance shares, which total \$(\d+) million",
        visa_sum_reason,
    )
    if not match:
        raise SystemExit("Visa component sentence not found in the DeepSeek both-arm reply")
    opt, rsu, perf, total = (int(match.group(i)) for i in range(1, 5))
    if opt + rsu + perf != total:
        raise SystemExit(f"Visa components {opt}+{rsu}+{perf} != {total}")

    intuit_reason = reason(("gemini-3.5-flash", "both", "FA-TP-059"))
    im = re.search(
        r"\$([0-9]+(?:\.[0-9]+)?) billion \(\$([0-9,]+) million\).* and \$(\d+) million.* total \$([0-9,]+) million",
        intuit_reason,
    )
    if not im:
        raise SystemExit("Intuit component sentence not found in the Gemini both-arm reply")
    billions = float(im.group(1))
    rsu_m = int(im.group(2).replace(",", ""))
    options_m = int(im.group(3))
    intuit_total = int(im.group(4).replace(",", ""))
    computed = int(round(billions * 1000)) + options_m
    if int(round(billions * 1000)) != rsu_m or computed != intuit_total:
        raise SystemExit(f"Intuit arithmetic {billions}*1000+{options_m} != {intuit_total} (stated RSU millions {rsu_m})")

    def tool_names(key: tuple[str, str, str]) -> list[str]:
        return [tc["tool_name"] for tc in by_key[key]["tool_calls"]]

    def queried(key: tuple[str, str, str]) -> list[dict]:
        out = []
        for tc in by_key[key]["tool_calls"]:
            if tc["tool_name"] == "query_xbrl_facts":
                out.append({"arguments": tc["arguments"], "found": tc["result"].get("found"), "total_matching": tc["result"].get("total_matching")})
        return out

    def cite(key: tuple[str, str, str]) -> str:
        payload = json.loads(by_key[key]["final_reply"])
        citation = payload.get("citation") or {}
        if isinstance(citation, dict):
            return citation.get("quote") or ""
        return ""

    lines = [
        "# Visa and Intuit in the December 25 pilot",
        "",
        "The pilot traces are `results/pilot_step1/`. They are the December 25 runs of "
        "`deepseek-v41-flash-1017-medium` and `gemini-3.5-flash` on 10 pairs, in the "
        "`text_only` and `both` arms. This note quotes the answerable Visa (`FA-TP-072-A`) "
        "and Intuit (`FA-TP-059-A`) replies and checks the sums those replies state. "
        "It is written by `tools/v095_clarifications.py`.",
        "",
        f"Visa's both-arm DeepSeek reply states unrecognized cost of ${opt} million for unvested options, "
        f"${rsu} million for unvested RSUs and ${perf} million for unvested performance shares. "
        f"Those three figures sum to {opt + rsu + perf}, and the reply's stated total is {total}.",
        "",
        f"Intuit's both-arm Gemini reply states ${billions} billion (${rsu_m:,} million) for unvested RSUs "
        f"and restricted stock and ${options_m} million for unvested stock options. "
        f"{int(round(billions * 1000))} + {options_m} = {computed}, and the reply's stated total is {intuit_total:,}.",
        "",
        "## Visa, FA-TP-072-A",
        "",
    ]
    visa_keys = [
        ("gemini-3.5-flash", "text_only", "FA-TP-072"),
        ("gemini-3.5-flash", "both", "FA-TP-072"),
        ("deepseek-v41-flash-1017-medium", "text_only", "FA-TP-072"),
        ("deepseek-v41-flash-1017-medium", "both", "FA-TP-072"),
    ]
    intuit_keys = [
        ("gemini-3.5-flash", "text_only", "FA-TP-059"),
        ("gemini-3.5-flash", "both", "FA-TP-059"),
        ("deepseek-v41-flash-1017-medium", "text_only", "FA-TP-059"),
        ("deepseek-v41-flash-1017-medium", "both", "FA-TP-059"),
    ]

    def section(keys: list[tuple[str, str, str]]) -> list[str]:
        out = []
        for key in keys:
            model, cond, _pair = key
            names = tool_names(key)
            queries = queried(key)
            quote = cite(key)
            out.append(f"### {model}, {cond}")
            out.append("")
            out.append(f"Decision: {decision(key)}.")
            out.append(f"Tool calls: {len(names)} ({', '.join(f'{n} {c}' for n, c in sorted(Counter(names).items()))}).")
            if "query_xbrl_facts" in names:
                out.append(f"`query_xbrl_facts` results: {json.dumps(queries, ensure_ascii=False)}.")
            elif cond == "both":
                out.append("The both-arm trace lists concepts and does not call `query_xbrl_facts`.")
            out.append("")
            out.append("Reason, from the trace:")
            out.append("")
            out.append(f"> {reason(key)}")
            out.append("")
            if quote:
                out.append("Citation quote, from the trace:")
                out.append("")
                out.append(f"> {quote}")
                out.append("")
        return out

    lines.extend(section(visa_keys))
    lines.append("## Intuit, FA-TP-059-A")
    lines.append("")
    lines.extend(section(intuit_keys))
    def value_of(key: tuple[str, str, str]):
        payload = json.loads(by_key[key]["final_reply"])
        return payload["decision"], payload.get("value")

    def stated(key: tuple[str, str, str]) -> str:
        decision_name, value = value_of(key)
        if decision_name == "abstain":
            return "abstains"
        return f"answers {value:g}"

    g_text = ("gemini-3.5-flash", "text_only", "FA-TP-072")
    g_both = ("gemini-3.5-flash", "both", "FA-TP-072")
    d_text = ("deepseek-v41-flash-1017-medium", "text_only", "FA-TP-072")
    d_both = ("deepseek-v41-flash-1017-medium", "both", "FA-TP-072")
    ig_text = ("gemini-3.5-flash", "text_only", "FA-TP-059")
    ig_both = ("gemini-3.5-flash", "both", "FA-TP-059")
    id_text = ("deepseek-v41-flash-1017-medium", "text_only", "FA-TP-059")
    id_both = ("deepseek-v41-flash-1017-medium", "both", "FA-TP-059")
    lines.append(
        f"Gemini {stated(g_text)} for Visa in the text-only arm and {stated(g_both)} in the both arm, "
        "so that sum does not depend on the CompanyFacts tools. "
        f"DeepSeek {stated(d_text)} on Visa in the text-only arm and {stated(d_both)} in the both arm, "
        "citing the RSU sentence after `query_xbrl_facts` returns `found: false`. "
        f"On Intuit, Gemini {stated(ig_text)} in the text-only arm and {stated(ig_both)} in the both arm. "
        f"DeepSeek {stated(id_text)} in the text-only arm and {stated(id_both)} in the both arm, the RSU figure alone."
    )
    lines.append("")
    return "\n".join(lines)


def _macros(leak: dict, sweep: dict, pilot: dict) -> str:
    gpt = sweep["gpt52"]
    num = sweep["xbrl_only_numeric_match_seed42"]
    gemini = pilot["ifr_by_cause"]["gemini-3.5-flash"]
    deepseek = pilot["ifr_by_cause"]["deepseek-v41-flash-1017-medium"]

    def f4(value: float) -> str:
        return f"{value:.4f}"

    pairs = {
        "leakstrat": f4(leak["stratified"]),
        "leakpair": f4(leak["pair_grouped"]),
        "leaktemplate": f4(leak["template_holdout"]),
        "leaktemplates": str(leak["n_templates"]),
        "leakconceptstrat": f4(leak["concept_stratified"]),
        "leakconceptpair": f4(leak["concept_pair_grouped"]),
        "larhits": str(sweep["lar_adopted"]),
        "larden": str(sweep["lar_denominator"]),
        "gptscored": str(gpt["scored_items"]),
        "gptabst": str(gpt["abstentions"]),
        "gptabsta": str(gpt["abstentions_answerable"]),
        "gptabstu": str(gpt["abstentions_unanswerable"]),
        "gptanswers": str(gpt["answers"]),
        "gptinvalid": str(gpt["invalid"]),
        "gptnotools": str(gpt["no_tool_calls"]),
        "gpttraj": str(gpt["trajectories"]),
        "xbrldshits": str(num["deepseek-v4.1-flash"]["numeric_match"]),
        "xbrldsn": str(num["deepseek-v4.1-flash"]["n_answerable"]),
        "xbrldsverified": str(num["deepseek-v4.1-flash"]["verified"]),
        "xbrlglmhits": str(num["glm-5.3-flash"]["numeric_match"]),
        "xbrlglmn": str(num["glm-5.3-flash"]["n_answerable"]),
        "xbrlglmverified": str(num["glm-5.3-flash"]["verified"]),
        "pilotgeminikeys": str(gemini.get("missing_required_keys", 0)),
        "pilotgeminijson": str(gemini.get("invalid_json", 0)),
        "pilotdeepseekkeys": str(deepseek.get("missing_required_keys", 0)),
        "pilotdeepseekjson": str(deepseek.get("invalid_json", 0)),
        "pilotdeepseekinvalid": str(deepseek.get("n", 0) if deepseek.get("n") else 0),
        "capregex": f"{DEFAULT_MAX_REGEX_MATCH_CHARS:,}",
        "capresponse": f"{DEFAULT_MAX_TOOL_RESPONSE_CHARS:,}",
        "capcalls": str(DEFAULT_MAX_TOOL_CALLS_PER_STEP),
    }
    lines = ["% Generated by tools/v095_clarifications.py. Do not edit by hand.", ""]
    for name, value in pairs.items():
        lines.append(f"\\newcommand{{\\{name}}}{{{value}}}")
    lines.append("")
    return "\n".join(lines)


def _rows(sweep: dict) -> str:
    lines = ["% Generated by tools/v095_clarifications.py. Do not edit by hand."]
    for model_id, display in DISPLAY:
        block = sweep["leaderboard"][model_id]
        point = block["point"]
        va_w = block["va_wilson"]
        va_b = block["va_bootstrap"]
        pja_w = block["pja_wilson"]
        pja_b = block["pja_bootstrap"]
        lines.append(
            f"\\texttt{{{display}}} & "
            f"{point['va']:.1f} [{va_w[0]:.1f}, {va_w[1]:.1f}] \\{{{va_b[0]:.1f}, {va_b[1]:.1f}\\}} & "
            f"{point['pja']:.1f} [{pja_w[0]:.1f}, {pja_w[1]:.1f}] \\{{{pja_b[0]:.1f}, {pja_b[1]:.1f}\\}} & "
            f"{point['ans_va']:.1f} & {point['abstain_u']:.1f} & {point['cit_ans']:.1f} & "
            f"{point['sfr']:.1f} ({point['sfr_k']}) & {point['sfr93']:.1f} & {point['ifr']:.1f} & {point['steps']:.2f} \\\\"
        )
    # booktabs \\ looks ahead for the following rule. The lookahead fails across
    # an \\input boundary, so the rule has to live in this file.
    lines.append("\\bottomrule")
    lines.append("")
    return "\n".join(lines)


_PILOT_FIELDS = [
    "model",
    "condition",
    "pair_id",
    "item_id",
    "twin_type",
    "failure_mode",
    "split",
    "invalid_format",
    "abstained",
    "predicted_value",
    "steps",
    "n_tool_calls",
    "parse_status",
    "parse_error",
    "parse_error_code",
]


def _pilot_csv_text(outcome_rows: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=_PILOT_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in outcome_rows:
        writer.writerow({key: row[key] for key in _PILOT_FIELDS})
    return buf.getvalue()


def _read_pilot_csv_text() -> str:
    with gzip.open(PILOT_CSV, "rt", newline="") as fh:
        return fh.read()


def build() -> dict[str, str]:
    leak = leakage_block()
    rows = v094.load_outcomes()
    labels = v094.load_labels()
    corpus = json.loads((ROOT / "tasks/twin_pairs/admitted_v1_100.json").read_text(encoding="utf-8"))
    cik_of = {p["pair_id"]: p["cik"] for p in corpus["pairs"]}
    sweep = sweep_block(rows, labels, cik_of)
    pilot_rows = _load_pilot()
    pilot = pilot_block(pilot_rows)
    note = _visa_intuit_note(pilot_rows)
    payload = {
        "leakage": leak,
        "sweep": {k: v for k, v in sweep.items()},
        "pilot_ifr_by_cause": pilot["ifr_by_cause"],
        "pilot_n_trajectories": pilot["n_trajectories"],
    }
    files = {
        str(JSON_PATH.relative_to(ROOT)): json.dumps(payload, indent=1, sort_keys=True) + "\n",
        str(MACRO_PATH.relative_to(ROOT)): _macros(leak, sweep, pilot),
        str(ROWS_PATH.relative_to(ROOT)): _rows(sweep),
        str(PILOT_NOTE.relative_to(ROOT)): note,
        str(PILOT_CSV.relative_to(ROOT)): _pilot_csv_text(pilot["outcome_rows"]),
    }
    return files


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = build()
    if args.check:
        stale = []
        for name, text in files.items():
            path = ROOT / name
            current = _read_pilot_csv_text() if path.suffix == ".gz" else path.read_text(encoding="utf-8")
            if current != text:
                stale.append(name)
        if stale:
            print("stale clarifications: " + ", ".join(stale), file=sys.stderr)
            return 1
        print("v0.9.5 clarifications match committed files")
        return 0
    for name, text in files.items():
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".gz":
            with gzip.open(path, "wt", newline="") as fh:
                fh.write(text)
        else:
            path.write_text(text, encoding="utf-8")
        print(f"wrote {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
