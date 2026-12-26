import { SITE } from '../config';
import { dataUrl } from './data';

export interface Step2FailureModeSummary {
  id: string;
  label: string;
  n_pairs: number;
  n_items: number;
  mean_verified_accuracy: number;
  mean_pair_joint_accuracy: number;
  mean_sfr: number;
  mean_ifr: number;
  mean_lar: number;
}

export interface Step2ModeBreakdown {
  n: number;
  verified_accuracy: number;
  pair_joint_accuracy: number;
  coverage: number;
  sfr: number;
  invalid_format_rate: number;
  lar: number;
}

export interface Step2ModelRow {
  rank: number;
  model_id: string;
  display_name: string;
  organization: string;
  condition: string;
  is_fixture: false;
  n_items: number;
  n_pairs: number;
  verified_accuracy: number;
  verified_accuracy_count: number;
  verified_accuracy_wilson_95: [number, number];
  pair_joint_accuracy: number;
  pair_joint_accuracy_count: number;
  pair_joint_accuracy_wilson_95: [number, number];
  answerable_accuracy: number;
  answerable_accuracy_count: number;
  unanswerable_abstention_rate: number;
  unanswerable_abstention_count: number;
  citation_accuracy_answerable: number;
  citation_accuracy_count: number;
  valid_parse_rate: number;
  valid_parse_count: number;
  silent_failure_rate: number;
  silent_failure_count: number;
  lure_adoption_rate: number;
  lure_adoption_count: number;
  invalid_format_rate: number;
  invalid_format_count: number;
  mean_steps: number;
  tools_per_trajectory: number;
  mean_latency_s: number;
  total_tokens: number;
  xbrl_query_rate: number;
  filing_search_rate: number;
  by_failure_mode: Record<string, Step2ModeBreakdown>;
  by_split: Record<string, Step2ModeBreakdown>;
}

export interface Step2TwinPairsFile {
  kind: 'finaudit.step2_twin_pairs';
  schema_version: string;
  dataset_status: 'live';
  generated_utc: string;
  condition: string;
  seed: number;
  max_steps: number;
  n_pairs: number;
  n_items: number;
  total_trajectories: number;
  total_cli_errors: number;
  splits: Record<string, number>;
  ablation_status: string;
  failure_modes: Step2FailureModeSummary[];
  models: Step2ModelRow[];
}

export async function loadStep2TwinPairs(): Promise<Step2TwinPairsFile | null> {
  try {
    const res = await fetch(dataUrl(SITE.data.step2));
    if (!res.ok) return null;
    const raw: unknown = await res.json();
    if (
      typeof raw !== 'object' ||
      raw === null ||
      (raw as Record<string, unknown>).kind !== 'finaudit.step2_twin_pairs' ||
      (raw as Record<string, unknown>).dataset_status !== 'live' ||
      !Array.isArray((raw as Record<string, unknown>).models)
    ) {
      return null;
    }
    const doc = raw as Step2TwinPairsFile;
    if (doc.models.some((row) => row.is_fixture !== false)) return null;
    return doc;
  } catch {
    return null;
  }
}
