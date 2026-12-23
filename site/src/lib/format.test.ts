import { describe, expect, it } from 'vitest';
import { formatDate, formatNumber, formatPercent, formatScore, formatSigned, shortHash, truncate } from './format';

describe('format', () => {
  it('formats rates as percentages', () => {
    expect(formatPercent(0.0767)).toBe('7.7%');
    expect(formatPercent(0.030548, 2)).toBe('3.05%');
    expect(formatScore(0.8377)).toBe('0.84');
  });

  it('formats numbers with grouping and a true minus sign', () => {
    expect(formatNumber(418650)).toBe('418,650');
    expect(formatNumber(-86.4)).toBe('\u221286.4');
  });

  it('signs deltas', () => {
    expect(formatSigned(86.4)).toBe('+86.4');
    expect(formatSigned(-412.6)).toBe('\u2212412.6');
    expect(formatSigned(0)).toBe('0');
    expect(formatSigned(-0.173536, (value) => formatPercent(value, 2))).toBe('\u221217.35%');
  });

  it('formats ISO dates without a time-zone shift', () => {
    expect(formatDate('2026-12-23')).toBe('23 Dec 2026');
    expect(formatDate('2026-01-01')).toBe('1 Jan 2026');
    expect(formatDate('not a date')).toBe('not a date');
  });

  it('shortens hashes and long quotes', () => {
    expect(shortHash('7b08fafcc71fa11e0000', 12)).toBe('7b08fafcc71f');
    expect(truncate('short', 10)).toBe('short');
    expect(truncate('a long highlighted sentence', 12)).toBe('a long high…');
  });
});
