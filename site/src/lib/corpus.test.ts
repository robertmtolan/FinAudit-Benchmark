import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { EMPTY_CORPUS_FILTERS, filterCorpusTasks, formatRegistry, formatStandard, parseCorpusFile } from './corpus';

const raw = JSON.parse(readFileSync(resolve(process.cwd(), 'public/data/corpus.json'), 'utf8'));
const corpus = parseCorpusFile(raw);

describe('corpus.json and filters', () => {
  it('loads all 93 active entries after purging withdrawn FA-001..FA-006 and FA-032', () => {
    expect(corpus.dataset_status).toBe('live');
    expect(corpus.tasks).toHaveLength(93);
    expect(corpus.summary.n_pilot_evaluated).toBe(0);
    expect(corpus.summary.n_global_expansion).toBe(93);
    expect(corpus.summary.jurisdictions).toEqual(['CA', 'DE', 'DK', 'FR', 'GB', 'JP', 'KR', 'NL', 'US']);
  });

  it('filters by jurisdiction, standard, abstention, and eval wave', () => {
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, jurisdiction: 'JP' })).toHaveLength(16);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, standard: 'K_IFRS' })).toHaveLength(12);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, abstention: 'abstain' })).toHaveLength(19);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, evalWave: 'pilot' })).toHaveLength(0);
    expect(filterCorpusTasks(corpus.tasks, { ...EMPTY_CORPUS_FILTERS, evalWave: 'expansion' })).toHaveLength(93);
  });

  it('formats registry and accounting standard labels', () => {
    expect(formatRegistry('jp_edinet')).toBe('Japan EDINET');
    expect(formatRegistry('kr_dart')).toBe('Korea Open DART');
    expect(formatStandard('K_IFRS')).toBe('K-IFRS');
    expect(formatStandard('US_GAAP')).toBe('US GAAP');
  });
});
