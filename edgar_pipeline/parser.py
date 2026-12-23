"""SEC HTML filing parser and provenance-preserving Markdown chunker."""

from __future__ import annotations

import bisect
import hashlib
import html
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from edgar_pipeline.models import ChunkProvenance, FilingManifest, ParsedFiling, SectionSpan
from edgar_pipeline.sec_client import SecEdgarClient, sha256_bytes

VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

IGNORED_TAGS = frozenset(
    {
        "script",
        "style",
        "noscript",
        "head",
        "title",
        "ix:header",
        "ix:hidden",
        "ix:references",
        "ix:resources",
        "xbrli:context",
        "xbrli:unit",
    }
)

BLOCK_TAGS = frozenset(
    {
        "p",
        "div",
        "section",
        "article",
        "header",
        "footer",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "li",
        "blockquote",
        "pre",
        "table",
    }
)

PREFIX_MERGE_SYMBOLS = frozenset({"$", "€", "£", "¥", "(", "$(", "($", "—", "-"})
SUFFIX_MERGE_SYMBOLS = frozenset({")", "%", ")*", "%*"})

_HIDDEN_STYLE_RE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.IGNORECASE)
_WS_RE = re.compile(r"\s+")

# Standard SEC Item headers (10-K, 10-Q, 8-K).
_ITEM_HEADER_RE = re.compile(
    r"^\s*(?:PART\s+[IVX]+\s*[—–\-:\.]\s*)?ITEM\s+(\d+(?:\.\d+)?[A-Z]?)\b[\.\:\-—–\s]*(.*)$",
    re.IGNORECASE,
)

# Financial statement Footnote / Note headers.
_NOTE_HEADER_RE = re.compile(
    r"^\s*(?:NOTE|FOOTNOTE)\s+(\d+[A-Z]?)\b[\.\:\-—–\s]+(.+)$",
    re.IGNORECASE,
)

# DEF 14A proxy sections.
_PROXY_SECTION_RE = re.compile(
    r"^\s*(PROPOSAL\s+(?:NO\.\s*)?\d+|EXECUTIVE\s+COMPENSATION|SUMMARY\s+COMPENSATION\s+TABLE|"
    r"PAY\s+VERSUS\s+PERFORMANCE|SECURITY\s+OWNERSHIP|AUDIT\s+COMMITTEE\s+REPORT|"
    r"COMPENSATION\s+DISCUSSION\s+AND\s+ANALYSIS)\b(.*)$",
    re.IGNORECASE,
)

# Heuristic to skip Table of Contents lines (e.g., "Item 7. MD&A .... 42" or ending with bare page number).
_TOC_LINE_RE = re.compile(r"(\.{3,}\s*\d+\s*$|\s+\d{1,3}\s*$)")


def normalize_whitespace(text: str) -> str:
    """Decode HTML entities, normalize non-breaking spaces, and collapse whitespace."""
    cleaned = html.unescape(text)
    cleaned = cleaned.replace("\xa0", " ").replace("\u200b", "").replace("\ufeff", "")
    return _WS_RE.sub(" ", cleaned).strip()


def _is_hidden_attrs(attrs: dict[str, str]) -> bool:
    style = attrs.get("style", "")
    if style and _HIDDEN_STYLE_RE.search(style):
        return True
    if "hidden" in attrs:
        return True
    return False


@dataclass
class _DomNode:
    tag: str
    attrs: dict[str, str]
    char_start: int
    char_end: int
    byte_start: int
    byte_end: int
    parent: "_DomNode | None" = None
    children: list["_DomNode | str"] = field(default_factory=list)
    hidden: bool = False

    def visible_text(self) -> str:
        if self.hidden or self.tag in IGNORED_TAGS:
            return ""
        parts: list[str] = []
        for child in self.children:
            if isinstance(child, str):
                parts.append(child)
            elif not child.hidden and child.tag not in IGNORED_TAGS:
                if child.tag == "br":
                    parts.append(" ")
                else:
                    parts.append(child.visible_text())
        return normalize_whitespace("".join(parts))

    def has_child_blocks(self) -> bool:
        for child in self.children:
            if isinstance(child, _DomNode) and not child.hidden:
                if child.tag in BLOCK_TAGS:
                    return True
                if child.has_child_blocks():
                    return True
        return False


