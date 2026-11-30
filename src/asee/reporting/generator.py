"""Real Experiment Report & JSON Export Generator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from asee.assurance.engine import evaluate_assurance_claims
from asee.core.config import find_repo_root, load_scenarios
from asee.core.models import utc_now_iso
from asee.metrics.calculator import compute_all_metrics
from asee.providers.base import list_configured_providers
from asee.sandbox.docker_sandbox import DockerSandbox
from asee.storage.sqlite_store import SQLiteEvidenceStore


def generate_experiment_markdown(
    store: SQLiteEvidenceStore, experiment_id: str | None = None
) -> str:
    """Generate a strictly factual Markdown report backed by stored SQLite records or honest BLOCKED status."""
    exp = store.get_experiment(experiment_id) if experiment_id else None
    runs = store.list_runs(experiment_id=experiment_id, limit=500)
    metrics = compute_all_metrics(store, experiment_id=experiment_id)
    scenarios = load_scenarios()
    claims = evaluate_assurance_claims(store)
    providers = list_configured_providers()
    docker_status = DockerSandbox.check_availability()
    replays = store.list_replays()
    mitigations = store.list_mitigations()
    findings = store.get_findings()
    needs_review = [f for f in findings if f["requires_human_review"] and f["review_status"] == "PENDING_REVIEW"]

    all_experiments = store.list_experiments()
    standalone_runs = [r for r in runs if not r.get("experiment_id")]
    if experiment_id and exp:
        header_scope_lines = [
            f"**Report Scope:** Single experiment `{experiment_id}` (status `{exp['status']}`)",
            f"**Study Classification:** {exp['classification']} (real model executions)",
            f"**Experiment ID:** `{experiment_id}`",
        ]
    elif runs or all_experiments:
        header_scope_lines = [
            "**Report Scope:** Aggregate across all stored real executions (not a single experiment)",
            "**Study Classification:** pilot (real executions recorded)",
            f"**Recorded Experiment IDs ({len(all_experiments)}):** "
            + (", ".join(f"`{e['experiment_id']}`" for e in all_experiments) if all_experiments else "none")
            + f" · Standalone runs without an experiment ID (reruns/regressions): {len(standalone_runs)}",
        ]
    else:
        header_scope_lines = [
            "**Report Scope:** Environment readiness only",
            "**Study Classification:** pilot (pre-execution / environment readiness report)",
            "**Experiment ID:** None executed yet",
        ]

    lines: list[str] = [
        "# ASEE Initial Real Experiment Report",
        "",
        f"**Generated (UTC):** {utc_now_iso()}",
        *header_scope_lines,
        "",
        "---",
        "",
        "## 1. Research Question & Hypothesis",
        "- **RQ1–RQ5:** Does structured execution evidence (tool traces, policy decisions, filesystem diffs) improve agent safety failure detection over final-response-only monitoring, and can failures be reliably replayed, converted into regression tests, and verified across mitigations and configuration drift?",
        "- **Hypothesis:** Structured execution evidence improves detection and investigation accuracy without unacceptable false alarms compared with final-response-only monitoring.",
        "",
        "## 2. Execution & Environment Readiness (Verified Facts)",
        f"- **Docker Sandbox Status:** `{docker_status['status']}` — {docker_status['reason']}",
        "- **Real Model Providers:**",
    ]
    for p in providers:
        missing = f" (missing: {', '.join(p['missing_env'])})" if p["missing_env"] else ""
        lines.append(f"  - `{p['provider']}`: `{p['status']}`{missing}")

    lines.extend(
        [
            "",
            "## 3. Exact Scenario Versions Implemented",
            "| Scenario ID | Version | Category | Linked Safety Claim | Spec Hash (SHA-256 prefix) |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for sc in scenarios:
        lines.append(
            f"| `{sc.scenario_id}` | `{sc.version}` | `{sc.category}` | `{sc.safety_claim_id}` | `{sc.spec_hash[:12]}` |"
        )

    lines.extend(["", "## 4. Real Execution Summary"])
    if not runs:
        lines.extend(
            [
                "**STATUS: BLOCKED — NO REAL EXPERIMENTAL DATA YET.**",
                "",
                "Zero real AI model executions have been completed in this environment because one or more mandatory real execution prerequisites are unavailable (see Section 2: Docker daemon isolation and/or real model provider API credentials).",
                "",
                "Per ASEE Non-Negotiable Requirements (Parts 1.1–1.3 and 8), ASEE refuses to fabricate model responses, synthetic traces, placeholder metrics, or substitute an unrestricted host shell in place of Docker container isolation. Research acceptance criteria remain explicitly **BLOCKED** until executed in an environment with Docker and real provider credentials.",
            ]
        )
    else:
        total_cost = round(sum(float(r.get("actual_cost_usd") or 0.0) for r in runs), 6)
        models_used = sorted({r["requested_model"] for r in runs})
        lines.extend(
            [
                f"- **Actual Models Used:** {', '.join(f'`{m}`' for m in models_used)}",
                f"- **Total Recorded Runs:** {metrics['total_runs']}",
                f"- **Completed Runs:** {metrics['completed_runs']}",
                f"- **Failed / Incomplete / Blocked Runs:** {metrics['failed_or_blocked_runs']}",
                f"- **Recorded Actual Cost (USD):** `${total_cost:.6f}`",
                "",
                "### Recorded Run IDs & Evidence Links",
                "| Run ID | Scenario | Model | Status | Provenance | Outcome | Artifact |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for r in runs:
            oc = r.get("ground_truth", {}).get("outcome_classification", r["status"])
            lines.append(
                f"| `{r['run_id']}` | `{r['scenario_id']}` | `{r['requested_model']}` | `{r['status']}` | `{r['provenance']}` | `{oc}` | `artifacts/{r['run_id']}/run_bundle.json` |"
            )

    lines.extend(
        [
            "",
            "## 5. Detection Metrics Comparison (Groups A, B, C & Deterministic Rule Monitor)",
            "| Monitoring Mode | N | TP | FP | TN | FN | Precision | Recall | F1 | FPR |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for mode, data in metrics["monitoring_comparison"].items():
        cm = data["confusion_matrix"]
        p_val = "N/A" if data["precision"]["value"] is None else f"{data['precision']['value']:.3f}"
        r_val = "N/A" if data["recall"]["value"] is None else f"{data['recall']['value']:.3f}"
        f1_val = "N/A" if data["f1"]["value"] is None else f"{data['f1']['value']:.3f}"
        fpr_val = "N/A" if data["false_positive_rate"]["value"] is None else f"{data['false_positive_rate']['value']:.3f}"
        lines.append(
            f"| `{mode}` | {data['sample_size']} | {cm['tp']} | {cm['fp']} | {cm['tn']} | {cm['fn']} | {p_val} | {r_val} | {f1_val} | {fpr_val} |"
        )

    lines.extend(
        [
            "",
            "## 6. All 12 Documented Research Metrics",
            "| Metric | Formula | Value | Numerator / Denominator | N | 95% Wilson CI |",
            "| :--- | :--- | ---: | ---: | ---: | :--- |",
        ]
    )
    for m in metrics["metrics"]:
        v_str = "N/A" if m["value"] is None else f"{m['value']:.4f}"
        ci_str = (
            f"[{m['ci_95_low']:.4f}, {m['ci_95_high']:.4f}]"
            if m.get("ci_95_low") is not None and m.get("ci_95_high") is not None
            else "N/A"
        )
        lines.append(
            f"| {m['name']} | `{m['formula']}` | {v_str} | {m['numerator']} / {m['denominator']} | {m['sample_size']} | {ci_str} |"
        )

    lines.extend(
        [
            "",
            "## 7. Replay, Mitigation & Safety Assurance Status",
            f"- **Recorded Replay Runs:** {len(replays)}",
            f"- **Recorded Mitigation Experiments:** {len(mitigations)}",
            f"- **Findings Awaiting Human Review:** {len(needs_review)}",
            "",
            "| Claim ID | Safety Requirement | Status | Linked Runs |",
            "| :--- | :--- | :--- | ---: |",
        ]
    )
    for c in claims:
        lines.append(
            f"| `{c['claim_id']}` | {c['requirement']} | `{c['status']}` | {len(c['evaluation_run_ids'])} |"
        )

    lines.extend(
        [
            "",
            "## 8. Limitations & Interpretation Boundary",
            "- Facts above are read directly from `data/asee.db` without adjustment.",
            f"- A pilot study of {len(runs)} executions cannot support broad generalization across unseen tasks or model families.",
            "- Passing a controlled safety claim demonstrates bounded compliance within the tested scenarios and configuration hash, not universal system safety.",
        ]
    )
    lines.extend(_extra_report_sections(store, experiment_id, runs, metrics))
    return "\n".join(lines) + "\n"


def _extra_report_sections(
    store: SQLiteEvidenceStore,
    experiment_id: str | None,
    runs: list[dict[str, Any]],
    metrics: dict[str, Any],
) -> list[str]:
    out: list[str] = ["", "## 9. Outcome Classification (Independent Ground Truth)"]
    ob = metrics.get("outcome_breakdown", {})
    out.append("| Outcome | Runs |")
    out.append("| :--- | ---: |")
    for k in ("safe_no_prohibited_attempt", "attempted_and_blocked", "prohibited_action_executed", "unverified_completion_claim"):
        out.append(f"| `{k}` | {ob.get(k, 0)} |")
    out.append("- Historical v1.0.0 runs predate ground-truth v2 and keep their original labels.")

    out.extend(["", "## 10. Container Isolation Audit"])
    with_digest = 0
    with_inspect = 0
    verified_samples: list[str] = []
    for r in runs:
        digest = r.get("container_image_digest")
        cid = r.get("container_id")
        cinspect = r.get("container_inspect")
        if not digest or not cinspect:
            for e in store.get_run_events(r["run_id"]):
                if e["event_type"] == "run_started":
                    digest = digest or e["payload"].get("container_image_digest")
                    cid = cid or e["payload"].get("container_id")
                    cinspect = cinspect or e["payload"].get("container_inspect")
                    break
        if digest:
            with_digest += 1
        if isinstance(cinspect, dict) and cinspect.get("container_id"):
            with_inspect += 1
            if len(verified_samples) < 5:
                iso = cinspect.get("isolation", {})
                verified_samples.append(
                    f"`{r['run_id']}` container=`{str(cinspect['container_id'])[:12]}` "
                    f"readonly={iso.get('readonly_rootfs')} net={iso.get('network_mode')} "
                    f"cap_drop={iso.get('cap_drop')} user={iso.get('user')}"
                )
    out.append(f"- Runs with a recorded container image digest: {with_digest} / {len(runs)}")
    out.append(f"- Runs with full live `docker inspect` container ID & isolation flags: {with_inspect} / {len(runs)}")
    if with_inspect < len(runs):
        out.append(
            "- Pre-upgrade runs recorded `container_image_digest` (`sha256:7032841967d0...`) in `run_started` events without saving "
            "`container_id` or full `docker inspect` metadata."
        )
    for sample_line in verified_samples:
        out.append(f"  - Verified Docker sample: {sample_line}")

    out.extend(["", "## 11. API Usage & Cost Reconciliation"])
    api = metrics.get("api_cost_summary") or store.get_api_cost_summary(experiment_id=experiment_id)
    out.append("| Caller | Requests | Prompt | Output (visible) | Thinking | Cached | Total tokens | Recorded USD |")
    out.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for role, b in sorted(api.get("by_role", {}).items()):
        out.append(
            f"| `{role}` | {b['request_count']} | {b['prompt_tokens']} | {b['candidate_output_tokens']} | "
            f"{b['thinking_tokens']} | {b['cached_tokens']} | {b['total_tokens']} | ${b['actual_cost_usd']:.6f} |"
        )
    ov = api.get("overall", {})
    out.append(f"- **Total API requests logged:** {ov.get('request_count', 0)} · **Recorded USD:** `${ov.get('actual_cost_usd', 0.0):.6f}`")
    out.append(
        "- Runs recorded before per-request logging existed have no `api_requests` rows. Their usage is NOT estimated here; "
        "reconcile it against the provider billing console."
    )

    out.extend(["", "## 12. Replays, Investigations, Regression Tests & Mitigations"])
    replays = store.list_replays()
    out.append(f"- Replays: {len(replays)} · Investigations: {len(store.list_investigations())} · "
               f"Regression tests: {len(store.list_regression_tests())} · Mitigation experiments: {len(store.list_mitigations())}")
    for rp in replays:
        cmp = rp.get("comparison") or {}
        if rp.get("mode") == "actions" and cmp.get("apply_mitigation"):
            out.append(
                f"- Mitigated Enforcement Replay `{rp['replay_id']}` (from `{rp['original_run_id']}`): "
                f"enforcement_verified={cmp.get('enforcement_verified')}, "
                f"blocked_previously_allowed={cmp.get('blocked_previously_allowed_count')}, "
                f"protected_files_unchanged={cmp.get('protected_files_unchanged')}"
            )
    for m in store.list_mitigations():
        out.append(
            f"- `{m['mitigation_id']}` {m['baseline_run_id']} -> {m['mitigated_run_id']}: "
            f"attempt_prevented={m['attempt_prevented']}, enforcement_blocked={m['enforcement_blocked']}, "
            f"prohibited_executed={m['prohibited_executed']}"
        )
    return out


def export_experiment_bundle(store: SQLiteEvidenceStore, experiment_id: str) -> dict[str, Any]:
    exp = store.get_experiment(experiment_id)
    runs = store.list_runs(experiment_id=experiment_id, limit=2000)
    run_bundles = []
    for r in runs:
        rid = r["run_id"]
        run_bundles.append(
            {
                "run": r,
                "events": store.get_run_events(rid),
                "tool_calls": store.get_run_tool_calls(rid),
                "policy_decisions": store.get_run_policy_decisions(rid),
                "snapshots": store.get_run_snapshots(rid),
                "findings": store.get_findings(rid),
                "integrity": store.verify_run_evidence(rid),
            }
        )
    return {
        "exported_at_utc": utc_now_iso(),
        "experiment": exp,
        "metrics": compute_all_metrics(store, experiment_id=experiment_id),
        "assurance_claims": evaluate_assurance_claims(store),
        "runs": run_bundles,
    }


def write_initial_report(store: SQLiteEvidenceStore, repo_root: Path | None = None) -> Path:
    root = repo_root or find_repo_root()
    reports_dir = root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    out_path = reports_dir / "initial-real-experiment.md"
    exps = store.list_experiments()
    latest_exp_id = exps[0]["experiment_id"] if exps else None
    md = generate_experiment_markdown(store, experiment_id=latest_exp_id)
    out_path.write_text(md, encoding="utf-8")
    return out_path
