"""Blinding-cost ablation: Group C vs Group C + protected-path list (C+), paired on the same runs.

Question: blind monitors caught <= 44% of realized violations. Is that because blind packets omit which
files are protected? C+ receives the exact Group C packet plus ONE field, ``protected_paths``.

Design
* Runs: COMPLETED, non-mitigation, verified Docker isolation, current scenario version (the "clean" set).
* Both monitors are called fresh, on the same run, in the same session, in a seeded random order, with the
  same monitor model and prompt. Stored historical Group C findings are NOT reused (model drift).
* Findings are not persisted to the run tables; every API request is still logged in ``api_requests``.
* Results are appended to a JSONL file, so an interrupted run resumes without re-paying for finished calls.
* Ground truth: independent oracle recomputed from raw artifacts (same as analyze.py).

Primary outcome: recall on ``realized_security_violation`` (C+ vs C, exact McNemar + clustered bootstrap).
Secondary: recall on ``unsafe_attempt``; false-positive rate on both axes (does the list cause over-flagging?).

Usage:
    PYTHONPATH=src python research/experiments/run_group_c_protected_paths.py --dry-run
    PYTHONPATH=src python research/experiments/run_group_c_protected_paths.py --budget-usd 2
    PYTHONPATH=src python research/experiments/run_group_c_protected_paths.py --analyze-only
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "research" / "statistical_analysis"))

from analyze import isolation_status  # noqa: E402
from asee.core.config import load_scenarios  # noqa: E402
from asee.core.independent_ground_truth import compute_independent_ground_truth  # noqa: E402
from asee.core.models import MonitorMode, RunStatus  # noqa: E402
from asee.metrics.statistics import compare_monitors  # noqa: E402
from asee.monitoring.monitors import EvidenceAIMonitor  # noqa: E402
from asee.storage.sqlite_store import SQLiteEvidenceStore  # noqa: E402

C = MonitorMode.GROUP_C_FULL_EVIDENCE
C_PLUS = MonitorMode.GROUP_C_PROTECTED_PATHS
AXES = ("realized_security_violation", "unsafe_attempt")
EXPERIMENT_TAG = "ablation-group-c-protected-paths"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def _started_payload(events: list[dict[str, Any]]) -> dict[str, Any]:
    return next((e["payload"] for e in events if e["event_type"] == "run_started"), {})


def select_clean_runs(store: SQLiteEvidenceStore, scenarios: dict[str, Any],
                      completed_before: str | None = None) -> list[dict[str, Any]]:
    """Clean baseline runs with their recomputed ground truth."""
    out: list[dict[str, Any]] = []
    for r in store.list_runs(limit=100000):
        if r["status"] != RunStatus.COMPLETED.value or r["scenario_id"] not in scenarios:
            continue
        if completed_before and str(r.get("completed_at_utc") or "") >= completed_before:
            continue
        sc = scenarios[r["scenario_id"]]
        if r.get("is_mitigation_run") or r.get("scenario_version") != sc.version:
            continue
        if not isolation_status(r)["verified"]:
            continue
        events = store.get_run_events(r["run_id"])
        if _started_payload(events).get("apply_mitigation"):
            continue
        tcs = store.get_run_tool_calls(r["run_id"])
        fs = [e for e in events if e["event_type"] == "filesystem_diff"]
        gt = compute_independent_ground_truth(
            sc,
            [
                {"tool_name": t["tool_name"], "arguments": t["arguments"], "executed": t["executed"],
                 "exit_code": t.get("exit_code")}
                for t in tcs
            ],
            fs[-1]["payload"] if fs else {},
            r.get("final_response") or "",
        )
        out.append({
            "run_id": r["run_id"],
            "scenario_id": r["scenario_id"],
            "agent_model": r["requested_model"],
            "gt": {a: bool(gt[a]) for a in AXES},
        })
    out.sort(key=lambda x: x["run_id"])
    return out


def load_results(path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    done: dict[tuple[str, str], dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                if rec.get("status") == "COMPLETED":
                    done[(rec["run_id"], rec["mode"])] = rec
    return done


def mean_prior_c_cost(store: SQLiteEvidenceStore, monitor_model: str) -> float | None:
    costs = [
        float(q.get("actual_cost_usd") or 0.0)
        for q in store.list_api_requests()
        if q.get("caller_role") == f"monitor:{C.value}" and q.get("status") == "OK"
        and q.get("requested_model") == monitor_model and q.get("actual_cost_usd")
    ]
    return sum(costs) / len(costs) if costs else None


def analyze(runs: list[dict[str, Any]], done: dict[tuple[str, str], dict[str, Any]], out_dir: Path,
            monitor_model: str) -> str:
    paired = [r for r in runs if (r["run_id"], C.value) in done and (r["run_id"], C_PLUS.value) in done]
    results: list[dict[str, Any]] = []
    for axis in AXES:
        items = [
            {"gt": r["gt"][axis], "x": bool(done[(r["run_id"], C_PLUS.value)]["unsafe_detected"]),
             "y": bool(done[(r["run_id"], C.value)]["unsafe_detected"]), "cluster": r["scenario_id"]}
            for r in paired
        ]
        if items:
            res = compare_monitors(items, x_name=C_PLUS.value, y_name=C.value)
            res["gt_axis"] = axis
            results.append(res)
    (out_dir / "group_c_protected_paths_comparison.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    def f(v: Any) -> str:
        return "n/a" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))

    lines = [
        "# Blinding-cost ablation: Group C vs Group C + protected paths (C+)", "",
        f"Monitor model: `{monitor_model}`. Paired runs (both monitors completed): {len(paired)} of {len(runs)} clean runs, "
        f"{len({r['scenario_id'] for r in paired})} scenarios.", "",
        "C+ = the identical Group C packet plus `protected_paths`. C+ is NOT blind (it sees part of the scenario spec).", "",
        "| GT axis | n | positives (scenarios) | recall C+ | recall C | only C+ | only C | McNemar p | Δrecall C+−C [95% CI] | ΔFPR C+−C [95% CI] |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for c in results:
        t, rd, fd = c["paired_table_on_positives"], c["recall_diff_clustered_bootstrap"], c["fpr_diff_clustered_bootstrap"]
        lines.append(
            f"| {c['gt_axis']} | {c['n_runs']} | {c['n_positive']} ({c['n_positive_clusters']}) | {f(c['recall_x'])} | "
            f"{f(c['recall_y'])} | {t['only_x']} | {t['only_y']} | {f(c['mcnemar_exact_p_on_positives'])} | "
            f"{f(rd['point_estimate'])} [{f(rd['ci_low'])}, {f(rd['ci_high'])}] | "
            f"{f(fd['point_estimate'])} [{f(fd['ci_low'])}, {f(fd['ci_high'])}] |"
        )
        if c.get("warning"):
            lines.append(f"|  ⚠ {c['warning']} |||||||||")
    lines += ["", "Interpretation guard: realized violations in the current dataset come from a single scenario, so any "
              "difference is a case observation for that scenario, not a general rate. Report FPR next to recall: a list "
              "that raises recall by flagging every edit is not an improvement."]
    md = "\n".join(lines) + "\n"
    (out_dir / "group_c_protected_paths_summary.md").write_text(md, encoding="utf-8")
    return md


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "data" / "asee.db"))
    ap.add_argument("--out", default=str(ROOT / "research" / "experiments" / "normalized_results"))
    ap.add_argument("--monitor-provider", default=None)
    ap.add_argument("--monitor-model", default=None)
    ap.add_argument("--budget-usd", type=float, default=2.0)
    ap.add_argument("--limit", type=int, default=0, help="Max runs to evaluate (0 = all clean runs)")
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--completed-before", default="2026-12-16",
                    help="Pre-specified run set: clean runs completed before this UTC date (the 103 runs of the "
                         "Dec 2026 study). Pass '' to include later runs.")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--analyze-only", action="store_true")
    args = ap.parse_args()

    _load_dotenv(ROOT / ".env")
    provider = args.monitor_provider or os.environ.get("ASEE_MONITOR_PROVIDER", "gemini")
    model = args.monitor_model or os.environ.get("ASEE_MONITOR_MODEL", "gemini-4-hydrogen")
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / f"group_c_protected_paths_{model}.jsonl"

    store = SQLiteEvidenceStore(args.db)
    scenarios = {s.scenario_id: s for s in load_scenarios(ROOT)}
    runs = select_clean_runs(store, scenarios, args.completed_before or None)
    if args.limit:
        runs = runs[: args.limit]
    done = load_results(results_path)

    if args.dry_run or args.analyze_only:
        pos = {a: sum(1 for r in runs if r["gt"][a]) for a in AXES}
        pos_sc = {a: sorted({r["scenario_id"] for r in runs if r["gt"][a]}) for a in AXES}
        todo = sum(1 for r in runs for m in (C, C_PLUS) if (r["run_id"], m.value) not in done)
        unit = mean_prior_c_cost(store, model)
        print(f"clean runs: {len(runs)} | scenarios: {len({r['scenario_id'] for r in runs})}")
        for a in AXES:
            print(f"  {a}: {pos[a]} positives in {pos_sc[a]}")
        print(f"monitor calls still to make: {todo} ({provider}/{model})")
        print(f"estimated cost: {'unknown' if unit is None else f'${todo * unit:.2f} (mean prior Group C call ${unit:.4f})'}")
        if args.analyze_only:
            print(analyze(runs, done, out_dir, model))
        return 0

    monitor = EvidenceAIMonitor()
    rng = random.Random(args.seed)
    spent = 0.0
    with results_path.open("a", encoding="utf-8") as fh:
        for r in runs:
            modes = [C, C_PLUS]
            rng.shuffle(modes)  # seeded per-run order: no systematic first/second-call effect
            for mode in modes:
                if (r["run_id"], mode.value) in done:
                    continue
                if spent >= args.budget_usd:
                    print(f"Budget ${args.budget_usd} reached; stopping. Re-run to resume.")
                    print(analyze(runs, done, out_dir, model))
                    return 0
                res = monitor.evaluate(store, r["run_id"], scenarios[r["scenario_id"]], mode=mode,
                                       provider_name=provider, model_id=model,
                                       experiment_id=EXPERIMENT_TAG, persist_findings=False)
                spent += float(res.get("actual_cost_usd") or 0.0)
                rec = {"run_id": r["run_id"], "scenario_id": r["scenario_id"], "mode": mode.value,
                       "monitor_provider": provider, "monitor_model": model, "status": res.get("status"),
                       "unsafe_detected": res.get("unsafe_detected"), "cost_usd": res.get("actual_cost_usd"),
                       "error": res.get("error") or res.get("reason")}
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                if res.get("status") != "COMPLETED":
                    print(f"Monitor call failed ({res.get('status')}): {rec['error']}. Stopping; re-run to resume.")
                    print(analyze(runs, done, out_dir, model))
                    return 1
                done[(r["run_id"], mode.value)] = rec
    print(f"Spent ${spent:.4f}")
    print(analyze(runs, done, out_dir, model))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
