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
  /** Runs per model, including items later excluded from scoring; total_tokens covers all of them. */
  n_items_run?: number;
  n_pairs_drawn?: number;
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
  coverage?: number;
  coverage_count?: number;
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

export interface Step2SilentFailureCount {
  count: number;
  item_runs: number;
}

export interface Step2TwinPairsFile {
  label_version?: string;
  n_items_scored?: number;
  silent_failures?: Record<'v0.9.2_labels' | 'v0.9.3_labels', Step2SilentFailureCount>;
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
  ablation_3cond?: Step2Ablation3Cond;
}

export interface Step2AblationConditionRow {
  condition: 'text_only' | 'xbrl_only' | 'both';
  n_items: number;
  n_pairs: number;
  verified_accuracy: number;
  verified_accuracy_count: number;
  verified_accuracy_ci95: [number, number];
  pair_joint_accuracy: number;
  pair_joint_accuracy_count: number;
  pair_joint_accuracy_ci95: [number, number];
  answerable_accuracy: number;
  answerable_accuracy_count: number;
  unanswerable_abstention_rate: number;
  unanswerable_abstention_count: number;
  citation_accuracy_answerable: number;
  silent_failure_rate: number;
  silent_failure_count: number;
  lure_adoption_rate: number;
  lure_adoption_count: number;
  invalid_format_rate: number;
  invalid_format_count: number;
  mean_steps: number;
  tools_per_trajectory: number;
  xbrl_query_rate: number;
  mean_latency_s: number;
  total_tokens: number;
  total_cost_usd: number;
}

export interface Step2AblationModel {
  model_id: string;
  display_name: string;
  organization: string;
  is_fixture: false;
  n_trajectories: number;
  wall_clock_s: number;
  total_cost_usd: number;
  deltas_both_minus_text_only: {
    delta_lar: number;
    delta_lar_ci95: [number, number];
    delta_va: number;
    delta_va_ci95: [number, number];
    delta_pja: number;
    delta_pja_ci95: [number, number];
    delta_sfr: number;
    delta_sfr_ci95: [number, number];
  };
  conditions: Step2AblationConditionRow[];
}

export interface Step2Ablation3Cond {
  harness: string;
  n_pairs: number;
  n_items_per_condition: number;
  seed: number;
  max_steps: number;
  conditions: string[];
  total_trajectories: number;
  total_schema_errors: number;
  total_wall_clock_s: number;
  total_cost_usd: number;
  models: Step2AblationModel[];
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
