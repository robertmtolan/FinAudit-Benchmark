export interface TextSpan {
  start: number;
  end: number;
}

export interface Segment<S extends TextSpan> {
  text: string;
  /** Present when this segment is a highlighted range. */
  span?: S;
}

/**
 * Splits text into plain and highlighted segments. Spans are half-open
 * [start, end) character ranges. Spans that are empty, out of bounds, or that
 * overlap an earlier span are dropped rather than rendered incorrectly.
 */
export function segmentText<S extends TextSpan>(text: string, spans: readonly S[]): Segment<S>[] {
  const ordered = [...spans].sort((a, b) => a.start - b.start || a.end - b.end);
  const segments: Segment<S>[] = [];
  let cursor = 0;

  for (const span of ordered) {
    if (span.start < cursor || span.end <= span.start || span.end > text.length) continue;
    if (span.start > cursor) segments.push({ text: text.slice(cursor, span.start) });
    segments.push({ text: text.slice(span.start, span.end), span });
    cursor = span.end;
  }

  if (cursor < text.length) segments.push({ text: text.slice(cursor) });
  return segments;
}