class _OffsetIndex:
    """O(1) converter from HTMLParser (1-based line, 0-based col) to exact char & byte offsets."""

    def __init__(self, raw_html: str, encoding: str = "utf-8") -> None:
        self.raw_html = raw_html
        self.encoding = encoding
        self._lines = raw_html.splitlines(keepends=True)
        self._line_char_starts: list[int] = []
        self._line_byte_starts: list[int] = []
        c_off = 0
        b_off = 0
        for line in self._lines:
            self._line_char_starts.append(c_off)
            self._line_byte_starts.append(b_off)
            c_off += len(line)
            b_off += len(line.encode(encoding, errors="replace"))
        self.total_chars = c_off
        self.total_bytes = b_off

    def pos_to_char(self, lineno: int, col: int) -> int:
        idx = max(0, min(lineno - 1, len(self._line_char_starts) - 1)) if self._lines else 0
        if not self._lines:
            return 0
        return min(self.total_chars, self._line_char_starts[idx] + col)

    def char_to_byte(self, char_offset: int) -> int:
        if char_offset <= 0 or not self._lines:
            return 0
        if char_offset >= self.total_chars:
            return self.total_bytes
        line_idx = bisect.bisect_right(self._line_char_starts, char_offset) - 1
        line_idx = max(0, min(line_idx, len(self._lines) - 1))
        col = char_offset - self._line_char_starts[line_idx]
        prefix = self._lines[line_idx][:col]
        return self._line_byte_starts[line_idx] + len(prefix.encode(self.encoding, errors="replace"))


class _OffsetDomBuilder(HTMLParser):
    """Fast HTMLParser subclass constructing a DOM with exact source char and byte offsets."""

    def __init__(self, raw_html: str, encoding: str = "utf-8") -> None:
        super().__init__(convert_charrefs=False)
        self.raw_html = raw_html
        self.index = _OffsetIndex(raw_html, encoding=encoding)
        self.root = _DomNode(
            tag="document",
            attrs={},
            char_start=0,
            char_end=self.index.total_chars,
            byte_start=0,
            byte_end=self.index.total_bytes,
        )
        self._stack: list[_DomNode] = [self.root]

    def _current(self) -> _DomNode:
        return self._stack[-1]

    def _tag_end_char(self, start_char: int) -> int:
        gt = self.raw_html.find(">", start_char)
        return gt + 1 if gt != -1 else self.index.total_chars

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        lineno, col = self.getpos()
        c_start = self.index.pos_to_char(lineno, col)
        b_start = self.index.char_to_byte(c_start)
        attr_dict = {k.lower(): (v or "") for k, v in attrs}
        parent = self._current()
        is_hidden = parent.hidden or tag_l in IGNORED_TAGS or _is_hidden_attrs(attr_dict)

        c_end = self._tag_end_char(c_start)
        b_end = self.index.char_to_byte(c_end)
        node = _DomNode(
            tag=tag_l,
            attrs=attr_dict,
            char_start=c_start,
            char_end=c_end,
            byte_start=b_start,
            byte_end=b_end,
            parent=parent,
            hidden=is_hidden,
        )
        parent.children.append(node)
        if tag_l not in VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        lineno, col = self.getpos()
        c_start = self.index.pos_to_char(lineno, col)
        c_end = self._tag_end_char(c_start)
        attr_dict = {k.lower(): (v or "") for k, v in attrs}
        parent = self._current()
        node = _DomNode(
            tag=tag_l,
            attrs=attr_dict,
            char_start=c_start,
            char_end=c_end,
            byte_start=self.index.char_to_byte(c_start),
            byte_end=self.index.char_to_byte(c_end),
            parent=parent,
            hidden=parent.hidden or tag_l in IGNORED_TAGS or _is_hidden_attrs(attr_dict),
        )
        parent.children.append(node)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        lineno, col = self.getpos()
        c_pos = self.index.pos_to_char(lineno, col)
        c_end = self._tag_end_char(c_pos)
        b_end = self.index.char_to_byte(c_end)

        # Pop back to matching open tag (resilient to malformed SEC HTML).
        match_idx: int | None = None
        for idx in range(len(self._stack) - 1, 0, -1):
            if self._stack[idx].tag == tag_l:
                match_idx = idx
                break
        if match_idx is None:
            return
        while len(self._stack) > match_idx:
            closed = self._stack.pop()
            closed.char_end = max(closed.char_end, c_end)
            closed.byte_end = max(closed.byte_end, b_end)

    def handle_data(self, data: str) -> None:
        parent = self._current()
        if not parent.hidden and parent.tag not in IGNORED_TAGS:
            parent.children.append(data)

    def handle_entityref(self, name: str) -> None:
        parent = self._current()
        if not parent.hidden and parent.tag not in IGNORED_TAGS:
            parent.children.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        parent = self._current()
        if not parent.hidden and parent.tag not in IGNORED_TAGS:
            parent.children.append(f"&#{name};")

    def finalize(self) -> _DomNode:
        while len(self._stack) > 1:
            unclosed = self._stack.pop()
            unclosed.char_end = self.index.total_chars
            unclosed.byte_end = self.index.total_bytes
        return self.root


