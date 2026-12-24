import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { EMPTY_CORPUS_FILTERS, filterCorpusTasks, formatRegistry, formatStandard, parseCorpusFile } from './corpus';

const raw = JSON.parse(readFileSync(resolve(process.cwd(), 'public/data/corpus.json'), 'utf8'));
const corpus = parseCorpusFile(raw);

describe('corpus.json and filters', () => {
  it('loads all 24 verified global primary filings', () => {
    expect(corpus.dataset_status).toBe('live');
    expect(corpus.tasks).toHaveLength(24);
    expect(corpus.summary.n_pilot_evaluated).toBe(6);
    expect(corpus.summary.n_global_expansion).toBe(18);
    expect(corpus.summary.jurisdictions).toEqual(['CA', 'DE', 'DK', 'FR', 'GB', 'JP', 'KR', 'NL', 'US']);
  });

  it('filters by jurisdiction, standard, abstention, and eval wave', () => {
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, jurisdiction: 'JP' })).toHaveLength(3);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, standard: 'K_IFRS' })).toHaveLength(3);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, abstention: 'abstain' })).toHaveLength(4);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, evalWave: 'pilot' })).toHaveLength(6);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, evalWave: 'expansion' })).toHaveLength(18);
  });

  it('formats registry and accounting standard labels', () => {
    expect(formatRegistry('jp_edinet')).toBe('Japan EDINET');
    expect(formatRegistry('kr_dart')).toBe('Korea Open DART');
    expect(formatStandard('K_IFRS')).toBe('K-IFRS');
    expect(formatStandard('US_GAAP')).toBe('US GAAP');
  });
});
