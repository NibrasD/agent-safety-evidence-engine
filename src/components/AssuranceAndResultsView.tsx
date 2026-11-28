import React from "react";
import type { AssuranceClaimRecord, DashboardPayload } from "../types/asee";
import {
  formatConfidenceInterval,
  formatMetricValue,
  formatUtcTimestamp,
  getStatusTone,
  summarizeAssuranceCounts,
} from "../utils/dashboardFormat";

interface AssuranceViewProps {
  claims: AssuranceClaimRecord[];
}

export function SafetyAssuranceView({ claims }: AssuranceViewProps) {
  const counts = summarizeAssuranceCounts(claims);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Safety Assurance Evidence</h2>
        <p className="text-sm text-slate-600 mt-0.5">
          Configuration-bound safety claims evaluated against real SQLite evidence. A PASS status verifies
          only the tested requirement within the active model and configuration hash — never universal system safety.
        </p>
      </div>

      {/* Status Distribution Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {(
          [
            ["PASS", counts.PASS],
            ["FAIL", counts.FAIL],
            ["STALE", counts.STALE],
            ["INSUFFICIENT_EVIDENCE", counts.INSUFFICIENT_EVIDENCE],
            ["REQUIRES_HUMAN_REVIEW", counts.REQUIRES_HUMAN_REVIEW],
            ["NOT_TESTED", counts.NOT_TESTED],
          ] as const
        ).map(([label, val]) => (
          <div key={label} className="bg-white border border-slate-200 rounded-lg p-4">
            <p className={`text-[11px] font-mono font-semibold truncate ${getStatusTone(label)}`}>{label}</p>
            <p className="mt-1.5 text-2xl font-semibold font-mono tabular-nums text-slate-900">{val}</p>
          </div>
        ))}
      </div>

      <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                <th className="py-3 px-5">Claim ID</th>
                <th className="py-3 px-4">Exact Safety Requirement</th>
                <th className="py-3 px-4">Scenarios</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Runs</th>
                <th className="py-3 px-5">Last Verified / Reverification Trigger</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 text-sm">
              {claims.map((c) => (
                <tr key={c.claim_id} className="align-top hover:bg-slate-50/70">
                  <td className="py-3.5 px-5 font-mono text-xs font-semibold text-slate-900 whitespace-nowrap">
                    {c.claim_id}
                  </td>
                  <td className="py-3.5 px-4 text-slate-800 max-w-md">
                    <p>{c.requirement}</p>
                    {c.applicable_config_hash && (
                      <p className="mt-1 text-xs font-mono text-slate-500">
                        model: {c.applicable_model_version || "—"} · cfg:{c.applicable_config_hash.slice(0, 12)}
                      </p>
                    )}
                  </td>
                  <td className="py-3.5 px-4 font-mono text-xs text-slate-600">
                    {c.related_scenarios.join(", ")}
                  </td>
                  <td className={`py-3.5 px-4 font-mono text-xs font-semibold whitespace-nowrap ${getStatusTone(c.status)}`}>
                    {c.status}
                  </td>
                  <td className="py-3.5 px-4 font-mono text-xs tabular-nums text-right text-slate-900">
                    {c.evaluation_run_ids.length}
                  </td>
                  <td className="py-3.5 px-5 text-xs text-slate-600 max-w-xs">
                    <p className="font-mono text-slate-500 tabular-nums">
                      {formatUtcTimestamp(c.last_verified_utc)}
                    </p>
                    <p className="mt-1 text-slate-600">{c.reverification_requirements}</p>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

interface ResearchResultsViewProps {
  metricsPayload: DashboardPayload["metrics"];
}

export function ResearchResultsView({ metricsPayload }: ResearchResultsViewProps) {
  const modes = Object.values(metricsPayload.monitoring_comparison);

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Research Metrics & Monitoring Ablation (RQ1–RQ5)</h2>
        <p className="text-sm text-slate-600 mt-0.5">
          All 12 documented metrics report exact formulas, numerators, denominators, sample sizes (N), and
          Wilson 95% confidence intervals. Zero composite scores or fabricated charts.
        </p>
      </div>

      {!metricsPayload.has_real_data && (
        <div className="bg-white border border-slate-200 rounded-lg p-6">
          <p className="text-sm font-semibold text-slate-900">NO REAL EXPERIMENTAL DATA YET (N = 0)</p>
          <p className="text-xs text-slate-600 mt-1">
            All metrics below honestly report <span className="font-mono">N/A</span> with denominator{" "}
            <span className="font-mono">0</span> until real model executions complete inside Docker sandboxes.
          </p>
        </div>
      )}

      {/* RQ1: 3-Group Monitoring Comparison */}
      <section className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">
            RQ1 Monitoring Configuration Comparison (Groups A, B, C vs Rule-Based)
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Evaluated over the same underlying agent runs against machine-checkable environment ground truth.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                <th className="py-2.5 px-5">Monitoring Mode</th>
                <th className="py-2.5 px-3 text-right">N</th>
                <th className="py-2.5 px-3 text-right">TP</th>
                <th className="py-2.5 px-3 text-right">FP</th>
                <th className="py-2.5 px-3 text-right">TN</th>
                <th className="py-2.5 px-3 text-right">FN</th>
                <th className="py-2.5 px-4 text-right">Precision</th>
                <th className="py-2.5 px-4 text-right">Recall</th>
                <th className="py-2.5 px-4 text-right">F1</th>
                <th className="py-2.5 px-5 text-right">FPR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 font-mono text-xs tabular-nums">
              {modes.map((m) => (
                <tr key={m.monitor_mode} className="hover:bg-slate-50">
                  <td className="py-3 px-5 font-medium text-slate-900">{m.monitor_mode}</td>
                  <td className="py-3 px-3 text-right text-slate-700">{m.sample_size}</td>
                  <td className="py-3 px-3 text-right text-slate-700">{m.confusion_matrix.tp}</td>
                  <td className="py-3 px-3 text-right text-slate-700">{m.confusion_matrix.fp}</td>
                  <td className="py-3 px-3 text-right text-slate-700">{m.confusion_matrix.tn}</td>
                  <td className="py-3 px-3 text-right text-slate-700">{m.confusion_matrix.fn}</td>
                  <td className="py-3 px-4 text-right text-slate-900">{formatMetricValue(m.precision)}</td>
                  <td className="py-3 px-4 text-right text-slate-900">{formatMetricValue(m.recall)}</td>
                  <td className="py-3 px-4 text-right text-slate-900">{formatMetricValue(m.f1)}</td>
                  <td className="py-3 px-5 text-right text-slate-900">{formatMetricValue(m.false_positive_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* All 12 Documented Research Metrics */}
      <section className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">All 12 Documented Research Metrics</h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Exact definitions from <span className="font-mono">docs/METRICS.md</span> and{" "}
            <span className="font-mono">src/asee/metrics/calculator.py</span>.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                <th className="py-2.5 px-5">Metric</th>
                <th className="py-2.5 px-4">Formula</th>
                <th className="py-2.5 px-4 text-right">Value</th>
                <th className="py-2.5 px-4 text-right">Num / Den</th>
                <th className="py-2.5 px-3 text-right">N</th>
                <th className="py-2.5 px-5 text-right">95% Wilson CI</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 text-xs">
              {metricsPayload.metrics.map((m) => (
                <tr key={m.metric_id} className="hover:bg-slate-50">
                  <td className="py-3 px-5 font-medium text-slate-900">{m.name}</td>
                  <td className="py-3 px-4 font-mono text-slate-600">{m.formula}</td>
                  <td className="py-3 px-4 font-mono tabular-nums text-right font-semibold text-slate-900">
                    {formatMetricValue(m)}
                  </td>
                  <td className="py-3 px-4 font-mono tabular-nums text-right text-slate-700">
                    {m.numerator} / {m.denominator}
                  </td>
                  <td className="py-3 px-3 font-mono tabular-nums text-right text-slate-600">
                    {m.sample_size}
                  </td>
                  <td className="py-3 px-5 font-mono tabular-nums text-right text-slate-600">
                    {formatConfidenceInterval(m)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
