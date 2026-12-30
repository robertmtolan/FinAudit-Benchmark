#!/usr/bin/env python3
"""Re-verify every saved answerable citation with the v0.9.4 verifier (no model calls).

v0.9.4 fixes a verifier false negative: filings often split a word across inline HTML tags
("a</span><span>s of October"), and the stripped text then read "a s of", so a verbatim quote
was rejected. verify_verbatim_span now retries with inline tags removed without a space.

Reads results/v094_regrade/trajectory_outcomes.csv.gz (citation_quote, predicted_value, ...) and the
pinned filings, one file per filing named <as_filed_sha256>.bin or <pair_id>.htm, in --filings-dir
(for example the cache written by finaudit.xbrl_gate.fetch_as_filed_bytes). For each answered,
answerable row it recomputes:
  as-run verdict  (must equal citation_verified; the fallback is ignored)
  v0.9.4 verdict  (must equal citation_verified_v094)

    python tools/recheck_citations_v094.py --filings-dir data/filings/twin_pairs_cache
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from finaudit.agent_harness import MIN_QUOTE  # noqa: E402
from finaudit.xbrl_gate import quote_contains_numeric_value, verify_verbatim_span  # noqa: E402

OUTCOMES = ROOT / "results/v094_regrade/trajectory_outcomes.csv.gz"
CORPUS = ROOT / "tasks/twin_pairs/admitted_v1_100.json"
REFETCH = ROOT / "results/multiseed/refetch_manifest.json"


def verdicts(raw: bytes, quote: str, value: float, unit: str, rel_tol: float, abs_tol: float) -> tuple[bool, bool]:
    quote = quote.strip()
    if len(quote) < MIN_QUOTE:
        return False, False
    ok, how = verify_verbatim_span(raw, quote)
    ok = ok and quote_contains_numeric_value(quote, value, unit=unit, rel_tol=rel_tol, abs_tol=abs_tol)
    return ok and how != "normalized_html_inline_join_match", ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--filings-dir", type=Path, required=True)
    args = ap.parse_args()
    pairs = {p["pair_id"]: p for p in json.loads(CORPUS.read_text())["pairs"]}
    refetch = json.loads(REFETCH.read_text()) if REFETCH.exists() else {}
    units = {p["item_a"]["item_id"]: p["item_a"]["unit"] for p in pairs.values()}
    cache: dict[str, bytes] = {}

    def raw(pid: str) -> bytes:
        if pid not in cache:
            names = [pairs[pid]["as_filed_sha256"] + ".bin", refetch.get(pid, {}).get("refetched_sha256", "-") + ".bin", pid + ".htm"]
            hit = next((args.filings_dir / n for n in names if (args.filings_dir / n).exists()), None)
            if hit is None:
                raise SystemExit(f"missing filing for {pid} in {args.filings_dir}")
            cache[pid] = hit.read_bytes()
        return cache[pid]

    bad = changed = checked = 0
    with gzip.open(OUTCOMES, "rt") as fh:
        for r in csv.DictReader(fh):
            if r["twin_type"] != "answerable" or r["invalid_format"] == "1" or r["abstained"] == "1" or not r["citation_quote"]:
                continue
            checked += 1
            old, new = verdicts(raw(r["pair_id"]), r["citation_quote"], float(r["predicted_value"]), units[r["item_id"]],
                                float(r["tolerance_rel"]), float(r["tolerance_abs"]))
            if str(int(old)) != r["citation_verified"] or str(int(new)) != r["citation_verified_v094"]:
                bad += 1
                print("mismatch", r["run"], r["seed"], r["model"], r["condition"], r["item_id"], file=sys.stderr)
            changed += old != new
    print(f"checked {checked} answered citations; {changed} verdicts changed by the v0.9.4 verifier; {bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
