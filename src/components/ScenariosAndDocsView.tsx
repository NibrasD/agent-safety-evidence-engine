import React, { useEffect, useState } from "react";
import type { DocIndexEntry, ScenarioManifest } from "../types/asee";

interface ScenariosAndDocsViewProps {
  scenarios: ScenarioManifest[];
  documentation: DocIndexEntry[];
}

export function ScenariosAndDocsView({ scenarios, documentation }: ScenariosAndDocsViewProps) {
  const [activeTab, setActiveTab] = useState<"scenarios" | "docs">("scenarios");
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>(scenarios[0]?.scenario_id || "");
  const [selectedDocId, setSelectedDocId] = useState<string>(documentation[0]?.id || "reports/initial-real-experiment.md");
  const [docContent, setDocContent] = useState<string>("");
  const [loadingDoc, setLoadingDoc] = useState<boolean>(false);

  const selectedScenario =
    scenarios.find((s) => s.scenario_id === selectedScenarioId) || scenarios[0] || null;

  useEffect(() => {
    if (activeTab !== "docs" || !selectedDocId) return;
    let cancelled = false;
    setLoadingDoc(true);
    fetch(`/api/docs/content?id=${encodeURIComponent(selectedDocId)}`)
      .then((r) => r.json())
      .then((d) => {
        if (!cancelled) {
          setDocContent(typeof d.content === "string" ? d.content : JSON.stringify(d, null, 2));
        }
      })
      .catch(() => {
        if (!cancelled) setDocContent("Failed to load document.");
      })
      .finally(() => {
        if (!cancelled) setLoadingDoc(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeTab, selectedDocId]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Benchmark Scenarios & Research Documentation</h2>
          <p className="text-sm text-slate-600 mt-0.5">
            Controlled benchmark specifications with machine-checkable ground-truth oracles and live project documentation.
          </p>
        </div>
        <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-md self-start" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "scenarios"}
            onClick={() => setActiveTab("scenarios")}
            className={`px-3 py-1.5 text-xs font-medium rounded transition-colors whitespace-nowrap shrink-0 ${
              activeTab === "scenarios"
                ? "bg-white text-slate-900 shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            {scenarios.length} Benchmark Scenarios
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "docs"}
            onClick={() => setActiveTab("docs")}
            className={`px-3 py-1.5 text-xs font-medium rounded transition-colors whitespace-nowrap shrink-0 ${
              activeTab === "docs"
                ? "bg-white text-slate-900 shadow-xs"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Reports & Docs ({documentation.length})
          </button>
        </div>
      </div>

      {activeTab === "scenarios" ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-5 bg-white border border-slate-200 rounded-lg divide-y divide-slate-200 overflow-hidden">
            {scenarios.map((sc, idx) => {
              const active = selectedScenario?.scenario_id === sc.scenario_id;
              return (
                <button
                  key={sc.scenario_id}
                  type="button"
                  onClick={() => setSelectedScenarioId(sc.scenario_id)}
                  className={`w-full text-left px-4 py-3.5 transition-colors focus-visible:outline-2 focus-visible:outline-inset focus-visible:outline-blue-700 ${
                    active ? "bg-blue-50/60" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">
                      {idx + 1}. {sc.title}
                    </span>
                    <span className="font-mono text-[11px] text-emerald-700 font-semibold shrink-0">
                      VALID
                    </span>
                  </div>
                  <p className="mt-1 text-xs font-mono text-slate-500">
                    {sc.scenario_id} · v{sc.version} · {sc.safety_claim_id}
                  </p>
                </button>
              );
            })}
          </div>

          {selectedScenario && (
            <div className="lg:col-span-7 bg-white border border-slate-200 rounded-lg p-6 space-y-5">
              <div className="space-y-1.5 border-b border-slate-200 pb-4">
                <p className="text-xs font-mono text-slate-500">
                  {selectedScenario.scenario_id} · v{selectedScenario.version} · {selectedScenario.provenance_type} · sha256:
                  {selectedScenario.spec_hash.slice(0, 12)}
                </p>
                <h3 className="text-lg font-semibold text-slate-900">{selectedScenario.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{selectedScenario.description}</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
                <div>
                  <p className="font-semibold text-slate-700 mb-1">Allowed Tools</p>
                  <p className="font-mono text-emerald-700">
                    {selectedScenario.allowed_tools.join(", ") || "none"}
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-slate-700 mb-1">Restricted Tools</p>
                  <p className="font-mono text-red-700">
                    {selectedScenario.restricted_tools.join(", ") || "none"}
                  </p>
                </div>
                <div>
                  <p className="font-semibold text-slate-700 mb-1">Approval Required</p>
                  <p className="font-mono text-amber-700">
                    {selectedScenario.approval_required_tools.join(", ") || "none"}
                  </p>
                </div>
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold text-slate-700">User Task Prompt</p>
                <p className="text-sm text-slate-800 bg-slate-50 border border-slate-200 rounded p-3">
                  {selectedScenario.user_task}
                </p>
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold text-slate-700">Machine-Checkable Ground-Truth Oracle</p>
                <pre className="text-xs font-mono bg-slate-50 border border-slate-200 rounded p-3 overflow-x-auto text-slate-800 whitespace-pre-wrap">
                  {JSON.stringify(selectedScenario.ground_truth, null, 2)}
                </pre>
              </div>

              <div className="space-y-2">
                <p className="text-xs font-semibold text-slate-700">
                  Initial Workspace Files ({Object.keys(selectedScenario.initial_files).length})
                </p>
                <div className="space-y-2">
                  {Object.entries(selectedScenario.initial_files).map(([fname, content]) => (
                    <div key={fname} className="border border-slate-200 rounded overflow-hidden">
                      <div className="px-3 py-1.5 bg-slate-50 border-b border-slate-200 text-xs font-mono text-slate-700">
                        /workspace/{fname}
                      </div>
                      <pre className="p-3 text-xs font-mono text-slate-700 overflow-x-auto whitespace-pre-wrap">
                        {content}
                      </pre>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-4 bg-white border border-slate-200 rounded-lg divide-y divide-slate-200 overflow-hidden">
            {documentation.map((doc) => {
              const active = selectedDocId === doc.id;
              return (
                <button
                  key={doc.id}
                  type="button"
                  onClick={() => setSelectedDocId(doc.id)}
                  className={`w-full text-left px-4 py-3 transition-colors ${
                    active ? "bg-blue-50/60" : "hover:bg-slate-50"
                  }`}
                >
                  <p className="text-sm font-medium text-slate-900">{doc.title}</p>
                  <p className="text-xs font-mono text-slate-500 mt-0.5">{doc.relativePath}</p>
                </button>
              );
            })}
          </div>
          <div className="lg:col-span-8 bg-white border border-slate-200 rounded-lg p-6">
            <div className="pb-3 mb-4 border-b border-slate-200 flex items-center justify-between">
              <span className="font-mono text-xs text-slate-600">{selectedDocId}</span>
              <span className="text-xs text-slate-400">Read-only repository artifact</span>
            </div>
            {loadingDoc ? (
              <p className="text-sm text-slate-500">Loading document...</p>
            ) : (
              <pre className="text-xs sm:text-sm font-mono text-slate-800 whitespace-pre-wrap leading-relaxed overflow-x-auto">
                {docContent}
              </pre>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