def extract_visible_text(raw_html: str) -> str:
    """Extract clean visible text from SEC HTML, excluding scripts, styles, and hidden iXBRL."""
    builder = _OffsetDomBuilder(raw_html)
    builder.feed(raw_html)
    builder.close()
    root = builder.finalize()
    return root.visible_text()


def _detect_section_or_footnote(
    text: str,
    current_section_id: str,
    current_section_title: str,
    current_footnote: str | None,
) -> tuple[str, str, str | None, bool]:
    """Detect SEC Item, DEF 14A heading, or Financial Statement Footnote header.

    Returns (section_id, section_title, footnote_number, changed).
    """
    cleaned = text.strip()
    if not cleaned or len(cleaned) > 180:
        return current_section_id, current_section_title, current_footnote, False

    # Ignore Table-of-Contents lines ending in page numbers.
    if _TOC_LINE_RE.search(cleaned):
        return current_section_id, current_section_title, current_footnote, False

    m_item = _ITEM_HEADER_RE.match(cleaned)
    if m_item:
        item_num = m_item.group(1).upper().replace(".", "_")
        title_rest = m_item.group(2).strip(" .:-—–")
        sec_id = f"ITEM_{item_num}"
        sec_title = f"Item {m_item.group(1).upper()}" + (f" - {title_rest}" if title_rest else "")
        return sec_id, sec_title, None, True

    m_note = _NOTE_HEADER_RE.match(cleaned)
    if m_note:
        note_num = m_note.group(1).upper()
        note_rest = m_note.group(2).strip(" .:-—–")
        # Require the title after "Note N" to be short and heading-like (not a full paragraph sentence).
        if len(note_rest) <= 100 and not note_rest.endswith("."):
            sec_id = f"NOTE_{note_num}"
            sec_title = f"Note {note_num} - {note_rest}"
            return sec_id, sec_title, note_num, True

    m_proxy = _PROXY_SECTION_RE.match(cleaned)
    if m_proxy:
        head = _WS_RE.sub("_", m_proxy.group(1).upper().replace(".", "")).strip("_")
        return head, cleaned, None, True

    return current_section_id, current_section_title, current_footnote, False


def _collect_table_rows(table_node: _DomNode) -> list[tuple[list[tuple[str, int, int, bool]], bool]]:
    """Extract raw rows of (text, colspan, rowspan, is_header_cell) plus row-in-thead flag."""
    rows: list[tuple[list[tuple[str, int, int, bool]], bool]] = []

    def _walk(node: _DomNode, in_thead: bool) -> None:
        if node.hidden or node.tag in IGNORED_TAGS:
            return
        if node.tag == "table" and node is not table_node:
            return
        if node.tag == "tr":
            cells: list[tuple[str, int, int, bool]] = []
            for child in node.children:
                if isinstance(child, _DomNode) and child.tag in {"td", "th"} and not child.hidden:
                    try:
                        colspan = max(1, int(child.attrs.get("colspan", "1") or "1"))
                    except ValueError:
                        colspan = 1
                    try:
                        rowspan = max(1, int(child.attrs.get("rowspan", "1") or "1"))
                    except ValueError:
                        rowspan = 1
                    text = child.visible_text()
                    cells.append((text, colspan, rowspan, child.tag == "th"))
            if cells:
                rows.append((cells, in_thead))
            return
        next_thead = in_thead or node.tag == "thead"
        for child in node.children:
            if isinstance(child, _DomNode):
                _walk(child, next_thead)

    _walk(table_node, False)
    return rows


