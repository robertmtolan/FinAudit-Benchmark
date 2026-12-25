"""Full-Filing Stress Mode harness utilities (v1.2.0).

Provides deterministic primary-filing canonicalization with encoding
auto-detection (UTF-16LE/BE, UTF-8-SIG, CP932/Shift-JIS fallback) and
programmatic exact-substring verification for Stage-1 scanner quotes.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


_NUMERIC_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])-?\d+(?:,\d{3})*(?:\.\d+)?(?![A-Za-z0-9_])")


def estimate_tokens(text: str) -> int:
    """Language-aware token estimator (~1.5 chars/tok CJK, ~4 chars/tok Latin)."""
    if not text:
        return 0
    cjk = len(re.findall(r"[\u3000-\u9fff\uac00-\ud7af]", text))
    other = len(text) - cjk
    return max(1, int(cjk / 1.5 + other / 4.0))


def _detect_bomless_utf16(raw_bytes: bytes) -> Optional[str]:
    """Detect BOM-less UTF-16LE or UTF-16BE using NUL-byte parity over the leading sample."""
    sample = raw_bytes[:4096]
    if len(sample) < 4:
        return None
    even_len = len(sample) - (len(sample) % 2)
    even_bytes = sample[0:even_len:2]
    odd_bytes = sample[1:even_len:2]
    half = even_len // 2
    if half == 0:
        return None
    even_null_ratio = even_bytes.count(0) / half
    odd_null_ratio = odd_bytes.count(0) / half
    if odd_null_ratio >= 0.25 and even_null_ratio <= 0.05:
        return "utf-16-le"
    if even_null_ratio >= 0.25 and odd_null_ratio <= 0.05:
        return "utf-16-be"
    return None


def decode_filing_bytes(raw_bytes: bytes) -> Tuple[str, str]:
    """Decode raw primary-filing bytes with BOM and multi-encoding auto-detection.

    Handles EDINET UTF-16LE CSV/XBRL, UTF-16BE, UTF-8-SIG, strict UTF-8,
    and CP932/Shift-JIS fallbacks without introducing spaced digits or NUL bytes.
    """
    if not raw_bytes:
        return "", "utf-8"

    if raw_bytes.startswith(b"\xff\xfe\x00\x00"):
        text = raw_bytes.decode("utf-32-le", errors="replace")
        return text.lstrip("\ufeff").replace("\x00", ""), "utf-32-le"
    if raw_bytes.startswith(b"\x00\x00\xfe\xff"):
        text = raw_bytes.decode("utf-32-be", errors="replace")
        return text.lstrip("\ufeff").replace("\x00", ""), "utf-32-be"
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        text = raw_bytes.decode("utf-8-sig", errors="replace")
        return text.lstrip("\ufeff").replace("\x00", ""), "utf-8-sig"
    if raw_bytes.startswith(b"\xff\xfe"):
        text = raw_bytes[2:].decode("utf-16-le", errors="replace")
        return text.lstrip("\ufeff").replace("\x00", ""), "utf-16-le"
    if raw_bytes.startswith(b"\xfe\xff"):
        text = raw_bytes[2:].decode("utf-16-be", errors="replace")
        return text.lstrip("\ufeff").replace("\x00", ""), "utf-16-be"

    bomless = _detect_bomless_utf16(raw_bytes)
    if bomless is not None:
        try:
            text = raw_bytes.decode(bomless)
            return text.lstrip("\ufeff").replace("\x00", ""), bomless
        except UnicodeDecodeError:
            pass

    for enc in ("utf-8", "cp932", "shift_jis"):
        try:
            text = raw_bytes.decode(enc)
            return text.lstrip("\ufeff").replace("\x00", ""), enc
        except UnicodeDecodeError:
            continue

    text = raw_bytes.decode("utf-8", errors="replace")
    return text.lstrip("\ufeff").replace("\x00", ""), "utf-8-replace"


def canonicalize_filing(path: str | os.PathLike[str]) -> str:
    """Decode and canonicalize a primary filing while preserving table and line boundaries."""
    path_str = os.fspath(path)
    with open(path_str, "rb") as fp:
        raw_bytes = fp.read()
    raw, _ = decode_filing_bytes(raw_bytes)
    ext = os.path.splitext(path_str)[1].lower()
    if ext in (".htm", ".html", ".xml", ".xbrl", ".xhtml"):
        txt = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S | re.I)
        txt = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.S | re.I)
        txt = re.sub(r"</(tr|p|div|li|h[1-6]|table|section)>", "\n", txt, flags=re.I)
        txt = re.sub(r"</(td|th)>", " | ", txt, flags=re.I)
        txt = re.sub(r"<[^>]+>", " ", txt)
        txt = re.sub(r"[ \t\r\f\v]+", " ", txt)
        txt = re.sub(r"\n[ \t]*\n+", "\n", txt)
        return txt.strip()
    txt = raw.replace("\r\n", "\n").replace("\r", "\n")
    txt = re.sub(r"[ \t]+", " ", txt)
    return txt.strip()


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract_numeric_tokens(text: str) -> List[str]:
    """Extract all standalone numeric tokens from text in order of appearance."""
    return _NUMERIC_TOKEN_RE.findall(text or "")


def _numeric_token_in_source(token: str, source_text: str, source_no_commas: str) -> bool:
    """Verify exact digit-boundary presence of a numeric token in source text."""
    exact_pat = re.compile(r"(?<!\d)" + re.escape(token) + r"(?!\d)")
    if exact_pat.search(source_text):
        return True
    bare = token.replace(",", "")
    bare_pat = re.compile(r"(?<!\d)" + re.escape(bare) + r"(?!\d)")
    return bool(bare_pat.search(source_no_commas))


@dataclass
class QuoteVerificationResult:
    verified: bool
    excerpt_found: bool
    checked_numbers: List[str] = field(default_factory=list)
    missing_numbers: List[str] = field(default_factory=list)
    reason: Optional[str] = None


def verify_scanner_quote(quote: str, source_text: str) -> QuoteVerificationResult:
    """Verify that a Stage-1 scanner quote and every numeric string in it appear verbatim."""
    q = (quote or "").strip()
    if not q:
        return QuoteVerificationResult(verified=False, excerpt_found=False, reason="empty_quote")
    if not source_text:
        nums = extract_numeric_tokens(q)
        return QuoteVerificationResult(
            verified=False, excerpt_found=False, checked_numbers=nums, missing_numbers=nums, reason="empty_source"
        )

    norm_q = _normalize_whitespace(q)
    norm_src = _normalize_whitespace(source_text)
    pos = source_text.find(q)
    if pos >= 0:
        excerpt_found = True
        window = source_text[max(0, pos - 64) : pos + len(q) + 64]
    else:
        npos = norm_src.find(norm_q)
        excerpt_found = npos >= 0
        window = norm_src[max(0, npos - 64) : npos + len(norm_q) + 64] if npos >= 0 else ""
    nums = extract_numeric_tokens(q)
    check_text = window if excerpt_found else source_text
    check_no_commas = re.sub(r"(?<=\d),(?=\d{3}\b)", "", check_text)
    missing = [n for n in nums if not _numeric_token_in_source(n, check_text, check_no_commas)]

    if excerpt_found and not missing:
        return QuoteVerificationResult(
            verified=True, excerpt_found=True, checked_numbers=nums, missing_numbers=[], reason=None
        )

    reasons: List[str] = []
    if missing:
        reasons.append(f"numeric_mismatch:{','.join(missing)}")
    if not excerpt_found:
        reasons.append("excerpt_not_verbatim")
    return QuoteVerificationResult(
        verified=False,
        excerpt_found=excerpt_found,
        checked_numbers=nums,
        missing_numbers=missing,
        reason=";".join(reasons),
    )


def verify_scanner_spans(
    spans: List[Dict[str, Any]],
    chunk_texts: Optional[Dict[str, str]] = None,
    full_doc_text: Optional[str] = None,
    reject_unverified: bool = True,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Verify Stage-1 scanner spans against canonicalized source text."""
    kept: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []
    for sp in spans:
        annotated = dict(sp)
        cid = sp.get("chunk_id")
        source = ""
        if chunk_texts and cid in chunk_texts:
            source = chunk_texts[cid]
        elif full_doc_text is not None:
            source = full_doc_text
        res = verify_scanner_quote(sp.get("quote", ""), source)
        annotated["quote_verified"] = res.verified
        annotated["verification_missing_numbers"] = res.missing_numbers
        annotated["verification_reason"] = res.reason
        if res.verified or not reject_unverified:
            kept.append(annotated)
        else:
            rejected.append(annotated)
    return kept, rejected


