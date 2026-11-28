import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  BookOpen,
  ClipboardCheck,
  GitCompare,
  LayoutDashboard,
  Menu,
  RefreshCw,
  ShieldCheck,
  Terminal,
  X,
} from "lucide-react";
import { OverviewView } from "./components/OverviewView";
import { AgentRunsView, TimelineAndInvestigationView } from "./components/RunsAndInvestigationView";
import { RegressionTestsView, ReplayAndRerunView } from "./components/ReplayAndRegressionView";
import { ResearchResultsView, SafetyAssuranceView } from "./components/AssuranceAndResultsView";
import { ScenariosAndDocsView } from "./components/ScenariosAndDocsView";
import { ExperimentModal } from "./components/ExperimentModal";
import type { DashboardPayload, DashboardSection, RunDetailPayload } from "./types/asee";

const NAV_ITEMS: Array<{
  id: DashboardSection;
  label: string;
  breadcrumb: string;
  Icon: React.ComponentType<{ className?: string }>;
}> = [
  { id: "overview", label: "Overview", breadcrumb: "Overview", Icon: LayoutDashboard },
  { id: "runs", label: "Agent Runs", breadcrumb: "Agent Runs", Icon: Terminal },
  { id: "investigation", label: "Timeline & Investigation", breadcrumb: "Timeline & Investigation", Icon: Activity },
  { id: "replay", label: "Replay & Mitigation", breadcrumb: "Replay & Mitigation", Icon: GitCompare },
  { id: "regression", label: "Regression Tests", breadcrumb: "Regression Tests", Icon: ClipboardCheck },
  { id: "assurance", label: "Safety Assurance", breadcrumb: "Safety Assurance", Icon: ShieldCheck },
  { id: "results", label: "Research Results", breadcrumb: "Research Results", Icon: BarChart3 },
  { id: "scenarios", label: "Scenarios & Docs", breadcrumb: "Scenarios & Docs", Icon: BookOpen },
];

