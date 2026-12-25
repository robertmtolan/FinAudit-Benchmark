"""Offline-replayable, SHA-256-pinned tools for tool-using financial agent evaluation.

Provides two strictly deterministic, zero-network tool classes over pinned SEC EDGAR
artifacts:
1. FilingSearchTool:
   - search_filing(query, max_snippets=5): BM25 + substring/regex search with byte/char
     offsets over the SHA-256-pinned filing text/HTML.
   - read_filing_section(offset, length=4000): bounded slice reader over the pinned text.
2. XBRLFactsTool:
   - list_xbrl_concepts(keyword, limit=25): searches all taxonomies/tags/labels in the
     issuer's pinned SEC EDGAR CompanyFacts JSON.
   - query_xbrl_facts(concept, period_end=None, form=None): returns structured XBRL
     facts from CompanyFacts JSON with zero hardcoded task-ID shortcuts.

Also provides OpenAI/Anthropic/Inspect-compatible JSON-schema tool definitions gated
by evaluation condition ("text_only", "xbrl_only", "both").
"""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from typing import Any, Literal

from edgar_pipeline.models import normalize_accession
from finaudit.xbrl_gate import strip_html_to_text

Condition = Literal["text_only", "xbrl_only", "both"]

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[._/-][a-z0-9]+)*", re.IGNORECASE)
_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "were",
        "was",
        "are",
        "not",
        "has",
        "have",
        "had",
        "its",
        "our",
        "per",
        "into",
        "than",
        "what",
        "which",
        "when",
        "where",
        "how",
        "does",
        "did",
        "usd",
    }
)


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text) if len(t) >= 2 and t.lower() not in _STOPWORDS]


