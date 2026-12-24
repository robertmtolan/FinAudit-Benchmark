import { describe, expect, it } from 'vitest';
import { results, traces as tracesFile } from './fixtures.test-util';
import {
  EMPTY_FILTERS,
  OUTCOME_ORDER,
  countByOutcome,
  filingCurrency,
  filingFiscalYear,
  filingIdentifier,
  filingJurisdiction,
  filingRegistryLabel,
  filingSourceUrl,
  filingStandard,
  filingStandardLabel,
  filterTraces,
  isFiltered,
  traceHash,
  traceIdFromHash,
  uniqueSorted,
} from './traces';

const { traces } = tracesFile;

describe('fixture traces', () => {
  it('cover each failure mode exactly once', () => {
    expect(traces.map((trace) => trace.failure_mode).sort()).toEqual(results.failure_modes.map((mode) => mode.id).sort());
  });

  it('cover every grader outcome', () => {
    const counts = countByOutcome(traces);
    expect(OUTCOME_ORDER.every((outcome) => counts[outcome] > 0)).toBe(true);
    expect(counts).toEqual({ SILENT_FAILURE: 3, CORRECT_PASS: 1, CORRECT_ABSTENTION: 1, FALSE_REFUSAL: 1 });
  });

  it('mark every highlighted range inside its text', () => {
    for (const trace of traces) {
      for (const excerpt of trace.excerpts) {
        for (const span of excerpt.spans) expect(excerpt.text.slice(span.start, span.end).length).toBe(span.end - span.start);
      }
    }
  });
});

describe('filterTraces', () => {
  it('returns everything when no filter is set', () => {
    expect(isFiltered(EMPTY_FILTERS)).toBe(false);
    expect(filterTraces(traces, EMPTY_FILTERS)).toHaveLength(traces.length);
  });

  it('filters by outcome', () => {
    const silent = filterTraces(traces, { ...EMPTY_FILTERS, outcome: 'SILENT_FAILURE' });
    expect(silent.map((trace) => trace.task_id)).toEqual(['FA-RST-0001', 'FA-FVF-0001', 'FA-ABS-0001']);
  });

  it('combines failure mode, company, filing type and model', () => {
    const filters = { ...EMPTY_FILTERS, form: '10-Q' };
    expect(isFiltered(filters)).toBe(true);
    expect(filterTraces(traces, filters).map((trace) => trace.task_id)).toEqual(['FA-COV-0001', 'FA-USS-0001']);
    expect(filterTraces(traces, { ...filters, failureMode: 'covenants_off_bs' })).toHaveLength(1);
    expect(filterTraces(traces, { ...filters, company: 'Halden Ridge Industrial Corp.' })).toHaveLength(0);
    expect(filterTraces(traces, { ...EMPTY_FILTERS, modelId: 'fixture-frontier-a' })).toHaveLength(1);
  });
});

describe('uniqueSorted', () => {
  it('deduplicates and sorts', () => {
    expect(uniqueSorted(['10-Q', '10-K', '10-Q', '8-K'])).toEqual(['10-K', '10-Q', '8-K']);
  });
});

describe('trace deep links', () => {
  it('round-trips a trace id through the URL hash', () => {
    const id = traces[0]!.trace_id;
    expect(traceHash(id)).toBe('#trace=FA-RST-0001%3A%3Afixture-open-e');
    expect(traceIdFromHash(traceHash(id))).toBe(id);
  });

  it('ignores section anchors and malformed hashes', () => {
    expect(traceIdFromHash('#leaderboard')).toBeNull();
    expect(traceIdFromHash('#trace=')).toBeNull();
    expect(traceIdFromHash('#trace=%E0%A4%A')).toBeNull();
  });
});

describe('global multi-jurisdiction and year-agnostic filing metadata', () => {
  it('defaults legacy US SEC traces cleanly and filters by jurisdiction, standard, and fiscal year', () => {
    const sample = traces[0]!;
    expect(filingJurisdiction(sample.filing)).toBe('US');
    expect(filingStandard(sample.filing)).toBe('US_GAAP');
    expect(filingStandardLabel(sample.filing)).toBe('US GAAP');
    expect(filingRegistryLabel(sample.filing)).toBe('SEC EDGAR');
    expect(filingCurrency(sample.filing)).toBe('USD');
    expect(filingFiscalYear(sample.filing)).toBe(Number(sample.filing.period_of_report.slice(0, 4)));
    expect(filingIdentifier(sample.filing)).toBe(sample.filing.accession_number);
    expect(filingSourceUrl(sample.filing)).toBe(sample.filing.edgar_url);

    const exUsTrace = {
      ...sample,
      trace_id: 'FA-EU-001::test',
      task_id: 'FA-EU-001',
      filing: {
        ...sample.filing,
        jurisdiction: 'NO',
        registry: 'esef_eu' as const,
        accounting_standard: 'IFRS' as const,
        reporting_currency: 'NOK',
        fiscal_year: 2022,
        filing_identifier: 'esef-9001',
        source_url: 'https://filings.xbrl.org/549300/2022/report.xhtml',
      },
    };
    const combined = [...traces, exUsTrace];
    expect(filterTraces(combined, { ...EMPTY_FILTERS, jurisdiction: 'NO' })).toHaveLength(1);
    expect(filterTraces(combined, { ...EMPTY_FILTERS, accountingStandard: 'IFRS' })).toHaveLength(1);
    expect(filterTraces(combined, { ...EMPTY_FILTERS, fiscalYear: '2022' })).toHaveLength(1);
    expect(filingRegistryLabel(exUsTrace.filing)).toBe('EU / EEA ESEF');
    expect(filingIdentifier(exUsTrace.filing)).toBe('esef-9001');
  });
});
