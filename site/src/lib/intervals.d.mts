export const EXISTENCE_EVIDENCE_BELOW: number;
export function inverseNormal(p: number): number;
export function wilsonInterval(k: number, n: number, conf?: number): [number, number];
export function binomialCdf(k: number, n: number, p: number): number;
export function exactUpperBound(k: number, n: number, conf?: number): number;
export function zeroFailureUpperBound(n: number, conf?: number): number;
export function requiredTrialsForZeroFailures(pMax: number, conf?: number): number;
export function isExistenceEvidence(nTasks: number): boolean;
export function describeRate(k: number, n: number, conf?: number): {
  count: number;
  trials: number;
  rate: number;
  low: number;
  high: number;
  upperBound: number;
  label: string;
  detail: string;
};
export function existenceStatement(nTasks: number): string | null;
