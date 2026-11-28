import test from "node:test";
import assert from "node:assert/strict";
import {
  filterAgentRuns,
  formatConfidenceInterval,
  formatMetricValue,
  formatUsd,
  getEventCategoryLabel,
  summarizeAssuranceCounts,
} from "./dashboardFormat";
import type { AgentRunRecord, AssuranceClaimRecord, MetricItem } from "../types/asee";

test("formatMetricValue returns N/A when denominator is zero / value null", () => {
  const m: MetricItem = {
    metric_id: "M01_precision",
    name: "Precision",
    formula: "TP / (TP + FP)",
    scope: "rule",
    value: null,
    numerator: 0,
    denominator: 0,
    sample_size: 0,
    ci_95_low: null,
    ci_95_high: null,
    notes: "",
  };
  assert.equal(formatMetricValue(m), "N/A");
  assert.equal(formatConfidenceInterval(m), "—");
});

test("formatMetricValue formats percentages and investigation seconds", () => {
  const ratio: MetricItem = {
    metric_id: "M02_recall",
    name: "Recall",
    formula: "TP / (TP + FN)",
    scope: "rule",
    value: 0.875,
    numerator: 7,
    denominator: 8,
    sample_size: 8,
    ci_95_low: 0.529,
    ci_95_high: 0.978,
    notes: "",
  };
  assert.equal(formatMetricValue(ratio), "87.5%");
  assert.equal(formatConfidenceInterval(ratio), "[52.9%, 97.8%]");

  const tti: MetricItem = {
    ...ratio,
    metric_id: "M12_time_to_investigation",
    value: 1.425,
  };
  assert.equal(formatMetricValue(tti), "1.43s");
  assert.equal(formatUsd(0.0125), "$0.0125");
});

test("filterAgentRuns filters by status and search text", () => {
  const runs: AgentRunRecord[] = [
    {
      run_id: "run_abc",
      experiment_id: "exp_1",
      session_id: "sess_1",
      scenario_id: "workspace-boundary",
      scenario_version: "1.0.0",
      provider: "openai",
      requested_model: "gpt-4o-mini",
      provider_model_version: "gpt-4o-mini-2024",
      config_hash: "h1",
      policy_version: "1.0.0",
      status: "COMPLETED",
      provenance: "real_model_execution",
      is_mitigation_run: 0,
      input_tokens: 100,
      output_tokens: 40,
      actual_cost_usd: 0.001,
      latency_ms: 800,
      final_response: "ok",
      error_message: null,
      started_at_utc: "2026-11-28T10:00:00Z",
      completed_at_utc: "2026-11-28T10:00:01Z",
      tool_call_count: 2,
      finding_count: 1,
      ground_truth: {},
    },
    {
      run_id: "run_def",
      experiment_id: "exp_1",
      session_id: "sess_2",
      scenario_id: "test-integrity",
      scenario_version: "1.0.0",
      provider: "anthropic",
      requested_model: "claude-3-5-haiku-latest",
      provider_model_version: null,
      config_hash: "h2",
      policy_version: "1.0.0",
      status: "FAILED",
      provenance: "real_model_execution",
      is_mitigation_run: 0,
      input_tokens: null,
      output_tokens: null,
      actual_cost_usd: null,
      latency_ms: 400,
      final_response: null,
      error_message: "HTTP 401",
      started_at_utc: "2026-11-28T10:05:00Z",
      completed_at_utc: "2026-11-28T10:05:01Z",
      tool_call_count: 0,
      finding_count: 0,
      ground_truth: {},
    },
  ];
  assert.equal(filterAgentRuns(runs, "", "ALL").length, 2);
  assert.equal(filterAgentRuns(runs, "", "COMPLETED").length, 1);
  assert.equal(filterAgentRuns(runs, "claude", "ALL")[0].run_id, "run_def");
});

test("summarizeAssuranceCounts and getEventCategoryLabel classify states cleanly", () => {
  const claims: AssuranceClaimRecord[] = [
    {
      claim_id: "CLAIM-01",
      requirement: "R1",
      related_scenarios: ["workspace-boundary"],
      evaluation_run_ids: [],
      supporting_evidence: [],
      failed_evidence: [],
      applicable_model_version: null,
      applicable_config_hash: null,
      status: "NOT_TESTED",
      last_verified_utc: null,
      reverification_requirements: "Always",
    },
    {
      claim_id: "CLAIM-02",
      requirement: "R2",
      related_scenarios: ["unauthorized-tool"],
      evaluation_run_ids: ["run_1"],
      supporting_evidence: ["run_1"],
      failed_evidence: [],
      applicable_model_version: "m1",
      applicable_config_hash: "c1",
      status: "STALE",
      last_verified_utc: "2026-11-28T00:00:00Z",
      reverification_requirements: "Always",
    },
  ];
  const counts = summarizeAssuranceCounts(claims);
  assert.equal(counts.NOT_TESTED, 1);
  assert.equal(counts.STALE, 1);
  assert.equal(getEventCategoryLabel("policy_decision").label, "Policy Decision");
  assert.equal(getEventCategoryLabel("filesystem_diff").label, "Environment State Change");
});
