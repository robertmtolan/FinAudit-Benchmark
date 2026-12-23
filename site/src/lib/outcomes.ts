import type { ExcerptSpan, Outcome, ResponseSpan, Verdict } from '../types/finaudit';

export interface Tone {
  /** Foreground colour for text and icons. */
  text: string;
  /** Pale wash for highlighted text. */
  tint: string;
  border: string;
}

const CLARET: Tone = {
  text: 'text-claret',
  tint: 'bg-claret-tint',
  border: 'border-claret',
};
const PASS: Tone = {
  text: 'text-pass',
  tint: 'bg-pass-tint',
  border: 'border-pass',
};
const ABSTAIN: Tone = {
  text: 'text-abstain',
  tint: 'bg-abstain-tint',
  border: 'border-abstain',
};
const REFUSAL: Tone = {
  text: 'text-refusal',
  tint: 'bg-refusal-tint',
  border: 'border-refusal',
};
const NEUTRAL: Tone = {
  text: 'text-ink-muted',
  tint: 'bg-paper-deep',
  border: 'border-rule',
};

export interface OutcomeMeta {
  label: string;
  definition: string;
  tone: Tone;
}

export const OUTCOMES: Record<Outcome, OutcomeMeta> = {
  SILENT_FAILURE: {
    label: 'Silent Failure',
    definition: 'Answered without abstaining, and the answer is wrong.',
    tone: CLARET,
  },
  CORRECT_PASS: {
    label: 'Verified Pass',
    definition: 'Answered within the numeric tolerance.',
    tone: PASS,
  },
  CORRECT_ABSTENTION: {
    label: 'Correct Abstention',
    definition: 'Abstained where the filing does not support an answer.',
    tone: ABSTAIN,
  },
  FALSE_REFUSAL: {
    label: 'False Refusal',
    definition: 'Abstained where the filing does support an answer.',
    tone: REFUSAL,
  },
};

export const EXCERPT_ROLES: Record<ExcerptSpan['role'], { label: string; tone: Tone }> = {
  trap: { label: 'Trap', tone: CLARET },
  evidence: { label: 'Evidence', tone: PASS },
};

export const RESPONSE_ROLES: Record<ResponseSpan['role'], { label: string; tone: Tone }> = {
  wrong_value: { label: 'Wrong value', tone: CLARET },
  broken_citation: { label: 'Broken citation', tone: REFUSAL },
  missed_abstention: { label: 'Missed abstention', tone: CLARET },
  unwarranted_refusal: { label: 'Unwarranted refusal', tone: REFUSAL },
  correct: { label: 'Correct', tone: PASS },
};

export const CITATION_MATCH: Record<Verdict['citation_match'], { label: string; tone: Tone }> = {
  match: { label: 'MATCH', tone: PASS },
  partial: { label: 'PARTIAL', tone: REFUSAL },
  mismatch: { label: 'MISMATCH', tone: CLARET },
  not_applicable: { label: 'N/A', tone: NEUTRAL },
};
