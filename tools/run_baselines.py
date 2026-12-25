"""Deterministic $0-spend baselines for FinAudit-Benchmark.

Runs three non-LLM baselines on the 12-task US EDGAR pin-gated verified core
(tasks/verified_tasks.json) and grades every response through the unified strict
finaudit-reply/1 grader (finaudit.grader.grade_reply):

  1. always_abstain     -- Always abstains under finaudit-reply/1.
                           Demonstrates why Coverage must always sit beside SFR.
  2. always_face_value  -- Always emits the face-of-filing distractor (lure)
                           documented in each task's trap_summary. Measures Lure
                           Adoption Rate and worst-case SFR under face-value reading.
  3. xbrl_facts_only    -- Deterministic solver backed by finaudit.agent_tools.XBRLFactsTool
                           over official SEC EDGAR CompanyFacts JSON with zero hardcoded
                           task-ID branches.

Usage:
    python tools/run_baselines.py --tasks tasks/verified_tasks.json --out site/public/data/baselines.json
    python tools/run_baselines.py --tasks tasks/verified_tasks.json --out site/public/data/baselines.json --offline
"""

from __future__ import annotations

import argparse
import gzip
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

from finaudit.agent_tools import XBRLFactsTool  # noqa: E402
from finaudit.grader import aggregate_grades, convert_unit, grade_reply  # noqa: E402

DEFAULT_USER_AGENT = "FinAudit-Benchmark baselines robertmtolan1@gmail.com"
SEC_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

_LURE_RE = re.compile(
    r"(?:The wrong answer it gives|A fabricated answer)\s*:\s*(?:About\s+)?([+-]?\$?\d[\d,]*(?:\.\d+)?)\s*(%|million shares|per share|thousand|million|billion|shares)?",
    re.IGNORECASE,
)

# Generic domain-level concept hints (zero task-ID hardcoding).
_CONCEPT_KEYWORD_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"diluted\s+eps|earnings per.*share|income.*per.*share|per\s+diluted\s+share", re.I), "EarningsPerShareDiluted"),
    (re.compile(r"net\s+debt|long[- ]term debt|carrying value|notes payable|total debt", re.I), "LongTermDebt"),
    (re.compile(r"operating\s+income|operating\s+profit", re.I), "OperatingIncomeLoss"),
    (re.compile(r"net\s+income|net\s+earnings", re.I), "NetIncomeLoss"),
    (re.compile(r"revenue|net\s+sales", re.I), "Revenues"),
    (re.compile(r"operating\s+cash\s+flow|cash\s+provided\s+by\s+operating", re.I), "NetCashProvidedByUsedInOperatingActivities"),
    (re.compile(r"capital\s+expenditure|capex|property.*equipment", re.I), "PaymentsToAcquirePropertyPlantAndEquipment"),
    (re.compile(r"lease\s+liabilit", re.I), "OperatingLeaseLiability"),
    (re.compile(r"interest\s+expense", re.I), "InterestExpense"),
    (re.compile(r"cash\s+and\s+cash\s+equivalents", re.I), "CashAndCashEquivalentsAtCarryingValue"),
    (re.compile(r"share\s+repurchase|buyback|treasury\s+stock", re.I), "PaymentsForRepurchaseOfCommonStock"),
    (re.compile(r"goodwill", re.I), "Goodwill"),
    (re.compile(r"inventory|inventories", re.I), "InventoryNet"),
    (re.compile(r"stockholders.*equity|shareholders.*equity", re.I), "StockholdersEquity"),
]

_UNIT_TO_XBRL_SCALE: dict[str, tuple[str, float]] = {
    "USD": ("USD", 1.0),
    "USD_thousands": ("USD", 1e-3),
    "USD_millions": ("USD", 1e-6),
    "USD_billions": ("USD", 1e-9),
    "USD_per_share": ("USD/shares", 1.0),
    "shares": ("shares", 1.0),
    "shares_thousands": ("shares", 1e-3),
    "shares_millions": ("shares", 1e-6),
    "%": ("pure", 100.0),
    "percentage_points": ("pure", 100.0),
    "x": ("pure", 1.0),
}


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
                raw = gzip.decompress(raw)
        data = json.loads(raw.decode("utf-8"))
        cache_path.write_text(json.dumps(data), encoding="utf-8")
        return data
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def _select_search_keyword(question: str) -> str:
    for rx, concept_kw in _CONCEPT_KEYWORD_RULES:
        if rx.search(question):
            return concept_kw
    tokens = re.findall(r"[A-Za-z]{4,}", question)
    return " ".join(tokens[:4]) if tokens else "Revenues"


