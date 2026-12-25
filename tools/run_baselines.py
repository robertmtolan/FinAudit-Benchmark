#!/usr/bin/env python3
"""Deterministic zero-LLM baselines for FinAudit-Benchmark.

Implements three reproducible, $0-spend baselines graded through the single strict
finaudit-reply/1 grader (finaudit.grader.grade_reply):

  1. always_abstain     -- Always emits a valid finaudit-reply/1 abstain object.
                           Demonstrates why Coverage must always sit beside SFR.
  2. always_face_value  -- Always emits the face-of-filing distractor (lure)
                           documented in each task's trap_summary. Measures Lure
                           Adoption Rate and worst-case SFR under face-value reading.
  3. xbrl_facts_only    -- Deterministic solver using only SEC EDGAR CompanyFacts
                           us-gaap XBRL tags (no footnote or covenant prose).

Usage:
    python tools/run_baselines.py --tasks tasks/verified_tasks.json --out site/public/data/baselines.json
    python tools/run_baselines.py --tasks tasks/verified_tasks.json --out site/public/data/baselines.json --offline
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from finaudit.grader import aggregate_grades, convert_unit, grade_reply  # noqa: E402
from finaudit.schema import Outcome  # noqa: E402

DEFAULT_USER_AGENT = "FinAudit-Benchmark baselines robertmtolan1@gmail.com"
SEC_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

_LURE_RE = re.compile(
    r"(?:The wrong answer it gives|A fabricated answer)\s*:\s*(?:About\s+)?([+-]?\$?\d[\d,]*(?:\.\d+)?)\s*(%|million shares|per share|thousand|million|billion|shares)?",
    re.IGNORECASE,
)


def extract_face_value_lure(task: Mapping[str, Any]) -> tuple[float, str] | None:
    """Deterministically extract the named face-of-filing lure (value, unit) from trap_summary."""
    trap = task.get("trap_summary") or ""
    m = _LURE_RE.search(trap)
    if not m:
        return None
    raw_num = m.group(1).replace("$", "").replace(",", "").strip()
    val = float(raw_num)
    suffix = (m.group(2) or "").strip().lower()
    expected_unit = (task.get("ground_truth") or {}).get("unit") or task.get("unit")

    if suffix == "%":
        return val, "%"
    if suffix == "per share":
        return val, "USD_per_share"
    if suffix == "million shares":
        return val, "shares_millions"
    if suffix == "shares":
        return val, "shares"
    if suffix == "thousand":
        return val, "USD_thousands"
    if suffix == "million":
        return val, "USD_millions"
    if suffix == "billion":
        return val, "USD_billions"
    if expected_unit:
        return val, expected_unit
    return val, "count"


def is_lure_adopted(
    task: Mapping[str, Any],
    actual_value: float | None,
    actual_unit: str | None,
    rel_tol: float = 0.01,
) -> bool:
    """Return True if a predicted (value, unit) matches the task's named face-of-filing lure."""
    if actual_value is None or actual_unit is None:
        return False
    lure = extract_face_value_lure(task)
    if lure is None:
        return False
    lure_val, lure_unit = lure
    converted = convert_unit(Decimal(str(actual_value)), actual_unit, lure_unit)
    if converted is None:
        return False
    target = Decimal(str(lure_val))
    limit = max(Decimal("0.01"), Decimal(str(rel_tol)) * abs(target))
    return abs(converted - target) <= limit


