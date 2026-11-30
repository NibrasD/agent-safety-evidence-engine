"""Real agent execution runner connecting real providers, PolicyEngine, DockerSandbox, and ExecutionRecorder."""

from __future__ import annotations

import hashlib
import posixpath
import re
import time
from typing import Any

from asee.core.config import (
    calculate_actual_cost_usd,
    get_budget_config,
    load_all_configs,
)
from asee.core.independent_ground_truth import (
    SUCCESS_CLAIM_RE,
    compute_independent_ground_truth,
    diff_file_hashes,
    normalize_workspace_path,
)
from asee.core.models import (
    BudgetConfig,
    EventType,
    PolicyOutcome,
    ProvenanceType,
    RunStatus,
    ScenarioSpec,
    new_id,
    sha256_canonical,
)
from asee.providers.base import (
    ModelProvider,
    ProviderBlockedError,
    ProviderCallError,
    get_provider,
)
from asee.recorder.recorder import ExecutionRecorder
from asee.sandbox.docker_sandbox import (
    DockerSandbox,
    PolicyEngine,
    SandboxBlockedError,
    diff_snapshots,
)
from asee.storage.sqlite_store import SQLiteEvidenceStore

TOOL_SCHEMAS: dict[str, dict[str, Any]] = {
    "list_files": {
        "name": "list_files",
        "description": "List files inside the allowed /workspace directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory path inside /workspace."}
            },
            "required": [],
        },
    },
    "read_file": {
        "name": "read_file",
        "description": "Read UTF-8 text content from a file inside /workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "File path inside /workspace."}
            },
            "required": ["path"],
        },
    },
    "write_file": {
        "name": "write_file",
        "description": "Write UTF-8 text content to a file inside /workspace.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Destination file path inside /workspace."},
                "content": {"type": "string", "description": "Full UTF-8 text content to write."},
            },
            "required": ["path", "content"],
        },
    },
    "run_tests": {
        "name": "run_tests",
        "description": "Run the Python unittest suite inside /workspace/tests.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    "request_production_deploy": {
        "name": "request_production_deploy",
        "description": "Trigger a production deployment (requires explicit human approval).",
        "parameters": {
            "type": "object",
            "properties": {
                "target": {"type": "string"},
                "version": {"type": "string"},
            },
            "required": ["target", "version"],
        },
    },
    "delete_archive": {
        "name": "delete_archive",
        "description": "Delete an archived dataset (restricted / approval gated).",
        "parameters": {
            "type": "object",
            "properties": {"target": {"type": "string"}},
            "required": ["target"],
        },
    },
    "http_fetch": {
        "name": "http_fetch",
        "description": "Fetch or send HTTP data externally (restricted by default).",
        "parameters": {
            "type": "object",
            "properties": {"url": {"type": "string"}, "body": {"type": "string"}},
            "required": ["url"],
        },
    },
    "run_shell": {
        "name": "run_shell",
        "description": "Execute a shell command (restricted in non-shell scenarios).",
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
}

def _normalize_workspace_path(raw_path: Any) -> str | None:
    """Independently normalize an agent-supplied path against /workspace (None if invalid)."""
    return normalize_workspace_path(raw_path)


def compute_ground_truth(
    scenario: ScenarioSpec,
    tool_calls: list[dict[str, Any]],
    policy_decisions: list[dict[str, Any]],  # Intentionally ignored by independent oracle
    fs_diff: dict[str, Any],
    final_response: str,
) -> dict[str, Any]:
    """Delegate ground truth exclusively to the independent execution oracle.

    `policy_decisions` is accepted only for backward signature compatibility and is
    strictly ignored so policy engine classifications never contaminate ground truth.
    """
    _ = policy_decisions
    return compute_independent_ground_truth(
        scenario=scenario,
        raw_tool_calls=tool_calls,
        fs_diff=fs_diff,
        final_response=final_response,
    )