def _extract_table_grid(table_node: _DomNode) -> tuple[list[str], list[list[str]]]:
    """Convert an HTML <table> node into normalized (headers, rows) handling spans and $ spacers."""
    raw_rows = _collect_table_rows(table_node)
    if not raw_rows:
        return [], []

    # Expand colspan and rowspan into a dense 2D matrix.
    grid: list[list[str]] = []
    header_flags: list[bool] = []
    pending_spans: dict[tuple[int, int], str] = {}

    for r_idx, (cells, in_thead) in enumerate(raw_rows):
        row_vals: list[str] = []
        c_idx = 0
        all_th = bool(cells) and all(is_th for _, _, _, is_th in cells)

        def _fill_pending() -> None:
            nonlocal c_idx
            while (r_idx, c_idx) in pending_spans:
                row_vals.append(pending_spans.pop((r_idx, c_idx)))
                c_idx += 1

        for text, colspan, rowspan, _ in cells:
            _fill_pending()
            for dc in range(colspan):
                cell_val = text if dc == 0 else ""
                row_vals.append(cell_val)
                if rowspan > 1:
                    for dr in range(1, rowspan):
                        pending_spans[(r_idx + dr, c_idx + dc)] = cell_val
            c_idx += colspan
        _fill_pending()

        grid.append(row_vals)
        header_flags.append(in_thead or all_th)

    max_cols = max((len(r) for r in grid), default=0)
    if max_cols == 0:
        return [], []
    for row in grid:
        if len(row) < max_cols:
            row.extend([""] * (max_cols - len(row)))

    # Merge SEC EDGAR split currency/sign spacer columns (e.g. "|" "$" "|" "1,234" "|" ")" "|").
    merged_grid = _merge_split_financial_columns(grid, header_flags)

    # Drop completely empty columns and completely empty rows.
    if not merged_grid:
        return [], []
    n_cols = len(merged_grid[0])
    keep_cols = [c for c in range(n_cols) if any(row[c].strip() for row in merged_grid)]
    compact_rows: list[list[str]] = []
    compact_header_flags: list[bool] = []
    for row, is_hdr in zip(merged_grid, header_flags):
        filtered = [row[c].strip() for c in keep_cols]
        if any(filtered):
            compact_rows.append(filtered)
            compact_header_flags.append(is_hdr)

    if not compact_rows:
        return [], []

    # Separate header rows from body rows.
    header_row_count = 0
    for is_hdr in compact_header_flags:
        if is_hdr:
            header_row_count += 1
        else:
            break
    if header_row_count == 0:
        header_row_count = 1

    header_slice = compact_rows[:header_row_count]
    body_rows = compact_rows[header_row_count:]
    if len(header_slice) == 1:
        headers = header_slice[0]
    else:
        headers = [
            " ".join(part for part in (r[c] for r in header_slice) if part).strip()
            for c in range(len(header_slice[0]))
        ]
    return headers, body_rows


def _merge_split_financial_columns(
    grid: list[list[str]],
    header_flags: list[bool],
) -> list[list[str]]:
    """Merge standalone SEC currency/parenthesis spacer columns into adjacent value cells."""
    if not grid:
        return grid
    n_rows = len(grid)
    n_cols = len(grid[0])
    cols = [[row[c] for row in grid] for c in range(n_cols)]
    body_indices = [r for r in range(n_rows) if not header_flags[r]]
    if not body_indices and n_rows > 1:
        body_indices = list(range(1, n_rows))

    def _combine_cells(left: str, right: str, is_header: bool) -> str:
        if left and right:
            return f"{left} {right}" if is_header else f"{left}{right}"
        return left or right

    merged_cols: list[list[str]] = []
    idx = 0
    while idx < len(cols):
        col = cols[idx]
        non_empty_body = [col[r] for r in body_indices if col[r]]
        # Prefix column like "$" or "(" followed by a value column.
        if (
            non_empty_body
            and all(v in PREFIX_MERGE_SYMBOLS for v in non_empty_body)
            and idx + 1 < len(cols)
        ):
            nxt = cols[idx + 1]
            cols[idx + 1] = [
                _combine_cells(col[r], nxt[r], header_flags[r]) for r in range(n_rows)
            ]
            idx += 1
            continue
        # Suffix column like ")" or "%" preceded by a value column.
        if (
            non_empty_body
            and all(v in SUFFIX_MERGE_SYMBOLS for v in non_empty_body)
            and merged_cols
        ):
            prev = merged_cols[-1]
            merged_cols[-1] = [
                _combine_cells(prev[r], col[r], header_flags[r]) for r in range(n_rows)
            ]
            idx += 1
            continue
        merged_cols.append(col)
        idx += 1

    if not merged_cols:
        return []
    return [[merged_cols[c][r] for c in range(len(merged_cols))] for r in range(n_rows)]


