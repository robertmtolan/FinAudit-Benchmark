#!/usr/bin/env python3
"""Reproducible filing-level XBRL audit of all 91 FinAudit-Benchmark twin pairs.

Classifies each answerable ground truth against:
  (a) SEC CompanyFacts API (flat, non-dimensional standard taxonomy facts)
  (b) The filing's own extracted XBRL instance (*_htm.xml), separating dimensional
      standard-taxonomy facts from company-specific extension tags
  (c) Genuinely untagged / XBRL-blind disclosures (narrative-only or non-GAAP)

Usage:
  python3 tools/audit_filing_xbrl.py --user-agent "Your Name your@email.com"
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
import requests

STANDARD_NS_SUBSTRS = ("fasb.org/", "xbrl.sec.gov/", "xbrl.org/", "ifrs.org/")

# Verified coincidental numeric collisions where an unrelated concept/instrument/period
# happens to match the ground-truth value within tolerance.
COINCIDENTAL_COLLISIONS = {
    "FA-TP-004",  # Carrying amount of debt vs. revolving credit facility borrowing capacity
    "FA-TP-019",  # Available-for-sale corporate debt securities vs. 364-day revolver capacity
    "FA-TP-029",  # 2027 Senior Notes vs. Mobility Global revolving credit facility capacity
    "FA-TP-030",  # Segment gross profit vs. 2021 Credit Facility capacity
    "FA-TP-032",  # Prior-year segment assets vs. current-period order backlog
    "FA-TP-041",  # Accumulated translation adjustment vs. revolving credit facility capacity
    "FA-TP-052",  # Prior-year retained earnings vs. Capital order backlog
    "FA-TP-055",  # Prior-quarter APIC vs. current-quarter order backlog
    "FA-TP-069",  # Prior-year finance lease cost vs. FX rate reduction to net sales
    "FA-TP-084",  # Intersegment elimination restatement vs. FX translation decrease
    "FA-TP-088",  # Prior-year redeemable NCI fair value vs. Adjusted EBITDA
    "FA-TP-106",  # Prior-year purchased oil & gas sales vs. Adjusted Net Income
}


def is_standard_ns(uri: str) -> bool:
    u = uri.lower()
    return any(s in u for s in STANDARD_NS_SUBSTRS)


def matches_gt(val_millions: float, gt: float, tol_abs: float, tol_rel: float) -> bool:
    tol = max(tol_abs, tol_rel * abs(gt))
    return abs(val_millions - gt) <= tol or abs(-val_millions - gt) <= tol


def extract_target_date(question: str, xbrl_spec: dict | None) -> str | None:
    dates = re.findall(r"20\d{2}-\d{2}-\d{2}", question)
    if len(dates) >= 2:
        return dates[-1]
    if xbrl_spec and xbrl_spec.get("period_end"):
        return xbrl_spec["period_end"]
    return None


def split_camel(s: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z]|$)|\d+", s)]


def semantic_score(question: str, concept: str, dims: list[str]) -> int:
    q_low = question.lower()
    joined = (concept + " " + " ".join(dims)).lower()
    checks = [
        (["unrecognized", "share-based", "compensation", "stock option", "rsu", "psu", "earnout"],
         ["notyetrecognized", "unrecognized", "sharebasedcompensation", "nonvested", "stockoptions", "restrictedstock", "earnout"]),
        (["fair value"], ["fairvalue"]),
        (["senior notes", "long-term debt", "notes", "debt", "borrowing", "credit facility", "revolving"],
         ["debt", "notes", "creditfacility", "lineofcredit", "borrowing", "revolving", "lettersofcredit", "lease"]),
        (["commitment", "obligation", "capacity", "unused", "remaining", "commercial paper"],
         ["commitment", "obligation", "credit", "available", "remaining", "capacity", "borrowing", "facility", "commercialpaper"]),
        (["backlog", "remaining performance", "rpo"],
         ["backlog", "remainingperformanceobligation", "performanceobligation", "unfilled"]),
        (["restatement", "error correction", "prior-period", "reclassif", "revision", "out-of-period"],
         ["restatement", "errorcorrection", "revisionofpriorperiod", "reclassification", "priorperiod", "adjustment"]),
        (["non-gaap", "adjusted ebitda", "adjusted", "free cash flow"],
         ["adjusted", "nongaap", "ebitda", "freecashflow"]),
        (["segment", "revenue", "outside the united states"],
         ["segment", "revenue", "nonus", "geographic"]),
    ]
    score = 0
    for q_keys, c_keys in checks:
        if any(qk in q_low for qk in q_keys):
            for ck in c_keys:
                if ck in joined:
                    score += 3
    q_tokens = set(re.findall(r"[a-z]{4,}", q_low))
    c_tokens = set(split_camel(concept))
    for d in dims:
        c_tokens.update(split_camel(d.split(":")[-1]))
    return score + len(q_tokens & c_tokens)


class SecClient:
    def __init__(self, user_agent: str, cache_dir: Path):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"})
        self.cache_dir = cache_dir
        for sub in ("companyfacts", "index", "xbrl_xml"):
            (cache_dir / sub).mkdir(parents=True, exist_ok=True)
        self._last = 0.0

    def _get(self, url: str, timeout: int = 45) -> requests.Response:
        wait = 0.14 - (time.time() - self._last)
        if wait > 0:
            time.sleep(wait)
        for attempt in range(4):
            self._last = time.time()
            r = self.session.get(url, timeout=timeout)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (attempt + 1))
                continue
            return r
        return r

    def companyfacts(self, cik10: str) -> dict | None:
        p = self.cache_dir / "companyfacts" / f"CIK{cik10}.json"
        if p.exists():
            return json.loads(p.read_text())
        r = self._get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json")
        if r.status_code == 200:
            p.write_bytes(r.content)
            return r.json()
        return None

    def filing_xml(self, cik10: str, accn: str) -> Path | None:
        accn_nodash = accn.replace("-", "")
        existing = list((self.cache_dir / "xbrl_xml").glob(f"{cik10}_{accn_nodash}_*.xml"))
        if existing:
            return existing[0]
        idx_p = self.cache_dir / "index" / f"{cik10}_{accn_nodash}.json"
        if idx_p.exists():
            idx = json.loads(idx_p.read_text())
        else:
            r = self._get(f"https://www.sec.gov/Archives/edgar/data/{int(cik10)}/{accn_nodash}/index.json")
            if r.status_code != 200:
                return None
            idx_p.write_bytes(r.content)
            idx = r.json()
        items = idx.get("directory", {}).get("item", [])
        names = [it.get("name", "") for it in items]
        htm_xmls = [n for n in names if n.endswith("_htm.xml")]
        fname = htm_xmls[0] if htm_xmls else None
        if not fname:
            return None
        xml_p = self.cache_dir / "xbrl_xml" / f"{cik10}_{accn_nodash}_{fname}"
        r = self._get(f"https://www.sec.gov/Archives/edgar/data/{int(cik10)}/{accn_nodash}/{fname}", timeout=60)
        if r.status_code == 200:
            xml_p.write_bytes(r.content)
            return xml_p
        return None


def audit_corpus(corpus_path: Path, out_dir: Path, client: SecClient) -> list[dict]:
    pairs = json.loads(corpus_path.read_text())["pairs"]
    results = []
    for p in pairs:
        pid = p["pair_id"]
        cik10 = p["cik"].zfill(10)
        accn = p["accession_number"]
        ia = p["item_a"]
        gt = float(ia["ground_truth_value"])
        tol_abs = float(ia.get("tolerance_abs", 0.05))
        tol_rel = float(ia.get("tolerance_rel", 0.005))
        target_date = extract_target_date(ia["question"], ia.get("xbrl_spec"))

        cf = client.companyfacts(cik10)
        cf_hits = []
        if cf:
            for tax, tags in cf.get("facts", {}).items():
                for tag, tdata in tags.items():
                    for obs in tdata.get("units", {}).get("USD", []):
                        if obs.get("accn") != accn or obs.get("val") is None:
                            continue
                        vm = float(obs["val"]) / 1e6
                        if matches_gt(vm, gt, tol_abs, tol_rel):
                            cf_hits.append({
                                "concept": f"{tax}:{tag}",
                                "end": obs.get("end"),
                                "date_match": obs.get("end") == target_date,
                                "score": semantic_score(ia["question"], tag, []),
                            })
        cf_hits.sort(key=lambda x: (x["date_match"], x["score"]), reverse=True)

        xml_path = client.filing_xml(cik10, accn)
        xml_hits = []
        if xml_path:
            root = ET.parse(xml_path).getroot()
            contexts, units = {}, {}
            for elem in root:
                local = elem.tag.split("}", 1)[-1]
                if local == "context":
                    cid = elem.attrib.get("id", "")
                    period, dims = {}, []
                    for c in elem.iter():
                        cl = c.tag.split("}", 1)[-1]
                        if cl == "instant" and c.text:
                            period["instant"] = c.text.strip()
                        elif cl == "endDate" and c.text:
                            period["end"] = c.text.strip()
                        elif cl == "explicitMember":
                            dims.append((c.text or "").strip().split(":")[-1])
                        elif cl == "typedMember":
                            dims.append("".join(c.itertext()).strip())
                    contexts[cid] = (period, dims)
                elif local == "unit":
                    uid = elem.attrib.get("id", "")
                    units[uid] = "/".join(c.text.strip() for c in elem.iter() if c.tag.split("}", 1)[-1] == "measure" and c.text)

            for elem in root:
                cid, uid = elem.attrib.get("contextRef"), elem.attrib.get("unitRef")
                if not cid or not uid:
                    continue
                ustr = units.get(uid, "").upper()
                if "USD" not in ustr or "SHARES" in ustr:
                    continue
                try:
                    vm = float((elem.text or "").strip()) / 1e6
                except ValueError:
                    continue
                if not matches_gt(vm, gt, tol_abs, tol_rel):
                    continue
                ns_uri = elem.tag[1:].split("}", 1)[0] if elem.tag.startswith("{") else ""
                local = elem.tag.split("}", 1)[-1]
                period, dims = contexts.get(cid, ({}, []))
                end_d = period.get("instant") or period.get("end")
                xml_hits.append({
                    "concept": local,
                    "std": is_standard_ns(ns_uri),
                    "dim": len(dims) > 0,
                    "dims": dims,
                    "end": end_d,
                    "date_match": end_d == target_date,
                    "score": semantic_score(ia["question"], local, dims),
                })
        xml_hits.sort(key=lambda x: (x["date_match"], x["score"]), reverse=True)

        if cf_hits and pid not in COINCIDENTAL_COLLISIONS:
            cat, sub = "in_companyfacts", "companyfacts_std"
            concept, dims_s, end_s = cf_hits[0]["concept"], "", cf_hits[0]["end"] or ""
        elif xml_hits and pid not in COINCIDENTAL_COLLISIONS:
            b = xml_hits[0]
            cat = "filing_xbrl_only"
            sub = "extension_tag" if not b["std"] else ("dimensional_std" if b["dim"] else "nondim_std")
            concept, dims_s, end_s = b["concept"], "; ".join(b["dims"]), b["end"] or ""
        else:
            cat, sub, concept, dims_s, end_s = "untagged", "untagged", "", "", ""

        results.append({
            "pair_id": pid,
            "ticker": p["ticker"],
            "issuer": p["issuer"],
            "cik": cik10,
            "form": p["form"],
            "accession_number": accn,
            "filing_date": p["filing_date"],
            "failure_mode": p["failure_mode"],
            "split": p["split"],
            "ground_truth_value": gt,
            "lure_value": ia["lure_value"],
            "xbrl_availability": cat,
            "xbrl_subtype": sub,
            "matched_concept": concept,
            "matched_dimensions": dims_s,
            "matched_period_end": end_s,
        })

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "audit_91_items.json").write_text(json.dumps(results, indent=2))
    with open(out_dir / "audit_91_items.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=Path, default=Path("tasks/twin_pairs/admitted_v1_100.json"))
    ap.add_argument("--out-dir", type=Path, default=Path("results/filing_xbrl_audit"))
    ap.add_argument("--cache-dir", type=Path, default=Path(".cache/filing_xbrl_audit"))
    ap.add_argument("--user-agent", type=str, default="FinAudit-Benchmark Research tolanro@tcd.ie")
    args = ap.parse_args()

    client = SecClient(args.user_agent, args.cache_dir)
    rows = audit_corpus(args.corpus, args.out_dir, client)
    totals = Counter(r["xbrl_availability"] for r in rows)
    subtypes = Counter(r["xbrl_subtype"] for r in rows)
    print(f"Audited {len(rows)} pairs -> {dict(totals)} | subtypes: {dict(subtypes)}")


if __name__ == "__main__":
    main()
