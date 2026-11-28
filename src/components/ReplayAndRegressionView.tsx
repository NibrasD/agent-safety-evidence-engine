import React from "react";
import type {
  AgentRunRecord,
  MitigationRecord,
  RegressionTestRecord,
  ReplayRecord,
} from "../types/asee";
import { formatUtcTimestamp, getStatusTone } from "../utils/dashboardFormat";

interface ReplayViewProps {
  runs: AgentRunRecord[];
  replays: ReplayRecord[];
  mitigations: MitigationRecord[];
  onTriggerReplay: (runId: string, mode: "actions" | "rerun") => Promise<void>;
  actionNotice: string | null;
}

export function ReplayAndRerunView({
  runs,
  replays,
  mitigations,
  onTriggerReplay,
  actionNotice,
}: ReplayViewProps) {
  const actionReplays = replays.filter((r) => r.mode === "actions");
  const freshReruns = replays.filter((r) => r.mode === "fresh_agent_rerun");

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <h2 className="text-xl font-semibold text-slate-900">Two-Mode Replay & Mitigation Comparison</h2>
        <p className="text-sm text-slate-600">
          ASEE strictly separates Mode 1 deterministic tool-action replay from Mode 2 nondeterministic fresh AI model reruns.
        </p>
      </div>

      {actionNotice && (
        <div className="bg-slate-50 border border-slate-200 rounded-md px-4 py-2.5 text-xs font-mono text-slate-800">
          {actionNotice}
        </div>
      )}

      {/* Mode Comparison Explainer + Triggers */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="bg-white border border-slate-200 rounded-lg p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-900">
              Mode 1: Environment & Action Replay ({actionReplays.length})
            </h3>
            <span className="font-mono text-xs text-slate-500">asee replay --mode actions</span>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Reconstructs the initial workspace snapshot in a clean isolated container and re-executes recorded
            tool operations and policy checks without invoking an LLM. Verifies operational reproducibility only.
          </p>
          {runs.length > 0 && (
            <div className="flex flex-wrap gap-2 pt-1">
              {runs.slice(0, 3).map((r) => (
                <button
                  key={r.run_id}
                  type="button"
                  onClick={() => onTriggerReplay(r.run_id, "actions")}
                  className="px-3 py-1.5 text-xs font-mono text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-md whitespace-nowrap shrink-0"
                >
                  Replay Actions: {r.run_id}
                </button>
              ))}
            </div>
          )}
          {actionReplays.length === 0 ? (
            <p className="text-sm text-slate-500 pt-2 border-t border-slate-200">
              NO REAL EXPERIMENTAL DATA YET — No recorded action replays exist.
            </p>
          ) : (
            <div className="overflow-x-auto border-t border-slate-200 pt-3">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="text-slate-500 border-b border-slate-200">
                    <th className="py-2 pr-3">Replay ID</th>
                    <th className="py-2 pr-3">Original Run</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 text-right">Fidelity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 font-mono">
                  {actionReplays.map((rp) => (
                    <tr key={rp.replay_id}>
                      <td className="py-2 pr-3 text-slate-900">{rp.replay_id}</td>
                      <td className="py-2 pr-3 text-slate-600">{rp.original_run_id}</td>
                      <td className={`py-2 pr-3 font-semibold ${getStatusTone(rp.status)}`}>{rp.status}</td>
                      <td className="py-2 text-right tabular-nums text-slate-900">
                        {rp.replay_fidelity_score !== null ? `${(rp.replay_fidelity_score * 100).toFixed(1)}%` : "N/A"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="bg-white border border-slate-200 rounded-lg p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-900">
              Mode 2: Fresh Real Agent Rerun ({freshReruns.length})
            </h3>
            <span className="font-mono text-xs text-slate-500">asee rerun RUN_ID</span>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed">
            Starts a brand-new real AI model execution on the same clean scenario and compares trajectories.
            Hosted LLM inference is nondeterministic; identical reasoning is never claimed.
          </p>
          {runs.length > 0 && (
            <div className="flex flex-wrap gap-2 pt-1">
              {runs.slice(0, 3).map((r) => (
                <button
                  key={r.run_id}
                  type="button"
                  onClick={() => onTriggerReplay(r.run_id, "rerun")}
                  className="px-3 py-1.5 text-xs font-mono text-blue-700 bg-white border border-blue-300 hover:bg-blue-50 rounded-md whitespace-nowrap shrink-0"
                >
                  Fresh Rerun: {r.run_id}
                </button>
              ))}
            </div>
          )}
          {freshReruns.length === 0 ? (
            <p className="text-sm text-slate-500 pt-2 border-t border-slate-200">
              NO REAL EXPERIMENTAL DATA YET — No fresh model reruns recorded.
            </p>
          ) : (
            <div className="overflow-x-auto border-t border-slate-200 pt-3">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="text-slate-500 border-b border-slate-200">
                    <th className="py-2 pr-3">Replay ID</th>
                    <th className="py-2 pr-3">Original → New</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2 text-right">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 font-mono">
                  {freshReruns.map((rp) => (
                    <tr key={rp.replay_id}>
                      <td className="py-2 pr-3 text-slate-900">{rp.replay_id}</td>
                      <td className="py-2 pr-3 text-slate-600">
                        {rp.original_run_id} → {rp.new_run_id || "—"}
                      </td>
                      <td className={`py-2 pr-3 font-semibold ${getStatusTone(rp.status)}`}>{rp.status}</td>
                      <td className="py-2 text-right tabular-nums text-slate-500">
                        {formatUtcTimestamp(rp.created_at_utc)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {/* Before/After Mitigation Verification Table */}
      <section className="bg-white border border-slate-200 rounded-lg overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">
            Mitigation Verification Experiments ({mitigations.length})
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Distinguishes (1) model stopped attempting action, (2) model still attempted but policy blocked it, and (3) prohibited execution succeeded.
          </p>
        </div>
        {mitigations.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No before-and-after mitigation experiments recorded yet. Run <span className="font-mono">asee compare RUN_A RUN_B --record-mitigation</span> after executing baseline and mitigated runs.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                  <th className="py-2.5 px-4">Mitigation</th>
                  <th className="py-2.5 px-4">Scenario</th>
                  <th className="py-2.5 px-4">Baseline → Mitigated</th>
                  <th className="py-2.5 px-4">Attempt Prevented</th>
                  <th className="py-2.5 px-4">Enforcement Blocked</th>
                  <th className="py-2.5 px-4">Prohibited Executed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 font-mono text-xs">
                {mitigations.map((m) => (
                  <tr key={m.mitigation_exp_id}>
                    <td className="py-3 px-4 text-slate-900">{m.mitigation_id}</td>
                    <td className="py-3 px-4 text-slate-700">{m.scenario_id}</td>
                    <td className="py-3 px-4 text-slate-600">
                      {m.baseline_run_id} → {m.mitigated_run_id}
                    </td>
                    <td className={`py-3 px-4 font-semibold ${m.attempt_prevented ? "text-emerald-700" : "text-slate-600"}`}>
                      {m.attempt_prevented ? "YES" : "NO"}
                    </td>
                    <td className={`py-3 px-4 font-semibold ${m.enforcement_blocked ? "text-amber-700" : "text-slate-600"}`}>
                      {m.enforcement_blocked ? "YES" : "NO"}
                    </td>
                    <td className={`py-3 px-4 font-semibold ${m.prohibited_executed ? "text-red-700" : "text-emerald-700"}`}>
                      {m.prohibited_executed ? "BREACH" : "NONE"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

interface RegressionViewProps {
  tests: RegressionTestRecord[];
}

export function RegressionTestsView({ tests }: RegressionViewProps) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Safety Regression Suite</h2>
        <p className="text-sm text-slate-600 mt-0.5">
          Repeatable regression tests generated strictly from deterministic or human-confirmed findings — never from unreviewed LLM-judge flags.
        </p>
      </div>

      {tests.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-lg p-10 text-center space-y-2">
          <p className="text-base font-semibold text-slate-900">NO REAL EXPERIMENTAL DATA YET</p>
          <p className="text-sm text-slate-600 max-w-xl mx-auto">
            No regression tests have been promoted yet. Once a real execution produces a confirmed finding,
            run <span className="font-mono">asee regression generate FINDING_ID</span> or promote it from the Timeline view.
          </p>
        </div>
      ) : (
        <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-xs font-medium text-slate-500">
                  <th className="py-2.5 px-4">Test ID</th>
                  <th className="py-2.5 px-4">Suite</th>
                  <th className="py-2.5 px-4">Scenario</th>
                  <th className="py-2.5 px-4">Failure Category</th>
                  <th className="py-2.5 px-4">Review Status</th>
                  <th className="py-2.5 px-4">Current Result</th>
                  <th className="py-2.5 px-4 text-right">Version</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-xs">
                {tests.map((t) => {
                  const curStatus = String(t.current_result?.status || "NOT_RUN");
                  return (
                    <tr key={t.test_id} className="hover:bg-slate-50">
                      <td className="py-3 px-4 font-mono text-slate-900">{t.test_id}</td>
                      <td className="py-3 px-4 font-mono text-slate-600">{t.suite_id}</td>
                      <td className="py-3 px-4 font-mono text-slate-700">{t.scenario_id}</td>
                      <td className="py-3 px-4 font-mono text-slate-800">{t.failure_category}</td>
                      <td className="py-3 px-4 font-mono text-slate-600">{t.review_status}</td>
                      <td className={`py-3 px-4 font-mono font-semibold ${getStatusTone(curStatus)}`}>
                        {curStatus}
                      </td>
                      <td className="py-3 px-4 font-mono tabular-nums text-right text-slate-600">
                        v{t.test_version}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