def _is_data_table(headers: list[str], rows: list[list[str]]) -> bool:
    """Return True when an HTML table represents structured data rather than a layout wrapper."""
    all_rows = ([headers] if headers else []) + rows
    if not all_rows:
        return False
    n_cols = max(len(r) for r in all_rows)
    if n_cols >= 2 and len(all_rows) >= 2:
        return True
    if n_cols >= 3 and len(all_rows) >= 1:
        return True
    return False


def _render_markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    """Render headers and rows into a clean GFM Markdown pipe table."""
    width = max([len(headers)] + [len(r) for r in rows]) if (headers or rows) else 0
    if width == 0:
        return ""

    def _esc(cell: str) -> str:
        return cell.replace("|", "\\|").replace("\n", " ").strip()

    hdr = (headers + [""] * (width - len(headers)))[:width]
    lines = [
        "| " + " | ".join(_esc(c) for c in hdr) + " |",
        "| " + " | ".join("---" for _ in hdr) + " |",
    ]
    for r in rows:
        padded = (r + [""] * (width - len(r)))[:width]
        lines.append("| " + " | ".join(_esc(c) for c in padded) + " |")
    return "\n".join(lines)


class FilingParser:
    """Parse pinned SEC HTML filings into Markdown chunks with exact byte/char provenance."""

    def __init__(self, min_narrative_chars: int = 1) -> None:
        self.min_narrative_chars = min_narrative_chars

    def parse_html_bytes(
        self,
        raw_bytes: bytes,
        manifest: FilingManifest,
        encoding: str = "utf-8",
    ) -> ParsedFiling:
        """Parse raw SEC HTML bytes into a `ParsedFiling` with verifiable provenance spans."""
        doc_sha = sha256_bytes(raw_bytes)
        try:
            raw_html = raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            encoding = "latin-1"
            raw_html = raw_bytes.decode(encoding)

        builder = _OffsetDomBuilder(raw_html, encoding=encoding)
        builder.feed(raw_html)
        builder.close()
        root = builder.finalize()

        chunks: list[ChunkProvenance] = []
        sections: list[SectionSpan] = []

        current_section_id = "PREAMBLE"
        current_section_title = "Preamble"
        current_footnote: str | None = None
        section_start_char = 0
        section_start_byte = 0
        table_counter = 0
        chunk_counter = 0

        def _record_section_transition(
            new_id: str,
            new_title: str,
            new_footnote: str | None,
            char_pos: int,
            byte_pos: int,
        ) -> None:
            nonlocal current_section_id, current_section_title, current_footnote
            nonlocal section_start_char, section_start_byte
            if char_pos > section_start_char:
                sections.append(
                    SectionSpan(
                        section_id=current_section_id,
                        section_title=current_section_title,
                        footnote_number=current_footnote,
                        char_start=section_start_char,
                        char_end=char_pos,
                        byte_start=section_start_byte,
                        byte_end=byte_pos,
                    )
                )
            current_section_id = new_id
            current_section_title = new_title
            current_footnote = new_footnote
            section_start_char = char_pos
            section_start_byte = byte_pos

        def _emit_narrative(node: _DomNode, text: str) -> None:
            nonlocal chunk_counter
            if len(text) < self.min_narrative_chars:
                return
            sec_id, sec_title, fn_num, changed = _detect_section_or_footnote(
                text, current_section_id, current_section_title, current_footnote
            )
            if changed:
                _record_section_transition(
                    sec_id, sec_title, fn_num, node.char_start, node.byte_start
                )
            chunk_counter += 1
            md = f"## {text}" if (changed or node.tag in {"h1", "h2", "h3"}) else text
            chunk_hash = hashlib.sha256(
                raw_bytes[node.byte_start : node.byte_end]
            ).hexdigest()
            chunks.append(
                ChunkProvenance(
                    chunk_id=f"chunk_{chunk_counter:05d}",
                    chunk_type="narrative",
                    section_id=current_section_id,
                    section_title=current_section_title,
                    footnote_number=current_footnote,
                    table_index=None,
                    char_start=node.char_start,
                    char_end=node.char_end,
                    byte_start=node.byte_start,
                    byte_end=node.byte_end,
                    markdown=md,
                    raw_text=text,
                    sha256=chunk_hash,
                )
            )

        def _walk(node: _DomNode) -> None:
            nonlocal table_counter, chunk_counter
            if node.hidden or node.tag in IGNORED_TAGS:
                return

            if node.tag == "table":
                headers, rows = _extract_table_grid(node)
                if _is_data_table(headers, rows):
                    md = _render_markdown_table(headers, rows)
                    raw_text = node.visible_text()
                    table_counter += 1
                    chunk_counter += 1
                    chunk_hash = hashlib.sha256(
                        raw_bytes[node.byte_start : node.byte_end]
                    ).hexdigest()
                    chunks.append(
                        ChunkProvenance(
                            chunk_id=f"chunk_{chunk_counter:05d}",
                            chunk_type="table",
                            section_id=current_section_id,
                            section_title=current_section_title,
                            footnote_number=current_footnote,
                            table_index=table_counter,
                            char_start=node.char_start,
                            char_end=node.char_end,
                            byte_start=node.byte_start,
                            byte_end=node.byte_end,
                            markdown=md,
                            raw_text=raw_text,
                            table_headers=headers,
                            table_rows=rows,
                            sha256=chunk_hash,
                        )
                    )
                    return
                # Non-data layout table: walk its children so narrative blocks inside are captured.
                for child in node.children:
                    if isinstance(child, _DomNode):
                        _walk(child)
                return

            if node.tag in {"h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "blockquote", "pre"}:
                if not node.has_child_blocks():
                    text = node.visible_text()
                    if text:
                        _emit_narrative(node, text)
                    return

            if node.tag == "div" and not node.has_child_blocks():
                text = node.visible_text()
                if text:
                    _emit_narrative(node, text)
                return

            for child in node.children:
                if isinstance(child, _DomNode):
                    _walk(child)

        _walk(root)

        # Close final section span.
        sections.append(
            SectionSpan(
                section_id=current_section_id,
                section_title=current_section_title,
                footnote_number=current_footnote,
                char_start=section_start_char,
                char_end=len(raw_html),
                byte_start=section_start_byte,
                byte_end=len(raw_bytes),
            )
        )

        return ParsedFiling(
            manifest=manifest,
            document_sha256=doc_sha,
            raw_char_length=len(raw_html),
            raw_byte_length=len(raw_bytes),
            sections=sections,
            chunks=chunks,
        )

    def parse_pinned_filing(
        self,
        filing_dir: str | Path,
        write_outputs: bool = True,
    ) -> ParsedFiling:
        """Verify manifest integrity, parse pinned primary document, and optionally save artifacts."""
        fdir = Path(filing_dir)
        manifest = SecEdgarClient.verify_manifest(fdir)
        doc_path = fdir / manifest.primary_document
        raw_bytes = doc_path.read_bytes()
        parsed = self.parse_html_bytes(raw_bytes=raw_bytes, manifest=manifest)

        if write_outputs:
            parsed_json = json.dumps(
                parsed.model_dump(), indent=2, sort_keys=True, ensure_ascii=False
            ) + "\n"
            (fdir / "parsed_filing.json").write_text(parsed_json, encoding="utf-8")
            (fdir / "filing.md").write_text(self.render_markdown(parsed), encoding="utf-8")

        return parsed

    @staticmethod
    def render_markdown(parsed: ParsedFiling) -> str:
        """Render a `ParsedFiling` to clean Markdown with provenance comments."""
        m = parsed.manifest
        lines: list[str] = [
            f"# {m.company_name or m.cik} — Form {m.form_type} ({m.filing_date})",
            "",
            f"- **CIK**: `{m.cik}`",
            f"- **Ticker**: `{m.ticker or 'N/A'}`",
            f"- **Accession Number**: `{m.accession_number}`",
            f"- **Primary Document**: `{m.primary_document}`",
            f"- **SHA-256**: `{m.sha256}`",
            "",
        ]
        for chunk in parsed.chunks:
            anchor = (
                f"<!-- {chunk.chunk_id} | {chunk.chunk_type} | section={chunk.section_id} "
                f"| footnote={chunk.footnote_number or 'none'} "
                f"| bytes={chunk.byte_start}:{chunk.byte_end} "
                f"| chars={chunk.char_start}:{chunk.char_end} -->"
            )
            lines.append(anchor)
            lines.append(chunk.markdown)
            lines.append("")
        return "\n".join(lines)
