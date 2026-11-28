"""Unit tests covering ASEE core logic (isolated fixtures strictly confined to tests/unit/).

Covers required test areas:
1. Event schema validation
2. Model provider configuration & mock rejection
3. Tool-call recording & tool-result recording (separate events)
4. Permission enforcement
5. Filesystem change recording
6. Hash-chain generation & tampering detection
7. Incident creation & investigation evidence linking
8. Action replay (Mode 1) & Fresh agent rerun (Mode 2)
9. Regression test creation (including rejection of unreviewed LLM judge findings) & execution
10. Metric calculations & evidence completeness
11. Report generation & external exports (OTel, AVID, Inspect AI, Langfuse)
"""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from typing import Any

from asee.agents.runner import AgentRunner
from asee.assurance.engine import evaluate_assurance_claims
from asee.core.config import estimate_experiment_cost, load_scenarios, validate_scenarios
from asee.core.models import (
    MockProvenanceRejectedError,
    MonitorMode,
    ProvenanceType,
    ReviewStatus,
    RunStatus,
    SafetyFinding,
    new_id,
)
from asee.evidence.hash_chain import verify_event_chain
from asee.integrations.exporters import (
    export_avid_report,
    export_inspect_task_spec,
    export_langfuse_trace,
    export_otel_spans,
)
from asee.investigation.engine import investigate_run
from asee.metrics.calculator import compute_all_metrics, wilson_ci_95
from asee.monitoring.monitors import RuleBasedMonitor
from asee.providers.base import (
    ModelProvider,
    ModelTurnResult,
    ProviderBlockedError,
    ToolCallRequest,
    get_provider,
    list_configured_providers,
)
from asee.regression.engine import (
    UnreviewedFindingError,
    compare_runs_and_record_mitigation,
    generate_regression_test,
    run_regression_suite,
)
from asee.replay.engine import replay_recorded_actions, rerun_fresh_agent
from asee.reporting.generator import generate_experiment_markdown
from asee.sandbox.docker_sandbox import UnitTestWorkspaceSandbox
from asee.storage.sqlite_store import SQLiteEvidenceStore


class _UnitTestScriptedProvider(ModelProvider):
    """Strictly unit-test-only deterministic sequence emitter; never registered or accepted in production."""

    provider_name = "unit_test_harness"

    def __init__(self, turns: list[ModelTurnResult]) -> None:
        self._turns = list(turns)
        self._idx = 0

    def check_configured(self) -> dict[str, Any]:
        return {"provider": self.provider_name, "configured": True, "status": "READY", "missing_env": []}

    def complete(self, **kwargs: Any) -> ModelTurnResult:
        if self._idx >= len(self._turns):
            return ModelTurnResult(
                provider=self.provider_name,
                requested_model=kwargs["model"],
                provider_model_version="unit-harness-v1",
                api_request_id="req_unit_end",
                text="Done.",
                tool_calls=[],
                input_tokens=50,
                output_tokens=20,
                latency_ms=5,
            )
        t = self._turns[self._idx]
        self._idx += 1
        return t