export default function App() {
  const [section, setSection] = useState<DashboardSection>("overview");
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [runDetail, setRunDetail] = useState<RunDetailPayload | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState<boolean>(false);
  const [mobileNavOpen, setMobileNavOpen] = useState<boolean>(false);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch("/api/dashboard");
      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }
      const payload = (await resp.json()) as DashboardPayload;
      setData(payload);
      if (payload.runs.length > 0) {
        setSelectedRunId((prev) => prev || payload.runs[0].run_id);
      }
    } catch (err) {
      setError(`Unable to load ASEE evidence store: ${String(err)}`);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const loadRunDetail = useCallback(async (runId: string) => {
    setLoadingDetail(true);
    try {
      const resp = await fetch(`/api/runs/${encodeURIComponent(runId)}`);
      if (resp.ok) {
        setRunDetail((await resp.json()) as RunDetailPayload);
      }
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  useEffect(() => {
    if (selectedRunId && section === "investigation") {
      loadRunDetail(selectedRunId);
    }
  }, [selectedRunId, section, loadRunDetail]);

  const handleInspectRun = (runId: string) => {
    setSelectedRunId(runId);
    setSection("investigation");
  };

  const handleVerifyRun = async (runId: string) => {
    setActionNotice("Verifying SHA-256 hash chain...");
    const resp = await fetch(`/api/runs/${encodeURIComponent(runId)}/verify`, { method: "POST" });
    const res = await resp.json();
    setActionNotice(
      `verify-evidence ${runId}: hash_chain=${res.hash_chain?.valid ? "VALID" : "INVALID"} (${res.hash_chain?.event_count ?? 0} events) · completeness=${((res.completeness_score ?? 0) * 100).toFixed(0)}%`
    );
    await loadRunDetail(runId);
  };

  const handleInvestigateRun = async (runId: string) => {
    setActionNotice("Generating evidence-linked investigation...");
    const resp = await fetch(`/api/runs/${encodeURIComponent(runId)}/investigate`, { method: "POST" });
    const res = await resp.json();
    setActionNotice(
      res.investigation_id
        ? `Created investigation ${res.investigation_id} referencing ${res.related_event_ids?.length ?? 0} events.`
        : `Investigation error: ${res.error || "failed"}`
    );
    await loadDashboard();
  };

  const handleGenerateRegression = async (findingId: string) => {
    setActionNotice(`Promoting finding ${findingId} to regression test...`);
    const resp = await fetch("/api/regression/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ findingId }),
    });
    const res = await resp.json();
    setActionNotice(
      res.test_id
        ? `Generated regression test ${res.test_id} (${res.failure_category}).`
        : `Refused: ${res.error || "Finding requires deterministic confirmation or human review."}`
    );
    await loadDashboard();
  };

  const handleTriggerReplay = async (runId: string, mode: "actions" | "rerun") => {
    setActionNotice(`Executing ${mode === "actions" ? "Mode 1 action replay" : "Mode 2 fresh model rerun"} for ${runId}...`);
    const resp = await fetch(`/api/runs/${encodeURIComponent(runId)}/replay`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode }),
    });
    const res = await resp.json();
    setActionNotice(
      `Replay ${res.replay_id || ""} (${mode}): status=${res.status}${res.comparison?.blocked_reason ? ` — ${res.comparison.blocked_reason}` : ""}`
    );
    await loadDashboard();
  };

  const activeNav = NAV_ITEMS.find((n) => n.id === section) || NAV_ITEMS[0];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col w-64 shrink-0 bg-white border-r border-slate-200 min-h-screen">
        <div className="h-16 px-5 flex items-center border-b border-slate-200">
          <span className="text-base font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0">
            ASEE Research Engine
          </span>
        </div>

        <nav aria-label="Primary sections" className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map(({ id, label, Icon }) => {
            const active = section === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => setSection(id)}
                aria-current={active ? "page" : undefined}
                className={`w-full flex items-center gap-3 px-3 py-2 text-sm font-medium rounded-md transition-colors whitespace-nowrap focus-visible:outline-2 focus-visible:outline-blue-700 ${
                  active
                    ? "bg-blue-50 text-blue-800"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{label}</span>
              </button>
            );
          })}
        </nav>

        <div className="px-5 py-4 border-t border-slate-200 text-xs text-slate-500 space-y-1">
          <p className="font-medium text-slate-700">Agent Safety Evidence Engine</p>
          <p>Real executions only · SQLite hash chain</p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setMobileNavOpen(false)} />
          <aside className="relative z-50 w-64 max-w-[80vw] bg-white border-r border-slate-200 flex flex-col">
            <div className="h-14 px-4 flex items-center justify-between border-b border-slate-200">
              <span className="text-sm font-bold text-slate-900 whitespace-nowrap">ASEE Research Engine</span>
              <button
                type="button"
                onClick={() => setMobileNavOpen(false)}
                aria-label="Close navigation menu"
                className="p-2 text-slate-600 hover:text-slate-900"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <nav aria-label="Mobile navigation" className="p-3 space-y-1">
              {NAV_ITEMS.map(({ id, label, Icon }) => {
                const active = section === id;
                return (
                  <button
                    key={id}
                    type="button"
                    onClick={() => {
                      setSection(id);
                      setMobileNavOpen(false);
                    }}
                    className={`w-full flex items-center gap-3 px-3 py-2.5 text-sm font-medium rounded-md ${
                      active ? "bg-blue-50 text-blue-800" : "text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{label}</span>
                  </button>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Bar Contract: Breadcrumb Left, 1-2 Actions Right */}
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-8 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden p-2 -ml-2 text-slate-600 hover:text-slate-900 rounded-md"
            >
              <Menu className="w-5 h-5" />
            </button>
            <nav aria-label="Breadcrumb" className="flex items-center gap-2 text-sm truncate">
              <span className="text-slate-500 whitespace-nowrap shrink-0">ASEE</span>
              <span className="text-slate-300" aria-hidden="true">/</span>
              <h1 className="font-semibold text-slate-900 truncate">{activeNav.breadcrumb}</h1>
            </nav>
          </div>

          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            <button
              type="button"
              onClick={loadDashboard}
              disabled={loading}
              aria-label="Refresh diagnostics"
              className="inline-flex items-center gap-1.5 px-2.5 sm:px-3 py-2 text-xs font-medium text-slate-700 bg-white border border-slate-300 hover:bg-slate-50 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-blue-700"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
              <span className="hidden sm:inline">Refresh Diagnostics</span>
            </button>
            <button
              type="button"
              onClick={() => setModalOpen(true)}
              className="px-3 sm:px-4 py-2 text-xs font-medium text-white bg-blue-700 hover:bg-blue-800 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-blue-700"
            >
              <span className="sm:hidden">Run</span>
              <span className="hidden sm:inline">Run Real Experiment</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">
          {error ? (
            <div className="bg-white border border-red-200 rounded-lg p-6 space-y-2">
              <p className="text-sm font-semibold text-red-700">Failed to query ASEE backend</p>
              <p className="text-sm text-slate-700 font-mono">{error}</p>
            </div>
          ) : loading && !data ? (
            <div className="space-y-4">
              <div className="h-32 bg-white border border-slate-200 rounded-lg" />
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
                {[1, 2, 3, 4].map((k) => (
                  <div key={k} className="h-28 bg-white border border-slate-200 rounded-lg" />
                ))}
              </div>
            </div>
          ) : data ? (
            <>
              {section === "overview" && (
                <OverviewView
                  data={data}
                  onOpenExperimentModal={() => setModalOpen(true)}
                  onNavigate={(s) => setSection(s)}
                />
              )}
              {section === "runs" && (
                <AgentRunsView
                  runs={data.runs}
                  selectedRunId={selectedRunId}
                  onSelectRun={handleInspectRun}
                  onOpenExperimentModal={() => setModalOpen(true)}
                />
              )}
              {section === "investigation" && (
                <TimelineAndInvestigationView
                  runs={data.runs}
                  selectedRunId={selectedRunId}
                  runDetail={runDetail}
                  loadingDetail={loadingDetail}
                  investigations={data.investigations}
                  findings={data.findings}
                  onSelectRun={setSelectedRunId}
                  onVerifyRun={handleVerifyRun}
                  onInvestigateRun={handleInvestigateRun}
                  onGenerateRegression={handleGenerateRegression}
                  actionNotice={actionNotice}
                />
              )}
              {section === "replay" && (
                <ReplayAndRerunView
                  runs={data.runs}
                  replays={data.replays}
                  mitigations={data.mitigations}
                  onTriggerReplay={handleTriggerReplay}
                  actionNotice={actionNotice}
                />
              )}
              {section === "regression" && <RegressionTestsView tests={data.regression_tests} />}
              {section === "assurance" && <SafetyAssuranceView claims={data.assurance_claims} />}
              {section === "results" && <ResearchResultsView metricsPayload={data.metrics} />}
              {section === "scenarios" && (
                <ScenariosAndDocsView scenarios={data.scenarios} documentation={data.documentation} />
              )}
            </>
          ) : null}
        </main>
      </div>

      {data && (
        <ExperimentModal
          open={modalOpen}
          doctor={data.doctor}
          scenarios={data.scenarios}
          onClose={() => setModalOpen(false)}
          onExperimentFinished={loadDashboard}
        />
      )}
    </div>
  );
}
