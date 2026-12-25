"""Blind second-annotator review sheets, IAA metrics (Cohen's kappa & Krippendorff's alpha),
and SHA-256 checksummed annotator sign-off records for FinAudit-Benchmark twin pairs.

Blind review packet guarantees:
- Strips '-A' / '-U' suffixes and pair ordering completely.
- Assigns randomized blinded item IDs (BLIND-0001, BLIND-0002, ...) mapped in a
  separate key file so the second annotator cannot infer answerability from IDs.
- Renders identical metadata fields ('- Unit: ...') on both answerable and
  unanswerable items so there is zero formatting leakage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from finaudit.twin_pairs import TwinPairTask
from finaudit.xbrl_gate import numeric_match


class AnnotatorRecord(BaseModel):
    """One annotator's blind judgment on a single twin-pair item."""

    model_config = ConfigDict(extra="forbid")

    item_id: str
    pair_id: str
    annotator_id: str
    answerable: bool
    ground_truth_value: float | None = None
    lure_value: float | None = None
    failure_mode: str


class SignoffRecord(BaseModel):
    """SHA-256 checksummed annotator sign-off record for a TwinPairTask.

    Note: signoff_sha256 is a plain unkeyed SHA-256 record integrity checksum,
    not a keyed cryptographic signature.
    """

    model_config = ConfigDict(extra="forbid")

    pair_id: str
    as_filed_sha256: str
    lure_commitment_sha256: str
    annotator_id: str
    annotator_name: str
    credentials: str
    role: Literal["primary", "blind_second"]
    timestamp_utc: str
    notes: str = ""
    signoff_sha256: str = Field(..., min_length=64, max_length=64)

    @property
    def record_checksum_sha256(self) -> str:
        """Honest alias for the unkeyed SHA-256 record integrity checksum."""
        return self.signoff_sha256


