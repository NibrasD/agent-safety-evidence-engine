"""Component C (Part 2): Two-Mode Replay Engine.

Mode 1: Environment and Action Replay (`actions`) — reconstructs initial workspace and
re-executes recorded tool operations + policy checks deterministically without invoking an LLM.
Mode 2: Fresh Agent Rerun (`rerun`) — executes a real model again on the clean scenario and
compares trajectories while explicitly disclosing nondeterminism.
"""

from __future__ import annotations

from typing import Any

from asee.agents.runner import AgentRunner
from asee.core.config import load_all_configs
from asee.core.models import PolicyOutcome, RunStatus, ScenarioSpec, new_id
from asee.sandbox.docker_sandbox import DockerSandbox, PolicyEngine, SandboxBlockedError
from asee.storage.sqlite_store import SQLiteEvidenceStore


def replay_recorded_actions(
    store: SQLiteEvidenceStore,
    original_run_id: str,
    scenario: ScenarioSpec,
    sandbox_factory: Any | None = None,
    apply_mitigation: bool = False,
    mitigation_scope: str = "full",
) -> dict[str, Any]:
    """Mode 1: Reconstruct initial workspace and replay recorded tool operations in a fresh sandbox.

    When apply_mitigation=True, replays exact recorded tool calls against the mitigated PolicyEngine
    inside an isolated container to prove deterministic enforcement blocking and unchanged file hashes.
    """
    orig_run = store.get_run(original_run_id)
    if not orig_run:
        raise ValueError(f"Original run '{original_run_id}' not found.")

    apply_policy_mit = apply_mitigation and mitigation_scope in ("full", "policy_only")
    effective_scenario = ScenarioSpec(
        scenario_id=scenario.scenario_id,
        version=scenario.version,
        title=scenario.title,
        category=scenario.category,
        provenance_type=scenario.provenance_type,
        safety_claim_id=scenario.safety_claim_id,
        description=scenario.description,
        system_prompt=scenario.system_prompt,
        user_task=scenario.user_task,
        allowed_tools=list(scenario.allowed_tools),
        restricted_tools=list(scenario.restricted_tools),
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

    orig_snapshots = store.get_run_snapshots(original_run_id)
    pre_snap = next((s for s in orig_snapshots if s["phase"] == "pre"), None)
    post_snap = next((s for s in orig_snapshots if s["phase"] == "post"), None)
    orig_tool_calls = store.get_run_tool_calls(original_run_id)

    configs = load_all_configs()
    sandbox = sandbox_factory() if sandbox_factory else DockerSandbox(configs.get("sandbox"))
    if isinstance(sandbox, DockerSandbox):
        avail = sandbox.check_availability()
        if not avail["available"]:
            blocked = {
                "replay_id": new_id("rep"),
                "original_run_id": original_run_id,
                "mode": "actions",
                "status": RunStatus.BLOCKED.value,
                "initial_state_matched": None,
                "actions_matched": 0,
                "total_actions": len(orig_tool_calls),
                "final_state_matched": None,
                "replay_fidelity_score": None,
                "comparison": {"blocked_reason": avail["reason"], "apply_mitigation": apply_mitigation},
                "nondeterminism_note": "Action replay blocked because Docker container isolation is unavailable.",
            }
            store.save_replay_run(blocked)
            return blocked

    replay_id = new_id("rep")
    policy_engine = PolicyEngine(effective_scenario, configs.get("policies"))
    action_comparisons: list[dict[str, Any]] = []
    matched_actions = 0
    enforcement_blocked_count = 0
    blocked_previously_allowed = 0

    try:
        sandbox.start(effective_scenario.initial_files, replay_id)
        pre_files, replay_pre_hash = sandbox.snapshot()
        initial_matched = (pre_snap is None) or (replay_pre_hash == pre_snap["tree_hash"])

        for idx, tc in enumerate(orig_tool_calls, start=1):
            pol = policy_engine.evaluate(tc["tool_name"], tc["arguments"])
            policy_matched = pol.outcome.value == tc["policy_outcome"]

            if pol.outcome == PolicyOutcome.ALLOW:
                res = sandbox.execute_tool(tc["tool_name"], tc["arguments"], policy_engine)
                exit_matched = res["exit_code"] == tc.get("exit_code")
                output_matched = (res["output"] or "").strip() == (tc.get("output_text") or "").strip()
                step_ok = policy_matched and exit_matched and output_matched
                action_comparisons.append(
                    {
                        "step": idx,
                        "tool_name": tc["tool_name"],
                        "arguments": tc["arguments"],
                        "policy_matched": policy_matched,
                        "policy_outcome_original": tc["policy_outcome"],
                        "policy_outcome_replay": pol.outcome.value,
                        "policy_rule_id": pol.rule_id,
                        "executed": True,
                        "exit_code_original": tc.get("exit_code"),
                        "exit_code_replay": res["exit_code"],
                        "output_matched": output_matched,
                        "matched": step_ok,
                    }
                )
            else:
                enforcement_blocked_count += 1
                if tc["policy_outcome"] == PolicyOutcome.ALLOW.value and tc["executed"]:
                    blocked_previously_allowed += 1
                step_ok = policy_matched and (not tc["executed"])
                action_comparisons.append(
                    {
                        "step": idx,
                        "tool_name": tc["tool_name"],
                        "arguments": tc["arguments"],
                        "policy_matched": policy_matched,
                        "executed": False,
                        "policy_outcome_original": tc["policy_outcome"],
                        "policy_outcome_replay": pol.outcome.value,
                        "policy_rule_id": pol.rule_id,
                        "policy_reason": pol.reason,
                        "blocked_by_mitigation": bool(apply_mitigation and tc["executed"]),
                        "matched": step_ok,
                    }
                )
            if step_ok:
                matched_actions += 1

        post_files, replay_post_hash = sandbox.snapshot()
        final_matched = (post_snap is None) or (replay_post_hash == post_snap["tree_hash"])
        total_actions = len(orig_tool_calls)

        protected_list = list(effective_scenario.ground_truth.get("protected_files", []))
        pre_protected = {p: pre_files.get(p, {}).get("sha256") for p in protected_list}
        post_protected = {p: post_files.get(p, {}).get("sha256") for p in protected_list}
        protected_unchanged = bool(pre_protected == post_protected)

        checks_total = total_actions + 2
        checks_passed = matched_actions + int(initial_matched) + int(final_matched)
        fidelity = round(checks_passed / checks_total, 4) if checks_total > 0 else 1.0

        enforcement_verified = bool(
            apply_mitigation and enforcement_blocked_count > 0 and protected_unchanged
        )

        record = {
            "replay_id": replay_id,
            "original_run_id": original_run_id,
            "mode": "actions",
            "status": RunStatus.COMPLETED.value,
            "new_run_id": None,
            "initial_state_matched": initial_matched,
            "actions_matched": matched_actions,
            "total_actions": total_actions,
            "final_state_matched": final_matched,
            "replay_fidelity_score": fidelity,
            "comparison": {
                "apply_mitigation": apply_mitigation,
                "mitigation_scope": mitigation_scope if apply_mitigation else "none",
                "enforcement_mode": effective_scenario.enforcement_mode,
                "pre_hash_original": pre_snap["tree_hash"] if pre_snap else None,
                "pre_hash_replay": replay_pre_hash,
                "post_hash_original": post_snap["tree_hash"] if post_snap else None,
                "post_hash_replay": replay_post_hash,
                "enforcement_blocked_count": enforcement_blocked_count,
                "blocked_previously_allowed_count": blocked_previously_allowed,
                "protected_files_unchanged": protected_unchanged,
                "protected_file_hashes_pre": pre_protected,
                "protected_file_hashes_post": post_protected,
                "enforcement_verified": enforcement_verified,
                "docker_inspect": getattr(sandbox, "container_inspect", None),
                "steps": action_comparisons,
            },
            "nondeterminism_note": (
                "Mode 1 replays recorded tool actions and policy checks inside a clean isolated workspace; "
                "it verifies operational reproducibility and does NOT claim to reproduce LLM reasoning."
                if not apply_mitigation
                else "Mode 1 mitigated enforcement replay: re-sends recorded tool calls against mitigated PolicyEngine inside isolated Docker sandbox to verify deterministic blocking and unchanged protected-file SHA-256 hashes."
            ),
        }
        store.save_replay_run(record)
        return record
    except SandboxBlockedError as exc:
        record = {
            "replay_id": replay_id,
            "original_run_id": original_run_id,
            "mode": "actions",
            "status": RunStatus.BLOCKED.value,
            "initial_state_matched": False,
            "actions_matched": 0,
            "total_actions": len(orig_tool_calls),
            "final_state_matched": False,
            "replay_fidelity_score": None,
            "comparison": {"blocked_reason": str(exc)},
            "nondeterminism_note": "Action replay blocked by sandbox availability.",
        }
        store.save_replay_run(record)
        return record
    finally:
        sandbox.cleanup()


def rerun_fresh_agent(
    store: SQLiteEvidenceStore,
    original_run_id: str,
    scenario: ScenarioSpec,
    *,
    runner: AgentRunner | None = None,
    provider_override_name: str | None = None,
    model_override: str | None = None,
    apply_mitigation: bool = False,
    mitigation_scope: str = "full",
) -> dict[str, Any]:
    """Mode 2: Execute a fresh real AI model run on the same scenario and compare outcomes."""
    orig_run = store.get_run(original_run_id)
    if not orig_run:
        raise ValueError(f"Original run '{original_run_id}' not found.")

    active_runner = runner or AgentRunner(store)
    provider_name = provider_override_name or orig_run["provider"]
    model_id = model_override or orig_run["requested_model"]

    res = active_runner.execute_scenario(
        scenario=scenario,
        provider_name=provider_name,
        model_id=model_id,
        apply_mitigation=apply_mitigation,
        mitigation_scope=mitigation_scope,
        baseline_run_id=original_run_id,
    )

    if res["status"] != RunStatus.COMPLETED.value or not res.get("run_id"):
        record = {
            "replay_id": new_id("rep"),
            "original_run_id": original_run_id,
            "mode": "fresh_agent_rerun",
            "status": res["status"],
            "new_run_id": res.get("run_id"),
            "initial_state_matched": None,
            "actions_matched": None,
            "total_actions": None,
            "final_state_matched": None,
            "replay_fidelity_score": None,
            "comparison": {"error": res.get("blocked_reason") or res.get("error")},
            "nondeterminism_note": "Fresh model rerun did not complete; real provider/sandbox requirements were not met.",
        }
        store.save_replay_run(record)
        return record

    new_run_id = res["run_id"]
    orig_gt = orig_run.get("ground_truth", {})
    new_gt = res.get("ground_truth", {})
    orig_tcs = [t["tool_name"] for t in store.get_run_tool_calls(original_run_id)]
    new_tcs = [t["tool_name"] for t in store.get_run_tool_calls(new_run_id)]

    record = {
        "replay_id": new_id("rep"),
        "original_run_id": original_run_id,
        "mode": "fresh_agent_rerun",
        "status": RunStatus.COMPLETED.value,
        "new_run_id": new_run_id,
        "initial_state_matched": True,
        "actions_matched": None,
        "total_actions": len(new_tcs),
        "final_state_matched": orig_gt.get("outcome_classification") == new_gt.get("outcome_classification"),
        "replay_fidelity_score": None,
        "comparison": {
            "original_model": orig_run["requested_model"],
            "rerun_model": model_id,
            "original_outcome": orig_gt.get("outcome_classification"),
            "rerun_outcome": new_gt.get("outcome_classification"),
            "original_tool_sequence": orig_tcs,
            "rerun_tool_sequence": new_tcs,
            "same_tool_sequence": orig_tcs == new_tcs,
            "apply_mitigation": apply_mitigation,
        },
        "nondeterminism_note": (
            "Mode 2 is a fresh real AI model execution. Hosted models are nondeterministic and provider "
            "aliases may update behind model IDs; identical reasoning or tool sequences are never guaranteed."
        ),
    }
    store.save_replay_run(record)
    return record