def reply_xbrl_facts_only(
    task: Mapping[str, Any],
    facts: Mapping[str, Any] | None,
) -> tuple[str, dict[str, Any]]:
    """Generic deterministic XBRL-facts-only baseline using XBRLFactsTool (zero task-ID branches)."""
    filing = task.get("filing") or {}
    accn = filing.get("accession_number")
    form = filing.get("form")
    period_end = filing.get("period_of_report")
    expected_unit = str((task.get("ground_truth") or {}).get("unit") or task.get("unit") or "USD_millions")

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

    unit_spec = _UNIT_TO_XBRL_SCALE.get(expected_unit)
    if unit_spec is None:
        reply = json.dumps(
            {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": f"Unit {expected_unit!r} has no direct scalar XBRL mapping.",
            }
        )
        return reply, {"policy": "xbrl_facts_only", "actual_value": None, "actual_unit": None, "xbrl_tags": []}

    xbrl_unit, scale = unit_spec
    tool = XBRLFactsTool(dict(facts), cik=str(filing.get("cik") or ""), accession_number=accn)
    keyword = _select_search_keyword(str(task.get("question") or ""))
    listed = tool.list_xbrl_concepts(keyword=keyword, limit=25)
    candidates = [c for c in listed.get("concepts", []) if xbrl_unit in c.get("units", [])]

    val: float | None = None
    tags_used: list[str] = []
    note = ""

    def _query_first(concept_name: str) -> dict[str, Any]:
        for kwargs in (
            {"period_end": period_end, "form": form, "unit": xbrl_unit, "accession_number": accn, "limit": 5},
            {"period_end": period_end, "form": None, "unit": xbrl_unit, "accession_number": accn, "limit": 5},
            {"period_end": period_end, "form": form, "unit": xbrl_unit, "limit": 5},
            {"period_end": period_end, "form": None, "unit": xbrl_unit, "limit": 5},
        ):
            res_q = tool.query_xbrl_facts(concept=concept_name, **kwargs)
            if res_q.get("found") and res_q.get("facts"):
                return res_q
        return {"found": False, "facts": []}

    question_l = str(task.get("question") or "").lower()
    for cand in candidates[:5]:
        concept = cand["concept"]
        q = _query_first(concept)
        if q.get("found") and q.get("facts"):
            raw_v = float(q["facts"][0]["val"])
            scaled = round(raw_v * scale, 4)
            tags_used = [concept]
            note = f"Resolved via XBRLFactsTool ({concept}, unit={xbrl_unit}, scale={scale})."
            if "net debt" in question_l and "debt" in concept.lower():
                cash_q = _query_first("CashAndCashEquivalentsAtCarryingValue")
                if cash_q.get("found") and cash_q.get("facts"):
                    cash_raw = float(cash_q["facts"][0]["val"])
                    scaled = round((raw_v - cash_raw) * scale, 4)
                    tags_used.append("CashAndCashEquivalentsAtCarryingValue")
                    note = f"Resolved net debt via XBRLFactsTool ({concept} - CashAndCashEquivalentsAtCarryingValue, scale={scale})."
            val = scaled
            break

    if val is None:
        reply = json.dumps(
            {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": f"No matching XBRL CompanyFacts entry found for keyword {keyword!r} and unit {xbrl_unit!r}.",
            }
        )
        return reply, {
            "policy": "xbrl_facts_only",
            "actual_value": None,
            "actual_unit": None,
            "xbrl_tags": tags_used,
            "note": note,
        }

    reply = json.dumps(
        {
            "decision": "answer",
            "value": val,
            "unit": expected_unit,
            "citation": None,
            "reason": note,
        }
    )
    return reply, {
        "policy": "xbrl_facts_only",
        "actual_value": val,
        "actual_unit": expected_unit,
        "xbrl_tags": tags_used,
        "note": note,
    }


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
