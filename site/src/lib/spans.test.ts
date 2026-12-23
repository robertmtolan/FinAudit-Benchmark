import { describe, expect, it } from 'vitest';
import { segmentText } from './spans';

describe('segmentText', () => {
  it('returns one plain segment when there are no spans', () => {
    expect(segmentText('Revenue 2,914.7', [])).toEqual([{ text: 'Revenue 2,914.7' }]);
  });

  it('splits text around spans regardless of input order', () => {
    const text = 'Revenue $ 2,914.7 (86.4) $ 2,828.3';
    const trap = { start: 8, end: 17, role: 'trap' };
    const evidence = { start: 25, end: 34, role: 'evidence' };

    const segments = segmentText(text, [evidence, trap]);

    expect(segments.map((segment) => segment.text)).toEqual(['Revenue ', '$ 2,914.7', ' (86.4) ', '$ 2,828.3']);
    expect(segments.map((segment) => segment.span?.role)).toEqual([undefined, 'trap', undefined, 'evidence']);
    expect(segments.map((segment) => segment.text).join('')).toBe(text);
  });

  it('keeps adjacent spans separate', () => {
    const segments = segmentText('abcd', [
      { start: 0, end: 2 },
      { start: 2, end: 4 },
    ]);
    expect(segments.map((segment) => segment.text)).toEqual(['ab', 'cd']);
  });

  it('drops overlapping, empty and out-of-bounds spans without losing text', () => {
    const text = 'abcdef';
    const segments = segmentText(text, [
      { start: 1, end: 4 },
      { start: 3, end: 5 },
      { start: 5, end: 5 },
      { start: 4, end: 99 },
    ]);
    expect(segments).toEqual([{ text: 'a' }, { text: 'bcd', span: { start: 1, end: 4 } }, { text: 'ef' }]);
  });
});
