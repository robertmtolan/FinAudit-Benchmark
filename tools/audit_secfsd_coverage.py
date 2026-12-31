#!/usr/bin/env python3
"""Does the pinned secfsdstools subset contain each of the 91 gold values?

No model calls. A hit is a tolerant numeric match, after unit conversion, on
any fact for that filing's accession. Either sign counts, because the data
sets store a ``negating`` presentation flag and XBRL sign conventions flip.
This is not the paper's manual semantic audit. A matching amount can be a
different concept that happens to share the number.

    python tools/audit_secfsd_coverage.py
    python tools/audit_secfsd_coverage.py --out-dir results/secfsd_coverage

The paper's split, from ``results/filing_xbrl_audit/audit_91_items.json``, is
0 in CompanyFacts, 55 tagged only in the filing's own XBRL instance, and 36
untagged. This report counts how many of those strata are numerically present
in the Financial Statement Data Sets.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from finaudit.secfsd_tool import SecfsdCorpus, tolerant_hits  # noqa: E402

CORPUS = ROOT / "tasks" / "twin_pairs" / "admitted_v1_100.json"
AUDIT = ROOT / "results" / "filing_xbrl_audit" / "audit_91_items.json"
SUBSET = ROOT / "data" / "secfsd"


def _period(question: str, spec: dict[str, Any] | None) -> str | None:
    import re

    dates = re.findall(r"20\d{2}-\d{2}-\d{2}", question)
    if dates:
        return dates[-1]
    if spec and spec.get("period_end"):
        return str(spec["period_end"])
    return None


def _summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    def count(predicate: Any) -> int:
        return sum(1 for row in rows if predicate(row))

    by_stratum: dict[str, dict[str, int]] = {}
    strata = sorted({row["xbrl_availability"] for row in rows})
    for stratum in strata:
        group = [row for row in rows if row["xbrl_availability"] == stratum]
        by_stratum[stratum] = {
            "n": len(group),
            "in_dataset": sum(1 for row in group if row["in_dataset"]),
            "tolerant_match_either_sign": sum(1 for row in group if row["tolerant_match_either_sign"]),
            "tolerant_match_same_sign": sum(1 for row in group if row["tolerant_match_same_sign"]),
            "period_aligned_either_sign": sum(1 for row in group if row["period_aligned_either_sign"]),
        }
    return {
        "n_pairs": len(rows),
        "in_dataset": count(lambda row: row["in_dataset"]),
        "absent_from_dataset": count(lambda row: not row["in_dataset"]),
        "tolerant_match_either_sign": count(lambda row: row["tolerant_match_either_sign"]),
        "tolerant_match_same_sign": count(lambda row: row["tolerant_match_same_sign"]),
        "period_aligned_either_sign": count(lambda row: row["period_aligned_either_sign"]),
        "by_paper_stratum": by_stratum,
        "paper_split": {
            "companyfacts": 0,
            "filing_xbrl_only": 55,
            "untagged": 36,
            "source": "results/filing_xbrl_audit/audit_91_items.json",
        },
    }


def audit(corpus_path: Path, audit_path: Path, subset_path: Path) -> dict[str, Any]:
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    paper = {row["pair_id"]: row for row in json.loads(audit_path.read_text(encoding="utf-8"))}
    loaded = SecfsdCorpus.load(subset_path)
    rows: list[dict[str, Any]] = []
    for pair in corpus["pairs"]:
        item = pair["item_a"]
        stratum = paper.get(pair["pair_id"], {})
        tool = loaded.tool_for(pair["accession_number"])
        hits = tolerant_hits(
            tool.facts,
            float(item["ground_truth_value"]),
            str(item["unit"]),
            tol_abs=float(item["tolerance_abs"]),
            tol_rel=float(item["tolerance_rel"]),
        )
        target = _period(item["question"], item.get("xbrl_spec"))
        period_hits = [hit for hit in hits if target is not None and hit.get("ddate") == target]
        same = [hit for hit in hits if hit["same_sign"]]
        rows.append(
            {
                "pair_id": pair["pair_id"],
                "adsh": pair["accession_number"],
                "form": pair["form"],
                "filing_date": pair["filing_date"],
                "issuer": pair["issuer"],
                "ground_truth_value": item["ground_truth_value"],
                "unit": item["unit"],
                "xbrl_availability": stratum.get("xbrl_availability", "unknown"),
                "xbrl_subtype": stratum.get("xbrl_subtype"),
                "in_dataset": bool(tool.facts),
                "n_facts": len(tool.facts),
                "n_segmented_facts": sum(1 for fact in tool.facts if fact.get("segments")),
                "tolerant_match_either_sign": bool(hits),
                "tolerant_match_same_sign": bool(same),
                "period_aligned_either_sign": bool(period_hits),
                "target_period": target,
                "hit_count": len(hits),
                "hits": hits[:8],
            }
        )
    summary = _summarize(rows)
    return {
        "summary": summary,
        "note": (
            "Tolerant numeric match on the accession's Financial Statement Data Set "
            "rows after unit conversion. Either sign is accepted. This does not "
            "confirm that the tag is the concept the question asks for. The data "
            "sets are face statements, not the notes data set and not CompanyFacts."
        ),
        "library": loaded.manifest.get("library"),
        "quarters": [quarter.get("quarter") for quarter in loaded.manifest.get("quarters", [])],
        "items": rows,
    }


def _markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# secfsdstools coverage of the 91 gold answers",
        "",
        report["note"],
        "",
        "No model was called. Counts are numeric presence, not agent accuracy.",
        "",
        "| | n |",
        "| --- | ---: |",
        f"| Pairs | {summary['n_pairs']} |",
        f"| Accession present in the pinned subset | {summary['in_dataset']} |",
        f"| Accession absent | {summary['absent_from_dataset']} |",
        f"| Tolerant match, either sign | {summary['tolerant_match_either_sign']} |",
        f"| Tolerant match, same sign | {summary['tolerant_match_same_sign']} |",
        f"| Period-aligned match, either sign | {summary['period_aligned_either_sign']} |",
        "",
        "Paper split for the same 91 answers: 0 in CompanyFacts, 55 tagged only in the filing's own XBRL instance, 36 untagged.",
        "",
        "| Paper stratum | n | In subset | Either sign | Same sign | Period-aligned |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for stratum, counts in summary["by_paper_stratum"].items():
        lines.append(
            f"| `{stratum}` | {counts['n']} | {counts['in_dataset']} | "
            f"{counts['tolerant_match_either_sign']} | {counts['tolerant_match_same_sign']} | "
            f"{counts['period_aligned_either_sign']} |"
        )
    lines.extend(["", "## Matches", ""])
    matched = [row for row in report["items"] if row["tolerant_match_either_sign"]]
    if not matched:
        lines.append("No gold value had a tolerant numeric match.")
    else:
        lines.append("| Pair | Stratum | Gold | Tag | Segments | Period | Same sign |")
        lines.append("| --- | --- | ---: | --- | --- | --- | --- |")
        for row in matched:
            hit = row["hits"][0]
            lines.append(
                f"| {row['pair_id']} | {row['xbrl_availability']} | {row['ground_truth_value']} | "
                f"`{hit['tag']}` | {hit['segments'] or ''} | {hit['ddate']} | {hit['same_sign']} |"
            )
    absent = [row for row in report["items"] if not row["in_dataset"]]
    lines.extend(["", f"## Absent accessions ({len(absent)})", ""])
    q4 = [row for row in absent if row["filing_date"] >= "2026-10-01"]
    earlier = [row for row in absent if row["filing_date"] < "2026-10-01"]
    earlier_forms = ", ".join(sorted({row["form"] for row in earlier})) or "none"
    lines.append(
        f"{len(q4)} of these filings are dated in 2026 Q4. The SEC page used for this pin "
        "lists quarters through 2026 Q3 (last reviewed September 30, 2026), so 2026 Q4 has "
        f"no zip. The other {len(earlier)} are forms {earlier_forms} and do not appear in "
        "`sub.txt` of the searched quarters."
    )
    lines.append("")
    if absent:
        quarters = Counter(row["filing_date"][:7] for row in absent)
        lines.append("By filing month: " + ", ".join(f"{key} ({count})" for key, count in sorted(quarters.items())))
        lines.append("")
        for row in absent:
            lines.append(f"- {row['pair_id']} {row['adsh']} filed {row['filing_date']} ({row['issuer']})")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--audit", type=Path, default=AUDIT)
    parser.add_argument("--subset", type=Path, default=SUBSET)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "results" / "secfsd_coverage")
    args = parser.parse_args()
    report = audit(args.corpus, args.audit, args.subset)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "coverage.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "coverage.md").write_text(_markdown(report), encoding="utf-8")
    summary = report["summary"]
    print(json.dumps(summary, indent=2))
    print(f"wrote {args.out_dir / 'coverage.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
