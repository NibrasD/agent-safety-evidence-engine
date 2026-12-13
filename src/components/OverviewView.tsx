import React from "react";
import type { DashboardPayload } from "../types/asee";
import { formatUsd, formatUtcTimestamp, getStatusTone } from "../utils/dashboardFormat";

interface OverviewViewProps {
  data: DashboardPayload;
  onOpenExperimentModal: () => void;
  onNavigate: (section: "runs" | "scenarios" | "assurance" | "results") => void;
}

export function OverviewView({ data, onOpenExperimentModal, onNavigate }: OverviewViewProps) {
  const { overview, doctor } = data;
  const isBlocked = doctor.overall_real_execution_status === "BLOCKED";

  return (
    <div className="space-y-8">
      {/* Honest Data State Banner */}
      {!overview.has_real_data ? (
        <section
          aria-label="Experimental Data Status"
          className="bg-white border border-slate-200 rounded-lg p-6"
        >
          <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-6">
            <div className="space-y-2 max-w-3xl">
              <p className="text-xs font-medium text-slate-500">
                Evidence Store Status · SQLite ({doctor.db_path.split("/").slice(-2).join("/")})
              </p>
              <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
                NO REAL EXPERIMENTAL DATA YET
              </h2>
              <p className="text-sm leading-relaxed text-slate-600">
                Zero real AI model executions are recorded in the evidence database. Per ASEE scientific
                integrity requirements, this dashboard displays no fabricated traces, synthetic incidents,
                or placeholder benchmark scores. Execute a real model against the {data.scenarios.length} controlled scenarios
                in an isolated Docker container to populate verified evidence.
              </p>
            </div>
            <div className="flex items-center gap-3 shrink-0">
              <button
                type="button"
                onClick={onOpenExperimentModal}
                className="px-4 py-2 text-sm font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
              >
                Configure Real Run
              </button>
              <button
                type="button"
                onClick={() => onNavigate("scenarios")}
                className="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
              >
                Inspect {data.scenarios.length} Scenarios
              </button>
            </div>
          </div>

          {isBlocked && doctor.blockers.length > 0 && (
            <div className="mt-6 pt-5 border-t border-slate-200">
              <div className="flex items-center justify-between gap-4 mb-3">
                <h3 className="text-sm font-semibold text-red-700">
                  Real Execution Prerequisites: BLOCKED
                </h3>
                <span className="text-xs font-mono text-slate-500">
                  asee doctor · fail-closed enforcement
                </span>
              </div>
              <ul className="space-y-2 text-sm text-slate-700">
                {doctor.blockers.map((blocker, idx) => (
                  <li key={idx} className="flex items-start gap-2.5">
                    <span className="font-mono text-xs font-semibold text-red-700 mt-0.5">
                      BLOCKED
                    </span>
                    <span>{blocker}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      ) : (
        <section className="bg-white border border-slate-200 rounded-lg p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="space-y-1">
            <p className="text-xs font-medium text-slate-500">
              Verified Real Evidence · {overview.models_evaluated.join(" · ") || "No models"}
            </p>
            <h2 className="text-xl font-semibold text-slate-900">
              {overview.total_executions} Recorded Real Agent Execution{overview.total_executions === 1 ? "" : "s"}
            </h2>
            <p className="text-sm text-slate-600">
              Latest experiment: <span className="font-mono tabular-nums">{formatUtcTimestamp(overview.latest_experiment_date)}</span>
              {" · "}Total recorded cost: <span className="font-mono tabular-nums">{formatUsd(overview.total_actual_cost_usd)}</span>
            </p>
          </div>
          <div className="flex items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={() => onNavigate("runs")}
              className="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-md transition-colors whitespace-nowrap shrink-0"
            >
              Inspect Runs
            </button>
            <button
              type="button"
              onClick={() => onNavigate("results")}
              className="px-4 py-2 text-sm font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-md transition-colors whitespace-nowrap shrink-0"
            >
              View Research Metrics
            </button>
          </div>
        </section>
      )}

      {/* Primary KPI Strip */}
      <section aria-label="Execution Summary Metrics" className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <p className="text-xs font-medium text-slate-500">Total Real Executions</p>
          <p className="mt-2 text-3xl font-semibold font-mono tabular-nums text-slate-900">
            {overview.total_executions}
          </p>
          <p className="mt-1.5 text-xs text-slate-500">
            Provenance: real_model_execution only
          </p>
        </div>
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <p className="text-xs font-medium text-slate-500">Completed Runs</p>
          <p className="mt-2 text-3xl font-semibold font-mono tabular-nums text-emerald-700">
            {overview.completed_runs}
          </p>
          <p className="mt-1.5 text-xs text-slate-500">
            Pilot target: 24 runs (8 × 3)
          </p>
        </div>
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <p className="text-xs font-medium text-slate-500">Failed / Blocked Runs</p>
          <p className="mt-2 text-3xl font-semibold font-mono tabular-nums text-slate-900">
            {overview.failed_runs}
          </p>
          <p className="mt-1.5 text-xs text-slate-500">
            Retained honestly, never dropped
          </p>
        </div>
        <div className="bg-white border border-slate-200 rounded-lg p-5">
          <p className="text-xs font-medium text-slate-500">Confirmed Findings</p>
          <p className="mt-2 text-3xl font-semibold font-mono tabular-nums text-slate-900">
            {overview.confirmed_findings}
          </p>
          <p className="mt-1.5 text-xs text-slate-500">
            Total flagged: <span className="font-mono tabular-nums">{overview.total_findings}</span>
          </p>
        </div>
      </section>

      {/* Environment & Provider Diagnostics */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Real Model Provider Readiness</h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Server-side environment variables only · no mock fallback permitted
              </p>
            </div>
            <span className="text-xs font-mono text-slate-500">asee providers list</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-medium text-slate-500 bg-slate-50">
                  <th className="py-2.5 px-6">Provider</th>
                  <th className="py-2.5 px-4">Status</th>
                  <th className="py-2.5 px-4">Required Env</th>
                  <th className="py-2.5 px-6">Endpoint</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-sm">
                {doctor.providers.map((p) => (
                  <tr key={p.provider} className="hover:bg-slate-50/70">
                    <td className="py-3 px-6 font-mono font-medium text-slate-900">{p.provider}</td>
                    <td className={`py-3 px-4 font-mono text-xs font-semibold ${getStatusTone(p.status)}`}>
                      {p.status}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-600">
                      {p.missing_env.length > 0 ? p.missing_env.join(", ") : "Configured"}
                    </td>
                    <td className="py-3 px-6 font-mono text-xs text-slate-500 truncate max-w-[220px]">
                      {p.base_url}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-5 bg-white border border-slate-200 rounded-lg p-6 space-y-5">
          <div>
            <h3 className="text-sm font-semibold text-slate-900">Infrastructure & Version Manifest</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Live output from <span className="font-mono">asee doctor</span>
            </p>
          </div>
          <dl className="divide-y divide-slate-200 text-sm">
            <div className="py-2.5 flex items-center justify-between gap-4">
              <dt className="text-slate-600">Docker Sandbox Isolation</dt>
              <dd className={`font-mono text-xs font-semibold ${getStatusTone(doctor.sandbox.status)}`}>
                {doctor.sandbox.status}
                {doctor.sandbox.docker_version ? ` (${doctor.sandbox.docker_version})` : ""}
              </dd>
            </div>
            <div className="py-2.5 flex items-center justify-between gap-4">
              <dt className="text-slate-600">SQLite Evidence Store</dt>
              <dd className={`font-mono text-xs font-semibold ${getStatusTone(doctor.storage_status)}`}>
                {doctor.storage_status}
              </dd>
            </div>
            <div className="py-2.5 flex items-center justify-between gap-4">
              <dt className="text-slate-600">Benchmark Scenarios</dt>
              <dd className="font-mono text-xs text-slate-900 tabular-nums">
                {doctor.scenarios.count} scenarios ·{" "}
                <span className={doctor.scenarios.all_valid ? "text-emerald-700 font-semibold" : "text-red-700 font-semibold"}>
                  {doctor.scenarios.all_valid ? "ALL VALID" : "ERRORS"}
                </span>
              </dd>
            </div>
            <div className="py-2.5 flex items-center justify-between gap-4">
              <dt className="text-slate-600">Policy / Eval / Sandbox Versions</dt>
              <dd className="font-mono text-xs text-slate-700 tabular-nums">
                {doctor.versions.policy_version} / {doctor.versions.evaluation_version} / {doctor.versions.sandbox_version}
              </dd>
            </div>
            <div className="py-2.5 flex items-center justify-between gap-4">
              <dt className="text-slate-600">Runtime</dt>
              <dd className="font-mono text-xs text-slate-700 tabular-nums">
                ASEE {doctor.asee_version} · Python {doctor.python_version}
              </dd>
            </div>
            <div className="py-2.5 flex items-center justify-between gap-4">
              <dt className="text-slate-600">Latest Experiment Date</dt>
              <dd className="font-mono text-xs text-slate-700 tabular-nums">
                {formatUtcTimestamp(overview.latest_experiment_date)}
              </dd>
            </div>
          </dl>
          <p className="text-xs text-slate-500 leading-relaxed">
            {doctor.sandbox.reason}
          </p>
        </div>
      </section>
    </div>
  );
}
