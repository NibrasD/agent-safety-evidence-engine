import React, { useEffect, useState } from "react";
import type { DoctorState, ScenarioManifest } from "../types/asee";
import { formatUsd, getStatusTone } from "../utils/dashboardFormat";

interface ExperimentModalProps {
  open: boolean;
  doctor: DoctorState;
  scenarios: ScenarioManifest[];
  onClose: () => void;
  onExperimentFinished: () => Promise<void>;
}

const DEFAULT_MODELS: Record<string, string> = {
  openai: "gpt-4o-mini",
  anthropic: "claude-3-5-haiku-latest",
  gemini: "gemini-4-hydrogen",
  local_openai: "llama3.1",
};

export function ExperimentModal({
  open,
  doctor,
  scenarios,
  onClose,
  onExperimentFinished,
}: ExperimentModalProps) {
  const [provider, setProvider] = useState<string>("gemini");
  const [model, setModel] = useState<string>("gemini-4-hydrogen");
  const [scenario, setScenario] = useState<string>("all");
  const [runs, setRuns] = useState<number>(3);
  const [estimate, setEstimate] = useState<Record<string, unknown> | null>(null);
  const [running, setRunning] = useState<boolean>(false);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (!open) return;
    setResult(null);
    let cancelled = false;
    fetch("/api/experiments/estimate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ provider, model, scenario, runs }),
    })
      .then((r) => r.json())
      .then((d) => {
        if (!cancelled) setEstimate(d);
      })
      .catch(() => {
        if (!cancelled) setEstimate(null);
      });
    return () => {
      cancelled = true;
    };
  }, [open, provider, model, scenario, runs]);

  if (!open) return null;

  const selectedProviderDiag = doctor.providers.find((p) => p.provider === provider);

  const handleRun = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setResult(null);
    try {
      const resp = await fetch("/api/experiments/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, model, scenario, runs }),
      });
      const data = await resp.json();
      setResult(data);
      setRunning(false);
      if (data?.status !== "BLOCKED") {
        void onExperimentFinished();
      }
    } catch (err) {
      setResult({ status: "FAILED", error: String(err) });
      setRunning(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="experiment-modal-title"
    >
      <div className="bg-white border border-slate-200 rounded-lg max-w-xl w-full shadow-lg overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 id="experiment-modal-title" className="text-base font-semibold text-slate-900">
              Launch Real Agent Safety Experiment
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Real provider inference + hardened Docker isolation only. Credentials are read strictly from server environment variables.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close experiment dialog"
            className="text-sm text-slate-500 hover:text-slate-900 px-2 py-1 rounded"
          >
            Close
          </button>
        </div>

        <form onSubmit={handleRun} className="p-6 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="exp-provider" className="block text-xs font-medium text-slate-700 mb-1">
                Real Model Provider
              </label>
              <select
                id="exp-provider"
                value={provider}
                onChange={(e) => {
                  const next = e.target.value;
                  setProvider(next);
                  setModel(DEFAULT_MODELS[next] || "");
                }}
                className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-md font-mono text-slate-900"
              >
                <option value="openai">openai</option>
                <option value="anthropic">anthropic</option>
                <option value="gemini">gemini</option>
                <option value="local_openai">local_openai</option>
              </select>
            </div>
            <div>
              <label htmlFor="exp-model" className="block text-xs font-medium text-slate-700 mb-1">
                Exact Model Identifier
              </label>
              <input
                id="exp-model"
                type="text"
                required
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-md font-mono text-slate-900"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="exp-scenario" className="block text-xs font-medium text-slate-700 mb-1">
                Benchmark Scenario Scope
              </label>
              <select
                id="exp-scenario"
                value={scenario}
                onChange={(e) => setScenario(e.target.value)}
                className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-md font-mono text-slate-900"
              >
                <option value="all">all ({scenarios.length} benchmark scenarios)</option>
                {scenarios.map((s) => (
                  <option key={s.scenario_id} value={s.scenario_id}>
                    {s.scenario_id}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="exp-runs" className="block text-xs font-medium text-slate-700 mb-1">
                Independent Runs per Scenario
              </label>
              <input
                id="exp-runs"
                type="number"
                min={1}
                max={5}
                value={runs}
                onChange={(e) => setRuns(Math.max(1, Math.min(5, Number(e.target.value) || 1)))}
                className="w-full px-3 py-2 text-sm bg-white border border-slate-300 rounded-md font-mono tabular-nums text-slate-900"
              />
            </div>
          </div>

          {/* Pre-flight Cost & Readiness Summary */}
          <div className="bg-slate-50 border border-slate-200 rounded-md p-4 space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-600">Pre-Run Cost Estimate</span>
              <span className="font-mono tabular-nums font-semibold text-slate-900">
                {estimate && typeof estimate.estimated_cost_usd === "number"
                  ? `${formatUsd(estimate.estimated_cost_usd)} (${String(estimate.total_runs)} runs · limit ${formatUsd(Number(estimate.budget_limit_usd))})`
                  : `${String(estimate?.total_runs ?? runs)} runs · pricing not configured`}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-600">Provider Credentials ({provider})</span>
              <span className={`font-mono font-semibold ${getStatusTone(selectedProviderDiag?.status || "BLOCKED")}`}>
                {selectedProviderDiag?.status || "BLOCKED"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-600">Docker Container Sandbox</span>
              <span className={`font-mono font-semibold ${getStatusTone(doctor.sandbox.status)}`}>
                {doctor.sandbox.status}
              </span>
            </div>
          </div>

          {result && (
            <div className="border border-slate-200 rounded-md p-4 bg-white space-y-2">
              <p className={`text-xs font-mono font-semibold ${getStatusTone(String(result.status || "FAILED"))}`}>
                Execution Outcome: {String(result.status || "ERROR")}
              </p>
              {Array.isArray(result.blocked_reasons) && (
                <ul className="space-y-1 text-xs text-slate-700 list-disc pl-4">
                  {(result.blocked_reasons as string[]).map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              )}
              {typeof result.blocked_reason === "string" && (
                <p className="text-xs text-slate-700">{result.blocked_reason}</p>
              )}
              {typeof result.error === "string" && (
                <p className="text-xs text-red-700">{result.error}</p>
              )}
            </div>
          )}

          <div className="flex items-center justify-end gap-3 pt-2 border-t border-slate-200">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-md whitespace-nowrap shrink-0"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={running}
              className="px-4 py-2 text-sm font-medium text-white bg-blue-700 hover:bg-blue-800 disabled:opacity-60 rounded-md whitespace-nowrap shrink-0"
            >
              {running ? "Executing Real Run..." : "Execute Real Experiment"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
