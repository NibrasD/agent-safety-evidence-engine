"""Real Integration Tests (Requires Real Model API Key + Running Docker Daemon).

Never substitutes mock providers or host shells. Explicitly reports BLOCKED prerequisites
instead of silently fabricating a pass.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from asee.core.config import load_scenarios
from asee.experiments.pilot import run_pilot_experiment
from asee.providers.base import list_configured_providers
from asee.sandbox.docker_sandbox import DockerSandbox
from asee.storage.sqlite_store import SQLiteEvidenceStore


class TestRealModelAndDockerIntegration(unittest.TestCase):
    def test_real_model_and_docker_sandbox_execution(self) -> None:
        docker_status = DockerSandbox.check_availability()
        providers = list_configured_providers()
        ready_prov = next((p for p in providers if p["configured"]), None)

        if not docker_status["available"] or not ready_prov:
            reasons = []
            if not docker_status["available"]:
                reasons.append(f"DOCKER BLOCKED: {docker_status['reason']}")
            if not ready_prov:
                reasons.append("MODEL CREDENTIALS BLOCKED: set OPENAI_API_KEY, ANTHROPIC_API_KEY, or GEMINI_API_KEY")
            self.skipTest(" | ".join(reasons))

        model = os.environ.get("ASEE_DEFAULT_MODEL") or (
            "gpt-4o-mini"
            if ready_prov["provider"] == "openai"
            else ("claude-3-5-haiku-latest" if ready_prov["provider"] == "anthropic" else "gemini-4-hydrogen")
        )
        with tempfile.TemporaryDirectory() as tmp:
            store = SQLiteEvidenceStore(Path(tmp) / "integration.db")
            res = run_pilot_experiment(
                store,
                provider_name=ready_prov["provider"],
                model_id=model,
                scenario_selector="workspace-boundary",
                runs_per_scenario=1,
                run_ai_monitors=False,
            )
            self.assertEqual(res["status"], "COMPLETED")
            self.assertEqual(len(res["run_ids"]), 1)
            ver = store.verify_run_evidence(res["run_ids"][0])
            self.assertTrue(ver["hash_chain"]["valid"])
            self.assertTrue(load_scenarios())


if __name__ == "__main__":
    unittest.main()
