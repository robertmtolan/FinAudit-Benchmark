import type { Tone } from '../lib/outcomes';
import { truncate } from '../lib/format';
import { segmentText } from '../lib/spans';

interface NotedSpan<R extends string> {
  start: number;
  end: number;
  role: R;
  note?: string;
}

type RoleMap<R extends string> = Record<R, { label: string; tone: Tone }>;

export function Figures({ text }: { text: string }) {
  return text.split(/(\$\s*[\d,]+(?:\.\d+)?|[+−-]?\d+(?:\.\d+)?%)/g).map((part, i) =>
    i % 2 ? <span className="tnum" key={i}>{part}</span> : part,
  );
}

/** Renders text with its spans marked. Adds no inline padding, so monospaced tables stay aligned. */
export function HighlightedText<R extends string>({
  text,
  spans,
  roles,
}: {
  text: string;
  spans: readonly NotedSpan<R>[];
  roles: RoleMap<R>;
}) {
  return (
    <>
      {segmentText(text, spans).map((segment, index) => {
        if (!segment.span) return <Figures key={index} text={segment.text} />;
        const { label, tone } = roles[segment.span.role];
        return (
          <mark
            key={index}
            title={segment.span.note ? `${label}: ${segment.span.note}` : label}
            className={`box-decoration-clone text-ink ${tone.tint} ${tone.border} border-b-2`}
          >
            <Figures text={segment.text} />
          </mark>
        );
      })}
    </>
  );
}

/** Lists the annotated spans beneath a text block, each quoting the marked text. */
export function SpanNotes<R extends string>({
  text,
  spans,
  roles,
}: {
  text: string;
  spans: readonly NotedSpan<R>[];
  roles: RoleMap<R>;
}) {
  const noted = spans.filter((span) => span.note);
  if (noted.length === 0) return null;
  return (
    <ul className="mt-2.5 space-y-1.5 text-[13px] leading-snug">
      {noted.map((span) => {
        const { label, tone } = roles[span.role];
        return (
          <li key={`${span.start}-${span.end}`} className={`border-l-2 pl-2.5 text-ink-soft ${tone.border}`}>
            <span className={`mr-1.5 text-[11px] font-semibold tracking-wide uppercase ${tone.text}`}>{label}</span>
            <span className="font-mono text-xs text-ink">“{truncate(text.slice(span.start, span.end), 44)}”</span>
            {' · '}
            <Figures text={span.note!} />
          </li>
        );
      })}
    </ul>
  );
}

export function RoleLegend<R extends string>({ roles, show }: { roles: RoleMap<R>; show: readonly R[] }) {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft">
      {show.map((role) => (
        <li key={role} className="flex items-center gap-1.5">
          <span aria-hidden="true" className={`inline-block h-3 w-4 border-b-2 ${roles[role].tone.tint} ${roles[role].tone.border}`} />
          {roles[role].label}
        </li>
      ))}
    </ul>
  );
}
