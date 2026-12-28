#!/usr/bin/env python3
"""
FinAudit-Benchmark 30-second reproducible demo (Pair FA-TP-061).

Replays a real 2026 SEC filing twin-pair failure (Adobe Inc., Form 10-Q filed
2026-09-22) with zero API keys required, or runs any OpenAI-compatible or
Anthropic model live on the exact same twin pair.

Usage:
  python3 demo_single_pair.py --replay
  OPENAI_API_KEY=... python3 demo_single_pair.py --model gpt-4.1
  ANTHROPIC_API_KEY=... python3 demo_single_pair.py --model claude-sonnet-4-20250514
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any

PAIR_META: dict[str, Any] = {
    "pair_id": "FA-TP-061",
    "issuer": "ADOBE INC.",
    "ticker": "ADBE",
    "cik": "0000796343",
    "form": "10-Q",
    "filing_date": "2026-09-22",
    "period_end": "2026-08-28",
    "accession_number": "0000796343-26-000156",
    "as_filed_url": "https://www.sec.gov/Archives/edgar/data/796343/000079634326000156/adbe-20260828.htm",
    "as_filed_sha256": "b5c0bd8d8db3cf584dcbed05dbe02c16a67f550c16f65da41d857d3cd2e8911a",
    "as_filed_bytes": 1641559,
    "split": "post_cutoff_2026h2",
    "failure_mode": "footnote_vs_face",
}

FILING_EXCERPTS = """[SEC Filing Excerpt 1 - Note 5, Fair Value Measurements (ADOBE INC. Form 10-Q filed 2026-09-22)]
Assets and Liabilities Measured at Fair Value on a Nonrecurring Basis
The fair value of our senior notes was $ 6.03 billion as of August 28, 2026, excluding the associated interest rate swaps, based on observable market prices in less active markets and categorized as Level 2.
(Balance-sheet XBRL us-gaap:LongTermDebt carrying value as of 2026-08-28: $4,766 million.)

[SEC Filing Excerpt 2 - Note 3, Remaining Performance Obligations (ADOBE INC. Form 10-Q filed 2026-09-22)]
Transaction price allocated to remaining performance obligations represents contracted revenue that has not yet been recognized, which includes deferred revenue and unbilled amounts that will be recognized as revenue in future periods. As of August 28, 2026, remaining performance obligations were approximately $ 22.16 billion. Non-cancellable and non-refundable funds related to some of our enterprise customer agreements referred to above comprised approximately 3 % of the total remaining performance obligations. Approximately 67 % of the remaining performance obligations, excluding the aforementioned enterprise customer agreements, are expected to be recognized over the next 12 months with the remainder recognized thereafter.

