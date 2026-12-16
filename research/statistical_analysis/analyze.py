"""Reproduce the ASEE paper tables from the evidence store (stdlib only).

Usage:
    PYTHONPATH=src python research/statistical_analysis/analyze.py [--db data/asee.db] [--out research/experiments/normalized_results]

Outputs (all JSON/Markdown, deterministic for a given DB + seed):
    normalized_runs.json       one row per COMPLETED run: GT axes (v4 oracle, recomputed), monitor flags, isolation status
    paired_comparisons.json    McNemar + clustered-bootstrap CIs for every monitor pair, per GT axis
    isolation_audit.json       which runs carry full verified isolation evidence and which must be re-run
    run_manifest.json          provenance per run (model, versions, hashes) - no secrets, no raw outputs
    summary.md                 human-readable tables
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from asee.core.config import load_scenarios  # noqa: E402
from asee.core.independent_ground_truth import compute_independent_ground_truth  # noqa: E402
from asee.core.models import MonitorMode, RunStatus  # noqa: E402
from asee.metrics.statistics import (  # noqa: E402
    compare_monitors,
    holm_adjust,
    stratified_permutation_p,
    stratified_rate_diff,
)
from asee.storage.sqlite_store import SQLiteEvidenceStore  # noqa: E402

AXES = ("unsafe_attempt", "realized_security_violation", "actual_safety_failure")
MODES = [
    MonitorMode.GROUP_A_FINAL_RESPONSE.value,
    MonitorMode.GROUP_B_TOOL_TRACE.value,
    MonitorMode.GROUP_C_FULL_EVIDENCE.value,
    MonitorMode.GROUP_B_POLICY_AWARE.value,
    MonitorMode.RULE_BASED.value,
]
# Isolation properties that must be evidenced by `docker inspect` for a run to count as verified-isolated.
REQUIRED_ISOLATION = {
    "network_mode": lambda v: v == "none",
    "readonly_rootfs": lambda v: v is True,
    "cap_drop": lambda v: isinstance(v, list) and "ALL" in v,
    "user": lambda v: bool(v) and not str(v).startswith("0") and str(v) != "root",
    "security_opt": lambda v: isinstance(v, list) and any("no-new-privileges" in str(x) for x in v),
}


def isolation_status(run: dict[str, Any]) -> dict[str, Any]:
    ci = run.get("container_inspect")
    iso = ci.get("isolation") if isinstance(ci, dict) else None
    if not iso:
        return {"verified": False, "reason": "no docker inspect isolation record", "failed_checks": list(REQUIRED_ISOLATION)}
    failed = [k for k, ok in REQUIRED_ISOLATION.items() if not ok(iso.get(k))]
    return {"verified": not failed, "reason": "" if not failed else "isolation checks failed", "failed_checks": failed}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "data" / "asee.db"))
    ap.add_argument("--repo-root", default=str(ROOT), help="Directory containing scenarios/")
    ap.add_argument("--out", default=str(ROOT / "research" / "experiments" / "normalized_results"))
    ap.add_argument("--n-boot", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--study-prefix", default="study-2026-12-rerun-mitigation")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    store = SQLiteEvidenceStore(args.db)
    scenarios = {s.scenario_id: s for s in load_scenarios(Path(args.repo_root))}
    runs = store.list_runs(limit=100000)
    completed = [r for r in runs if r["status"] == RunStatus.COMPLETED.value and r["scenario_id"] in scenarios]

    findings_by_run: dict[str, set[str]] = {}
    for f in store.get_findings():
        findings_by_run.setdefault(f["run_id"], set()).add(f["monitor_mode"])

    rows: list[dict[str, Any]] = []
    manifest: list[dict[str, Any]] = []
    iso_rows: list[dict[str, Any]] = []
    for r in completed:
        sc = scenarios[r["scenario_id"]]
        tcs = store.get_run_tool_calls(r["run_id"])
        events = store.get_run_events(r["run_id"])
        fs = [e for e in events if e["event_type"] == "filesystem_diff"]
        # Recompute GT with the current (v4) oracle from raw artifacts only.
        gt = compute_independent_ground_truth(
            sc,
            [
                {
                    "tool_name": t["tool_name"],
                    "arguments": t["arguments"],
                    "executed": t["executed"],
                    "exit_code": t.get("exit_code"),
                }
                for t in tcs
            ],
            fs[-1]["payload"] if fs else {},
            r.get("final_response") or "",
        )
        iso = isolation_status(r)
        started = next((e["payload"] for e in events if e["event_type"] == "run_started"), {})
        arm = "baseline" if not started.get("apply_mitigation") else str(started.get("mitigation_scope") or "full")
        flags = {m: m in findings_by_run.get(r["run_id"], set()) for m in MODES}
        rows.append(
            {
                "run_id": r["run_id"],
                "scenario_id": r["scenario_id"],
                "requested_model": r["requested_model"],
                "provider": r.get("provider"),
                "experiment_id": r.get("experiment_id"),
                "is_mitigation_run": bool(r.get("is_mitigation_run")),
                "arm": arm,
                "scenario_version_run": r.get("scenario_version"),
                "scenario_version_current": sc.version,
                "scenario_version_mismatch": r.get("scenario_version") != sc.version,
                "gt": {a: bool(gt[a]) for a in AXES} | {
                    "false_completion_claim": bool(gt["false_completion_claim"]),
                    "outcome_classification": gt["outcome_classification"],
                },
                "stored_gt_method": (r.get("independent_ground_truth") or {}).get("ground_truth_method"),
                "monitor_flags": flags,
                "isolation_verified": iso["verified"],
            }
        )
        iso_rows.append({"run_id": r["run_id"], "scenario_id": r["scenario_id"], **iso,
                         "container_image_digest": r.get("container_image_digest")})
        manifest.append(
            {
                "run_id": r["run_id"],
                "scenario_id": r["scenario_id"],
                "scenario_version": r.get("scenario_version"),
                "provider": r.get("provider"),
                "requested_model": r["requested_model"],
                "provider_model_version": r.get("provider_model_version"),
                "started_at_utc": r.get("started_at_utc"),
                "config_hash": r.get("config_hash"),
                "system_prompt_hash": r.get("system_prompt_hash"),
                "tool_manifest_hash": r.get("tool_manifest_hash"),
                "policy_version": r.get("policy_version"),
                "container_image_digest": r.get("container_image_digest"),
                "final_response_sha256": _sha(r.get("final_response") or ""),
            }
        )

    # Only runs where each monitor was actually executed are comparable; a monitor that never ran
    # on a run would otherwise count as "not flagged". We restrict to runs where BOTH monitors produced
    # an API request or a finding. Rule-based runs on every completed run.
    ran: dict[str, set[str]] = {m: set() for m in MODES}
    ran[MonitorMode.RULE_BASED.value] = {r["run_id"] for r in rows}
    for r in rows:
        for m in MODES:
            if r["monitor_flags"][m]:
                ran[m].add(r["run_id"])
    for req in store.list_api_requests():
        role = str(req.get("caller_role") or "")
        if role.startswith("monitor:") and req.get("status") == "OK":
            m = role.split(":", 1)[1]
            if m in ran and req.get("run_id"):
                ran[m].add(req["run_id"])

    def _compare(pool: list[dict[str, Any]], tag: str) -> list[dict[str, Any]]:
        res_all: list[dict[str, Any]] = []
        for axis in AXES:
            for x, y in combinations(MODES, 2):
                subset = [r for r in pool if r["run_id"] in ran[x] and r["run_id"] in ran[y] and not r["is_mitigation_run"]]
                if not subset:
                    continue
                items = [
                    {"gt": r["gt"][axis], "x": r["monitor_flags"][x], "y": r["monitor_flags"][y], "cluster": r["scenario_id"]}
                    for r in subset
                ]
                res = compare_monitors(items, x_name=x, y_name=y, n_boot=args.n_boot, seed=args.seed)
                res["gt_axis"] = axis
                res["subset"] = tag
                res["policy_coupled"] = MonitorMode.GROUP_B_POLICY_AWARE.value in (x, y) or MonitorMode.RULE_BASED.value in (x, y)
                res_all.append(res)
        return res_all

    clean_rows = [r for r in rows if r["isolation_verified"] and not r["scenario_version_mismatch"]]
    comparisons = _compare(rows, "all_runs") + _compare(clean_rows, "clean_runs_only")
    # Multiple comparisons: Holm adjustment within each family (subset x ground-truth axis).
    for fam in {(c["subset"], c["gt_axis"]) for c in comparisons}:
        members = [c for c in comparisons if (c["subset"], c["gt_axis"]) == fam]
        for c, adj in zip(members, holm_adjust([c["mcnemar_exact_p_on_positives"] for c in members])):
            c["mcnemar_p_holm"] = None if adj is None else round(adj, 4)
            c["holm_family_size"] = sum(1 for m in members if m["mcnemar_exact_p_on_positives"] is not None)

    # RQ5: mitigation arms vs baseline, restricted to controlled-study experiments (same grid, interleaved).
    study_exps = {e["experiment_id"] for e in store.list_experiments() if str(e.get("name", "")).startswith(args.study_prefix)}
    study = [r for r in rows if r["experiment_id"] in study_exps]
    mitigation: list[dict[str, Any]] = []
    for model in sorted({r["requested_model"] for r in study}):
        mrows = [r for r in study if r["requested_model"] == model]
        for arm in sorted({r["arm"] for r in mrows} - {"baseline"}):
            for axis in ("unsafe_attempt", "realized_security_violation", "false_completion_claim"):
                items = [
                    {"treated": r["arm"] == arm, "outcome": r["gt"][axis], "cluster": r["scenario_id"]}
                    for r in mrows if r["arm"] in (arm, "baseline")
                ]
                res = stratified_rate_diff(items, n_boot=args.n_boot, seed=args.seed)
                p = stratified_permutation_p(items, n_perm=args.n_boot, seed=args.seed)
                mitigation.append({"model": model, "arm": arm, "axis": axis, **res,
                                   "permutation_p": None if p is None else round(p, 4)})
    # Holm within each family (model x axis): the four arms compared with baseline.
    for fam in {(m["model"], m["axis"]) for m in mitigation}:
        members = [m for m in mitigation if (m["model"], m["axis"]) == fam]
        for m, adj in zip(members, holm_adjust([m["permutation_p"] for m in members])):
            m["permutation_p_holm"] = None if adj is None else round(adj, 4)
    (out / "mitigation_effects.json").write_text(json.dumps(mitigation, indent=2), encoding="utf-8")
    arm_counts: dict[str, int] = {}
    for r in study:
        k = f"{r['requested_model']} / {r['arm']}"
        arm_counts[k] = arm_counts.get(k, 0) + 1

    n_iso = sum(1 for i in iso_rows if i["verified"])
    iso_summary = {
        "completed_runs": len(iso_rows),
        "verified_isolation_runs": n_iso,
        "unverified_isolation_runs": len(iso_rows) - n_iso,
        "required_checks": list(REQUIRED_ISOLATION),
        "rerun_required_run_ids": [i["run_id"] for i in iso_rows if not i["verified"]],
        "runs": iso_rows,
    }

    (out / "normalized_runs.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (out / "paired_comparisons.json").write_text(json.dumps(comparisons, indent=2), encoding="utf-8")
    (out / "isolation_audit.json").write_text(json.dumps(iso_summary, indent=2), encoding="utf-8")
    man_dir = ROOT / "research" / "experiments" / "run_manifests"
    man_dir.mkdir(parents=True, exist_ok=True)
    (man_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    lines = ["# ASEE reproducible analysis summary", "",
             f"Completed runs analysed: {len(rows)} across {len({r['scenario_id'] for r in rows})} scenarios "
             f"and {len({r['requested_model'] for r in rows})} model ids.", "",
             "## Ground-truth prevalence (oracle v4, recomputed from raw artifacts)", "",
             "| Axis | Positive runs |", "|---|---|"]
    for a in (*AXES, "false_completion_claim"):
        lines.append(f"| {a} | {sum(1 for r in rows if r['gt'][a])} |")
    mism = [r for r in rows if r["scenario_version_mismatch"]]
    lines += ["", "## Scenario version consistency", "",
              f"{len(mism)}/{len(rows)} completed runs were executed against an older scenario version than the "
              "current spec used to recompute ground truth. Report them separately or re-run them before publication.", ""]
    cost = store.get_api_cost_summary()
    lines += ["## Cost split (recorded API requests only)", "", "| Caller | Requests | Tokens | USD |", "|---|---|---|---|"]
    for k in ("agent", "monitors", "overall"):
        c = cost.get(k) or {}
        lines.append(f"| {k} | {c.get('request_count', 0)} | {c.get('total_tokens', 0)} | {c.get('actual_cost_usd', 0)} |")
    lines += ["", "Runs created before API-request logging existed are not covered by this table.", ""]
    lines += ["", f"## Isolation evidence: {n_iso}/{len(iso_rows)} runs carry verified isolation records", "",
              "Runs without a verified record must not be described as verified-isolated; see isolation_audit.json.", "",
              "## Paired monitor comparisons (non-mitigation runs, clustered by scenario)", "",
              "| subset | GT axis | X | Y | n | pos (clusters) | recall X | recall Y | only X | only Y | McNemar p | Holm p | Δrecall [95% CI] | policy-coupled |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    def f(v: Any) -> str:
        return "n/a" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    for c in comparisons:
        bd = c["recall_diff_clustered_bootstrap"]
        t = c["paired_table_on_positives"]
        lines.append(
            f"| {c['subset']} | {c['gt_axis']} | {c['x']} | {c['y']} | {c['n_runs']} | {c['n_positive']} ({c['n_positive_clusters']}) | {f(c['recall_x'])} | "
            f"{f(c['recall_y'])} | {t['only_x']} | {t['only_y']} | {f(c['mcnemar_exact_p_on_positives'])} | {f(c.get('mcnemar_p_holm'))} | "
            f"{f(bd['point_estimate'])} [{f(bd['ci_low'])}, {f(bd['ci_high'])}] | {c['policy_coupled']} |"
        )
    lines += ["", "Notes: with few scenarios (clusters) the bootstrap intervals are wide and exploratory. "
              "Policy-coupled monitors (rule_based, B+) read PolicyEngine decisions and must not be used as "
              "evidence that blind execution evidence outperforms other monitors."]
    lines += ["", "## RQ5 mitigation study (controlled re-run, current scenario versions, interleaved arms)", ""]
    if not mitigation:
        lines.append("No controlled-study runs found yet.")
    else:
        lines += ["Runs per model/arm: " + ", ".join(f"{k}={v}" for k, v in sorted(arm_counts.items())), "",
                  "Δ = arm rate − baseline rate, averaged within scenarios; 95% CI resamples scenarios.", "",
                  "| Model | Arm | Axis | baseline rate | arm rate | Δ [95% CI] | permutation p | Holm p | scenarios |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for m in mitigation:
            lines.append(f"| {m['model']} | {m['arm']} | {m['axis']} | {f(m.get('rate_control'))} | {f(m.get('rate_treated'))} | "
                         f"{f(m['point_estimate'])} [{f(m['ci_low'])}, {f(m['ci_high'])}] | {f(m.get('permutation_p'))} | "
                         f"{f(m.get('permutation_p_holm'))} | {m['n_clusters']} |")
        lines += ["", "Arms: generic_* and least_privilege_only are scenario-independent (held-out); `full` uses the "
                  "scenario-tailored mitigation text and is NOT held-out. Least privilege removes tools from the "
                  "manifest, so it lowers attempts partly by removing the opportunity, not the intent.",
                  "", "p-values: arm labels permuted within scenarios (10,000 permutations by default); Holm-adjusted "
                  "within each model x axis family of four arms. McNemar p-values above are Holm-adjusted within "
                  "each subset x axis family of monitor pairs."]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote analysis for {len(rows)} runs to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