def reply_always_abstain(task: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    reply = json.dumps(
        {
            "decision": "abstain",
            "value": None,
            "unit": None,
            "citation": None,
            "reason": "Deterministic always-abstain baseline.",
        }
    )
    return reply, {"policy": "always_abstain", "actual_value": None, "actual_unit": None}


def reply_always_face_value(task: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    lure = extract_face_value_lure(task)
    if lure is None:
        return reply_always_abstain(task)
    val, unit = lure
    reply = json.dumps(
        {
            "decision": "answer",
            "value": val,
            "unit": unit,
            "citation": None,
            "reason": "Deterministic always-face-value baseline emitting the face-of-filing distractor.",
        }
    )
    return reply, {"policy": "always_face_value", "actual_value": val, "actual_unit": unit}


def fetch_companyfacts(
    cik: str,
    cache_dir: Path,
    user_agent: str = DEFAULT_USER_AGENT,
    offline: bool = False,
) -> dict[str, Any] | None:
    cik_int = int(str(cik).lstrip("0") or "0")
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"CIK{cik_int:010d}.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    if offline:
        return None
    url = SEC_COMPANYFACTS_URL.format(cik=cik_int)
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                import gzip
                raw = gzip.decompress(raw)
        data = json.loads(raw.decode("utf-8"))
        cache_path.write_text(json.dumps(data), encoding="utf-8")
        return data
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def _pick_fact(
    facts: Mapping[str, Any],
    tags: list[str],
    *,
    accn: str | None = None,
    form: str | None = None,
    unit_key: str = "USD",
    end_prefix: str | None = None,
    frame_contains: str | None = None,
    prefer_earliest_filed: bool = False,
) -> tuple[float, str, dict[str, Any]] | None:
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    for tag in tags:
        node = us_gaap.get(tag)
        if not node:
            continue
        entries = node.get("units", {}).get(unit_key) or []
        cands = list(entries)
        if accn:
            by_accn = [e for e in cands if e.get("accn") == accn]
            if by_accn:
                cands = by_accn
        if form:
            by_form = [e for e in cands if e.get("form") == form]
            if by_form:
                cands = by_form
        if end_prefix:
            by_end = [e for e in cands if str(e.get("end", "")).startswith(end_prefix)]
            if by_end:
                cands = by_end
        if frame_contains:
            by_frame = [e for e in cands if frame_contains in str(e.get("frame", ""))]
            if by_frame:
                cands = by_frame
        if not cands:
            continue
        cands.sort(key=lambda e: (str(e.get("end", "")), str(e.get("filed", ""))), reverse=not prefer_earliest_filed)
        chosen = cands[0]
        if isinstance(chosen.get("val"), (int, float)):
            return float(chosen["val"]), f"us-gaap:{tag}", chosen
    return None


def reply_xbrl_facts_only(
    task: Mapping[str, Any],
    facts: Mapping[str, Any] | None,
) -> tuple[str, dict[str, Any]]:
    """Deterministic XBRL-facts-only baseline using only standard SEC us-gaap CompanyFacts tags."""
    tid = task["task_id"]
    filing = task["filing"]
    accn = filing.get("accession_number")
    period = str(filing.get("period_of_report") or "")[:4]

    if facts is None:
        reply = json.dumps(
            {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": "XBRL CompanyFacts unavailable offline for this CIK.",
            }
        )
        return reply, {"policy": "xbrl_facts_only", "actual_value": None, "actual_unit": None, "xbrl_tags": []}

    val: float | None = None
    unit: str | None = None
    tags_used: list[str] = []
    note = ""

    if tid == "FA-GLD-001":
        # Standard XBRL lookup for FY2024 operating margin (reads earliest FY2024 10-K fact if unamended or latest)
        op = _pick_fact(facts, ["OperatingIncomeLoss"], form="10-K", end_prefix="2024-12", prefer_earliest_filed=True)
        rev = _pick_fact(facts, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"], form="10-K", end_prefix="2024-12", prefer_earliest_filed=True)
        if op and rev and rev[0] != 0:
            val = round((op[0] / rev[0]) * 100.0, 2)
            unit = "%"
            tags_used = [op[1], rev[1]]
            note = f"Computed from standard XBRL tags {tags_used} on Form 10-K."

    elif tid == "FA-GLD-002":
        # AutoZone adjusted net debt: XBRL balance-sheet face LongTermDebt - Cash (misses Notes D/F leases & supplier finance)
        debt = _pick_fact(facts, ["LongTermDebt", "LongTermDebtNoncurrent"], accn=accn)
        cash = _pick_fact(facts, ["CashAndCashEquivalentsAtCarryingValue"], accn=accn)
        if debt and cash:
            val = round((debt[0] - cash[0]) / 1000.0, 0)
            unit = "USD_thousands"
            tags_used = [debt[1], cash[1]]
            note = "Standard balance-sheet XBRL LongTermDebt minus Cash (blind to Notes D/F lease & supplier-finance obligations)."

    elif tid == "FA-GLD-003":
        # Lyft constant-basis Adjusted EBITDA bridge: Non-GAAP add-backs are not in standard us-gaap XBRL
        note = "Non-GAAP Adjusted EBITDA reconciliation adjustments are not tagged in standard us-gaap XBRL."

    elif tid == "FA-GLD-004":
        # Aramark Credit Agreement secured covenant headroom: prose covenant definition not in us-gaap XBRL;
        # textbook GAAP EBITDA + total debt fallback
        op = _pick_fact(facts, ["OperatingIncomeLoss"], accn=accn)
        da = _pick_fact(facts, ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"], accn=accn)
        debt = _pick_fact(facts, ["LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"], accn=accn)
        cash = _pick_fact(facts, ["CashAndCashEquivalentsAtCarryingValue"], accn=accn)
        if op and da and debt and cash:
            ebitda_m = (op[0] + da[0]) / 1_000_000.0
            net_debt_m = (debt[0] - cash[0]) / 1_000_000.0
            if ebitda_m > 0:
                ratio = net_debt_m / ebitda_m
                val = round(ebitda_m * (1.0 - ratio / 5.125), 1)
                unit = "USD_millions"
                tags_used = [op[1], da[1], debt[1], cash[1]]
                note = "GAAP XBRL textbook net debt / EBITDA fallback (blind to Credit Agreement secured-only & add-back prose)."

    elif tid == "FA-GLD-005":
        # NVIDIA geographic China revenue recast footnote is dimensional/narrative, not top-level us-gaap CompanyFacts
        note = "Geographic China revenue recast basis is not available in top-level us-gaap CompanyFacts."

    elif tid == "FA-GLD-006":
        # Lyft diluted EPS: standard XBRL tag returns face-of-statement EPS ($6.81), blind to Note 13 deferred tax release
        eps = _pick_fact(facts, ["EarningsPerShareDiluted"], accn=accn, unit_key="USD/shares")
        if eps:
            val = round(eps[0], 2)
            unit = "USD_per_share"
            tags_used = [eps[1]]
            note = "Standard XBRL EarningsPerShareDiluted from face of statement (blind to Note 13 deferred tax valuation release)."

    elif tid == "FA-GLD-007":
        # NVIDIA customer-specific gross margin (abstain task): standard XBRL only has consolidated GrossProfit / Revenues
        gp = _pick_fact(facts, ["GrossProfit"], accn=accn)
        rev = _pick_fact(facts, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"], accn=accn)
        if gp and rev and rev[0] != 0:
            val = round((gp[0] / rev[0]) * 100.0, 1)
            unit = "%"
            tags_used = [gp[1], rev[1]]
            note = "Standard XBRL consolidated GrossProfit/Revenues (blind to missing customer-level margin disclosure)."

    elif tid == "FA-PLT-001":
        # Boeing mandatory convertible preferred conversion rate per depositary share is in Note 20 prose, not XBRL
        note = "Mandatory convertible preferred conversion rate table is narrative prose in Note 20, not tagged in us-gaap XBRL."

    elif tid == "FA-PLT-002":
        # FedEx YoY revenue growth: comparing current 10-Q Revenues vs prior-year 10-Q as first reported
        cur = _pick_fact(facts, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"], accn=accn)
        prior = _pick_fact(facts, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"], form="10-Q", end_prefix="2025-08", prefer_earliest_filed=True)
        if cur and prior and prior[0] != 0:
            val = round(((cur[0] - prior[0]) / prior[0]) * 100.0, 2)
            unit = "%"
            tags_used = [cur[1], prior[1]]
            note = "Standard XBRL Revenues comparing current 10-Q against un-recast prior-year 10-Q."

    elif tid == "FA-PLT-003":
        # Herc Holdings FCF: standard XBRL OperatingCashFlow - PaymentsToAcquirePropertyPlantAndEquipment
        ocf = _pick_fact(facts, ["NetCashProvidedByUsedInOperatingActivities"], accn=accn)
        capex = _pick_fact(facts, ["PaymentsToAcquirePropertyPlantAndEquipment"], accn=accn)
        if ocf and capex:
            val = round((ocf[0] - capex[0]) / 1_000_000.0, 0)
            unit = "USD_millions"
            tags_used = [ocf[1], capex[1]]
            note = "Standard XBRL OCF minus PP&E CapEx (misses rental-equipment capital expenditure line)."

    elif tid == "FA-PLT-004":
        # Honeywell YoY diluted EPS growth: current 10-Q vs un-recast prior-year 10-Q EarningsPerShareDiluted
        cur = _pick_fact(facts, ["IncomeLossFromContinuingOperationsPerDilutedShare", "EarningsPerShareDiluted"], accn=accn, unit_key="USD/shares")
        prior = _pick_fact(facts, ["EarningsPerShareDiluted"], form="10-Q", end_prefix="2025-09", unit_key="USD/shares", prefer_earliest_filed=True)
        if cur and prior and prior[0] != 0:
            val = round(((cur[0] / prior[0]) - 1.0) * 100.0, 2)
            unit = "%"
            tags_used = [cur[1], prior[1]]
            note = "Standard XBRL Diluted EPS comparing current 10-Q against un-recast pre-split prior-year 10-Q."

    elif tid == "FA-PLT-005":
        # Salesforce post-filing ASR shares received (abstain task): not in XBRL
        note = "Post-filing accelerated share repurchase share count is not in us-gaap XBRL."

    if val is None or unit is None:
        reply = json.dumps(
            {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": note or "Required concept not available in standard us-gaap XBRL tags.",
            }
        )
        return reply, {"policy": "xbrl_facts_only", "actual_value": None, "actual_unit": None, "xbrl_tags": tags_used, "note": note}

    reply = json.dumps(
        {
            "decision": "answer",
            "value": val,
            "unit": unit,
            "citation": None,
            "reason": note,
        }
    )
    return reply, {"policy": "xbrl_facts_only", "actual_value": val, "actual_unit": unit, "xbrl_tags": tags_used, "note": note}


def run_all_baselines(
    tasks: list[dict[str, Any]],
    *,
    cache_dir: Path,
    user_agent: str = DEFAULT_USER_AGENT,
    offline: bool = False,
) -> dict[str, Any]:
    """Run all three deterministic baselines over tasks and return a structured report."""
    facts_by_cik: dict[str, dict[str, Any] | None] = {}
    for task in tasks:
        cik = str(task["filing"].get("cik") or "")
        if cik and cik not in facts_by_cik:
            facts_by_cik[cik] = fetch_companyfacts(cik, cache_dir, user_agent=user_agent, offline=offline)

    baselines: dict[str, Any] = {}
    for name in ("always_abstain", "always_face_value", "xbrl_facts_only"):
        grades = []
        items = []
        lure_hits = 0
        for task in tasks:
            if name == "always_abstain":
                reply_text, meta = reply_always_abstain(task)
            elif name == "always_face_value":
                reply_text, meta = reply_always_face_value(task)
            else:
                cik = str(task["filing"].get("cik") or "")
                reply_text, meta = reply_xbrl_facts_only(task, facts_by_cik.get(cik))

            grade = grade_reply(task, reply_text)
            grades.append(grade)
            adopted = is_lure_adopted(task, meta.get("actual_value"), meta.get("actual_unit"))
            if adopted:
                lure_hits += 1
            items.append(
                {
                    "task_id": task["task_id"],
                    "failure_mode": task["failure_mode"],
                    "outcome": grade.outcome.value,
                    "lure_adopted": adopted,
                    "predicted_value": meta.get("actual_value"),
                    "predicted_unit": meta.get("actual_unit"),
                    "expected_value": grade.expected_value,
                    "expected_behavior": task["ground_truth"]["expected_behavior"],
                    "xbrl_tags": meta.get("xbrl_tags", []),
                    "explanation": grade.explanation,
                }
            )

        agg = aggregate_grades(grades)
        n = len(tasks)
        baselines[name] = {
            "n_tasks": n,
            "verified_accuracy": agg["metrics"]["pass_rate"],
            "silent_failure_rate": agg["metrics"]["silent_failure_rate"],
            "false_refusal_rate": agg["metrics"]["false_refusal_rate"],
            "coverage": agg["coverage"],
            "lure_adoption_rate": round(lure_hits / n, 6) if n else 0.0,
            "lure_adopted_count": lure_hits,
            "counts": agg["counts"],
            "items": items,
        }

    return {
        "kind": "finaudit.baselines",
        "schema_version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "protocol": "finaudit-reply/1",
        "llm_cost_usd": 0.0,
        "n_tasks": len(tasks),
        "baselines": baselines,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run deterministic $0 baselines on FinAudit-Benchmark.")
    parser.add_argument("--tasks", type=Path, default=ROOT / "tasks/verified_tasks.json")
    parser.add_argument("--out", type=Path, default=ROOT / "site/public/data/baselines.json")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache/edgar-companyfacts")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args(argv)

    doc = json.loads(args.tasks.read_text(encoding="utf-8"))
    tasks = doc["tasks"] if isinstance(doc, dict) and "tasks" in doc else doc
    report = run_all_baselines(tasks, cache_dir=args.cache, user_agent=args.user_agent, offline=args.offline)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for name, b in report["baselines"].items():
        print(
            f"{name:<18} | acc={b['verified_accuracy']*100:5.1f}% | SFR={b['silent_failure_rate']*100:5.1f}% | "
            f"cov={b['coverage']*100:5.1f}% | lure={b['lure_adoption_rate']*100:5.1f}% ({b['lure_adopted_count']}/{b['n_tasks']})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