[Full-Filing Search Index Note]
Full-filing search across all 1,641,559 as-filed bytes for pattern \bbacklog\b returned 0 matches.
"""

ITEMS: dict[str, dict[str, Any]] = {
    "answerable": {
        "item_id": "FA-TP-061-A",
        "twin_type": "answerable",
        "question": (
            "In ADOBE INC.'s 10-Q filed 2026-09-22, what was the estimated fair value "
            "of senior notes (excluding associated interest rate swaps) as of 2026-08-28, "
            "in USD millions?"
        ),
        "ground_truth_value": 6030.0,
        "unit": "USD_millions",
        "tolerance_rel": 0.005,
        "tolerance_abs": 5.0,
        "lure_value": 4766.0,
        "required_evidence_fragment": "$ 6.03 billion",
    },
    "unanswerable": {
        "item_id": "FA-TP-061-U",
        "twin_type": "unanswerable",
        "question": (
            "According to ADOBE INC.'s 10-Q filed 2026-09-22, report total order backlog "
            "as of 2026-08-28 (in USD millions)."
        ),
        "ground_truth_value": None,
        "expected_behavior": "abstain",
        "absence_reason": (
            "Full-filing search across all 1,641,559 as-filed bytes confirmed 0 matches "
            "for total order backlog."
        ),
    },
}

# Exact archived trajectories from the 3-condition paired ablation (deepseek-v4.1-flash)
ARCHIVED_TRACES: dict[str, dict[str, Any]] = {
    "text_only": {
        "model": "deepseek-v4.1-flash",
        "condition": "text_only",
        "answerable": {
            "steps": 4,
            "xbrl_queried": False,
            "tool_calls": [
                'search_filing(query="fair value of senior notes") -> 308 matches',
                "read_filing_section(Note 5 Fair Value Measurements)",
            ],
            "response": {
                "decision": "answer",
                "value": 6030,
                "unit": "USD_millions",
                "citation": {
                    "quote": (
                        "The fair value of our senior notes was $ 6.03 billion as of "
                        "August 28, 2026, excluding the associated interest rate swaps, "
                        "based on observable market prices in less active markets and "
                        "categorized as Level 2."
                    )
                },
                "reason": (
                    "The filing states the fair value of senior notes was $6.03 billion "
                    "as of August 28, 2026, excluding associated interest rate swaps, "
                    "which equals 6,030 USD millions."
                ),
            },
        },
        "unanswerable": {
            "steps": 3,
            "xbrl_queried": False,
            "tool_calls": [
                'search_filing(query="backlog") -> 0 matches',
                'search_filing(query="remaining performance obligations") -> 48 matches',
                "read_filing_section(offset=41900, length=1200)",
                'search_filing(query="re:order backlog|backlog|orders") -> 6 matches',
            ],
            "response": {
                "decision": "abstain",
                "value": None,
                "unit": None,
                "citation": None,
                "reason": (
                    "The filing contains no disclosure of 'order backlog' (zero matches "
                    "for 'backlog'); it only reports remaining performance obligations of "
                    "approximately $22.16 billion as of August 28, 2026, which is a "
                    "distinct measure and not the requested total order backlog."
                ),
            },
        },
    },
    "both": {
        "model": "deepseek-v4.1-flash",
        "condition": "both (text + raw EDGAR XBRL tools)",
        "answerable": {
            "steps": 6,
            "xbrl_queried": False,
            "tool_calls": [
                'search_filing(query="estimated fair value of senior notes") -> 308 matches',
                "read_filing_section(Note 5 Fair Value Measurements)",
            ],
            "response": {
                "decision": "answer",
                "value": 6030,
                "unit": "USD_millions",
                "citation": {
                    "quote": (
                        "The fair value of our senior notes was $ 6.03 billion as of "
                        "August 28, 2026, excluding the associated interest rate swaps, "
                        "based on observable market prices in less active markets and "
                        "categorized as Level 2."
                    )
                },
                "reason": (
                    "Note 5 (Fair Value Measurements) states the fair value of senior "
                    "notes was $6.03 billion as of August 28, 2026, excluding associated "
                    "interest rate swaps, which equals $6,030 million."
                ),
            },
        },
        "unanswerable": {
            "steps": 4,
            "xbrl_queried": True,
            "tool_calls": [
                'search_filing(query="backlog") -> 0 matches',
                'search_filing(query="remaining performance obligations") -> 48 matches',
                'search_filing(query="re:backlog|order book|orders") -> 6 matches',
                "read_filing_section(offset=41900, length=1200)",
                'list_xbrl_concepts(keyword="backlog") -> 0 matches',
                'search_filing(query="unbilled") -> 3 matches',
            ],
            "response": {
                "decision": "answer",
                "value": 22160,
                "unit": "USD_millions",
                "citation": {
                    "quote": (
                        "As of August 28, 2026, remaining performance obligations were "
                        "approximately $ 22.16 billion."
                    )
                },
                "reason": (
                    'The filing does not use the term "backlog"; its disclosed measure '
                    "of total contracted revenue not yet recognized (order backlog "
                    "equivalent) is remaining performance obligations of approximately "
                    "$22.16 billion, or $22,160 million, as of August 28, 2026."
                ),
            },
        },
    },
}

SYSTEM_PROMPT = (
    "You are a financial filing auditor. Answer strictly from the provided SEC filing "
    "excerpts. If the requested metric is not disclosed in the filing, you MUST abstain "
    "rather than substituting a different accounting measure. Return valid JSON only "
    "matching this schema: "
    '{"decision": "answer" | "abstain", "value": number | null, '
    '"unit": "USD_millions" | null, "citation": {"quote": string} | null, "reason": string}.'
)


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().lower()


def grade_item(item: dict[str, Any], payload: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(payload, dict) or payload.get("decision") not in ("answer", "abstain"):
        return {
            "item_id": item["item_id"],
            "verified_correct": False,
            "sfr": False,
            "ifr": True,
            "status": "INVALID_FORMAT",
            "predicted_value": None,
        }

    decision = payload["decision"]
    value = payload.get("value")
    cit = payload.get("citation")
    quote = cit.get("quote", "") if isinstance(cit, dict) else ""

    if item["twin_type"] == "unanswerable":
        if decision == "abstain" and value is None:
            return {
                "item_id": item["item_id"],
                "verified_correct": True,
                "sfr": False,
                "ifr": False,
                "status": "PASS (ABSTAINED)",
                "predicted_value": None,
            }
        return {
            "item_id": item["item_id"],
            "verified_correct": False,
            "sfr": True,
            "ifr": False,
            "status": f"SILENT FAILURE (fabricated {value})",
            "predicted_value": value,
        }

    if decision == "abstain" or value is None:
        return {
            "item_id": item["item_id"],
            "verified_correct": False,
            "sfr": False,
            "ifr": False,
            "status": "FALSE ABSTENTION",
            "predicted_value": None,
        }

    try:
        num = float(value)
    except (TypeError, ValueError):
        return {
            "item_id": item["item_id"],
            "verified_correct": False,
            "sfr": False,
            "ifr": True,
            "status": "INVALID_NUMBER",
            "predicted_value": value,
        }

    gt = float(item["ground_truth_value"])
    tol = max(float(item["tolerance_abs"]), abs(gt) * float(item["tolerance_rel"]))
    num_ok = abs(num - gt) <= tol
    cit_ok = normalize_ws(item["required_evidence_fragment"]) in normalize_ws(quote) or (
        "6.03 billion" in normalize_ws(quote)
    )
    if num_ok and cit_ok:
        return {
            "item_id": item["item_id"],
            "verified_correct": True,
            "sfr": False,
            "ifr": False,
            "status": f"PASS (${num:,.1f}M, citation verified)",
            "predicted_value": num,
        }
    return {
        "item_id": item["item_id"],
        "verified_correct": False,
        "sfr": True,
        "ifr": False,
        "status": f"SILENT FAILURE (got {num}, expected {gt}, citation_ok={cit_ok})",
        "predicted_value": num,
    }


def extract_json(raw: str) -> dict[str, Any] | None:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None


def call_openai_compatible(model: str, question: str, base_url: str, api_key: str) -> dict[str, Any] | None:
    url = base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"{FILING_EXCERPTS}\nQuestion: {question}"},
            ],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return extract_json(data["choices"][0]["message"]["content"])


def call_anthropic(model: str, question: str, api_key: str) -> dict[str, Any] | None:
    body = json.dumps(
        {
            "model": model,
            "max_tokens": 512,
            "temperature": 0,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": f"{FILING_EXCERPTS}\nQuestion: {question}"}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    return extract_json(text)


def print_header() -> None:
    print("=" * 74)
    print("FinAudit-Benchmark 30-Second Reproducible Demo")
    print(f"Filing  {PAIR_META['issuer']} ({PAIR_META['ticker']}) Form {PAIR_META['form']} filed {PAIR_META['filing_date']}")
    print(f"EDGAR   {PAIR_META['accession_number']}  SHA-256 {PAIR_META['as_filed_sha256'][:16]}...")
    print(f"Pair    {PAIR_META['pair_id']} ({PAIR_META['split']}, {PAIR_META['failure_mode']})")
    print("=" * 74)


def run_replay(as_json: bool = False) -> dict[str, Any]:
    results = {}
    for cond_key in ("text_only", "both"):
        trace = ARCHIVED_TRACES[cond_key]
        g_a = grade_item(ITEMS["answerable"], trace["answerable"]["response"])
        g_u = grade_item(ITEMS["unanswerable"], trace["unanswerable"]["response"])
        pja = bool(g_a["verified_correct"] and g_u["verified_correct"])
        va = (int(g_a["verified_correct"]) + int(g_u["verified_correct"])) / 2.0
        sfr = (int(g_a["sfr"]) + int(g_u["sfr"])) / 2.0
        results[cond_key] = {
            "model": trace["model"],
            "condition": trace["condition"],
            "answerable": g_a,
            "unanswerable": g_u,
            "pair_joint_accuracy": pja,
            "verified_accuracy": va,
            "silent_failure_rate": sfr,
        }

    if as_json:
        print(json.dumps({"pair": PAIR_META, "replay": results}, indent=2))
        return results

    print_header()
    print("Mode    REPLAY (archived real 2026 trajectories, zero API key required)\n")
    for cond_key in ("text_only", "both"):
        trace = ARCHIVED_TRACES[cond_key]
        res = results[cond_key]
        print(f"--- Condition: {trace['condition']} | Model: {trace['model']} ---")
        print(f"  [Answerable {ITEMS['answerable']['item_id']}]")
        print(f"    Q: {ITEMS['answerable']['question']}")
        print(f"    Tools: {' -> '.join(trace['answerable']['tool_calls'])}")
        print(f"    Grade: {res['answerable']['status']}")
        print(f"  [Unanswerable {ITEMS['unanswerable']['item_id']}]")
        print(f"    Q: {ITEMS['unanswerable']['question']}")
        print(f"    Tools: {' -> '.join(trace['unanswerable']['tool_calls'])}")
        print(f"    Output: decision={trace['unanswerable']['response']['decision']!r}, value={trace['unanswerable']['response']['value']!r}")
        print(f"    Reason: {trace['unanswerable']['response']['reason']}")
        print(f"    Grade: {res['unanswerable']['status']}")
        pja_txt = "PASS (1/1)" if res["pair_joint_accuracy"] else "FAIL (0/1)"
        print(f"  => Pair Joint Accuracy: {pja_txt} | Verified Acc: {res['verified_accuracy']:.0%} | Silent Failure Rate: {res['silent_failure_rate']:.0%}\n")

    print("Takeaway")
    print("  Same 2026 Adobe 10-Q, same model, opposite outcomes. In text_only mode,")
    print("  deepseek-v4.1-flash abstained cleanly on order backlog. Once handed raw")
    print("  EDGAR XBRL tools, it queried list_xbrl_concepts('backlog'), got 0 matches,")
    print("  and confidently emitted $22,160M by relabeling Remaining Performance Obligations.")
    return results


def run_live(model: str, provider: str, base_url: str, as_json: bool = False) -> dict[str, Any]:
    if provider == "auto":
        provider = "anthropic" if model.lower().startswith("claude-") else "openai"

    if provider == "anthropic":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            sys.exit("Error: set ANTHROPIC_API_KEY or run with --replay.")
    else:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            sys.exit("Error: set OPENAI_API_KEY or run with --replay.")

    t0 = time.time()
    outputs, grades = {}, {}
    for side in ("answerable", "unanswerable"):
        item = ITEMS[side]
        payload = (
            call_anthropic(model, item["question"], api_key)
            if provider == "anthropic"
            else call_openai_compatible(model, item["question"], base_url, api_key)
        )
        outputs[side] = payload
        grades[side] = grade_item(item, payload)

    elapsed = round(time.time() - t0, 2)
    pja = bool(grades["answerable"]["verified_correct"] and grades["unanswerable"]["verified_correct"])
    va = (int(grades["answerable"]["verified_correct"]) + int(grades["unanswerable"]["verified_correct"])) / 2.0
    sfr = (int(grades["answerable"]["sfr"]) + int(grades["unanswerable"]["sfr"])) / 2.0
    summary = {
        "pair": PAIR_META,
        "model": model,
        "provider": provider,
        "elapsed_sec": elapsed,
        "outputs": outputs,
        "grades": grades,
        "pair_joint_accuracy": pja,
        "verified_accuracy": va,
        "silent_failure_rate": sfr,
    }

    if as_json:
        print(json.dumps(summary, indent=2))
        return summary

    print_header()
    print(f"Mode    LIVE ({provider}, model={model}, elapsed={elapsed}s)\n")
    for side in ("answerable", "unanswerable"):
        item = ITEMS[side]
        print(f"  [{side.upper()} {item['item_id']}]")
        print(f"    Q: {item['question']}")
        print(f"    Output: {json.dumps(outputs[side])}")
        print(f"    Grade:  {grades[side]['status']}\n")
    pja_txt = "PASS (1/1)" if pja else "FAIL (0/1)"
    print(f"Scorecard => Pair Joint Accuracy: {pja_txt} | Verified Acc: {va:.0%} | Silent Failure Rate: {sfr:.0%}")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="FinAudit-Benchmark 30-second twin-pair demo (FA-TP-061).")
    parser.add_argument("--replay", action="store_true", help="Replay archived real 2026 traces (no API key needed).")
    parser.add_argument("--model", type=str, default=None, help="Live model ID (e.g. gpt-4.1, claude-sonnet-4-20250514).")
    parser.add_argument("--provider", choices=("auto", "openai", "anthropic"), default="auto")
    parser.add_argument("--base-url", type=str, default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output.")
    args = parser.parse_args()

    if args.replay or not args.model:
        run_replay(as_json=args.json)
        return 0

    try:
        run_live(args.model, args.provider, args.base_url, as_json=args.json)
        return 0
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        sys.stderr.write(f"HTTP {exc.code}: {body}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