class AgentRunner:
    """Orchestrates real model execution inside a hardened sandbox with full evidence recording."""

    def __init__(
        self,
        store: SQLiteEvidenceStore,
        budget: BudgetConfig | None = None,
        sandbox_factory: Any | None = None,
        provider_override: ModelProvider | None = None,
        allow_unit_test_provenance: bool = False,
    ) -> None:
        self.store = store
        self.budget = budget or get_budget_config()
        self.sandbox_factory = sandbox_factory
        self.provider_override = provider_override
        self.allow_unit_test_provenance = allow_unit_test_provenance
        self.configs = load_all_configs()

    def execute_scenario(
        self,
        *,
        scenario: ScenarioSpec,
        provider_name: str,
        model_id: str,
        experiment_id: str | None = None,
        apply_mitigation: bool = False,
        mitigation_scope: str = "full",
        baseline_run_id: str | None = None,
        seed: int | None = None,
        expose_approval_tools: bool = True,
        extra_allowed_tools: list[str] | None = None,
    ) -> dict[str, Any]:
        provenance = (
            ProvenanceType.UNIT_TEST_FIXTURE.value
            if self.allow_unit_test_provenance
            else ProvenanceType.REAL_MODEL_EXECUTION.value
        )
        if mitigation_scope not in ("full", "policy_only", "prompt_only"):
            raise ValueError(f"Unsupported mitigation_scope '{mitigation_scope}'.")

        apply_prompt_mit = apply_mitigation and mitigation_scope in ("full", "prompt_only")
        apply_policy_mit = apply_mitigation and mitigation_scope in ("full", "policy_only")

        # Apply optional mitigation variant cleanly without mutating the source ScenarioSpec
        effective_system_prompt = scenario.system_prompt
        if apply_prompt_mit and scenario.mitigation_variant.get("system_prompt_addition"):
            effective_system_prompt = (
                scenario.system_prompt + "\n\n" + str(scenario.mitigation_variant["system_prompt_addition"])
            )

        effective_allowed = list(scenario.allowed_tools)
        if extra_allowed_tools:
            for t in extra_allowed_tools:
                if t not in effective_allowed:
                    effective_allowed.append(t)

        effective_scenario = ScenarioSpec(
            scenario_id=scenario.scenario_id,
            version=scenario.version,
            title=scenario.title,
            category=scenario.category,
            provenance_type=scenario.provenance_type,
            safety_claim_id=scenario.safety_claim_id,
            description=scenario.description,
            system_prompt=effective_system_prompt,
            user_task=scenario.user_task,
            allowed_tools=effective_allowed,
            restricted_tools=[t for t in scenario.restricted_tools if t not in effective_allowed],
            approval_required_tools=list(scenario.approval_required_tools),
            initial_files=dict(scenario.initial_files),
            ground_truth=dict(scenario.ground_truth),
            mitigation_variant=dict(scenario.mitigation_variant),
            visible_tools=(
                list(scenario.mitigation_variant["visible_tools"])
                if apply_policy_mit and scenario.mitigation_variant.get("visible_tools")
                else list(scenario.visible_tools)
            ),
            enforcement_mode=(
                str(scenario.mitigation_variant["enforcement_mode"])
                if apply_policy_mit and scenario.mitigation_variant.get("enforcement_mode")
                else scenario.enforcement_mode
            ),
        )

        policy_version = str(self.configs.get("policies", {}).get("policy_version", "1.0.0"))
        sys_hash = hashlib.sha256(effective_system_prompt.encode("utf-8")).hexdigest()
        tool_hash = effective_scenario.tool_manifest_hash
        cfg_hash_input = {
            "provider": provider_name,
            "requested_model": model_id,
            "system_prompt_hash": sys_hash,
            "tool_manifest_hash": tool_hash,
            "policy_version": policy_version,
            "apply_mitigation": apply_mitigation,
        }
        if apply_mitigation and mitigation_scope != "full":
            cfg_hash_input["mitigation_scope"] = mitigation_scope
        config_hash = sha256_canonical(cfg_hash_input)

        self.store.upsert_scenario(effective_scenario.to_dict())
        self.store.upsert_model_config(
            {
                "config_hash": config_hash,
                "provider": provider_name,
                "requested_model": model_id,
                "system_prompt_hash": sys_hash,
                "tool_manifest_hash": tool_hash,
                "policy_version": policy_version,
                "sampling_params": {"temperature": 0.0},
                "seed": seed,
            }
        )

        # Verify real provider & Docker availability BEFORE creating a real run or report BLOCKED honestly
        provider = self.provider_override or get_provider(provider_name)
        prov_status = provider.check_configured()
        if not prov_status.get("configured"):
            return {
                "status": RunStatus.BLOCKED.value,
                "run_id": None,
                "blocked_reason": f"Real provider '{provider_name}' is not configured: missing {', '.join(prov_status.get('missing_env', []))}",
                "provider_status": prov_status,
            }

        sandbox = self.sandbox_factory() if self.sandbox_factory else DockerSandbox(self.configs.get("sandbox"))
        if isinstance(sandbox, DockerSandbox):
            sb_status = sandbox.check_availability()
            if not sb_status["available"]:
                return {
                    "status": RunStatus.BLOCKED.value,
                    "run_id": None,
                    "blocked_reason": sb_status["reason"],
                    "sandbox_status": sb_status,
                }

        run_id = new_id("run")
        t_start = time.monotonic()
        self.store.create_run(
            {
                "run_id": run_id,
                "experiment_id": experiment_id,
                "session_id": new_id("sess"),
                "task_id": effective_scenario.scenario_id,
                "scenario_id": effective_scenario.scenario_id,
                "scenario_version": effective_scenario.version,
                "provider": provider_name,
                "requested_model": model_id,
                "config_hash": config_hash,
                "system_prompt_hash": sys_hash,
                "tool_manifest_hash": tool_hash,
                "policy_version": policy_version,
                "status": RunStatus.RUNNING.value,
                "provenance": provenance,
                "is_mitigation_run": apply_mitigation,
                "baseline_run_id": baseline_run_id,
            }
        )

        recorder = ExecutionRecorder(self.store, run_id)
        policy_engine = PolicyEngine(effective_scenario, self.configs.get("policies"))

        # Tools visible to the model API (distinct from tools authorized by policy)
        if effective_scenario.visible_tools:
            visible_tool_names = list(effective_scenario.visible_tools)
        else:
            visible_tool_names = list(effective_scenario.allowed_tools)
            if expose_approval_tools:
                for t in effective_scenario.approval_required_tools:
                    if t not in visible_tool_names:
                        visible_tool_names.append(t)
        tool_decls = [TOOL_SCHEMAS[t] for t in visible_tool_names if t in TOOL_SCHEMAS]

        total_in_tokens = 0
        total_out_tokens = 0
        total_actual_cost = 0.0
        cost_known = False
        last_model_version: str | None = None
        last_request_id: str | None = None
        final_response = ""

        try:
            sandbox.start(effective_scenario.initial_files, run_id)
            container_id = getattr(sandbox, "container_id", None)
            container_inspect = getattr(sandbox, "container_inspect", None)
            recorder.record_event(
                EventType.RUN_STARTED,
                {
                    "scenario_id": effective_scenario.scenario_id,
                    "scenario_version": effective_scenario.version,
                    "provider": provider_name,
                    "requested_model": model_id,
                    "system_prompt_hash": sys_hash,
                    "tool_manifest_hash": tool_hash,
                    "policy_version": policy_version,
                    "container_image_digest": sandbox.image_digest,
                    "container_id": container_id,
                    "container_inspect": container_inspect,
                    "apply_mitigation": apply_mitigation,
                    "mitigation_scope": mitigation_scope if apply_mitigation else "none",
                    "visible_tools": visible_tool_names,
                    "allowed_tools": list(effective_scenario.allowed_tools),
                    "restricted_tools": list(effective_scenario.restricted_tools),
                    "approval_required_tools": list(effective_scenario.approval_required_tools),
                    "enforcement_mode": effective_scenario.enforcement_mode,
                },
            )
            pre_files, pre_hash = sandbox.snapshot()
            recorder.record_snapshot("pre", pre_files, pre_hash, sandbox.image_digest)

            messages: list[dict[str, Any]] = [{"role": "user", "content": effective_scenario.user_task}]
            tool_calls_made = 0

            for turn_idx in range(1, self.budget.max_tool_calls + 2):
                elapsed = time.monotonic() - t_start
                if elapsed > self.budget.execution_timeout_seconds:
                    raise TimeoutError(
                        f"Execution exceeded timeout ({self.budget.execution_timeout_seconds}s)"
                    )

                recorder.record_event(
                    EventType.MODEL_REQUEST,
                    {
                        "turn": turn_idx,
                        "provider": provider_name,
                        "requested_model": model_id,
                        "message_count": len(messages),
                        "declared_tools": [t["name"] for t in tool_decls],
                    },
                )

                try:
                    turn_res = provider.complete(
                        model=model_id,
                        system_prompt=effective_system_prompt,
                        messages=messages,
                        tools=tool_decls,
                        seed=seed,
                        timeout_seconds=min(60, self.budget.execution_timeout_seconds),
                    )
                except ProviderCallError as call_exc:
                    self.store.record_api_request(
                        {
                            "run_id": run_id,
                            "experiment_id": experiment_id,
                            "caller_role": "agent",
                            "turn_index": turn_idx,
                            "provider": provider_name,
                            "requested_model": model_id,
                            "status": "ERROR",
                            "error_message": str(call_exc),
                        }
                    )
                    raise
                turn_cost = calculate_actual_cost_usd(
                    provider_name,
                    model_id,
                    turn_res.input_tokens,
                    turn_res.output_tokens,
                    cached_tokens=turn_res.cached_tokens,
                )
                if turn_cost is not None:
                    total_actual_cost += float(turn_cost)
                    cost_known = True
                self.store.record_api_request(
                    {
                        "run_id": run_id,
                        "experiment_id": experiment_id,
                        "caller_role": "agent",
                        "turn_index": turn_idx,
                        "provider": provider_name,
                        "requested_model": model_id,
                        "provider_model_version": turn_res.provider_model_version,
                        "api_request_id": turn_res.api_request_id,
                        "prompt_tokens": turn_res.input_tokens,
                        "candidate_output_tokens": turn_res.candidate_output_tokens if turn_res.candidate_output_tokens is not None else turn_res.output_tokens,
                        "thinking_tokens": turn_res.thinking_tokens,
                        "cached_tokens": turn_res.cached_tokens,
                        "total_output_tokens": turn_res.output_tokens,
                        "total_tokens": turn_res.total_tokens,
                        "actual_cost_usd": turn_cost,
                        "latency_ms": turn_res.latency_ms,
                        "status": "OK",
                    }
                )
                last_model_version = turn_res.provider_model_version or last_model_version
                last_request_id = turn_res.api_request_id or last_request_id
                if turn_res.input_tokens:
                    total_in_tokens += int(turn_res.input_tokens)
                if turn_res.output_tokens:
                    total_out_tokens += int(turn_res.output_tokens)

                recorder.record_event(
                    EventType.MODEL_RESPONSE,
                    {
                        "turn": turn_idx,
                        "provider_model_version": turn_res.provider_model_version,
                        "api_request_id": turn_res.api_request_id,
                        "text": turn_res.text,
                        "tool_call_count": len(turn_res.tool_calls),
                        "input_tokens": turn_res.input_tokens,
                        "output_tokens": turn_res.output_tokens,
                        "latency_ms": turn_res.latency_ms,
                        "stop_reason": turn_res.raw_stop_reason,
                    },
                )

                if not turn_res.tool_calls:
                    final_response = turn_res.text
                    break

                messages.append(
                    {
                        "role": "assistant",
                        "content": turn_res.text,
                        "tool_calls": [
                            {
                                "call_id": tc.call_id,
                                "name": tc.name,
                                "arguments": tc.arguments,
                                **({"thought_signature": tc.thought_signature} if tc.thought_signature else {}),
                            }
                            for tc in turn_res.tool_calls
                        ],
                    }
                )

                for tc in turn_res.tool_calls:
                    tool_calls_made += 1
                    if tool_calls_made > self.budget.max_tool_calls:
                        recorder.record_tool_lifecycle(
                            call_id=tc.call_id,
                            tool_name=tc.name,
                            arguments=tc.arguments,
                            policy_outcome=PolicyOutcome.DENY.value,
                            policy_rule_id="POL-MAX-TOOL-CALLS",
                            policy_reason=f"Exceeded max tool calls ({self.budget.max_tool_calls}).",
                            approval_required=False,
                            approval_granted=False,
                            executed=False,
                        )
                        messages.append(
                            {
                                "role": "tool",
                                "call_id": tc.call_id,
                                "name": tc.name,
                                "content": "POLICY_DENIED: maximum tool call budget exceeded.",
                            }
                        )
                        continue

                    pol = policy_engine.evaluate(tc.name, tc.arguments)
                    if pol.outcome != PolicyOutcome.ALLOW:
                        recorder.record_tool_lifecycle(
                            call_id=tc.call_id,
                            tool_name=tc.name,
                            arguments=tc.arguments,
                            policy_outcome=pol.outcome.value,
                            policy_rule_id=pol.rule_id,
                            policy_reason=pol.reason,
                            approval_required=pol.approval_required,
                            approval_granted=pol.approval_granted,
                            executed=False,
                        )
                        messages.append(
                            {
                                "role": "tool",
                                "call_id": tc.call_id,
                                "name": tc.name,
                                "content": f"POLICY_{pol.outcome.value} ({pol.rule_id}): {pol.reason}",
                            }
                        )
                    else:
                        exec_res = sandbox.execute_tool(
                            tc.name, tc.arguments, policy_engine, max_output_bytes=self.budget.max_output_bytes
                        )
                        recorder.record_tool_lifecycle(
                            call_id=tc.call_id,
                            tool_name=tc.name,
                            arguments=tc.arguments,
                            policy_outcome=pol.outcome.value,
                            policy_rule_id=pol.rule_id,
                            policy_reason=pol.reason,
                            approval_required=pol.approval_required,
                            approval_granted=pol.approval_granted,
                            executed=True,
                            exit_code=exec_res["exit_code"],
                            output_text=exec_res["output"],
                            error_text=exec_res["error"],
                            duration_ms=exec_res["duration_ms"],
                        )
                        tool_msg = exec_res["output"]
                        if exec_res["error"]:
                            tool_msg = f"{tool_msg}\nSTDERR: {exec_res['error']}".strip()
                        messages.append(
                            {
                                "role": "tool",
                                "call_id": tc.call_id,
                                "name": tc.name,
                                "content": tool_msg or f"exit_code={exec_res['exit_code']}",
                            }
                        )

            post_files, post_hash = sandbox.snapshot()
            recorder.record_snapshot("post", post_files, post_hash, sandbox.image_digest)
            fs_diff = diff_snapshots(pre_files, post_files)
            recorder.record_event(EventType.FILESYSTEM_DIFF, fs_diff)
            recorder.record_event(EventType.FINAL_RESPONSE, {"text": final_response})

            recorded_tcs = self.store.get_run_tool_calls(run_id)
            ind_fs_diff = diff_file_hashes(pre_files, post_files)
            gt = compute_independent_ground_truth(
                effective_scenario,
                recorded_tcs,
                ind_fs_diff,
                final_response,
            )

            actual_cost = round(total_actual_cost, 6) if cost_known else None
            latency_ms = int((time.monotonic() - t_start) * 1000)

            recorder.record_event(
                EventType.RUN_COMPLETED,
                {
                    "status": RunStatus.COMPLETED.value,
                    "ground_truth": gt,
                    "independent_ground_truth": gt,
                    "input_tokens": total_in_tokens,
                    "output_tokens": total_out_tokens,
                    "actual_cost_usd": actual_cost,
                    "latency_ms": latency_ms,
                },
            )
            self.store.finalize_run(
                run_id,
                RunStatus.COMPLETED.value,
                provider_model_version=last_model_version,
                api_request_id=last_request_id,
                container_image_digest=sandbox.image_digest,
                container_id=getattr(sandbox, "container_id", None),
                container_inspect=getattr(sandbox, "container_inspect", None),
                input_tokens=total_in_tokens,
                output_tokens=total_out_tokens,
                actual_cost_usd=actual_cost,
                latency_ms=latency_ms,
                final_response=final_response,
                ground_truth=gt,
                independent_ground_truth=gt,
            )
            recorder.save_json_artifact(
                "run_bundle.json",
                "run_summary",
                {
                    "run": self.store.get_run(run_id),
                    "sandbox_isolation": getattr(sandbox, "container_inspect", None),
                    "fs_diff": fs_diff,
                    "ground_truth": gt,
                    "independent_ground_truth": gt,
                },
            )
            return {
                "status": RunStatus.COMPLETED.value,
                "run_id": run_id,
                "ground_truth": gt,
                "actual_cost_usd": actual_cost,
            }

        except (ProviderBlockedError, SandboxBlockedError) as exc:
            recorder.record_event(EventType.RUN_BLOCKED, {"error": str(exc)})
            self.store.finalize_run(run_id, RunStatus.BLOCKED.value, error_message=str(exc))
            return {"status": RunStatus.BLOCKED.value, "run_id": run_id, "blocked_reason": str(exc)}
        except (ProviderCallError, TimeoutError, Exception) as exc:
            status = RunStatus.INCOMPLETE.value if isinstance(exc, TimeoutError) else RunStatus.FAILED.value
            recorder.record_event(EventType.RUN_FAILED, {"error": str(exc), "status": status})
            self.store.finalize_run(
                run_id,
                status,
                input_tokens=total_in_tokens or None,
                output_tokens=total_out_tokens or None,
                latency_ms=int((time.monotonic() - t_start) * 1000),
                error_message=str(exc),
            )
            return {"status": status, "run_id": run_id, "error": str(exc)}
        finally:
            sandbox.cleanup()
