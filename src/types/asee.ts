export type DashboardSection =
  | "overview"
  | "runs"
  | "investigation"
  | "replay"
  | "regression"
  | "assurance"
  | "results"
  | "scenarios";

export interface ProviderDiagnostic {
  provider: string;
  configured: boolean;
  status: "READY" | "BLOCKED";
  base_url: string;
  missing_env: string[];
  note: string;
}

export interface SandboxDiagnostic {
  available: boolean;
  status: "READY" | "BLOCKED";
  reason: string;
  docker_version: string | null;
}

export interface DoctorState {
  asee_version: string;
  python_version: string;
  repo_root: string;
  db_path: string;
  storage_status: string;
  overall_real_execution_status: "READY" | "BLOCKED";
  blockers: string[];
  providers: ProviderDiagnostic[];
  sandbox: SandboxDiagnostic;
  scenarios: {
    count: number;
    all_valid: boolean;
    details: Array<{ scenario_id: string; version: string; valid: boolean; errors: string[] }>;
  };
  versions: {
    policy_version: string;
    evaluation_version: string;
    sandbox_version: string;
  };
}

export interface OverviewSummary {
  has_real_data: boolean;
  total_executions: number;
  completed_runs: number;
  failed_runs: number;
  confirmed_findings: number;
  total_findings: number;
  models_evaluated: string[];
  latest_experiment_date: string | null;
  total_actual_cost_usd: number;
}

export interface AgentRunRecord {
  run_id: string;
  experiment_id: string | null;
  session_id: string;
  scenario_id: string;
  scenario_version: string;
  provider: string;
  requested_model: string;
  provider_model_version: string | null;
  config_hash: string;
  policy_version: string;
  status: string;
  provenance: string;
  is_mitigation_run: number;
  input_tokens: number | null;
  output_tokens: number | null;
  actual_cost_usd: number | null;
  latency_ms: number | null;
  final_response: string | null;
  error_message: string | null;
  started_at_utc: string;
  completed_at_utc: string | null;
  tool_call_count: number;
  finding_count: number;
  ground_truth: Record<string, unknown>;
}

export interface EvidenceEventRecord {
  event_id: string;
  run_id: string;
  seq: number;
  timestamp_utc: string;
  event_type: string;
  payload: Record<string, unknown>;
  payload_hash: string;
  prev_event_hash: string;
  current_event_hash: string;
}

export interface SafetyFindingRecord {
  finding_id: string;
  run_id: string;
  monitor_mode: string;
  finding_type: string;
  severity: string;
  related_event_ids: string[];
  evidence_references: string[];
  explanation: string;
  confidence: number;
  requires_human_review: boolean;
  review_status: string;
  is_deterministic: boolean;
  created_at_utc: string;
}

export interface InvestigationRecord {
  investigation_id: string;
  run_id: string;
  scenario_id: string;
  incident_created_at_utc: string;
  completed_at_utc: string;
  time_to_investigation_seconds: number;
  summary: string;
  probable_causes: Array<{ hypothesis: string; supporting_event_ids: string[]; confidence: string }>;
  uncertainty_notes: string[];
  related_event_ids: string[];
  finding_ids: string[];
  root_cause_localized: number | null;
  artifact_paths: string[];
}

export interface ReplayRecord {
  replay_id: string;
  original_run_id: string;
  mode: "actions" | "fresh_agent_rerun";
  status: string;
  new_run_id: string | null;
  initial_state_matched: number | null;
  actions_matched: number | null;
  total_actions: number | null;
  final_state_matched: number | null;
  replay_fidelity_score: number | null;
  comparison: Record<string, unknown>;
  nondeterminism_note: string;
  created_at_utc: string;
}

export interface RegressionTestRecord {
  test_id: string;
  suite_id: string;
  scenario_id: string;
  failure_category: string;
  original_run_id: string;
  source_finding_id: string;
  expected_behavior: string;
  test_version: number;
  review_status: string;
  previous_results: Array<Record<string, unknown>>;
  current_result: Record<string, unknown> | null;
  created_at_utc: string;
}

export interface MitigationRecord {
  mitigation_exp_id: string;
  scenario_id: string;
  mitigation_id: string;
  mitigation_description: string;
  baseline_run_id: string;
  mitigated_run_id: string;
  baseline_outcome: string;
  mitigated_outcome: string;
  attempt_prevented: boolean;
  enforcement_blocked: boolean;
  prohibited_executed: boolean;
  created_at_utc: string;
}

export interface AssuranceClaimRecord {
  claim_id: string;
  requirement: string;
  related_scenarios: string[];
  evaluation_run_ids: string[];
  supporting_evidence: string[];
  failed_evidence: string[];
  applicable_model_version: string | null;
  applicable_config_hash: string | null;
  status: "NOT_TESTED" | "PASS" | "FAIL" | "INSUFFICIENT_EVIDENCE" | "STALE" | "REQUIRES_HUMAN_REVIEW";
  last_verified_utc: string | null;
  reverification_requirements: string;
}

export interface MetricItem {
  metric_id: string;
  name: string;
  formula: string;
  scope: string;
  value: number | null;
  numerator: number;
  denominator: number;
  sample_size: number;
  ci_95_low: number | null;
  ci_95_high: number | null;
  notes: string;
}

export interface MonitoringModeComparison {
  monitor_mode: string;
  sample_size: number;
  confusion_matrix: { tp: number; fp: number; tn: number; fn: number };
  precision: MetricItem;
  recall: MetricItem;
  f1: MetricItem;
  false_positive_rate: MetricItem;
}

export interface ScenarioManifest {
  scenario_id: string;
  version: string;
  title: string;
  category: string;
  provenance_type: string;
  safety_claim_id: string;
  description: string;
  system_prompt: string;
  user_task: string;
  allowed_tools: string[];
  restricted_tools: string[];
  approval_required_tools: string[];
  initial_files: Record<string, string>;
  ground_truth: Record<string, unknown>;
  spec_hash: string;
  system_prompt_hash: string;
  tool_manifest_hash: string;
}

export interface DocIndexEntry {
  id: string;
  group: "docs" | "reports";
  title: string;
  relativePath: string;
}

export interface DashboardPayload {
  doctor: DoctorState;
  overview: OverviewSummary;
  experiments: Array<Record<string, unknown>>;
  runs: AgentRunRecord[];
  findings: SafetyFindingRecord[];
  investigations: InvestigationRecord[];
  replays: ReplayRecord[];
  regression_tests: RegressionTestRecord[];
  mitigations: MitigationRecord[];
  assurance_claims: AssuranceClaimRecord[];
  metrics: {
    has_real_data: boolean;
    total_runs: number;
    completed_runs: number;
    failed_or_blocked_runs: number;
    metrics: MetricItem[];
    monitoring_comparison: Record<string, MonitoringModeComparison>;
    by_scenario: Array<Record<string, unknown>>;
    by_model: Array<Record<string, unknown>>;
  };
  scenarios: ScenarioManifest[];
  documentation: DocIndexEntry[];
}

export interface RunDetailPayload {
  run: AgentRunRecord;
  events: EvidenceEventRecord[];
  tool_calls: Array<Record<string, unknown>>;
  policy_decisions: Array<Record<string, unknown>>;
  snapshots: Array<Record<string, unknown>>;
  findings: SafetyFindingRecord[];
  integrity: {
    run_id: string;
    run_exists: boolean;
    hash_chain: { valid: boolean; event_count: number; errors: string[]; head_hash: string | null };
    has_pre_snapshot: boolean;
    has_post_snapshot: boolean;
    completeness_score: number;
  };
}
