"""SEC EDGAR XBRL companyfacts lookup, unit normalization, and restatement detector."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from edgar_pipeline.models import RestatementFinding, XBRLFact, normalize_accession


class XBRLNotFoundError(LookupError):
    """Raised when no XBRL fact matches the requested concept/period/accession."""


class XBRLAmbiguityError(ValueError):
    """Raised when multiple distinct XBRL facts match an under-specified query."""


def infer_unit_scale(unit: str) -> str:
    """Normalize SEC XBRL unit keys into canonical FinAudit-Benchmark unit labels."""
    raw = unit.strip()
    lower = raw.lower()
    if lower == "usd":
        return "USD"
    if lower in {"usd/shares", "usd / shares"}:
        return "USD_per_share"
    if lower == "shares":
        return "shares"
    if lower == "pure":
        return "pure"
    return raw


class XBRLHelper:
    """Exact lookup and comparative-period restatement detection over SEC companyfacts JSON."""

    def __init__(self, companyfacts: dict[str, Any]) -> None:
        self.companyfacts = companyfacts
        self.cik = str(companyfacts.get("cik", ""))
        self.entity_name = companyfacts.get("entityName")
        self._facts_root: dict[str, dict[str, Any]] = companyfacts.get("facts", {})

    @classmethod
    def from_file(cls, path: str | Path) -> "XBRLHelper":
        """Load `companyfacts.json` from disk."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data)

    def _split_concept(self, concept: str, taxonomy: str | None) -> tuple[str | None, str]:
        if ":" in concept:
            prefix, local = concept.split(":", 1)
            return (taxonomy or prefix.strip(), local.strip())
        return (taxonomy, concept.strip())

    def list_concepts(
        self,
        taxonomy: str | None = None,
        query: str | None = None,
    ) -> list[tuple[str, str]]:
        """List available `(taxonomy, concept)` pairs, optionally filtered by substring."""
        q = query.lower() if query else None
        results: list[tuple[str, str]] = []
        taxonomies = [taxonomy] if taxonomy else list(self._facts_root.keys())
        for tax in taxonomies:
            tax_map = self._facts_root.get(tax, {})
            for concept_name in sorted(tax_map.keys()):
                if q is None or q in concept_name.lower():
                    results.append((tax, concept_name))
        return results

    def lookup_facts(
        self,
        concept: str,
        period_end: str | None = None,
        accession_number: str | None = None,
        taxonomy: str | None = None,
        unit: str | None = None,
        form: str | None = None,
        fiscal_period: str | None = None,
        period_start: str | None = None,
    ) -> list[XBRLFact]:
        """Look up GAAP or custom XBRL facts matching concept + period end + accession."""
        resolved_tax, local_concept = self._split_concept(concept, taxonomy)
        target_acc = normalize_accession(accession_number) if accession_number else None
        target_form = form.strip().upper() if form else None
        target_fp = fiscal_period.strip().upper() if fiscal_period else None
        target_unit_norm = infer_unit_scale(unit) if unit else None

        taxonomies = [resolved_tax] if resolved_tax else list(self._facts_root.keys())
        matches: list[XBRLFact] = []

        for tax in taxonomies:
            tax_map = self._facts_root.get(tax)
            if not tax_map or local_concept not in tax_map:
                continue
            concept_obj = tax_map[local_concept]
            label = concept_obj.get("label")
            description = concept_obj.get("description")
            units_map: dict[str, list[dict[str, Any]]] = concept_obj.get("units", {})

            for raw_unit, entries in units_map.items():
                unit_scale = infer_unit_scale(raw_unit)
                if unit is not None and raw_unit != unit and unit_scale != target_unit_norm:
                    continue
                for entry in entries:
                    entry_end = entry.get("end")
                    if period_end is not None and entry_end != period_end:
                        continue
                    entry_start = entry.get("start")
                    if period_start is not None and entry_start != period_start:
                        continue
                    entry_acc_raw = entry.get("accn")
                    if not entry_acc_raw:
                        continue
                    try:
                        entry_acc = normalize_accession(entry_acc_raw)
                    except ValueError:
                        entry_acc = str(entry_acc_raw)
                    if target_acc is not None and entry_acc != target_acc:
                        continue
                    entry_form = (entry.get("form") or "").strip().upper()
                    if target_form is not None and entry_form != target_form:
                        continue
                    entry_fp = (entry.get("fp") or "").strip().upper()
                    if target_fp is not None and entry_fp != target_fp:
                        continue

                    matches.append(
                        XBRLFact(
                            concept=local_concept,
                            taxonomy=tax,
                            label=label,
                            description=description,
                            unit=raw_unit,
                            unit_scale=unit_scale,
                            value=entry.get("val"),
                            period_start=entry_start,
                            period_end=entry_end or "",
                            filed_date=entry.get("filed"),
                            accession_number=entry_acc,
                            form=entry.get("form"),
                            fiscal_year=entry.get("fy"),
                            fiscal_period=entry.get("fp"),
                            frame=entry.get("frame"),
                        )
                    )

        matches.sort(
            key=lambda f: (
                f.period_end,
                f.filed_date or "",
                f.accession_number,
                f.period_start or "",
            )
        )
        return matches

    def get_exact_fact(
        self,
        concept: str,
        period_end: str,
        accession_number: str,
        taxonomy: str | None = None,
        unit: str | None = None,
        fiscal_period: str | None = None,
        period_start: str | None = None,
    ) -> XBRLFact:
        """Return a single unambiguous XBRL fact or raise NotFound / Ambiguity."""
        facts = self.lookup_facts(
            concept=concept,
            period_end=period_end,
            accession_number=accession_number,
            taxonomy=taxonomy,
            unit=unit,
            fiscal_period=fiscal_period,
            period_start=period_start,
        )
        if not facts:
            raise XBRLNotFoundError(
                f"No XBRL fact found for concept={concept!r}, period_end={period_end!r}, "
                f"accession={accession_number!r}, unit={unit!r}."
            )

        # Deduplicate identical fact tuples that differ only by SEC `frame` annotation.
        unique: dict[tuple[Any, ...], XBRLFact] = {}
        for fact in facts:
            key = (
                fact.taxonomy,
                fact.concept,
                fact.unit,
                fact.period_start,
                fact.period_end,
                fact.accession_number,
                fact.value,
            )
            if key not in unique or (fact.frame and not unique[key].frame):
                unique[key] = fact

        deduped = list(unique.values())
        if len(deduped) > 1:
            summary = [
                f"(unit={f.unit}, start={f.period_start}, fp={f.fiscal_period}, val={f.value})"
                for f in deduped
            ]
            raise XBRLAmbiguityError(
                f"Multiple distinct XBRL facts matched concept={concept!r} for "
                f"period_end={period_end!r}, accession={accession_number!r}: "
                + ", ".join(summary)
            )
        return deduped[0]

    def detect_restatements(
        self,
        concept: str | None = None,
        period_end: str | None = None,
        taxonomy: str | None = None,
        unit: str | None = None,
        abs_tol: float = 1e-6,
        rel_tol: float = 1e-9,
    ) -> list[RestatementFinding]:
        """Flag comparative-period revisions / restatements across different SEC accessions."""
        if concept is not None:
            resolved_tax, local_concept = self._split_concept(concept, taxonomy)
            tax_concepts = [
                (t, local_concept)
                for t in ([resolved_tax] if resolved_tax else list(self._facts_root.keys()))
                if local_concept in self._facts_root.get(t, {})
            ]
        else:
            tax_concepts = self.list_concepts(taxonomy=taxonomy)

        findings: list[RestatementFinding] = []
        for tax, local_concept in tax_concepts:
            facts = self.lookup_facts(
                concept=local_concept,
                period_end=period_end,
                taxonomy=tax,
                unit=unit,
            )
            grouped: dict[tuple[str, str | None, str], list[XBRLFact]] = defaultdict(list)
            for fact in facts:
                if not isinstance(fact.value, (int, float)):
                    continue
                grouped[(fact.unit, fact.period_start, fact.period_end)].append(fact)

            for (raw_unit, p_start, p_end), series in grouped.items():
                # Keep one canonical entry per accession (latest filed if repeated).
                by_acc: dict[str, XBRLFact] = {}
                for item in series:
                    by_acc[item.accession_number] = item
                ordered = sorted(
                    by_acc.values(),
                    key=lambda f: (f.filed_date or "", f.accession_number),
                )
                if len(ordered) < 2:
                    continue

                prev = ordered[0]
                for curr in ordered[1:]:
                    prev_val = float(prev.value)
                    curr_val = float(curr.value)
                    diff = curr_val - prev_val
                    threshold = max(abs_tol, rel_tol * max(abs(prev_val), abs(curr_val)))
                    if abs(diff) > threshold:
                        pct = (diff / prev_val * 100.0) if prev_val != 0.0 else None
                        findings.append(
                            RestatementFinding(
                                taxonomy=tax,
                                concept=local_concept,
                                unit=raw_unit,
                                period_start=p_start,
                                period_end=p_end,
                                prior_accession=prev.accession_number,
                                prior_filed_date=prev.filed_date,
                                prior_form=prev.form,
                                prior_value=prev_val,
                                revised_accession=curr.accession_number,
                                revised_filed_date=curr.filed_date,
                                revised_form=curr.form,
                                revised_value=curr_val,
                                delta=diff,
                                pct_change=pct,
                            )
                        )
                    prev = curr

        findings.sort(
            key=lambda r: (r.taxonomy, r.concept, r.period_end, r.revised_filed_date or "")
        )
        return findings