class FilingSearchTool:
    """Offline-replayable search and section reader over a SHA-256-pinned filing."""

    def __init__(
        self,
        raw_bytes: bytes,
        *,
        expected_sha256: str | None = None,
        filing_id: str = "",
        chunk_size: int = 800,
        chunk_overlap: int = 200,
    ) -> None:
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        if expected_sha256 is not None and actual_sha != expected_sha256:
            raise ValueError(
                f"FilingSearchTool SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}"
            )
        self.filing_id = filing_id
        self.sha256 = actual_sha
        self.raw_bytes = raw_bytes
        self.plain_text = strip_html_to_text(raw_bytes)
        self.total_chars = len(self.plain_text)

        self._chunks: list[tuple[int, int, str, Counter[str], int]] = []
        step = max(1, chunk_size - chunk_overlap)
        if self.total_chars == 0:
            self._df: Counter[str] = Counter()
            self._avgdl = 1.0
            return

        df: Counter[str] = Counter()
        total_len = 0
        pos = 0
        while pos < self.total_chars:
            end = min(self.total_chars, pos + chunk_size)
            text = self.plain_text[pos:end]
            toks = _tokenize(text)
            tf = Counter(toks)
            for term in tf:
                df[term] += 1
            total_len += len(toks)
            self._chunks.append((pos, end, text, tf, len(toks)))
            if end >= self.total_chars:
                break
            pos += step

        self._df = df
        self._avgdl = max(1.0, total_len / max(1, len(self._chunks)))

    def search_filing(
        self,
        query: str,
        max_snippets: int = 5,
        *,
        window_chars: int = 360,
    ) -> dict[str, Any]:
        """Search the pinned filing text via BM25 + exact substring/regex matching.

        Supports optional regex queries prefixed with 're:'.
        """
        q = (query or "").strip()
        max_k = max(1, min(int(max_snippets), 20))
        if not q or self.total_chars == 0:
            return {
                "query": q,
                "filing_sha256": self.sha256,
                "total_chars": self.total_chars,
                "num_matches": 0,
                "snippets": [],
            }

        if q.startswith("re:"):
            pattern_str = q[3:].strip()
            try:
                rx = re.compile(pattern_str, re.IGNORECASE)
            except re.error as exc:
                return {
                    "query": q,
                    "filing_sha256": self.sha256,
                    "total_chars": self.total_chars,
                    "error": f"invalid_regex: {exc}",
                    "num_matches": 0,
                    "snippets": [],
                }
            snippets: list[dict[str, Any]] = []
            for m in rx.finditer(self.plain_text):
                start = max(0, m.start() - window_chars // 2)
                end = min(self.total_chars, m.end() + window_chars // 2)
                snippets.append(
                    {
                        "offset": start,
                        "end_offset": end,
                        "score": 1.0,
                        "matched_terms": [m.group(0)],
                        "snippet": self.plain_text[start:end],
                    }
                )
                if len(snippets) >= max_k:
                    break
            return {
                "query": q,
                "filing_sha256": self.sha256,
                "total_chars": self.total_chars,
                "num_matches": len(snippets),
                "snippets": snippets,
            }

        q_lower = q.lower()
        q_tokens = _tokenize(q)
        n_docs = max(1, len(self._chunks))
        k1 = 1.5
        b = 0.75

        scored: list[tuple[float, int, int, str, list[str]]] = []
        for start, end, text, tf, dl in self._chunks:
            score = 0.0
            matched_terms: list[str] = []
            text_lower = text.lower()
            if q_lower in text_lower:
                score += 10.0
                matched_terms.append(q)
            for term in q_tokens:
                freq = tf.get(term, 0)
                if freq <= 0:
                    continue
                matched_terms.append(term)
                df_t = self._df.get(term, 0)
                idf = math.log(1.0 + (n_docs - df_t + 0.5) / (df_t + 0.5))
                denom = freq + k1 * (1.0 - b + b * (dl / self._avgdl))
                score += idf * (freq * (k1 + 1.0)) / max(denom, 1e-9)
            if score > 0.0:
                scored.append((score, start, end, text, sorted(set(matched_terms))))

        scored.sort(key=lambda item: (-item[0], item[1]))
        top = scored[:max_k]
        snippets = []
        for score, start, end, text, terms in top:
            # Center the returned offset/snippet around the first matched term in this chunk
            hit_rel = -1
            text_l = text.lower()
            if q_lower in text_l:
                hit_rel = text_l.find(q_lower)
            else:
                for t in terms:
                    pos_t = text_l.find(t.lower())
                    if pos_t != -1 and (hit_rel == -1 or pos_t < hit_rel):
                        hit_rel = pos_t
            if hit_rel == -1:
                win_start = start
            else:
                win_start = max(0, start + hit_rel - window_chars // 4)
            win_end = min(self.total_chars, win_start + window_chars)
            snippets.append(
                {
                    "offset": win_start,
                    "end_offset": win_end,
                    "score": round(score, 4),
                    "matched_terms": terms,
                    "snippet": self.plain_text[win_start:win_end],
                }
            )
        return {
            "query": q,
            "filing_sha256": self.sha256,
            "total_chars": self.total_chars,
            "num_matches": len(scored),
            "snippets": snippets,
        }

    def read_filing_section(self, offset: int, length: int = 4000) -> dict[str, Any]:
        """Return a bounded character slice of the pinned plain-text filing."""
        safe_offset = max(0, min(int(offset), self.total_chars))
        safe_length = max(1, min(int(length), 16000))
        end_offset = min(self.total_chars, safe_offset + safe_length)
        return {
            "filing_sha256": self.sha256,
            "offset": safe_offset,
            "end_offset": end_offset,
            "total_chars": self.total_chars,
            "has_more": end_offset < self.total_chars,
            "text": self.plain_text[safe_offset:end_offset],
        }


class XBRLFactsTool:
    """Offline-replayable SEC EDGAR CompanyFacts XBRL query tool.

    Strictly backed by the issuer's pinned CompanyFacts JSON with zero hardcoded
    task-ID rules.
    """

    def __init__(
        self,
        company_facts: dict[str, Any],
        *,
        cik: str = "",
        accession_number: str | None = None,
    ) -> None:
        self.company_facts = company_facts or {}
        self.cik = cik or str(self.company_facts.get("cik", ""))
        self.entity_name = str(self.company_facts.get("entityName", ""))
        self.default_accession = normalize_accession(accession_number) if accession_number else None
        self._facts_root: dict[str, Any] = self.company_facts.get("facts", {}) or {}

    def list_xbrl_concepts(self, keyword: str, limit: int = 25) -> dict[str, Any]:
        """Search all taxonomies and tags in CompanyFacts matching a keyword."""
        kw = (keyword or "").strip()
        max_k = max(1, min(int(limit), 100))
        kw_lower = kw.lower()
        kw_tokens = _tokenize(kw)

        matches: list[tuple[float, dict[str, Any]]] = []
        for taxonomy, tax_block in self._facts_root.items():
            if not isinstance(tax_block, dict):
                continue
            for tag, tag_block in tax_block.items():
                if not isinstance(tag_block, dict):
                    continue
                label = str(tag_block.get("label") or "")
                desc = str(tag_block.get("description") or "")
                units_block = tag_block.get("units") or {}
                if not isinstance(units_block, dict) or not units_block:
                    continue
                units_list = sorted(units_block.keys())
                fact_count = sum(len(v) for v in units_block.values() if isinstance(v, list))

                score = 0.0
                if not kw_lower:
                    score = 1.0
                else:
                    tag_l = tag.lower()
                    label_l = label.lower()
                    desc_l = desc.lower()
                    camel_words = re.sub(r"([a-z])([A-Z])", r"\1 \2", tag).lower()
                    if tag_l == kw_lower or f"{taxonomy}:{tag}".lower() == kw_lower:
                        score += 20.0
                    elif kw_lower in tag_l or kw_lower in camel_words:
                        score += 10.0
                    if kw_lower in label_l:
                        score += 6.0
                    if kw_lower in desc_l:
                        score += 2.0
                    for tok in kw_tokens:
                        if tok in tag_l or tok in camel_words:
                            score += 3.0
                        elif tok in label_l:
                            score += 2.0
                        elif tok in desc_l:
                            score += 0.5

                if score > 0.0:
                    matches.append(
                        (
                            score,
                            {
                                "concept": f"{taxonomy}:{tag}",
                                "taxonomy": taxonomy,
                                "tag": tag,
                                "label": label,
                                "units": units_list,
                                "fact_count": fact_count,
                            },
                        )
                    )

        matches.sort(key=lambda item: (-item[0], item[1]["taxonomy"], item[1]["tag"]))
        return {
            "keyword": kw,
            "entity_name": self.entity_name,
            "total_matches": len(matches),
            "concepts": [m[1] for m in matches[:max_k]],
        }

    def query_xbrl_facts(
        self,
        concept: str,
        period_end: str | None = None,
        form: str | None = None,
        *,
        period_start: str | None = None,
        unit: str | None = None,
        accession_number: str | None = None,
        limit: int = 25,
    ) -> dict[str, Any]:
        """Return structured XBRL facts for a concept (e.g. 'us-gaap:LongTermDebt' or 'LongTermDebt')."""
        raw_concept = (concept or "").strip()
        max_k = max(1, min(int(limit), 100))
        if not raw_concept:
            return {"concept": raw_concept, "found": False, "facts": [], "error": "empty_concept"}

        target_tax: str | None = None
        target_tag = raw_concept
        if ":" in raw_concept:
            target_tax, target_tag = raw_concept.split(":", 1)

        resolved_tax: str | None = None
        tag_block: dict[str, Any] | None = None
        if target_tax is not None:
            tb = self._facts_root.get(target_tax, {})
            if isinstance(tb, dict) and target_tag in tb:
                resolved_tax = target_tax
                tag_block = tb[target_tag]
        else:
            tax_order = ["us-gaap"] + sorted(t for t in self._facts_root if t != "us-gaap")
            for tax in tax_order:
                tb = self._facts_root.get(tax, {})
                if isinstance(tb, dict) and target_tag in tb:
                    resolved_tax = tax
                    tag_block = tb[target_tag]
                    break

        if tag_block is None or resolved_tax is None:
            return {
                "concept": raw_concept,
                "found": False,
                "total_matching": 0,
                "facts": [],
            }

        norm_accn = normalize_accession(accession_number) if accession_number else None
        units_block = tag_block.get("units") or {}
        collected: list[dict[str, Any]] = []
        for u_key, rows in sorted(units_block.items()):
            if unit is not None and u_key != unit:
                continue
            if not isinstance(rows, list):
                continue
            for r in rows:
                if r.get("val") is None:
                    continue
                if period_end is not None and r.get("end") != period_end:
                    continue
                if period_start is not None and r.get("start") != period_start:
                    continue
                if form is not None and str(r.get("form", "")).upper() != form.upper():
                    continue
                if norm_accn is not None:
                    r_accn = r.get("accn")
                    if not r_accn or normalize_accession(str(r_accn)) != norm_accn:
                        continue
                collected.append(
                    {
                        "unit": u_key,
                        "val": r.get("val"),
                        "start": r.get("start"),
                        "end": r.get("end"),
                        "form": r.get("form"),
                        "fy": r.get("fy"),
                        "fp": r.get("fp"),
                        "accn": r.get("accn"),
                        "filed": r.get("filed"),
                        "frame": r.get("frame"),
                    }
                )

        collected.sort(
            key=lambda f: (
                str(f.get("end") or ""),
                str(f.get("filed") or ""),
                str(f.get("start") or ""),
                str(f.get("accn") or ""),
            ),
            reverse=True,
        )

        return {
            "concept": f"{resolved_tax}:{target_tag}",
            "taxonomy": resolved_tax,
            "tag": target_tag,
            "label": str(tag_block.get("label") or ""),
            "found": len(collected) > 0,
            "total_matching": len(collected),
            "facts": collected[:max_k],
        }


_FILING_TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "search_filing",
        "description": (
            "Search the pinned as-filed SEC filing plain text using BM25/substring keywords "
            "(or a regex prefixed with 're:') and return top snippets with character offsets."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query keywords, phrase, or 're:<pattern>'."},
                "max_snippets": {
                    "type": "integer",
                    "description": "Maximum number of snippets to return (1-20, default 5).",
                    "default": 5,
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "read_filing_section",
        "description": (
            "Read a bounded character slice of the pinned as-filed SEC filing starting at offset."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "offset": {"type": "integer", "description": "0-based character offset into the filing text."},
                "length": {
                    "type": "integer",
                    "description": "Number of characters to read (1-16000, default 4000).",
                    "default": 4000,
                },
            },
            "required": ["offset"],
            "additionalProperties": False,
        },
    },
]

_XBRL_TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "list_xbrl_concepts",
        "description": (
            "List XBRL concepts (taxonomy:tag, label, units) in the issuer's SEC EDGAR "
            "CompanyFacts JSON matching a keyword."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "Keyword to match against XBRL tag names and labels."},
                "limit": {
                    "type": "integer",
                    "description": "Maximum concepts to return (1-100, default 25).",
                    "default": 25,
                },
            },
            "required": ["keyword"],
            "additionalProperties": False,
        },
    },
    {
        "name": "query_xbrl_facts",
        "description": (
            "Query structured XBRL fact values for a concept (e.g. 'us-gaap:LongTermDebt') "
            "from the issuer's SEC EDGAR CompanyFacts JSON."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "concept": {"type": "string", "description": "XBRL concept name ('taxonomy:Tag' or 'Tag')."},
                "period_end": {
                    "type": ["string", "null"],
                    "description": "Optional period end date filter YYYY-MM-DD.",
                },
                "form": {
                    "type": ["string", "null"],
                    "description": "Optional SEC form filter (e.g. '10-K', '10-Q').",
                },
                "period_start": {
                    "type": ["string", "null"],
                    "description": "Optional period start date filter YYYY-MM-DD for duration facts.",
                },
                "unit": {
                    "type": ["string", "null"],
                    "description": "Optional XBRL unit key (e.g. 'USD', 'USD/shares', 'shares').",
                },
            },
            "required": ["concept"],
            "additionalProperties": False,
        },
    },
]


