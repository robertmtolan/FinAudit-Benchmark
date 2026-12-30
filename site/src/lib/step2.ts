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
  silent_failures?: Record<'v0.9.2_labels' | 'v0.9.3_labels' | 'v0.9.4_labels' | 'v0.9.4_labels_and_verifier', Step2SilentFailureCount>;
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
  failure_modes: Step2FailureModeSummary[];
  models: Step2ModelRow[];
  benchmark_version?: string;
  paper?: { title: string; version: string; url: string; leaderboard_table?: string };
  corpus?: Step2Corpus;
  xbrl_availability_audit?: Step2XbrlAudit;
  multiseed?: Step2Multiseed;
  label_corrections?: { source: string; items: Step2LabelCorrection[] };
  notes?: string[];
}

export interface Step2Corpus {
  n_pairs: number;
  n_items: number;
  n_items_scored?: number;
  n_unique_ciks: number;
  n_post_cutoff_2026h2: number;
  by_failure_mode: Record<string, number>;
  excluded_items?: string[];
  source: string;
}

export interface Step2XbrlAudit {
  n_answerable: number;
  in_companyfacts: number;
  filing_xbrl_only: number;
  filing_xbrl_only_dimensional_std: number;
  filing_xbrl_only_extension_tag: number;
  untagged: number;
  source: string;
}

export interface Step2LabelCorrection {
  item_id: string;
  issuer: string;
  change: 'ground_truth' | 'excluded';
  old?: number;
  new?: number;
  accepted_values?: number[];
  reason?: string;
}

/** Percentage points across draws. */
export interface Step2Spread {
  mean: number;
  std: number;
  min: number;
  max: number;
}

export interface Step2MultiseedMetric {
  model_id: string;
  condition: string;
  va: Step2Spread;
  pja: Step2Spread;
  abstain_u: Step2Spread;
  ans_va: Step2Spread;
  sfr: Step2Spread;
  ifr: Step2Spread;
}

/** Paired deltas in percentage points, pooled across draws, with 95% bootstrap intervals. */
export interface Step2MultiseedDelta {
  model_id: string;
  contrast: string;
  pooled_va: number;
  pooled_va_ci95: [number, number];
  pooled_pja: number;
  pooled_pja_ci95: [number, number];
  pooled_sfr: number;
  pooled_sfr_ci95: [number, number];
  va_per_seed: Record<string, number>;
}

export interface Step2RerunAgreement {
  shared_item_runs: number;
  same: number;
  agreement_pct: number;
  flip_pct: number;
}

export interface Step2Multiseed {
  source: string;
  units: string;
  seeds: number[];
  seed_semantics: string;
  models: string[];
  conditions: string[];
  trajectories_total: number;
  unique_pairs_covered: number;
  metrics: Step2MultiseedMetric[];
  paired_deltas: Step2MultiseedDelta[];
  rerun_agreement_vs_seed42: Record<string, Step2RerunAgreement>;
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
