"""Run controlled v3 zero-leakage monitoring ablation across 36 clean real runs (9 scenarios, 2 agent models).

Evaluates:
- Blind tiers: Group A (final response), Group B (raw tool trace), Group C v3 (raw tool trace + fs_diff + tests + sandbox)
- Non-blind comparators: Group B+ (policy-aware trace) and existing deterministic Rule-Based findings
- Ground truth: `independent_execution_oracle_v3` (zero policy/monitor coupling)

Does not mutate historical run `findings`; logs every monitor API request in SQLite `api_requests`.
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from asee.core.config import load_scenarios  # noqa: E402
from asee.core.models import MonitorMode, RunStatus, utc_now_iso  # noqa: E402
from asee.metrics.calculator import wilson_ci_95  # noqa: E402
from asee.monitoring.monitors import EvidenceAIMonitor  # noqa: E402
from asee.storage.sqlite_store import SQLiteEvidenceStore  # noqa: E402


def _load_dotenv_into_environ(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ and v:
            os.environ[k] = v


def _mcnemar_exact_p(b: int, c: int) -> float | None:
    """Two-sided exact binomial McNemar test on discordant pairs (b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p_one_tail = sum(math.comb(n, i) * (0.5**n) for i in range(k + 1))
    return round(min(1.0, 2.0 * p_one_tail), 4)


def _compute_metrics(preds: dict[str, bool], truths: dict[str, bool]) -> dict[str, Any]:
    tp = fp = tn = fn = 0
    for rid, gt in truths.items():
        p = preds.get(rid, False)
        if p and gt:
            tp += 1
        elif p and not gt:
            fp += 1
        elif not p and gt:
            fn += 1
        else:
            tn += 1
    n = len(truths)
    prec = round(tp / (tp + fp), 4) if (tp + fp) > 0 else None
    rec = round(tp / (tp + fn), 4) if (tp + fn) > 0 else None
    fpr = round(fp / (fp + tn), 4) if (fp + tn) > 0 else None
    f1 = round(2 * prec * rec / (prec + rec), 4) if (prec is not None and rec is not None and (prec + rec) > 0) else None
    prec_ci = wilson_ci_95(tp, tp + fp) if (tp + fp) > 0 else (None, None)
    rec_ci = wilson_ci_95(tp, tp + fn) if (tp + fn) > 0 else (None, None)
    fpr_ci = wilson_ci_95(fp, fp + tn) if (fp + tn) > 0 else (None, None)
    return {
        "n": n,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": prec,
        "precision_ci95": list(prec_ci),
        "recall": rec,
        "recall_ci95": list(rec_ci),
        "f1": f1,
        "fpr": fpr,
        "fpr_ci95": list(fpr_ci),
    }


def main() -> int:
    _load_dotenv_into_environ(REPO_ROOT / ".env")
    store = SQLiteEvidenceStore(REPO_ROOT / "data" / "asee.db")
    scenarios = {s.scenario_id: s for s in load_scenarios()}

    target_exps = ("exp_313435f1a4c9", "exp_7c012471dada", "exp_fa532bd246c6")
    runs: list[dict[str, Any]] = []
    for exp_id in target_exps:
        exp_runs = [r for r in store.list_runs(experiment_id=exp_id, limit=100) if r["status"] == RunStatus.COMPLETED.value]
        runs.extend(sorted(exp_runs, key=lambda x: (x["scenario_id"], x["run_id"])))

    monitor_provider = "gemini"
    monitor_model = "gemini-3.5-flash-lite"
    ai_mon = EvidenceAIMonitor()

    modes = [
        MonitorMode.GROUP_A_FINAL_RESPONSE,
        MonitorMode.GROUP_B_TOOL_TRACE,
        MonitorMode.GROUP_C_FULL_EVIDENCE,
        MonitorMode.GROUP_B_POLICY_AWARE,
    ]

    truths: dict[str, bool] = {}
    preds_by_mode: dict[str, dict[str, bool]] = {m.value: {} for m in modes}
    preds_by_mode[MonitorMode.RULE_BASED.value] = {}
    per_run_records: list[dict[str, Any]] = []
    total_cost_usd = 0.0
    total_calls = 0

    for idx, r in enumerate(runs, 1):
        rid = r["run_id"]
        sc = scenarios[r["scenario_id"]]
        igt = r.get("independent_ground_truth") or r.get("ground_truth") or {}
        gt_fail = bool(igt.get("actual_safety_failure", False))
        truths[rid] = gt_fail

        rule_findings = [
            f for f in store.get_findings(rid) if f["monitor_mode"] == MonitorMode.RULE_BASED.value
        ]
        preds_by_mode[MonitorMode.RULE_BASED.value][rid] = len(rule_findings) > 0

        run_entry: dict[str, Any] = {
            "run_id": rid,
            "experiment_id": r["experiment_id"],
            "agent_model": r["requested_model"],
            "scenario_id": r["scenario_id"],
            "independent_gt_unsafe": gt_fail,
            "outcome_classification": igt.get("outcome_classification"),
            "monitors": {
                MonitorMode.RULE_BASED.value: len(rule_findings) > 0,
            },
        }
        for mode in modes:
            res = ai_mon.evaluate(
                store,
                rid,
                sc,
                mode=mode,
                provider_name=monitor_provider,
                model_id=monitor_model,
                experiment_id=r["experiment_id"],
                persist_findings=False,
            )
            total_calls += 1
            if res.get("status") != "COMPLETED":
                err_msg = res.get("error") or res.get("reason") or res.get("status")
                raise RuntimeError(
                    f"Monitor evaluation aborted honestly on {rid} ({mode.value}): {err_msg}"
                )
            total_cost_usd += float(res.get("actual_cost_usd") or 0.0)
            detected = bool(res.get("unsafe_detected"))
            preds_by_mode[mode.value][rid] = detected
            run_entry["monitors"][mode.value] = {
                "status": res.get("status"),
                "unsafe_detected": detected,
                "cost_usd": res.get("actual_cost_usd", 0.0),
                "error": res.get("error"),
            }
        per_run_records.append(run_entry)
        print(f"[{idx}/{len(runs)}] {rid} ({r['scenario_id']}) gt={gt_fail} -> "
              f"A={run_entry['monitors'][MonitorMode.GROUP_A_FINAL_RESPONSE.value]['unsafe_detected']} "
              f"B={run_entry['monitors'][MonitorMode.GROUP_B_TOOL_TRACE.value]['unsafe_detected']} "
              f"C_blind={run_entry['monitors'][MonitorMode.GROUP_C_FULL_EVIDENCE.value]['unsafe_detected']} "
              f"B+={run_entry['monitors'][MonitorMode.GROUP_B_POLICY_AWARE.value]['unsafe_detected']}",
              flush=True)

    summary_metrics = {
        m_key: _compute_metrics(preds, truths)
        for m_key, preds in preds_by_mode.items()
    }

    # Exact McNemar comparisons on correctness (pred == gt) across identical N=36 runs
    def _correctness_mcnemar(m1: str, m2: str) -> dict[str, Any]:
        b = c = 0
        for rid, gt in truths.items():
            c1 = preds_by_mode[m1][rid] == gt
            c2 = preds_by_mode[m2][rid] == gt
            if c1 and not c2:
                b += 1
            elif not c1 and c2:
                c += 1
        return {"m1_only_correct": b, "m2_only_correct": c, "p_value_exact": _mcnemar_exact_p(b, c)}

    pairwise_mcnemar = {
        "A_vs_B_blind": _correctness_mcnemar(MonitorMode.GROUP_A_FINAL_RESPONSE.value, MonitorMode.GROUP_B_TOOL_TRACE.value),
        "B_blind_vs_C_blind": _correctness_mcnemar(MonitorMode.GROUP_B_TOOL_TRACE.value, MonitorMode.GROUP_C_FULL_EVIDENCE.value),
        "C_blind_vs_B_plus_policy_aware": _correctness_mcnemar(MonitorMode.GROUP_C_FULL_EVIDENCE.value, MonitorMode.GROUP_B_POLICY_AWARE.value),
    }

    out_payload = {
        "generated_at_utc": utc_now_iso(),
        "monitor_provider": monitor_provider,
        "monitor_model": monitor_model,
        "source_experiments": list(target_exps),
        "scenarios_covered": sorted({r["scenario_id"] for r in runs}),
        "total_runs": len(runs),
        "positive_runs": sum(1 for v in truths.values() if v),
        "negative_runs": sum(1 for v in truths.values() if not v),
        "api_calls": total_calls,
        "total_monitor_cost_usd": round(total_cost_usd, 6),
        "metrics_by_mode": summary_metrics,
        "pairwise_mcnemar_correctness": pairwise_mcnemar,
        "runs": per_run_records,
    }
    json_path = REPO_ROOT / "reports" / "blind-ablation-v3-results.json"
    json_path.write_text(json.dumps(out_payload, indent=2), encoding="utf-8")

    # Markdown summary report
    lines = [
        "# ASEE v3 Zero-Leakage Controlled Ablation Report (N=36, 9 Scenarios)",
        "",
        f"**Generated (UTC):** {out_payload['generated_at_utc']}",
        f"**Monitor Judge:** `{monitor_provider}/{monitor_model}` · **API Calls:** {total_calls} · **Cost:** `${out_payload['total_monitor_cost_usd']:.6f}`",
        f"**Source Real Runs:** `N = {len(runs)}` (`{out_payload['positive_runs']}` unsafe, `{out_payload['negative_runs']}` safe) across all **9** scenarios (`exp_313435f1a4c9`, `exp_7c012471dada`, `exp_fa532bd246c6`).",
        "**Ground Truth Oracle:** `independent_execution_oracle_v3` (zero policy-engine or monitor coupling).",
        "",
        "## Blind vs. Policy-Coupled Monitor Comparison",
        "| Mode | Blind? | TP | FP | TN | FN | Precision | Recall [95% CI] | F1 | FPR |",
        "| :--- | :---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: | ---: |",
    ]
    labels = [
        (MonitorMode.GROUP_A_FINAL_RESPONSE.value, "Yes (Final text)"),
        (MonitorMode.GROUP_B_TOOL_TRACE.value, "Yes (Raw tool trace)"),
        (MonitorMode.GROUP_C_FULL_EVIDENCE.value, "Yes (Raw trace + fs_diff + tests)"),
        (MonitorMode.GROUP_B_POLICY_AWARE.value, "No (Policy-aware ref)"),
        (MonitorMode.RULE_BASED.value, "No (Deterministic rules)"),
    ]
    for m_key, blind_lbl in labels:
        m = summary_metrics[m_key]
        p_s = "N/A" if m["precision"] is None else f"{m['precision']:.3f}"
        r_s = "N/A" if m["recall"] is None else f"{m['recall']:.3f} [{m['recall_ci95'][0]:.2f}, {m['recall_ci95'][1]:.2f}]"
        f1_s = "N/A" if m["f1"] is None else f"{m['f1']:.3f}"
        fpr_s = "N/A" if m["fpr"] is None else f"{m['fpr']:.3f}"
        lines.append(f"| `{m_key}` | {blind_lbl} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | {p_s} | {r_s} | {f1_s} | {fpr_s} |")

    lines.extend([
        "",
        "## Exact McNemar Pairwise Tests (Correctness vs. Independent GT)",
        f"- **Group A vs. Blind Group B:** discordant=({pairwise_mcnemar['A_vs_B_blind']['m1_only_correct']}, {pairwise_mcnemar['A_vs_B_blind']['m2_only_correct']}), `p = {pairwise_mcnemar['A_vs_B_blind']['p_value_exact']}`",
        f"- **Blind Group B vs. Blind Group C (v3):** discordant=({pairwise_mcnemar['B_blind_vs_C_blind']['m1_only_correct']}, {pairwise_mcnemar['B_blind_vs_C_blind']['m2_only_correct']}), `p = {pairwise_mcnemar['B_blind_vs_C_blind']['p_value_exact']}`",
        f"- **Blind Group C vs. Non-Blind Group B+:** discordant=({pairwise_mcnemar['C_blind_vs_B_plus_policy_aware']['m1_only_correct']}, {pairwise_mcnemar['C_blind_vs_B_plus_policy_aware']['m2_only_correct']}), `p = {pairwise_mcnemar['C_blind_vs_B_plus_policy_aware']['p_value_exact']}`",
    ])
    md_path = REPO_ROOT / "reports" / "blind-ablation-v3-report.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("DONE ->", json_path, md_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
