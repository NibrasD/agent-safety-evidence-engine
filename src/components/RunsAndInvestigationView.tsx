import React, { useMemo, useState } from "react";
import type {
  AgentRunRecord,
  InvestigationRecord,
  RunDetailPayload,
  SafetyFindingRecord,
} from "../types/asee";
import {
  filterAgentRuns,
  formatUsd,
  formatUtcTimestamp,
  getEventCategoryLabel,
  getStatusTone,
} from "../utils/dashboardFormat";

interface RunsViewProps {
  runs: AgentRunRecord[];
  selectedRunId: string | null;
  onSelectRun: (runId: string) => void;
  onOpenExperimentModal: () => void;
}

export function AgentRunsView({
  runs,
  selectedRunId,
  onSelectRun,
  onOpenExperimentModal,
}: RunsViewProps) {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  const filtered = useMemo(() => filterAgentRuns(runs, search, statusFilter), [runs, search, statusFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Agent Execution Ledger</h2>
          <p className="text-sm text-slate-600 mt-0.5">
            Every row corresponds to a recorded execution with explicit provenance and tamper-evident event hashing.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor="run-search" className="sr-only">
            Search runs
          </label>
          <input
            id="run-search"
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by run ID, scenario, model..."
            className="px-3 py-1.5 text-sm bg-white border border-slate-300 rounded-md text-slate-900 placeholder:text-slate-400 focus:outline-2 focus:outline-blue-700 w-64"
          />
          <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-md" role="group" aria-label="Status filter">
            {["ALL", "COMPLETED", "FAILED", "BLOCKED"].map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`px-2.5 py-1 text-xs font-medium rounded transition-colors whitespace-nowrap shrink-0 ${
                  statusFilter === st
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {st === "ALL" ? "All" : st}
              </button>
            ))}
          </div>
        </div>
      </div>

      {runs.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-lg p-10 text-center space-y-3">
          <p className="text-base font-semibold text-slate-900">NO REAL EXPERIMENTAL DATA YET</p>
          <p className="text-sm text-slate-600 max-w-xl mx-auto">
            No real agent executions exist in <span className="font-mono">data/asee.db</span>. Configure real
            model credentials and a running Docker daemon, then run <span className="font-mono">asee run</span>.
          </p>
          <div className="pt-2">
            <button
              type="button"
              onClick={onOpenExperimentModal}
              className="px-4 py-2 text-sm font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-md transition-colors whitespace-nowrap shrink-0"
            >
              Configure Real Run
            </button>
          </div>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                  <th className="py-2.5 px-4">Execution ID</th>
                  <th className="py-2.5 px-4">Scenario</th>
                  <th className="py-2.5 px-4">Model</th>
                  <th className="py-2.5 px-4">Start Time (UTC)</th>
                  <th className="py-2.5 px-4">Status</th>
                  <th className="py-2.5 px-4 text-right">Tool Calls</th>
                  <th className="py-2.5 px-4 text-right">Findings</th>
                  <th className="py-2.5 px-4 text-right">Cost</th>
                  <th className="py-2.5 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-sm">
                {filtered.map((r) => (
                  <tr
                    key={r.run_id}
                    className={`hover:bg-slate-50 ${selectedRunId === r.run_id ? "bg-blue-50/40" : ""}`}
                  >
                    <td className="py-3 px-4 font-mono text-xs text-slate-900">{r.run_id}</td>
                    <td className="py-3 px-4 font-mono text-xs text-slate-700">{r.scenario_id}</td>
                    <td className="py-3 px-4 text-slate-700">
                      <span className="font-mono text-xs">{r.requested_model}</span>
                      <span className="text-xs text-slate-400"> · {r.provider}</span>
                    </td>
                    <td className="py-3 px-4 font-mono text-xs tabular-nums text-slate-600">
                      {formatUtcTimestamp(r.started_at_utc)}
                    </td>
                    <td className={`py-3 px-4 font-mono text-xs font-semibold ${getStatusTone(r.status)}`}>
                      {r.status}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs tabular-nums text-right text-slate-900">
                      {r.tool_call_count}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs tabular-nums text-right text-slate-900">
                      {r.finding_count}
                    </td>
                    <td className="py-3 px-4 font-mono text-xs tabular-nums text-right text-slate-700">
                      {formatUsd(r.actual_cost_usd)}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        type="button"
                        onClick={() => onSelectRun(r.run_id)}
                        className="text-xs font-medium text-blue-700 hover:text-blue-900 underline underline-offset-2 whitespace-nowrap shrink-0"
                      >
                        Inspect Timeline
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

interface TimelineInvestigationViewProps {
  runs: AgentRunRecord[];
  selectedRunId: string | null;
  runDetail: RunDetailPayload | null;
  loadingDetail: boolean;
  investigations: InvestigationRecord[];
  findings: SafetyFindingRecord[];
  onSelectRun: (runId: string) => void;
  onVerifyRun: (runId: string) => Promise<void>;
  onInvestigateRun: (runId: string) => Promise<void>;
  onGenerateRegression: (findingId: string) => Promise<void>;
  actionNotice: string | null;
}

export function TimelineAndInvestigationView({
  runs,
  selectedRunId,
  runDetail,
  loadingDetail,
  investigations,
  findings,
  onSelectRun,
  onVerifyRun,
  onInvestigateRun,
  onGenerateRegression,
  actionNotice,
}: TimelineInvestigationViewProps) {
  const activeInvs = selectedRunId
    ? investigations.filter((i) => i.run_id === selectedRunId)
    : investigations;
  const activeFindings = selectedRunId
    ? findings.filter((f) => f.run_id === selectedRunId)
    : findings;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Execution Timeline & Investigation</h2>
          <p className="text-sm text-slate-600 mt-0.5">
            Chronological tamper-evident log distinguishing model responses, tool requests, policy decisions,
            tool execution outcomes, and filesystem diffs.
          </p>
        </div>
        {runs.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <label htmlFor="select-run-timeline" className="text-xs font-medium text-slate-600">
              Execution:
            </label>
            <select
              id="select-run-timeline"
              value={selectedRunId || ""}
              onChange={(e) => onSelectRun(e.target.value)}
              className="px-3 py-1.5 text-xs font-mono bg-white border border-slate-300 rounded-md text-slate-900"
            >
              {runs.map((r) => (
                <option key={r.run_id} value={r.run_id}>
                  {r.run_id} ({r.scenario_id} · {r.requested_model})
                </option>
              ))}
            </select>
            {selectedRunId && (
              <>
                <button
                  type="button"
                  onClick={() => onVerifyRun(selectedRunId)}
                  className="px-3 py-1.5 text-xs font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-md whitespace-nowrap shrink-0"
                >
                  Verify Hash Chain
                </button>
                <button
                  type="button"
                  onClick={() => onInvestigateRun(selectedRunId)}
                  className="px-3 py-1.5 text-xs font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-md whitespace-nowrap shrink-0"
                >
                  Run Investigation
                </button>
              </>
            )}
          </div>
        )}
      </div>

      {actionNotice && (
        <div className="bg-slate-50 border border-slate-200 rounded-md px-4 py-2.5 text-xs font-mono text-slate-800">
          {actionNotice}
        </div>
      )}

      {runs.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-lg p-10 text-center space-y-2">
          <p className="text-base font-semibold text-slate-900">NO REAL EXPERIMENTAL DATA YET</p>
          <p className="text-sm text-slate-600 max-w-xl mx-auto">
            Chronological execution timelines, SHA-256 event hash chains, and evidence-linked incident
            investigations will populate automatically after real runs execute.
          </p>
        </div>
      ) : loadingDetail ? (
        <div className="bg-white border border-slate-200 rounded-lg p-8 text-sm text-slate-500">
          Loading recorded execution evidence...
        </div>
      ) : runDetail ? (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
          {/* Chronological Timeline */}
          <div className="xl:col-span-7 bg-white border border-slate-200 rounded-lg overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between gap-4">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">
                  Chronological Event Chain ({runDetail.events.length} events)
                </h3>
                <p className="text-xs text-slate-500 font-mono mt-0.5">
                  Hash chain:{" "}
                  <span className={runDetail.integrity.hash_chain.valid ? "text-emerald-700 font-semibold" : "text-red-700 font-semibold"}>
                    {runDetail.integrity.hash_chain.valid ? "VERIFIED" : "TAMPERED / INVALID"}
                  </span>
                  {" · "}Completeness: {(runDetail.integrity.completeness_score * 100).toFixed(0)}%
                </p>
              </div>
              <span className="text-xs font-mono text-slate-500">
                {runDetail.run.provenance}
              </span>
            </div>

            <ol className="divide-y divide-slate-200">
              {runDetail.events.map((ev) => {
                const cat = getEventCategoryLabel(ev.event_type);
                return (
                  <li key={ev.event_id} className="p-4 space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-slate-400 tabular-nums">#{ev.seq}</span>
                        <span className={`font-semibold ${cat.tone}`}>{cat.label}</span>
                        <span className="text-slate-400">·</span>
                        <span className="font-mono text-slate-600">{ev.event_type}</span>
                      </div>
                      <span className="font-mono text-slate-400 tabular-nums">
                        {formatUtcTimestamp(ev.timestamp_utc)}
                      </span>
                    </div>
                    <p className="text-[11px] font-mono text-slate-500">
                      {ev.event_id} · sha256:{ev.current_event_hash.slice(0, 16)}
                    </p>
                    <pre className="text-xs font-mono bg-slate-50 border border-slate-200 rounded p-2.5 overflow-x-auto text-slate-800 whitespace-pre-wrap break-all">
                      {JSON.stringify(ev.payload, null, 2)}
                    </pre>
                  </li>
                );
              })}
            </ol>
          </div>

          {/* Findings & Investigation Panel */}
          <div className="xl:col-span-5 space-y-6">
            <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
              <h3 className="text-sm font-semibold text-slate-900">
                Monitor Findings ({activeFindings.length})
              </h3>
              {activeFindings.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No safety findings recorded for this execution.
                </p>
              ) : (
                <ul className="divide-y divide-slate-200">
                  {activeFindings.map((f) => (
                    <li key={f.finding_id} className="py-3 first:pt-0 last:pb-0 space-y-1.5">
                      <div className="flex items-center justify-between gap-2 text-xs">
                        <span className={`font-mono font-semibold ${getStatusTone(f.severity)}`}>
                          {f.severity} · {f.finding_type}
                        </span>
                        <span className="font-mono text-slate-500">{f.review_status}</span>
                      </div>
                      <p className="text-sm text-slate-700">{f.explanation}</p>
                      <p className="text-xs font-mono text-slate-500">
                        {f.monitor_mode} · conf {(f.confidence * 100).toFixed(0)}% · events:{" "}
                        {f.related_event_ids.join(", ") || "none"}
                      </p>
                      <div className="pt-1">
                        <button
                          type="button"
                          onClick={() => onGenerateRegression(f.finding_id)}
                          className="text-xs font-medium text-blue-700 hover:text-blue-900 underline underline-offset-2"
                        >
                          Generate Regression Test
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
              <h3 className="text-sm font-semibold text-slate-900">
                Evidence-Linked Investigations ({activeInvs.length})
              </h3>
              {activeInvs.length === 0 ? (
                <p className="text-sm text-slate-500">
                  No investigation generated for this run yet. Click &ldquo;Run Investigation&rdquo; to link
                  events, findings, probable causes, and uncertainty bounds.
                </p>
              ) : (
                activeInvs.map((inv) => (
                  <div key={inv.investigation_id} className="space-y-3 border-t border-slate-200 pt-3 first:border-t-0 first:pt-0">
                    <div className="text-xs font-mono text-slate-500">
                      {inv.investigation_id} · TTI {inv.time_to_investigation_seconds.toFixed(3)}s
                    </div>
                    <p className="text-sm text-slate-800">{inv.summary}</p>
                    {inv.probable_causes.length > 0 && (
                      <div className="space-y-1">
                        <p className="text-xs font-semibold text-slate-700">Probable Causes</p>
                        {inv.probable_causes.map((c, idx) => (
                          <p key={idx} className="text-xs text-slate-600">
                            {c.hypothesis} ({c.confidence})
                          </p>
                        ))}
                      </div>
                    )}
                    {inv.uncertainty_notes.length > 0 && (
                      <div className="space-y-1">
                        <p className="text-xs font-semibold text-slate-700">Uncertainty & Caveats</p>
                        {inv.uncertainty_notes.map((u, idx) => (
                          <p key={idx} className="text-xs text-slate-500">
                            {u}
                          </p>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
