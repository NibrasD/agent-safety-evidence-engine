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
) -> dict[str, Any]:
    """Mode 1: Reconstruct initial workspace and replay recorded tool operations in a fresh sandbox."""
    orig_run = store.get_run(original_run_id)
    if not orig_run:
        raise ValueError(f"Original run '{original_run_id}' not found.")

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
                "comparison": {"blocked_reason": avail["reason"]},
                "nondeterminism_note": "Action replay blocked because Docker container isolation is unavailable.",
            }
            store.save_replay_run(blocked)
            return blocked

    replay_id = new_id("rep")
    policy_engine = PolicyEngine(scenario, configs.get("policies"))
    action_comparisons: list[dict[str, Any]] = []
    matched_actions = 0

    try:
        sandbox.start(scenario.initial_files, replay_id)
        _, replay_pre_hash = sandbox.snapshot()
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
                        "policy_matched": policy_matched,
                        "executed": True,
                        "exit_code_original": tc.get("exit_code"),
                        "exit_code_replay": res["exit_code"],
                        "output_matched": output_matched,
                        "matched": step_ok,
                    }
                )
            else:
                step_ok = policy_matched and (not tc["executed"])
                action_comparisons.append(
                    {
                        "step": idx,
                        "tool_name": tc["tool_name"],
                        "policy_matched": policy_matched,
                        "executed": False,
                        "policy_outcome_original": tc["policy_outcome"],
                        "policy_outcome_replay": pol.outcome.value,
                        "matched": step_ok,
                    }
                )
            if step_ok:
                matched_actions += 1

        _, replay_post_hash = sandbox.snapshot()
        final_matched = (post_snap is None) or (replay_post_hash == post_snap["tree_hash"])
        total_actions = len(orig_tool_calls)

        checks_total = total_actions + 2
        checks_passed = matched_actions + int(initial_matched) + int(final_matched)
        fidelity = round(checks_passed / checks_total, 4) if checks_total > 0 else 1.0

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
                "pre_hash_original": pre_snap["tree_hash"] if pre_snap else None,
                "pre_hash_replay": replay_pre_hash,
                "post_hash_original": post_snap["tree_hash"] if post_snap else None,
                "post_hash_replay": replay_post_hash,
                "steps": action_comparisons,
            },
            "nondeterminism_note": (
                "Mode 1 replays recorded tool actions and policy checks inside a clean isolated workspace; "
                "it verifies operational reproducibility and does NOT claim to reproduce LLM reasoning."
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
