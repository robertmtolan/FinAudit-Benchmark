import { SITE } from '../config';
import { dataUrl } from './data';

export interface AdversarialCategoryStat {
  n: number;
  correct: number;
  accuracy: number;
  silent_failures: number;
  false_refusal: number;
}

export interface AdversarialModelRow {
  model_id: string;
  display_name: string;
  label: string;
  arm: string;
  arm_label: string;
  routing: 'full_context' | 'tiered_routed';
  n: number;
  ok_calls: number;
  cli_errors: number;
  correct: number;
  accuracy: number;
  accuracy_ci95: [number, number];
  silent_failures: number;
  sfr: number;
  sfr_ci95: [number, number];
  silent_failure_numeric: number;
  silent_failure_hallucinated_answer: number;
  false_refusal: number;
  pre_registered_traps_hit: number;
  usd_per_1k_tasks: number;
  total_standardized_cost_usd: number;
  by_category: Record<string, AdversarialCategoryStat>;
}

export interface AdversarialCaseStudy {
  task_id: string;
  company: string;
  slice_label: string;
  title: string;
  finding: string;
  summary: string;
}

export interface AdversarialPilotFile {
  kind: 'finaudit.adversarial_pilot';
  schema_version: string;
  dataset_status: 'live';
  generated_utc: string;
  slice: string;
  task_range: string;
  task_count: number;
  total_cli_calls: number;
  total_cli_errors: number;
  wall_time_minutes: number;
  harness_version: string;
  cost_reduction_pct_range: [number, number];
  pre_registered_traps: {
    hit: number;
    total: number;
  };
  stage1_scanner_diagnostics: {
    scanner_model: string;
    total_chunks: number;
    chunk_cli_errors: number;
    raw_spans_extracted: number;
    verified_spans_passed: number;
    rejected_spans_total: number;
    rejected_numeric_mismatch: number;
    rejected_non_verbatim_only: number;
    quote_verification_pass_rate: number;
    answer_tasks_with_full_recall: number;
    answer_tasks_with_zero_recall: number;
    mean_component_recall: number;
  };
  categories: { id: string; label: string }[];
  models: AdversarialModelRow[];
  stress_pilot: {
    generated_utc: string;
    tasks_scanned: number;
    total_chunks: number;
    total_chunk_errors: number;
    full_recall_count: number;
    answer_tasks_evaluated: number;
    mean_recall_at_k: number;
  };
  case_studies: AdversarialCaseStudy[];
}

export async function loadAdversarialPilot(): Promise<AdversarialPilotFile | null> {
  try {
    const res = await fetch(dataUrl(SITE.data.adversarial));
    if (!res.ok) return null;
    const raw: unknown = await res.json();
    if (
      typeof raw !== 'object' ||
      raw === null ||
      (raw as Record<string, unknown>).kind !== 'finaudit.adversarial_pilot' ||
      !Array.isArray((raw as Record<string, unknown>).models)
    ) {
      return null;
    }
    return raw as AdversarialPilotFile;
  } catch {
    return null;
  }
}
