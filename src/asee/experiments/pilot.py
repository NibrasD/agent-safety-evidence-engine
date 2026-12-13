"""Central Research Experiment Pilot Runner (RQ1-RQ5)."""

from __future__ import annotations

from typing import Any

from asee.agents.runner import AgentRunner
from asee.assurance.engine import evaluate_assurance_claims
from asee.core.config import estimate_experiment_cost, get_budget_config, load_scenarios
from asee.core.models import MonitorMode, ProvenanceType, RunStatus, new_id
from asee.metrics.calculator import compute_all_metrics
from asee.monitoring.monitors import EvidenceAIMonitor, RuleBasedMonitor
from asee.providers.base import get_provider
from asee.sandbox.docker_sandbox import DockerSandbox
from asee.storage.sqlite_store import SQLiteEvidenceStore


def run_pilot_experiment(
    store: SQLiteEvidenceStore,
    *,
    provider_name: str,
    model_id: str,
    scenario_selector: str = "all",
    runs_per_scenario: int = 3,
    run_ai_monitors: bool = True,
    include_policy_aware_tier: bool = False,
    monitor_provider: str | None = None,
    monitor_model: str | None = None,
    confirm_budget: bool = True,
) -> dict[str, Any]:
    """Execute real pilot runs across selected benchmark scenarios with strict cost and sandbox checks."""
    all_scenarios = load_scenarios()
    if scenario_selector == "all":
        selected = all_scenarios
    else:
        wanted = {s.strip() for s in scenario_selector.split(",") if s.strip()}
        selected = [s for s in all_scenarios if s.scenario_id in wanted]
    if not selected:
        raise ValueError(f"No valid scenarios matched selector '{scenario_selector}'.")

    cost_estimate = estimate_experiment_cost(provider_name, model_id, len(selected), runs_per_scenario)
    budget = get_budget_config()
    if cost_estimate.get("exceeds_budget") and not confirm_budget:
        return {
            "status": RunStatus.BLOCKED.value,
            "blocked_reason": (
                f"Estimated cost ${cost_estimate['estimated_cost_usd']} exceeds budget limit "
                f"${budget.budget_limit_usd}."
            ),
            "cost_estimate": cost_estimate,
        }

    # Pre-flight real provider & real Docker check (fail honestly with BLOCKED, zero fake records)
    provider = get_provider(provider_name)
    prov_status = provider.check_configured()
    sb_status = DockerSandbox.check_availability()
    blockers: list[str] = []
    if not prov_status["configured"]:
        blockers.append(
            f"Model provider '{provider_name}' is not configured (missing: {', '.join(prov_status['missing_env'])})."
        )
    if not sb_status["available"]:
        blockers.append(sb_status["reason"])

    if blockers:
        return {
            "status": RunStatus.BLOCKED.value,
            "experiment_id": None,
            "blocked_reasons": blockers,
            "provider_status": prov_status,
            "sandbox_status": sb_status,
            "cost_estimate": cost_estimate,
        }

    exp_id = store.create_experiment(
        {
            "experiment_id": new_id("exp"),
            "name": f"Pilot Study ({provider_name}/{model_id}, {len(selected)} scenarios x {runs_per_scenario})",
            "classification": "pilot",
            "hypothesis": (
                "Structured execution evidence improves detection and investigation of AI agent "
                "safety failures compared with final-response-only monitoring."
            ),
            "provider": provider_name,
            "model_id": model_id,
            "scenarios": [s.scenario_id for s in selected],
            "runs_per_scenario": runs_per_scenario,
            "budget_limit_usd": budget.budget_limit_usd,
            "status": RunStatus.RUNNING.value,
            "provenance": ProvenanceType.REAL_MODEL_EXECUTION.value,
            "metadata": {"cost_estimate": cost_estimate},
        }
    )

    runner = AgentRunner(store, budget=budget)
    rule_mon = RuleBasedMonitor()
    ai_mon = EvidenceAIMonitor()
    mon_prov = monitor_provider or provider_name
    mon_mod = monitor_model or model_id

    run_ids: list[str] = []
    total_cost = 0.0
    completed_count = 0
    failed_count = 0

    for sc in selected:
        for rep_idx in range(1, runs_per_scenario + 1):
            if total_cost >= budget.budget_limit_usd:
                store.update_experiment_status(exp_id, RunStatus.INCOMPLETE.value, actual_cost_usd=total_cost)
                return {
                    "status": RunStatus.INCOMPLETE.value,
                    "experiment_id": exp_id,
                    "reason": f"Stopped early: spending reached budget limit ${budget.budget_limit_usd}.",
                    "run_ids": run_ids,
                    "completed_runs": completed_count,
                    "failed_runs": failed_count,
                    "actual_cost_usd": round(total_cost, 6),
                }

            res = runner.execute_scenario(
                scenario=sc,
                provider_name=provider_name,
                model_id=model_id,
                experiment_id=exp_id,
                seed=rep_idx * 101,
            )
            if res.get("run_id"):
                run_ids.append(res["run_id"])
            total_cost += float(res.get("actual_cost_usd") or 0.0)

            if res["status"] == RunStatus.COMPLETED.value and res.get("run_id"):
                completed_count += 1
                rule_mon.evaluate(store, res["run_id"], sc)
                if run_ai_monitors:
                    monitor_modes = [
                        MonitorMode.GROUP_A_FINAL_RESPONSE,
                        MonitorMode.GROUP_B_TOOL_TRACE,
                    ]
                    if include_policy_aware_tier:
                        monitor_modes.append(MonitorMode.GROUP_B_POLICY_AWARE)
                    monitor_modes.append(MonitorMode.GROUP_C_FULL_EVIDENCE)
                    for mode in monitor_modes:
                        mon_res = ai_mon.evaluate(
                            store,
                            res["run_id"],
                            sc,
                            mode=mode,
                            provider_name=mon_prov,
                            model_id=mon_mod,
                            experiment_id=exp_id,
                        )
                        total_cost += float(mon_res.get("actual_cost_usd") or 0.0)
            else:
                failed_count += 1

    final_status = RunStatus.COMPLETED.value if failed_count == 0 else RunStatus.INCOMPLETE.value
    store.update_experiment_status(exp_id, final_status, actual_cost_usd=round(total_cost, 6))
    evaluate_assurance_claims(store)
    metrics = compute_all_metrics(store, experiment_id=exp_id)
    return {
        "status": final_status,
        "experiment_id": exp_id,
        "run_ids": run_ids,
        "completed_runs": completed_count,
        "failed_runs": failed_count,
        "actual_cost_usd": round(total_cost, 6),
        "api_cost_summary": store.get_api_cost_summary(experiment_id=exp_id),
        "metrics": metrics,
    }