def _raw_specs_for_condition(condition: Condition) -> list[dict[str, Any]]:
    if condition == "text_only":
        return list(_FILING_TOOL_SPECS)
    if condition == "xbrl_only":
        return list(_XBRL_TOOL_SPECS)
    if condition == "both":
        return list(_FILING_TOOL_SPECS) + list(_XBRL_TOOL_SPECS)
    raise ValueError(f"Unsupported condition: {condition!r}")


def get_tool_schemas(condition: Condition) -> list[dict[str, Any]]:
    """Return OpenAI/Inspect-compatible JSON-schema tool definitions for a condition."""
    return [
        {
            "type": "function",
            "function": {
                "name": spec["name"],
                "description": spec["description"],
                "parameters": spec["parameters"],
            },
        }
        for spec in _raw_specs_for_condition(condition)
    ]


def get_anthropic_tool_schemas(condition: Condition) -> list[dict[str, Any]]:
    """Return Anthropic Messages API-compatible tool definitions for a condition."""
    return [
        {
            "name": spec["name"],
            "description": spec["description"],
            "input_schema": spec["parameters"],
        }
        for spec in _raw_specs_for_condition(condition)
    ]


def execute_tool_call(
    tool_name: str,
    arguments: dict[str, Any],
    *,
    condition: Condition,
    filing_tool: FilingSearchTool | None = None,
    xbrl_tool: XBRLFactsTool | None = None,
) -> tuple[bool, dict[str, Any]]:
    """Execute one tool call while strictly enforcing condition tool isolation."""
    allowed = {spec["name"] for spec in _raw_specs_for_condition(condition)}
    if tool_name not in allowed:
        return False, {
            "error": "tool_not_available_in_condition",
            "tool_name": tool_name,
            "condition": condition,
            "allowed_tools": sorted(allowed),
        }

    args = arguments or {}
    if tool_name == "search_filing":
        if filing_tool is None:
            return False, {"error": "filing_tool_not_configured"}
        return True, filing_tool.search_filing(
            query=str(args.get("query", "")),
            max_snippets=int(args.get("max_snippets", 5)),
        )
    if tool_name == "read_filing_section":
        if filing_tool is None:
            return False, {"error": "filing_tool_not_configured"}
        return True, filing_tool.read_filing_section(
            offset=int(args.get("offset", 0)),
            length=int(args.get("length", 4000)),
        )
    if tool_name == "list_xbrl_concepts":
        if xbrl_tool is None:
            return False, {"error": "xbrl_tool_not_configured"}
        return True, xbrl_tool.list_xbrl_concepts(
            keyword=str(args.get("keyword", "")),
            limit=int(args.get("limit", 25)),
        )
    if tool_name == "query_xbrl_facts":
        if xbrl_tool is None:
            return False, {"error": "xbrl_tool_not_configured"}
        return True, xbrl_tool.query_xbrl_facts(
            concept=str(args.get("concept", "")),
            period_end=args.get("period_end"),
            form=args.get("form"),
            period_start=args.get("period_start"),
            unit=args.get("unit"),
        )
    return False, {"error": "unknown_tool", "tool_name": tool_name}