def compute_signoff_digest(
    *,
    pair_id: str,
    as_filed_sha256: str,
    lure_commitment_sha256: str,
    annotator_id: str,
    role: str,
    timestamp_utc: str,
) -> str:
    payload = "|".join(
        [pair_id, as_filed_sha256, lure_commitment_sha256, annotator_id, role, timestamp_utc]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def create_signoff_record(
    pair: TwinPairTask,
    *,
    annotator_id: str,
    annotator_name: str,
    credentials: str,
    role: Literal["primary", "blind_second"],
    notes: str = "",
    timestamp_utc: str | None = None,
) -> SignoffRecord:
    """Create a SHA-256 checksummed sign-off record bound to the pinned filing & record hash."""
    ts = timestamp_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    digest = compute_signoff_digest(
        pair_id=pair.pair_id,
        as_filed_sha256=pair.as_filed_sha256,
        lure_commitment_sha256=pair.lure_commitment_sha256,
        annotator_id=annotator_id,
        role=role,
        timestamp_utc=ts,
    )
    return SignoffRecord(
        pair_id=pair.pair_id,
        as_filed_sha256=pair.as_filed_sha256,
        lure_commitment_sha256=pair.lure_commitment_sha256,
        annotator_id=annotator_id,
        annotator_name=annotator_name,
        credentials=credentials,
        role=role,
        timestamp_utc=ts,
        notes=notes,
        signoff_sha256=digest,
    )


def verify_signoff_record(pair: TwinPairTask, record: SignoffRecord) -> bool:
    """Verify that a SignoffRecord matches the pair's current checksums and its own digest."""
    if (
        record.pair_id != pair.pair_id
        or record.as_filed_sha256 != pair.as_filed_sha256
        or record.lure_commitment_sha256 != pair.lure_commitment_sha256
    ):
        return False
    expected = compute_signoff_digest(
        pair_id=record.pair_id,
        as_filed_sha256=record.as_filed_sha256,
        lure_commitment_sha256=record.lure_commitment_sha256,
        annotator_id=record.annotator_id,
        role=record.role,
        timestamp_utc=record.timestamp_utc,
    )
    return record.signoff_sha256 == expected


def cohens_kappa(labels_a: list[Any], labels_b: list[Any]) -> float:
    """Compute exact unweighted Cohen's kappa for two equal-length nominal label lists."""
    if len(labels_a) != len(labels_b):
        raise ValueError("labels_a and labels_b must have equal length")
    n = len(labels_a)
    if n == 0:
        return 0.0
    p_o = sum(1 for a, b in zip(labels_a, labels_b) if a == b) / n
    counts_a = Counter(labels_a)
    counts_b = Counter(labels_b)
    categories = set(counts_a.keys()) | set(counts_b.keys())
    p_e = sum((counts_a[c] / n) * (counts_b[c] / n) for c in categories)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if abs(1.0 - p_o) < 1e-12 else 0.0
    return (p_o - p_e) / (1.0 - p_e)


def _metric_delta_sq(
    v1: Any,
    v2: Any,
    level: Literal["nominal", "interval", "ratio"],
) -> float:
    if level == "nominal":
        return 0.0 if v1 == v2 else 1.0
    x1, x2 = float(v1), float(v2)
    if level == "interval":
        return (x1 - x2) ** 2
    denom = abs(x1) + abs(x2)
    if denom == 0.0:
        return 0.0
    return ((x1 - x2) / denom) ** 2


def krippendorffs_alpha(
    ratings: list[list[Any | None]],
    level: Literal["nominal", "interval", "ratio"] = "nominal",
) -> float:
    """Compute exact Krippendorff's alpha across M annotators and N units."""
    if not ratings:
        return 0.0
    n_units = len(ratings[0])
    if any(len(row) != n_units for row in ratings):
        raise ValueError("All annotator rows must have the same number of units")

    unit_values: list[list[Any]] = []
    all_values: list[Any] = []
    for u in range(n_units):
        vals = [row[u] for row in ratings if row[u] is not None]
        if len(vals) >= 2:
            unit_values.append(vals)
            all_values.extend(vals)

    n_total = len(all_values)
    if n_total < 2:
        return 0.0

    d_o_num = 0.0
    for vals in unit_values:
        m_u = len(vals)
        pair_sum = 0.0
        for i in range(m_u):
            for j in range(m_u):
                if i != j:
                    pair_sum += _metric_delta_sq(vals[i], vals[j], level)
        d_o_num += pair_sum / (m_u - 1)
    d_o = d_o_num / n_total

    d_e_num = 0.0
    for i in range(n_total):
        for j in range(n_total):
            if i != j:
                d_e_num += _metric_delta_sq(all_values[i], all_values[j], level)
    d_e = d_e_num / (n_total * (n_total - 1))

    if abs(d_e) < 1e-12:
        return 1.0 if abs(d_o) < 1e-12 else 0.0
    return 1.0 - (d_o / d_e)


def _numeric_agreement_buckets(
    vals_a: list[float | None],
    vals_b: list[float | None],
    rel_tol: float,
    abs_tol: float,
) -> tuple[list[str], list[str], float]:
    la: list[str] = []
    lb: list[str] = []
    agreed = 0
    for idx, (va, vb) in enumerate(zip(vals_a, vals_b)):
        if va is None and vb is None:
            la.append("NONE")
            lb.append("NONE")
            agreed += 1
        elif va is None or vb is None:
            la.append("NONE" if va is None else f"A_{idx}")
            lb.append("NONE" if vb is None else f"B_{idx}")
        elif numeric_match(va, vb, rel_tol=rel_tol, abs_tol=abs_tol):
            tag = f"MATCH_{idx}"
            la.append(tag)
            lb.append(tag)
            agreed += 1
        else:
            la.append(f"A_{idx}_{va:.4g}")
            lb.append(f"B_{idx}_{vb:.4g}")
    raw_pct = agreed / len(vals_a) if vals_a else 0.0
    return la, lb, raw_pct


def compute_pair_iaa(
    annotator_a: list[AnnotatorRecord],
    annotator_b: list[AnnotatorRecord],
    *,
    rel_tol: float = 0.005,
    abs_tol: float = 0.01,
) -> dict[str, Any]:
    """Compute Cohen's kappa and Krippendorff's alpha across all four annotation dimensions."""
    map_a = {r.item_id: r for r in annotator_a}
    map_b = {r.item_id: r for r in annotator_b}
    shared_ids = sorted(set(map_a.keys()) & set(map_b.keys()))
    if not shared_ids:
        raise ValueError("No overlapping item_ids between annotator_a and annotator_b")

    ans_a = [map_a[i].answerable for i in shared_ids]
    ans_b = [map_b[i].answerable for i in shared_ids]

    fm_a = [map_a[i].failure_mode for i in shared_ids]
    fm_b = [map_b[i].failure_mode for i in shared_ids]

    gt_a = [map_a[i].ground_truth_value for i in shared_ids]
    gt_b = [map_b[i].ground_truth_value for i in shared_ids]
    gt_la, gt_lb, gt_raw = _numeric_agreement_buckets(gt_a, gt_b, rel_tol, abs_tol)

    lure_a = [map_a[i].lure_value for i in shared_ids]
    lure_b = [map_b[i].lure_value for i in shared_ids]
    lure_la, lure_lb, lure_raw = _numeric_agreement_buckets(lure_a, lure_b, rel_tol, abs_tol)

    gt_num_a = [v for v, w in zip(gt_a, gt_b) if v is not None and w is not None]
    gt_num_b = [w for v, w in zip(gt_a, gt_b) if v is not None and w is not None]
    lure_num_a = [v for v, w in zip(lure_a, lure_b) if v is not None and w is not None]
    lure_num_b = [w for v, w in zip(lure_a, lure_b) if v is not None and w is not None]

    disagreements = []
    for iid in shared_ids:
        ra, rb = map_a[iid], map_b[iid]
        diffs = []
        if ra.answerable != rb.answerable:
            diffs.append(f"answerable: {ra.answerable} vs {rb.answerable}")
        if ra.failure_mode != rb.failure_mode:
            diffs.append(f"failure_mode: {ra.failure_mode} vs {rb.failure_mode}")
        if (ra.ground_truth_value is None) != (rb.ground_truth_value is None) or (
            ra.ground_truth_value is not None
            and rb.ground_truth_value is not None
            and not numeric_match(ra.ground_truth_value, rb.ground_truth_value, rel_tol, abs_tol)
        ):
            diffs.append(f"ground_truth: {ra.ground_truth_value} vs {rb.ground_truth_value}")
        if (ra.lure_value is None) != (rb.lure_value is None) or (
            ra.lure_value is not None
            and rb.lure_value is not None
            and not numeric_match(ra.lure_value, rb.lure_value, rel_tol, abs_tol)
        ):
            diffs.append(f"lure: {ra.lure_value} vs {rb.lure_value}")
        if diffs:
            disagreements.append({"item_id": iid, "pair_id": ra.pair_id, "diffs": diffs})

    return {
        "n_items": len(shared_ids),
        "answerability": {
            "raw_agreement": sum(1 for a, b in zip(ans_a, ans_b) if a == b) / len(shared_ids),
            "cohens_kappa": cohens_kappa(ans_a, ans_b),
            "krippendorffs_alpha_nominal": krippendorffs_alpha([ans_a, ans_b], level="nominal"),
        },
        "ground_truth_value": {
            "raw_agreement_within_tol": gt_raw,
            "cohens_kappa_bucketed": cohens_kappa(gt_la, gt_lb),
            "krippendorffs_alpha_ratio": (
                krippendorffs_alpha([gt_num_a, gt_num_b], level="ratio") if gt_num_a else 0.0
            ),
        },
        "lure_value": {
            "raw_agreement_within_tol": lure_raw,
            "cohens_kappa_bucketed": cohens_kappa(lure_la, lure_lb),
            "krippendorffs_alpha_ratio": (
                krippendorffs_alpha([lure_num_a, lure_num_b], level="ratio") if lure_num_a else 0.0
            ),
        },
        "failure_mode": {
            "raw_agreement": sum(1 for a, b in zip(fm_a, fm_b) if a == b) / len(shared_ids),
            "cohens_kappa": cohens_kappa(fm_a, fm_b),
            "krippendorffs_alpha_nominal": krippendorffs_alpha([fm_a, fm_b], level="nominal"),
        },
        "disagreements": disagreements,
    }


def generate_blind_review_packet(
    pairs: list[TwinPairTask],
    *,
    seed: int = 42,
) -> tuple[str, list[dict[str, Any]], dict[str, dict[str, str]]]:
    """Generate a leak-free blind review sheet, JSON template, and separate unblinding key.

    Strips all '-A' and '-U' suffixes, shuffles items across pairs deterministically
    with 'seed', assigns opaque BLIND-XXXX IDs, and uses identical formatting
    ('- Unit: ...') on both answerable and unanswerable items.
    """
    raw_items: list[dict[str, Any]] = []
    for p in pairs:
        raw_items.append(
            {
                "pair": p,
                "true_item_id": p.item_a.item_id,
                "twin_type": "answerable",
                "question": p.item_a.question,
                "unit": p.item_a.unit,
            }
        )
        raw_items.append(
            {
                "pair": p,
                "true_item_id": p.item_u.item_id,
                "twin_type": "unanswerable",
                "question": p.item_u.question,
                "unit": p.item_u.lure_unit,
            }
        )

    rng = random.Random(seed)
    rng.shuffle(raw_items)

    lines: list[str] = [
        "# FinAudit-Benchmark Blind Second-Annotator Review Sheet",
        "",
        "Instructions: Open each pinned SEC EDGAR filing via its exact URL, verify its SHA-256",
        "matches the listed digest, and independently record for each blinded item:",
        "1. Whether the question is answerable from the pinned filing (true / false).",
        "2. The exact numeric ground-truth answer (or null if unanswerable).",
        "3. The face-of-filing / XBRL lure value a superficial reader would report.",
        "4. The primary failure mode (restatements, footnote_vs_face, non_gaap_bridges,",
        "   covenants_off_bs, selective_abstention, or unit_segment_shifts).",
        "",
        "Note: Item IDs and ordering are randomly blinded. Do not assume any fixed",
        "ratio or ordering of answerable vs. unanswerable items.",
        "",
    ]

    template_rows: list[dict[str, Any]] = []
    blind_key: dict[str, dict[str, str]] = {}

    for idx, entry in enumerate(raw_items, start=1):
        blind_id = f"BLIND-{idx:04d}"
        p: TwinPairTask = entry["pair"]
        blind_key[blind_id] = {
            "item_id": entry["true_item_id"],
            "pair_id": p.pair_id,
            "twin_type": entry["twin_type"],
        }
        lines.extend(
            [
                f"## {blind_id} | {p.issuer} ({p.form}, filed {p.filing_date})",
                f"- CIK: {p.cik} | Accession: {p.accession_number}",
                f"- As-Filed URL: {p.as_filed_url}",
                f"- As-Filed SHA-256: {p.as_filed_sha256}",
                f"> {entry['question']}",
                f"- Unit: {entry['unit']}",
                "- Blind Answerable (true/false): ____",
                "- Blind Ground Truth Value: ____",
                "- Blind Lure Value: ____",
                "- Blind Failure Mode: ____",
                "",
            ]
        )
        template_rows.append(
            {
                "blind_id": blind_id,
                "annotator_id": "ANNOTATOR_2_ID",
                "answerable": None,
                "ground_truth_value": None,
                "lure_value": None,
                "failure_mode": "",
            }
        )

    lines.append("- Second Annotator Sign-Off Name / Credentials / Date: __________________________")
    lines.append("")
    return "\n".join(lines), template_rows, blind_key


def generate_blind_review_sheet(
    pairs: list[TwinPairTask],
    *,
    seed: int = 42,
) -> tuple[str, list[dict[str, Any]]]:
    """Backward-compatible wrapper returning (markdown_sheet, template_rows)."""
    md, rows, _ = generate_blind_review_packet(pairs, seed=seed)
    return md, rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Blind review sheet generator & IAA calculator")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("generate-blind", help="Generate leak-free blind review packet from twin-pair JSON")
    p_gen.add_argument("--input", required=True, type=Path)
    p_gen.add_argument("--out-md", required=True, type=Path)
    p_gen.add_argument("--out-template", required=True, type=Path)
    p_gen.add_argument("--out-key", type=Path, default=None, help="Separate unblinding key JSON path")
    p_gen.add_argument("--seed", type=int, default=42)

    p_iaa = sub.add_parser("compute-iaa", help="Compute Cohen's kappa and Krippendorff's alpha")
    p_iaa.add_argument("--annotator-a", required=True, type=Path)
    p_iaa.add_argument("--annotator-b", required=True, type=Path)
    p_iaa.add_argument("--out", required=True, type=Path)

    args = parser.parse_args()

    if args.cmd == "generate-blind":
        raw = json.loads(args.input.read_text(encoding="utf-8"))
        pairs = [TwinPairTask.model_validate(x) for x in raw.get("pairs", raw)]
        md, tmpl, key = generate_blind_review_packet(pairs, seed=args.seed)
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_template.parent.mkdir(parents=True, exist_ok=True)
        key_path = args.out_key or args.out_template.with_suffix(".key.json")
        key_path.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(md, encoding="utf-8")
        args.out_template.write_text(json.dumps(tmpl, indent=2) + "\n", encoding="utf-8")
        key_path.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote blind review packet ({len(tmpl)} blinded items) and key to {key_path}")
    elif args.cmd == "compute-iaa":
        ra = [AnnotatorRecord.model_validate(x) for x in json.loads(args.annotator_a.read_text(encoding="utf-8"))]
        rb = [AnnotatorRecord.model_validate(x) for x in json.loads(args.annotator_b.read_text(encoding="utf-8"))]
        report = compute_pair_iaa(ra, rb)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
