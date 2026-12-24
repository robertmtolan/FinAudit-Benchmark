import { readFileSync } from 'node:fs';
import type { ResultsFile, TracesFile } from '../types/finaudit';

function readData(name: string): unknown {
  return JSON.parse(readFileSync(new URL(`../../tests/fixtures/${name}`, import.meta.url), 'utf8'));
}

export const results = readData('results.json') as ResultsFile;
export const traces = readData('traces.json') as TracesFile;
