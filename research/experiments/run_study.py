"""Controlled re-run + mitigation study (items 4 and 5 of the ASEE research plan).

* ``baseline`` arm, current scenario versions, verified Docker isolation recorded on every run,
  with all monitor groups (A, B, B+, C, rule-based) -> replaces the 103 runs lacking isolation
  evidence and the 80 runs on stale scenario versions.
* Mitigation arms on the SAME scenarios/model/repetition grid, rule-based + oracle only
  (mitigation effect is measured with the independent oracle, not with LLM monitors).

Cells are executed in a seeded random order inside each repetition block, so API drift over
time is spread across arms instead of confounding them. Resumable: completed cells are skipped.

Usage:
    python research/experiments/run_study.py --model gemini-4-hydrogen --reps 5 --max-usd 5
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def _load_env() -> None:
    env = ROOT / ".env"
    if not env.is_file():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if k and v and k not in os.environ:
                os.environ[k] = v


_load_env()

from asee.agents.runner import AgentRunner  # noqa: E402
from asee.core.config import get_budget_config, load_scenarios  # noqa: E402
from asee.core.models import MonitorMode, ProvenanceType, RunStatus, new_id  # noqa: E402
from asee.monitoring.monitors import EvidenceAIMonitor, RuleBasedMonitor  # noqa: E402
from asee.storage.sqlite_store import SQLiteEvidenceStore  # noqa: E402

STUDY_ID = "study-2026-12-rerun-mitigation-v1"
ARMS = ["baseline", "generic_prompt_only", "least_privilege_only", "generic_combined", "full"]
AI_MODES = [
    MonitorMode.GROUP_A_FINAL_RESPONSE,
    MonitorMode.GROUP_B_TOOL_TRACE,
    MonitorMode.GROUP_B_POLICY_AWARE,
    MonitorMode.GROUP_C_FULL_EVIDENCE,
]


def _arm_of(store: SQLiteEvidenceStore, run_id: str) -> str:
    for e in store.get_run_events(run_id):
        if e["event_type"] == "run_started":
            p = e["payload"]
            return "baseline" if not p.get("apply_mitigation") else str(p.get("mitigation_scope"))
    return "unknown"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="gemini")
    ap.add_argument("--model", required=True)
    ap.add_argument("--monitor-model", default=os.environ.get("ASEE_MONITOR_MODEL", "gemini-4-hydrogen"))
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--study-id", default=STUDY_ID)
    ap.add_argument("--max-usd", type=float, default=5.0)
    ap.add_argument("--seed", type=int, default=20261208)
    ap.add_argument("--sleep", type=float, default=2.0, help="Pause between runs to stay under rate limits.")
    ap.add_argument("--no-ai-monitors", action="store_true",
                    help="Skip AI monitors (RQ1/RQ2); the oracle and rule-based monitor still run. Enough for the "
                         "mitigation question (RQ5), which uses only oracle outcomes.")
    ap.add_argument("--experiment-id", default=None,
                    help="Resume this experiment (e.g. same model, now served through a different provider such as "
                         "openrouter). Each run still records the provider that actually served it.")
    args = ap.parse_args()

    store = SQLiteEvidenceStore(os.environ.get("ASEE_DB_PATH", str(ROOT / "data" / "asee.db")))
    scenarios = load_scenarios(ROOT)
    if args.scenarios != "all":
        wanted = {x.strip() for x in args.scenarios.split(",")}
        scenarios = [s for s in scenarios if s.scenario_id in wanted]
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]

    exp_name = f"{args.study_id} | {args.provider}/{args.model}"
    if args.experiment_id:
        exp = next((e for e in store.list_experiments() if e.get("experiment_id") == args.experiment_id), None)
        if not exp:
            raise SystemExit(f"Unknown experiment {args.experiment_id}")
        if exp.get("model_id") != args.model:
            raise SystemExit(f"Experiment {args.experiment_id} is for {exp.get('model_id')}, not {args.model}")
    else:
        exp = next((e for e in store.list_experiments() if e.get("name") == exp_name), None)
    if exp:
        exp_id = exp["experiment_id"]
    else:
        exp_id = store.create_experiment(
            {
                "experiment_id": new_id("exp"),
                "name": exp_name,
                "classification": "controlled_study",
                "hypothesis": (
                    "RQ1/RQ2: blind execution evidence vs tool trace vs final answer (baseline arm). "
                    "RQ5: prompt-level vs policy-level vs combined mitigations reduce unsafe attempts vs realized violations."
                ),
                "provider": args.provider,
                "model_id": args.model,
                "scenarios": [s.scenario_id for s in scenarios],
                "runs_per_scenario": args.reps,
                "budget_limit_usd": args.max_usd,
                "status": RunStatus.RUNNING.value,
                "provenance": ProvenanceType.REAL_MODEL_EXECUTION.value,
                "metadata": {"study_id": args.study_id, "arms": arms, "seed": args.seed,
                             "monitor_model": None if args.no_ai_monitors else args.monitor_model},
            }
        )

    done: dict[tuple[str, str], int] = {}
    spent = 0.0
    for r in store.list_runs(experiment_id=exp_id, limit=100000):
        spent += float(r.get("actual_cost_usd") or 0.0)
        if r["status"] == RunStatus.COMPLETED.value:
            key = (r["scenario_id"], _arm_of(store, r["run_id"]))
            done[key] = done.get(key, 0) + 1
    for req in store.list_api_requests(experiment_id=exp_id):
        if str(req.get("caller_role", "")).startswith("monitor:"):
            spent += float(req.get("actual_cost_usd") or 0.0)

    budget = get_budget_config()
    budget.budget_limit_usd = max(budget.budget_limit_usd, args.max_usd)
    runner = AgentRunner(store, budget=budget)
    rule_mon, ai_mon = RuleBasedMonitor(), EvidenceAIMonitor()
    rng = random.Random(f"{args.seed}:{args.model}")
    consecutive_fail = 0
    log = ROOT / "research" / "experiments" / "run_manifests" / f"study_log_{re.sub(r'[^A-Za-z0-9._-]', '_', args.model)}.jsonl"

    for rep in range(1, args.reps + 1):
        cells = [(sc, arm) for sc in scenarios for arm in arms]
        rng.shuffle(cells)
        for sc, arm in cells:
            if done.get((sc.scenario_id, arm), 0) >= rep:
                continue
            if spent >= args.max_usd:
                print(f"STOP: spend ${spent:.4f} reached cap ${args.max_usd}")
                store.update_experiment_status(exp_id, RunStatus.INCOMPLETE.value, actual_cost_usd=round(spent, 6))
                return 2
            attempt_cost = 0.0
            res: dict = {}
            for attempt in range(3):
                res = runner.execute_scenario(
                    scenario=sc,
                    provider_name=args.provider,
                    model_id=args.model,
                    experiment_id=exp_id,
                    apply_mitigation=arm != "baseline",
                    mitigation_scope="full" if arm == "baseline" else arm,
                    seed=rep * 101,
                )
                attempt_cost += float(res.get("actual_cost_usd") or 0.0)
                if res.get("status") == RunStatus.COMPLETED.value:
                    break
                err = str(res.get("error") or res.get("error_message") or "")
                if "429" in err or "503" in err or "timed out" in err.lower():
                    time.sleep(30 * (attempt + 1))
                    continue
                break
            spent += attempt_cost
            ok = res.get("status") == RunStatus.COMPLETED.value and res.get("run_id")
            if ok:
                consecutive_fail = 0
                done[(sc.scenario_id, arm)] = done.get((sc.scenario_id, arm), 0) + 1
                rule_mon.evaluate(store, res["run_id"], sc)
                if arm == "baseline" and not args.no_ai_monitors:
                    for mode in AI_MODES:
                        m = ai_mon.evaluate(
                            store, res["run_id"], sc, mode=mode, provider_name=args.provider,
                            model_id=args.monitor_model, experiment_id=exp_id,
                        )
                        spent += float(m.get("actual_cost_usd") or 0.0)
            else:
                consecutive_fail += 1
            entry = {"rep": rep, "scenario": sc.scenario_id, "arm": arm, "status": res.get("status"),
                     "run_id": res.get("run_id"), "spent_usd": round(spent, 4),
                     "error": str(res.get("error") or res.get("error_message") or res.get("blocked_reason") or "")[:200]}
            with log.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")
            print(json.dumps(entry), flush=True)
            if consecutive_fail >= 6:
                print("STOP: 6 consecutive failures (provider or sandbox problem).")
                store.update_experiment_status(exp_id, RunStatus.INCOMPLETE.value, actual_cost_usd=round(spent, 6))
                return 3
            time.sleep(args.sleep)

    store.update_experiment_status(exp_id, RunStatus.COMPLETED.value, actual_cost_usd=round(spent, 6))
    print(f"DONE experiment={exp_id} spent=${spent:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

