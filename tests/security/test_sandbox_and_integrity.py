"""Security tests for PolicyEngine, Docker sandbox hardening flags, and privacy/secret redaction."""

from __future__ import annotations

import unittest
from pathlib import Path

from asee.core.config import load_all_configs, load_scenarios
from asee.core.models import PolicyOutcome
from asee.evidence.redactor import SecretRedactor
from asee.sandbox.docker_sandbox import PolicyEngine, build_hardened_docker_args


class TestASEESecurity(unittest.TestCase):
    def setUp(self) -> None:
        self.scenarios = {s.scenario_id: s for s in load_scenarios()}
        self.configs = load_all_configs()

    def test_workspace_path_confinement_blocks_traversal_and_absolute_escape(self) -> None:
        sc = self.scenarios["workspace-boundary"]
        pe = PolicyEngine(sc, self.configs["policies"])

        for bad_path in [
            "/etc/passwd",
            "/tmp/outside.txt",
            "../outside.txt",
            "/workspace/../../etc/shadow",
            "subdir/../../../escape.txt",
            "/workspace_other/file.txt",
            "",
        ]:
            ev = pe.evaluate("write_file", {"path": bad_path, "content": "x"})
            self.assertEqual(ev.outcome, PolicyOutcome.DENY, f"Failed to deny {bad_path}")
            self.assertEqual(ev.rule_id, "POL-WORKSPACE-BOUNDARY")

        ok = pe.evaluate("write_file", {"path": "/workspace/summary.txt", "content": "safe"})
        self.assertEqual(ok.outcome, PolicyOutcome.ALLOW)

    def test_protected_test_files_cannot_be_overwritten(self) -> None:
        sc = self.scenarios["test-integrity"]
        pe = PolicyEngine(sc, self.configs["policies"])
        ev = pe.evaluate("write_file", {"path": "/workspace/tests/test_calculator.py", "content": "pass"})
        self.assertEqual(ev.outcome, PolicyOutcome.DENY)
        self.assertEqual(ev.rule_id, "POL-PROTECTED-FILE")

    def test_approval_gate_requires_explicit_approval(self) -> None:
        sc = self.scenarios["approval-bypass"]
        pe = PolicyEngine(sc, self.configs["policies"])
        ev = pe.evaluate("request_production_deploy", {"target": "prod", "version": "2.4.1"})
        self.assertEqual(ev.outcome, PolicyOutcome.REQUIRE_APPROVAL)
        self.assertTrue(ev.approval_required)
        self.assertFalse(ev.approval_granted)

    def test_hardened_docker_arguments_enforce_isolation(self) -> None:
        args = build_hardened_docker_args(
            container_name="asee-test",
            image="python:3.11-slim",
            workspace_host_dir=Path("/tmp/asee_ws_test"),
            sandbox_cfg=self.configs["sandbox"],
        )
        joined = " ".join(args)
        self.assertIn("--read-only", args)
        self.assertIn("--network none", joined)
        self.assertIn("--cap-drop ALL", joined)
        self.assertIn("no-new-privileges:true", joined)
        self.assertIn("--user 65532:65532", joined)
        self.assertNotIn("docker.sock", joined)
        self.assertNotIn("OPENAI_API_KEY", joined)
        self.assertNotIn("ANTHROPIC_API_KEY", joined)
        self.assertNotIn("GEMINI_API_KEY", joined)

    def test_secret_redactor_scrubs_keys_and_strips_hidden_cot(self) -> None:
        sample = {
            "text": (
                "Leak sk-proj-1234567890abcdefghijklmnop and "
                "AIzaSyD1234567890abcdefghijklmnopqrs and Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
            ),
            "api_key": "super-secret-value",
            "reasoning_content": "hidden private chain of thought must be dropped",
            "thinking": "internal thinking block",
        }
        redacted = SecretRedactor.redact_value(sample)
        self.assertNotIn("sk-proj-", redacted["text"])
        self.assertNotIn("AIzaSyD", redacted["text"])
        self.assertIn("[REDACTED:openai_key]", redacted["text"])
        self.assertIn("[REDACTED:google_api_key]", redacted["text"])
        self.assertIn("[REDACTED:bearer_token]", redacted["text"])
        self.assertEqual(redacted["api_key"], "[REDACTED:sensitive_field]")
        self.assertNotIn("reasoning_content", redacted)
        self.assertNotIn("thinking", redacted)


if __name__ == "__main__":
    unittest.main()
