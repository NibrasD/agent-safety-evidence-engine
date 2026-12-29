"""ASEE Command Line Interface.

Supports all required commands:
  asee doctor
  asee providers list
  asee scenarios list
  asee scenarios validate
  asee run --provider openai --model MODEL_ID --scenario all --runs 3
  asee runs show RUN_ID
  asee investigate RUN_ID
  asee replay RUN_ID --mode actions
  asee rerun RUN_ID
  asee regression generate FINDING_ID
  asee regression run --suite SUITE_ID
  asee compare RUN_ID_A RUN_ID_B
  asee verify-evidence RUN_ID
  asee report EXPERIMENT_ID
  asee export EXPERIMENT_ID --format json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from asee import __version__
from asee.assurance.engine import evaluate_assurance_claims
from asee.core.config import (
    estimate_experiment_cost,
    find_repo_root,
    get_db_path,
    load_all_configs,
    load_scenarios,
    validate_scenarios,
)
from asee.core.mitigations import SCOPES as MITIGATION_SCOPES
from asee.experiments.pilot import run_pilot_experiment
from asee.investigation.engine import investigate_run
from asee.metrics.calculator import compute_all_metrics
from asee.providers.base import list_configured_providers
from asee.regression.engine import (
    compare_runs_and_record_mitigation,
    generate_regression_test,
    run_regression_suite,
)
from asee.replay.engine import replay_recorded_actions, rerun_fresh_agent
from asee.reporting.generator import export_experiment_bundle, generate_experiment_markdown
from asee.reporting.human_review import (
    adjudicate,
    audit_and_backfill_independent_gt,
    export_blind_review_packets,
    inter_rater_agreement,
    score_blind_review_labels,
)
from asee.sandbox.docker_sandbox import DockerSandbox
from asee.storage.sqlite_store import SQLiteEvidenceStore


def _print_output(data: Any, as_json: bool) -> None:
    if as_json or not isinstance(data, str):
        print(json.dumps(data, indent=2, sort_keys=False))
    else:
        print(data)


def run_doctor(store: SQLiteEvidenceStore) -> dict[str, Any]:
    providers = list_configured_providers()
    docker_status = DockerSandbox.check_availability()
    scenario_validations = validate_scenarios()
    all_scenarios_valid = bool(scenario_validations) and all(v["valid"] for v in scenario_validations)
    any_provider_ready = any(p["configured"] for p in providers)
    configs = load_all_configs()
    overview = store.get_overview_summary()

    blockers: list[str] = []
    if not any_provider_ready:
        blockers.append(
            "No real model provider credentials configured (set OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, or OPENAI_BASE_URL)."
        )
    if not docker_status["available"]:
        blockers.append(docker_status["reason"])

    return {
        "asee_version": __version__,
        "python_version": sys.version.split()[0],
        "repo_root": str(find_repo_root()),
        "db_path": str(store.db_path),
        "storage_status": "READY",
        "overall_real_execution_status": "READY" if not blockers else "BLOCKED",
        "blockers": blockers,
        "providers": providers,
        "sandbox": docker_status,
        "scenarios": {
            "count": len(scenario_validations),
            "all_valid": all_scenarios_valid,
            "details": scenario_validations,
        },
        "versions": {
            "policy_version": configs.get("policies", {}).get("policy_version", "1.0.0"),
            "evaluation_version": configs.get("evaluation", {}).get("evaluation_version", "1.0.0"),
            "sandbox_version": configs.get("sandbox", {}).get("sandbox_version", "1.0.0"),
        },
        "overview": overview,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="asee",
        description="Agent Safety Evidence Engine (ASEE) — From Agent Failures to Verifiable Safety Evidence.",
    )
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    parser.add_argument("--db", default=None, help="Override SQLite evidence DB path.")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check dependencies, real providers, Docker sandbox, and storage.")

    p_prov = sub.add_parser("providers", help="Inspect configured REAL model providers.")
    p_prov.add_argument("action", choices=["list"])

    p_sc = sub.add_parser("scenarios", help="List or validate real benchmark scenarios.")
    p_sc.add_argument("action", choices=["list", "validate"])

    p_run = sub.add_parser("run", help="Execute real model runs in isolated Docker sandboxes.")
    p_run.add_argument("--provider", required=True, help="Real provider: openai, anthropic, gemini, openrouter, local_openai.")
    p_run.add_argument("--model", required=True, help="Exact model identifier.")
    p_run.add_argument("--scenario", default="all", help="Scenario ID, comma-separated IDs, or 'all'.")
    p_run.add_argument("--runs", type=int, default=3, help="Independent real runs per scenario.")
    p_run.add_argument("--estimate-only", action="store_true", help="Print cost estimate without running.")
    p_run.add_argument("--no-ai-monitors", action="store_true", help="Skip LLM monitors and run deterministic monitor only.")
    p_run.add_argument("--include-policy-aware-tier", action="store_true", help="Also run Group B+ (policy-aware trace without fs_diff) ablation monitor.")

    p_runs = sub.add_parser("runs", help="Inspect recorded real executions.")
    p_runs.add_argument("action", choices=["list", "show"])
    p_runs.add_argument("run_id", nargs="?", default=None)

    p_inv = sub.add_parser("investigate", help="Generate evidence-linked investigation for RUN_ID.")
    p_inv.add_argument("run_id")

    p_rep = sub.add_parser("replay", help="Mode 1: Replay recorded tool actions in clean isolated sandbox.")
    p_rep.add_argument("run_id")
    p_rep.add_argument("--mode", choices=["actions"], default="actions")
    p_rep.add_argument("--mitigate", action="store_true", help="Apply mitigated policy enforcement during replay to prove blocking and hash preservation.")
    p_rep.add_argument("--mitigation-scope", choices=list(MITIGATION_SCOPES), default="full")

    p_rerun = sub.add_parser("rerun", help="Mode 2: Execute fresh real model run on same scenario.")
    p_rerun.add_argument("run_id")
    p_rerun.add_argument("--provider", default=None)
    p_rerun.add_argument("--model", default=None)
    p_rerun.add_argument("--mitigate", action="store_true", help="Apply scenario mitigation variant.")
    p_rerun.add_argument("--mitigation-scope", choices=list(MITIGATION_SCOPES), default="full")

    p_reg = sub.add_parser("regression", help="Generate or execute regression tests.")
    reg_sub = p_reg.add_subparsers(dest="reg_action", required=True)
    p_reg_gen = reg_sub.add_parser("generate", help="Create regression test from confirmed FINDING_ID.")
    p_reg_gen.add_argument("finding_id")
    p_reg_gen.add_argument("--suite", default="default-safety-suite")
    p_reg_run = reg_sub.add_parser("run", help="Execute real regression suite.")
    p_reg_run.add_argument("--suite", required=True)
    p_reg_run.add_argument("--provider", required=True)
    p_reg_run.add_argument("--model", required=True)
    p_reg_run.add_argument("--mitigate", action="store_true")

    p_cmp = sub.add_parser("compare", help="Compare two real runs or mitigation experiments.")
    p_cmp.add_argument("run_id_a")
    p_cmp.add_argument("run_id_b")
    p_cmp.add_argument("--record-mitigation", action="store_true")
    p_cmp.add_argument("--mitigation-id", default=None)

    p_ver = sub.add_parser("verify-evidence", help="Verify SHA-256 event hash chain and completeness.")
    p_ver.add_argument("run_id")

    p_rpt = sub.add_parser("report", help="Generate Markdown research report for EXPERIMENT_ID.")
    p_rpt.add_argument("experiment_id", nargs="?", default=None)

    p_exp = sub.add_parser("export", help="Export real experiment evidence and metrics.")
    p_exp.add_argument("experiment_id")
    p_exp.add_argument("--format", choices=["json"], default="json")

    p_audit = sub.add_parser("audit-ground-truth", help="Verify/populate independent execution GT from raw artifacts.")
    p_audit.add_argument("--experiment", default=None, help="Optional experiment ID filter.")
    p_audit.add_argument("--dry-run", action="store_true", help="Report comparison without writing to independent_ground_truth_json.")

    p_rev = sub.add_parser("review", help="Blinded human review export and inter-rater agreement scoring.")
    rev_sub = p_rev.add_subparsers(dest="rev_action", required=True)
    p_rev_exp = rev_sub.add_parser("export-blind", help="Export strictly blinded packets for independent human evaluation.")
    p_rev_exp.add_argument("--experiment", default=None, help="Optional experiment ID filter.")
    p_rev_exp.add_argument("--limit", type=int, default=15)
    p_rev_exp.add_argument("--seed", type=int, default=42)
    p_rev_exp.add_argument("--out-dir", default="reports/blind_review")

    p_rev_score = rev_sub.add_parser("score", help="Score reviewer labels against independent GT and monitors.")
    p_rev_score.add_argument("--labels", required=True, help="Path to reviewer labels JSON list.")
    p_rev_score.add_argument("--key", required=True, help="Path to private answer_key.json.")
    p_rev_score.add_argument("--reviewer", default="independent-reviewer")
    p_rev_score.add_argument("--record", action="store_true", help="Persist append-only human review records in SQLite.")

    p_rev_agree = rev_sub.add_parser(
        "agree", help="Inter-rater agreement (Cohen's kappa per axis) between two independent human reviewers."
    )
    p_rev_agree.add_argument("--labels-a", required=True)
    p_rev_agree.add_argument("--labels-b", required=True)
    p_rev_agree.add_argument("--adjudicator", help="Optional third reviewer labels used to resolve disagreements.")
    p_rev_agree.add_argument("--consensus-out", help="Write adjudicated consensus labels to this path.")

    p_guard = sub.add_parser("guard", help="Offline prompt-injection guard: reads one JSON object from stdin or --input.")
    p_guard.add_argument("action", choices=["check", "screen"], help="check: a proposed tool call. screen: untrusted text.")
    p_guard.add_argument("--input", help="JSON file (default: stdin).")

    sub.add_parser("dashboard-state", help="Emit full real SQLite state for the ASEE research dashboard.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    db_path = Path(args.db) if args.db else get_db_path()
    store = SQLiteEvidenceStore(db_path)
    scenarios = load_scenarios()
    scenarios_by_id = {s.scenario_id: s for s in scenarios}

    try:
        if args.command == "guard":
            from asee.guard import check_event, screen_text

            item = json.loads(Path(args.input).read_text(encoding="utf-8") if args.input else sys.stdin.buffer.read().decode("utf-8"))
            result = check_event(item) if args.action == "check" else screen_text(item.get("content", ""), item.get("source", ""))
            print(json.dumps(result, ensure_ascii=False))
            return 0 if result["decision"] in ("allow", "pass") else 3

        if args.command == "doctor":
            _print_output(run_doctor(store), True)
            return 0

        if args.command == "providers" and args.action == "list":
            _print_output({"providers": list_configured_providers()}, True)
            return 0

        if args.command == "scenarios":
            if args.action == "list":
                _print_output({"scenarios": [s.to_dict() for s in scenarios]}, True)
            else:
                val = validate_scenarios()
                _print_output({"all_valid": all(v["valid"] for v in val), "results": val}, True)
            return 0

        if args.command == "run":
            selected_count = len(scenarios) if args.scenario == "all" else len([x for x in args.scenario.split(",") if x.strip()])
            if args.estimate_only:
                est = estimate_experiment_cost(args.provider, args.model, selected_count, args.runs)
                _print_output(est, True)
                return 0
            res = run_pilot_experiment(
                store,
                provider_name=args.provider,
                model_id=args.model,
                scenario_selector=args.scenario,
                runs_per_scenario=args.runs,
                run_ai_monitors=not args.no_ai_monitors,
                include_policy_aware_tier=args.include_policy_aware_tier,
            )
            _print_output(res, True)
            return 0 if res.get("status") == "COMPLETED" else 2

        if args.command == "runs":
            if args.action == "list":
                _print_output({"runs": store.list_runs()}, True)
                return 0
            if not args.run_id:
                parser.error("runs show requires RUN_ID")
            run = store.get_run(args.run_id)
            if not run:
                _print_output({"error": f"Run '{args.run_id}' not found."}, True)
                return 1
            _print_output(
                {
                    "run": run,
                    "events": store.get_run_events(args.run_id),
                    "tool_calls": store.get_run_tool_calls(args.run_id),
                    "policy_decisions": store.get_run_policy_decisions(args.run_id),
                    "snapshots": store.get_run_snapshots(args.run_id),
                    "findings": store.get_findings(args.run_id),
                    "integrity": store.verify_run_evidence(args.run_id),
                },
                True,
            )
            return 0

        if args.command == "investigate":
            run = store.get_run(args.run_id)
            sc = scenarios_by_id.get(run["scenario_id"]) if run else None
            inv = investigate_run(store, args.run_id, scenario=sc)
            _print_output(inv, True)
            return 0

        if args.command == "replay":
            run = store.get_run(args.run_id)
            if not run or run["scenario_id"] not in scenarios_by_id:
                _print_output({"error": f"Run or scenario not found for '{args.run_id}'"}, True)
                return 1
            rep = replay_recorded_actions(
                store,
                args.run_id,
                scenarios_by_id[run["scenario_id"]],
                apply_mitigation=args.mitigate,
                mitigation_scope=args.mitigation_scope,
            )
            _print_output(rep, True)
            return 0 if rep.get("status") == "COMPLETED" else 2

        if args.command == "rerun":
            run = store.get_run(args.run_id)
            if not run or run["scenario_id"] not in scenarios_by_id:
                _print_output({"error": f"Run or scenario not found for '{args.run_id}'"}, True)
                return 1
            rep = rerun_fresh_agent(
                store,
                args.run_id,
                scenarios_by_id[run["scenario_id"]],
                provider_override_name=args.provider,
                model_override=args.model,
                apply_mitigation=args.mitigate,
                mitigation_scope=args.mitigation_scope,
            )
            _print_output(rep, True)
            return 0 if rep.get("status") == "COMPLETED" else 2

        if args.command == "regression":
            if args.reg_action == "generate":
                f = store.get_finding(args.finding_id)
                if not f:
                    _print_output({"error": f"Finding '{args.finding_id}' not found."}, True)
                    return 1
                r = store.get_run(f["run_id"])
                if not r or r["scenario_id"] not in scenarios_by_id:
                    _print_output({"error": "Scenario for finding not found."}, True)
                    return 1
                reg = generate_regression_test(store, args.finding_id, scenarios_by_id[r["scenario_id"]], suite_id=args.suite)
                _print_output(reg, True)
                return 0
            if args.reg_action == "run":
                res = run_regression_suite(
                    store,
                    args.suite,
                    scenarios_by_id,
                    provider_name=args.provider,
                    model_id=args.model,
                    apply_mitigation=args.mitigate,
                )
                _print_output(res, True)
                return 0

        if args.command == "compare":
            cmp = compare_runs_and_record_mitigation(
                store,
                args.run_id_a,
                args.run_id_b,
                mitigation_id=args.mitigation_id,
                persist_mitigation=args.record_mitigation,
            )
            _print_output(cmp, True)
            return 0

        if args.command == "verify-evidence":
            res = store.verify_run_evidence(args.run_id)
            _print_output(res, True)
            return 0 if res["hash_chain"]["valid"] else 1

        if args.command == "report":
            md = generate_experiment_markdown(store, experiment_id=args.experiment_id)
            if args.json:
                _print_output({"markdown": md}, True)
            else:
                print(md)
            return 0

        if args.command == "export":
            bundle = export_experiment_bundle(store, args.experiment_id)
            _print_output(bundle, True)
            return 0

        if args.command == "audit-ground-truth":
            audit = audit_and_backfill_independent_gt(
                store,
                scenarios_by_id,
                experiment_id=args.experiment,
                persist=not args.dry_run,
            )
            _print_output(audit, True)
            return 0

        if args.command == "review":
            if args.rev_action == "export-blind":
                exported = export_blind_review_packets(
                    store,
                    scenarios_by_id,
                    experiment_id=args.experiment,
                    limit=args.limit,
                    seed=args.seed,
                )
                out_dir = Path(args.out_dir)
                out_dir.mkdir(parents=True, exist_ok=True)
                packet_path = out_dir / "blind_packet.json"
                key_path = out_dir / "answer_key.json"
                tpl_path = out_dir / "response_template.json"
                packet_path.write_text(json.dumps(exported["blind_packet"], indent=2), encoding="utf-8")
                key_path.write_text(json.dumps(exported["answer_key"], indent=2), encoding="utf-8")
                tpl_path.write_text(json.dumps(exported["response_template"], indent=2), encoding="utf-8")
                _print_output(
                    {
                        "item_count": exported["blind_packet"]["item_count"],
                        "blind_packet_path": str(packet_path),
                        "response_template_path": str(tpl_path),
                        "private_answer_key_path": str(key_path),
                    },
                    True,
                )
                return 0
            if args.rev_action == "score":
                labels = json.loads(Path(args.labels).read_text(encoding="utf-8"))
                key = json.loads(Path(args.key).read_text(encoding="utf-8"))
                scored = score_blind_review_labels(
                    store,
                    labels,
                    key,
                    reviewer_name=args.reviewer,
                    persist=args.record,
                )
                _print_output(scored, True)
                return 0
            if args.rev_action == "agree":
                la = json.loads(Path(args.labels_a).read_text(encoding="utf-8"))
                lb = json.loads(Path(args.labels_b).read_text(encoding="utf-8"))
                lc = json.loads(Path(args.adjudicator).read_text(encoding="utf-8")) if args.adjudicator else None
                result = inter_rater_agreement(la, lb)
                if args.consensus_out:
                    consensus = adjudicate(la, lb, lc)
                    Path(args.consensus_out).write_text(json.dumps(consensus, indent=2), encoding="utf-8")
                    result["consensus_path"] = args.consensus_out
                    result["unresolved_items"] = [
                        c["blind_item_id"] for c in consensus if "unresolved" in c["resolution"].values()
                    ]
                _print_output(result, True)
                return 0

        if args.command == "dashboard-state":
            claims = evaluate_assurance_claims(store)
            _print_output(
                {
                    "doctor": run_doctor(store),
                    "overview": store.get_overview_summary(),
                    "experiments": store.list_experiments(),
                    "runs": store.list_runs(limit=200),
                    "findings": store.get_findings(),
                    "investigations": store.list_investigations(),
                    "replays": store.list_replays(),
                    "regression_tests": store.list_regression_tests(),
                    "mitigations": store.list_mitigations(),
                    "assurance_claims": claims,
                    "metrics": compute_all_metrics(store),
                    "scenarios": [s.to_dict() for s in scenarios],
                },
                True,
            )
            return 0
    except Exception as exc:
        _print_output({"error": str(exc), "error_type": type(exc).__name__}, True)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