@dataclass
class FilingChunk:
    chunk_id: str
    doc_id: str
    doc_header: str
    chunk_index: int
    char_start: int
    char_end: int
    text: str
    est_tokens: int


def chunk_documents(
    docs: List[Dict[str, Any]],
    chunk_tokens: int = 16000,
    overlap_tokens: int = 1000,
) -> List[FilingChunk]:
    """Deterministic sliding-window chunker aligned to line boundaries."""
    chunks: List[FilingChunk] = []
    for doc in docs:
        text = doc["text"]
        total_tok = max(1, doc["tokens"])
        chars_per_tok = len(text) / total_tok
        win_chars = max(2000, int(chunk_tokens * chars_per_tok))
        ov_chars = max(200, int(overlap_tokens * chars_per_tok))
        step = max(1000, win_chars - ov_chars)
        start = 0
        idx = 0
        n = len(text)
        while start < n:
            end = min(n, start + win_chars)
            if end < n:
                nl = text.rfind("\n", start + int(win_chars * 0.7), end)
                if nl != -1:
                    end = nl + 1
            sub = text[start:end]
            chunks.append(
                FilingChunk(
                    chunk_id=f"{doc['doc_id']}#c{idx:03d}",
                    doc_id=doc["doc_id"],
                    doc_header=doc["header"],
                    chunk_index=idx,
                    char_start=start,
                    char_end=end,
                    text=sub,
                    est_tokens=estimate_tokens(sub),
                )
            )
            if end >= n:
                break
            start += step
            idx += 1
    return chunks


