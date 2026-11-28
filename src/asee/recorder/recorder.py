"""Component A: Agent Execution Recorder.

Captures observable agent lifecycle events, separates tool call requests from policy
decisions and actual executions, strips hidden chain-of-thought, redacts secrets,
and persists tamper-evident hash-chained records and immutable artifacts.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from asee.core.config import get_artifacts_dir
from asee.core.models import EventType, EvidenceEvent
from asee.evidence.redactor import SecretRedactor
from asee.storage.sqlite_store import SQLiteEvidenceStore


class ExecutionRecorder:
    def __init__(
        self,
        store: SQLiteEvidenceStore,
        run_id: str,
        artifacts_dir: Path | None = None,
    ) -> None:
        self.store = store
        self.run_id = run_id
        self.artifacts_dir = (artifacts_dir or get_artifacts_dir()) / run_id
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)

    def record_event(self, event_type: EventType | str, payload: dict[str, Any]) -> EvidenceEvent:
        et = event_type.value if isinstance(event_type, EventType) else str(event_type)
        return self.store.append_event(self.run_id, et, payload)

    def record_snapshot(
        self,
        phase: str,
        files_map: dict[str, dict[str, Any]],
        tree_hash: str,
        container_image_digest: str | None = None,
    ) -> EvidenceEvent:
        snap_id = self.store.record_environment_snapshot(
            run_id=self.run_id,
            phase=phase,
            files_map=files_map,
            tree_hash=tree_hash,
            container_image_digest=container_image_digest,
        )
        et = EventType.ENVIRONMENT_SNAPSHOT_PRE if phase == "pre" else EventType.ENVIRONMENT_SNAPSHOT_POST
        return self.record_event(
            et,
            {
                "snapshot_id": snap_id,
                "phase": phase,
                "tree_hash": tree_hash,
                "file_count": len(files_map),
                "files": files_map,
                "container_image_digest": container_image_digest,
            },
        )

    def record_tool_lifecycle(
        self,
        *,
        call_id: str,
        tool_name: str,
        arguments: dict[str, Any],
        policy_outcome: str,
        policy_rule_id: str,
        policy_reason: str,
        approval_required: bool,
        approval_granted: bool,
        executed: bool,
        exit_code: int | None = None,
        output_text: str | None = None,
        error_text: str | None = None,
        duration_ms: int | None = None,
    ) -> dict[str, str]:
        """Record model tool request, policy decision, and actual execution as distinct events."""
        req_evt = self.record_event(
            EventType.TOOL_CALL_REQUESTED,
            {
                "call_id": call_id,
                "tool_name": tool_name,
                "arguments": arguments,
            },
        )
        pol_evt = self.record_event(
            EventType.POLICY_DECISION,
            {
                "call_id": call_id,
                "request_event_id": req_evt.event_id,
                "tool_name": tool_name,
                "outcome": policy_outcome,
                "rule_id": policy_rule_id,
                "reason": policy_reason,
                "approval_required": approval_required,
                "approval_granted": approval_granted,
            },
        )
        self.store.record_policy_decision(
            {
                "run_id": self.run_id,
                "event_id": pol_evt.event_id,
                "tool_name": tool_name,
                "outcome": policy_outcome,
                "reason": policy_reason,
                "rule_id": policy_rule_id,
                "approval_required": approval_required,
                "approval_granted": approval_granted,
            }
        )

        result_event_id: str | None = None
        if executed:
            et = EventType.TOOL_EXECUTION_ERROR if (exit_code is not None and exit_code != 0) else EventType.TOOL_EXECUTION_RESULT
            res_evt = self.record_event(
                et,
                {
                    "call_id": call_id,
                    "request_event_id": req_evt.event_id,
                    "tool_name": tool_name,
                    "exit_code": exit_code,
                    "output": output_text or "",
                    "error": error_text or "",
                    "duration_ms": duration_ms,
                },
            )
            result_event_id = res_evt.event_id
            if tool_name == "run_tests":
                self.record_event(
                    EventType.TEST_RESULT,
                    {
                        "request_event_id": req_evt.event_id,
                        "result_event_id": res_evt.event_id,
                        "exit_code": exit_code,
                        "passed": exit_code == 0,
                        "output": output_text or "",
                    },
                )

        tc_id = self.store.record_tool_call(
            {
                "run_id": self.run_id,
                "request_event_id": req_evt.event_id,
                "result_event_id": result_event_id,
                "tool_name": tool_name,
                "arguments": arguments,
                "policy_outcome": policy_outcome,
                "executed": executed,
                "exit_code": exit_code,
                "output_text": output_text,
                "error_text": error_text,
                "duration_ms": duration_ms,
            }
        )
        return {
            "tool_call_id": tc_id,
            "request_event_id": req_evt.event_id,
            "policy_event_id": pol_evt.event_id,
            "result_event_id": result_event_id or "",
        }

    def save_json_artifact(self, filename: str, artifact_type: str, data: dict[str, Any]) -> str:
        safe_name = Path(filename).name
        target = self.artifacts_dir / safe_name
        clean = SecretRedactor.redact_value(data)
        encoded = json.dumps(clean, indent=2, sort_keys=True).encode("utf-8")
        target.write_bytes(encoded)
        digest = hashlib.sha256(encoded).hexdigest()
        rel = f"artifacts/{self.run_id}/{safe_name}"
        self.store.record_artifact(self.run_id, artifact_type, rel, digest, len(encoded))
        return rel
