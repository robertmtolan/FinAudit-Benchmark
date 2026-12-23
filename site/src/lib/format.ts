const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] as const;
const MINUS = '\u2212';

const numberFormat = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

export function formatPercent(rate: number, digits = 1): string {
  return `${(rate * 100).toFixed(digits)}%`;
}

export function formatScore(rate: number): string {
  return rate.toFixed(2);
}

export function formatNumber(value: number): string {
  return numberFormat.format(value).replace('-', MINUS);
}

export function dollars(value?: number): string {
  return value === undefined ? '—' : `$${formatNumber(value)}`;
}

export function formatSigned(value: number, format: (absolute: number) => string = formatNumber): string {
  if (value === 0) return format(0);
  return `${value > 0 ? '+' : MINUS}${format(Math.abs(value))}`;
}

/** Formats an ISO calendar date (YYYY-MM-DD) without passing through a time zone. */
export function formatDate(isoDate: string): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(isoDate);
  if (!match) return isoDate;
  const month = MONTHS[Number(match[2]) - 1];
  if (!month) return isoDate;
  return `${Number(match[3])} ${month} ${match[1]}`;
}

export function shortHash(sha256: string, length = 12): string {
  return sha256.slice(0, length);
}

export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return `${text.slice(0, maxLength - 1).trimEnd()}…`;
}