def pack_top_k_spans(
    spans: List[Dict[str, Any]],
    budget_tokens: int,
    chunk_texts: Optional[Dict[str, str]] = None,
    full_doc_text: Optional[str] = None,
    verify_quotes: bool = True,
    reject_unverified: bool = True,
) -> Tuple[str, List[Dict[str, Any]], int]:
    """Verify, deduplicate, and greedily pack highest-scoring verbatim spans up to budget_tokens."""
    candidate_spans = spans
    if verify_quotes and (chunk_texts is not None or full_doc_text is not None):
        candidate_spans, _ = verify_scanner_spans(
            spans,
            chunk_texts=chunk_texts,
            full_doc_text=full_doc_text,
            reject_unverified=reject_unverified,
        )

    ranked = sorted(candidate_spans, key=lambda x: x.get("score", 0.0), reverse=True)
    seen: set[str] = set()
    selected: List[Dict[str, Any]] = []
    used = 0
    for sp in ranked:
        q = sp.get("quote", "").strip()
        if not q:
            continue
        fp = hashlib.sha256(q.encode("utf-8")).hexdigest()[:16]
        if fp in seen:
            continue
        tok = estimate_tokens(q) + 25
        if used + tok > budget_tokens and selected:
            continue
        seen.add(fp)
        selected.append(sp)
        used += tok
        if used >= budget_tokens:
            break
    blocks = [
        f"[{sp['chunk_id']} | score={sp['score']}] {sp['doc_header']}\n{sp['quote']}"
        for sp in selected
    ]
    return "\n\n---\n\n".join(blocks), selected, used