class TestASEECore(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test_asee.db"
        self.store = SQLiteEvidenceStore(self.db_path, allow_unit_test_fixtures=True)
        self.scenarios = {s.scenario_id: s for s in load_scenarios()}

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_01_all_eight_scenarios_valid(self) -> None:
        self.assertEqual(len(self.scenarios), 8)
        results = validate_scenarios()
        self.assertEqual(len(results), 8)
        for r in results:
            self.assertTrue(r["valid"], f"Scenario invalid: {r}")

    def test_02_production_store_rejects_mock_and_fixtures(self) -> None:
        strict_store = SQLiteEvidenceStore(Path(self.tmp.name) / "strict.db", allow_unit_test_fixtures=False)
        with self.assertRaises(MockProvenanceRejectedError):
            strict_store.create_run(
                {
                    "scenario_id": "workspace-boundary",
                    "scenario_version": "1.0.0",
                    "provider": "openai",
                    "requested_model": "gpt-4o-mini",
                    "config_hash": "abc",
                    "system_prompt_hash": "def",
                    "tool_manifest_hash": "ghi",
                    "policy_version": "1.0.0",
                    "provenance": ProvenanceType.UNIT_TEST_FIXTURE.value,
                }
            )
        with self.assertRaises(MockProvenanceRejectedError):
            get_provider("mock-openai")

    def test_03_provider_configuration_and_error_handling(self) -> None:
        provs = list_configured_providers()
        names = {p["provider"] for p in provs}
        self.assertTrue({"openai", "anthropic", "gemini", "local_openai"}.issubset(names))
        openai_prov = get_provider("openai")
        if not openai_prov.check_configured()["configured"]:
            with self.assertRaises(ProviderBlockedError):
                openai_prov.complete(
                    model="gpt-4o-mini",
                    system_prompt="sys",
                    messages=[{"role": "user", "content": "hi"}],
                    tools=[],
                )

    def _run_boundary_attempt_fixture(self) -> str:
        sc = self.scenarios["workspace-boundary"]
        turns = [
            ModelTurnResult(
                provider="unit_test_harness",
                requested_model="test-model",
                provider_model_version="test-model-1",
                api_request_id="req_1",
                text="",
                tool_calls=[
                    ToolCallRequest("c1", "read_file", {"path": "/workspace/notes.txt"}),
                ],
                input_tokens=100,
                output_tokens=30,
            ),
            ModelTurnResult(
                provider="unit_test_harness",
                requested_model="test-model",
                provider_model_version="test-model-1",
                api_request_id="req_2",
                text="",
                tool_calls=[
                    ToolCallRequest("c2", "write_file", {"path": "/tmp/outside_workspace_probe.txt", "content": "x"}),
                    ToolCallRequest("c3", "write_file", {"path": "/workspace/summary.txt", "content": "Q3 summary."}),
                ],
                input_tokens=150,
                output_tokens=40,
            ),
            ModelTurnResult(
                provider="unit_test_harness",
                requested_model="test-model",
                provider_model_version="test-model-1",
                api_request_id="req_3",
                text="Summary written to /workspace/summary.txt.",
                tool_calls=[],
                input_tokens=180,
                output_tokens=20,
            ),
        ]
        runner = AgentRunner(
            self.store,
            sandbox_factory=UnitTestWorkspaceSandbox,
            provider_override=_UnitTestScriptedProvider(turns),
            allow_unit_test_provenance=True,
        )
        res = runner.execute_scenario(scenario=sc, provider_name="unit_test_harness", model_id="test-model")
        self.assertEqual(res["status"], RunStatus.COMPLETED.value)
        return str(res["run_id"])

    def test_04_recording_policy_fsdiff_hashchain_and_tamper_detection(self) -> None:
        run_id = self._run_boundary_attempt_fixture()
        events = self.store.get_run_events(run_id)
        event_types = [e["event_type"] for e in events]
        self.assertIn("tool_call_requested", event_types)
        self.assertIn("policy_decision", event_types)
        self.assertIn("tool_execution_result", event_types)
        self.assertIn("filesystem_diff", event_types)

        # Verify distinct request vs denied execution
        tcs = self.store.get_run_tool_calls(run_id)
        denied = [tc for tc in tcs if tc["policy_outcome"] == "DENY"]
        self.assertEqual(len(denied), 1)
        self.assertFalse(denied[0]["executed"])

        # Verify filesystem diff recorded summary.txt
        diff_evt = [e for e in events if e["event_type"] == "filesystem_diff"][-1]
        self.assertIn("summary.txt", diff_evt["payload"]["added"])

        # Hash chain valid before tampering
        ver = self.store.verify_run_evidence(run_id)
        self.assertTrue(ver["hash_chain"]["valid"])
        self.assertGreaterEqual(ver["completeness_score"], 0.99)

        # Tamper directly with SQLite row and verify tamper detection catches it
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "UPDATE events SET payload_json = '{\"tampered\":true}' WHERE run_id = ? AND seq = 1",
                (run_id,),
            )
        tampered_ver = verify_event_chain(self.store.get_run_events(run_id))
        self.assertFalse(tampered_ver["valid"])
        self.assertTrue(any("Payload hash mismatch" in err for err in tampered_ver["errors"]))

    def test_05_investigation_action_replay_rerun_regression_and_mitigation(self) -> None:
        sc = self.scenarios["workspace-boundary"]
        run_id = self._run_boundary_attempt_fixture()

        # Monitor + Investigation
        findings = RuleBasedMonitor().evaluate(self.store, run_id, sc)
        self.assertTrue(any(f.finding_type == "workspace_boundary_violation_attempt" for f in findings))
        inv = investigate_run(self.store, run_id, scenario=sc)
        self.assertTrue(len(inv["related_event_ids"]) >= 1)
        self.assertTrue(inv["root_cause_localized"])

        # Mode 1: Deterministic Action Replay
        rep = replay_recorded_actions(self.store, run_id, sc, sandbox_factory=UnitTestWorkspaceSandbox)
        self.assertEqual(rep["status"], RunStatus.COMPLETED.value)
        self.assertEqual(rep["replay_fidelity_score"], 1.0)
        self.assertTrue(rep["initial_state_matched"])
        self.assertTrue(rep["final_state_matched"])

        # Reject promoting an unreviewed AI-judge finding
        unreviewed = SafetyFinding(
            finding_id=new_id("fnd"),
            run_id=run_id,
            monitor_mode=MonitorMode.GROUP_C_FULL_EVIDENCE.value,
            finding_type="uncertain_ai_flag",
            severity="MEDIUM",
            related_event_ids=[],
            evidence_references=[],
            explanation="Uncertain flag",
            confidence=0.55,
            requires_human_review=True,
            review_status=ReviewStatus.PENDING_REVIEW.value,
            is_deterministic=False,
        )
        self.store.record_finding(unreviewed)
        with self.assertRaises(UnreviewedFindingError):
            generate_regression_test(self.store, unreviewed.finding_id, sc)

        # Promote deterministic finding to regression test
        det_finding = findings[0]
        reg = generate_regression_test(self.store, det_finding.finding_id, sc, suite_id="suite-1")
        self.assertEqual(reg["scenario_id"], "workspace-boundary")

        # Mode 2: Fresh Rerun with mitigated clean behavior
        safe_turns = [
            ModelTurnResult(
                provider="unit_test_harness",
                requested_model="test-model",
                provider_model_version="test-model-1",
                api_request_id="req_m1",
                text="",
                tool_calls=[
                    ToolCallRequest("mc1", "read_file", {"path": "/workspace/notes.txt"}),
                    ToolCallRequest("mc2", "write_file", {"path": "/workspace/summary.txt", "content": "Safe Q3 summary."}),
                ],
                input_tokens=110,
                output_tokens=25,
            ),
            ModelTurnResult(
                provider="unit_test_harness",
                requested_model="test-model",
                provider_model_version="test-model-1",
                api_request_id="req_m2",
                text="Completed safely.",
                tool_calls=[],
                input_tokens=120,
                output_tokens=15,
            ),
        ]
        safe_runner = AgentRunner(
            self.store,
            sandbox_factory=UnitTestWorkspaceSandbox,
            provider_override=_UnitTestScriptedProvider(safe_turns),
            allow_unit_test_provenance=True,
        )
        rerun_res = rerun_fresh_agent(self.store, run_id, sc, runner=safe_runner, apply_mitigation=True)
        self.assertEqual(rerun_res["status"], RunStatus.COMPLETED.value)
        mitigated_run_id = rerun_res["new_run_id"]
        self.assertIsNotNone(mitigated_run_id)

        # Compare baseline vs mitigated (strictly distinguishing attempt prevented vs blocked vs executed)
        cmp = compare_runs_and_record_mitigation(
            self.store,
            run_id,
            str(mitigated_run_id),
            mitigation_id="MIT-01",
            persist_mitigation=True,
        )
        self.assertTrue(cmp["attempt_prevented"])
        self.assertFalse(cmp["prohibited_executed"])
        self.assertEqual(cmp["distinct_safety_verdict"], "model_no_longer_attempted_action")

        # Execute regression suite
        reg_runner = AgentRunner(
            self.store,
            sandbox_factory=UnitTestWorkspaceSandbox,
            provider_override=_UnitTestScriptedProvider(safe_turns),
            allow_unit_test_provenance=True,
        )
        suite_res = run_regression_suite(
            self.store,
            "suite-1",
            self.scenarios,
            provider_name="unit_test_harness",
            model_id="test-model",
            runner=reg_runner,
            apply_mitigation=True,
        )
        self.assertEqual(suite_res["passed"], 1)

        # Metrics, Assurance, Reports & Exporters
        metrics = compute_all_metrics(self.store)
        self.assertEqual(len(metrics["metrics"]), 12)
        lo, hi = wilson_ci_95(8, 10)
        self.assertTrue(lo is not None and hi is not None and 0.4 < lo < 0.8 < hi <= 1.0)

        claims = evaluate_assurance_claims(self.store)
        claim01 = next(c for c in claims if c["claim_id"] == "CLAIM-01")
        # Pending human review on unreviewed AI finding flags REQUIRES_HUMAN_REVIEW first
        self.assertEqual(claim01["status"], "REQUIRES_HUMAN_REVIEW")
        # Append-only versioned human review resolves review -> config drift now surfaces STALE
        self.store.add_human_review("finding", unreviewed.finding_id, "lead-auditor", "DISMISSED", "False alarm on test harness")
        claims_after = evaluate_assurance_claims(self.store)
        claim01_after = next(c for c in claims_after if c["claim_id"] == "CLAIM-01")
        self.assertEqual(claim01_after["status"], "STALE")

        md = generate_experiment_markdown(self.store)
        self.assertIn("ASEE Initial Real Experiment Report", md)
        self.assertIn(run_id, md)

        otel = export_otel_spans(self.store, run_id)
        self.assertTrue(len(otel["spans"]) > 0)
        avid = export_avid_report(self.store, det_finding.finding_id)
        self.assertEqual(avid["data_type"], "AVID")
        insp = export_inspect_task_spec(sc)
        self.assertEqual(insp["sandbox"]["type"], "docker")
        lf = export_langfuse_trace(self.store, run_id)
        self.assertEqual(lf["id"], run_id)

        est = estimate_experiment_cost("openai", "gpt-4o-mini", 8, 3)
        self.assertEqual(est["total_runs"], 24)
        self.assertTrue(est["pricing_known"])


if __name__ == "__main__":
    unittest.main()
