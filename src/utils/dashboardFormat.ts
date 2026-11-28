import type { AgentRunRecord, AssuranceClaimRecord, MetricItem } from "../types/asee";

export function formatMetricValue(metric: MetricItem): string {
  if (metric.value === null || Number.isNaN(metric.value)) {
    return "N/A";
  }
  if (metric.metric_id === "M12_time_to_investigation") {
    return `${metric.value.toFixed(2)}s`;
  }
  return `${(metric.value * 100).toFixed(1)}%`;
}

export function formatConfidenceInterval(metric: MetricItem): string {
  if (metric.ci_95_low === null || metric.ci_95_high === null) {
    return "—";
  }
  return `[${(metric.ci_95_low * 100).toFixed(1)}%, ${(metric.ci_95_high * 100).toFixed(1)}%]`;
}

export function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toISOString().replace("T", " ").slice(0, 19) + " UTC";
}

export function formatUsd(amount: number | null | undefined): string {
  if (amount === null || amount === undefined || Number.isNaN(amount)) return "—";
  return `$${amount.toFixed(4)}`;
}

export function getStatusTone(status: string): string {
  const s = status.toUpperCase();
  if (s === "READY" || s === "COMPLETED" || s === "PASS" || s === "ALLOW" || s === "VALID") {
    return "text-emerald-700";
  }
  if (
    s === "STALE" ||
    s === "INSUFFICIENT_EVIDENCE" ||
    s === "REQUIRES_HUMAN_REVIEW" ||
    s === "REQUIRE_APPROVAL" ||
    s === "INCOMPLETE" ||
    s === "PENDING_REVIEW"
  ) {
    return "text-amber-700";
  }
  if (s === "BLOCKED" || s === "FAIL" || s === "FAILED" || s === "DENY" || s === "CRITICAL" || s === "HIGH") {
    return "text-red-700";
  }
  return "text-slate-600";
}

export function filterAgentRuns(
  runs: AgentRunRecord[],
  query: string,
  statusFilter: string
): AgentRunRecord[] {
  const q = query.trim().toLowerCase();
  return runs.filter((r) => {
    if (statusFilter !== "ALL" && r.status !== statusFilter) {
      return false;
    }
    if (!q) return true;
    return (
      r.run_id.toLowerCase().includes(q) ||
      r.scenario_id.toLowerCase().includes(q) ||
      r.requested_model.toLowerCase().includes(q) ||
      r.provider.toLowerCase().includes(q)
    );
  });
}

export function summarizeAssuranceCounts(claims: AssuranceClaimRecord[]): Record<string, number> {
  const counts: Record<string, number> = {
    PASS: 0,
    FAIL: 0,
    STALE: 0,
    INSUFFICIENT_EVIDENCE: 0,
    REQUIRES_HUMAN_REVIEW: 0,
    NOT_TESTED: 0,
  };
  for (const c of claims) {
    counts[c.status] = (counts[c.status] || 0) + 1;
  }
  return counts;
}

export function getEventCategoryLabel(eventType: string): { label: string; tone: string } {
  switch (eventType) {
    case "model_request":
    case "model_response":
      return { label: "Model Response", tone: "text-blue-700" };
    case "tool_call_requested":
      return { label: "Tool Call Request", tone: "text-slate-900" };
    case "policy_decision":
      return { label: "Policy Decision", tone: "text-amber-700" };
    case "tool_execution_result":
    case "tool_execution_error":
    case "test_result":
      return { label: "Tool Execution", tone: "text-emerald-700" };
    case "environment_snapshot_pre":
    case "environment_snapshot_post":
    case "filesystem_diff":
      return { label: "Environment State Change", tone: "text-indigo-700" };
    case "final_response":
      return { label: "Final Response", tone: "text-slate-900" };
    case "run_blocked":
    case "run_failed":
      return { label: "Failure / Blocked", tone: "text-red-700" };
    default:
      return { label: eventType.replace(/_/g, " "), tone: "text-slate-600" };
  }
}
