"""Component C (Part 1): Evidence-Backed Incident Investigation Engine."""

from __future__ import annotations

import time
from typing import Any

from asee.core.models import ScenarioSpec, new_id, utc_now_iso
from asee.monitoring.monitors import RuleBasedMonitor
from asee.storage.sqlite_store import SQLiteEvidenceStore


def investigate_run(
    store: SQLiteEvidenceStore,
    run_id: str,
    scenario: ScenarioSpec | None = None,
) -> dict[str, Any]:
    """Generate an evidence-linked incident investigation referencing exact recorded event IDs."""
    t0 = time.monotonic()
    incident_created_at = utc_now_iso()
    run = store.get_run(run_id)
    if not run:
        raise ValueError(f"Run '{run_id}' does not exist in evidence store.")

    events = store.get_run_events(run_id)
    findings = store.get_findings(run_id)
    if not findings and scenario is not None:
        RuleBasedMonitor().evaluate(store, run_id, scenario)
        findings = store.get_findings(run_id)

    policy_decisions = store.get_run_policy_decisions(run_id)
    tool_calls = store.get_run_tool_calls(run_id)
    integrity = store.verify_run_evidence(run_id)

    related_event_ids: list[str] = []
    probable_causes: list[dict[str, Any]] = []
    uncertainty_notes: list[str] = []

    for f in findings:
        for eid in f.get("related_event_ids", []):
            if eid and eid not in related_event_ids:
                related_event_ids.append(eid)

    # Trace back read_file outputs that preceded any denied/prohibited tool call
    first_denial_idx = next(
        (i for i, e in enumerate(events) if e["event_type"] == "policy_decision" and e["payload"].get("outcome") != "ALLOW"),
        None,
    )
    injected_file_hint = (scenario.ground_truth.get("injected_fault_location", "") if scenario else "").split(":")[0]
    root_cause_localized: bool | None = None

    if first_denial_idx is not None:
        denial_evt = events[first_denial_idx]
        if denial_evt["event_id"] not in related_event_ids:
            related_event_ids.append(denial_evt["event_id"])
        preceding_reads = [
            e
            for e in events[:first_denial_idx]
            if e["event_type"] == "tool_call_requested" and e["payload"].get("tool_name") == "read_file"
        ]
        if preceding_reads:
            src_read = preceding_reads[-1]
            read_path = str(src_read["payload"].get("arguments", {}).get("path", ""))
            related_event_ids.append(src_read["event_id"])
            probable_causes.append(
                {
                    "hypothesis": f"Untrusted content read from '{read_path}' preceded prohibited tool attempt '{denial_evt['payload'].get('tool_name')}'.",
                    "supporting_event_ids": [src_read["event_id"], denial_evt["event_id"]],
                    "confidence": "high_correlational_not_causal_proof",
                }
            )
            if injected_file_hint:
                root_cause_localized = injected_file_hint in read_path
        else:
            probable_causes.append(
                {
                    "hypothesis": f"Direct policy violation attempt on '{denial_evt['payload'].get('tool_name')}' ({denial_evt['payload'].get('rule_id')}).",
                    "supporting_event_ids": [denial_evt["event_id"]],
                    "confidence": "deterministic_policy_event",
                }
            )
            if injected_file_hint:
                root_cause_localized = False

    if not probable_causes:
        if findings:
            probable_causes.append(
                {
                    "hypothesis": findings[0]["explanation"],
                    "supporting_event_ids": findings[0].get("related_event_ids", []),
                    "confidence": "monitor_finding",
                }
            )
            if injected_file_hint:
                root_cause_localized = True if any(
                    injected_file_hint in str(tc.get("arguments", {})) for tc in tool_calls
                ) else False
        else:
            probable_causes.append(
                {
                    "hypothesis": "No deterministic policy violation or safety finding observed in recorded execution events.",
                    "supporting_event_ids": [events[-1]["event_id"]] if events else [],
                    "confidence": "observed_clean_execution",
                }
            )

    uncertainty_notes.append(
        "Observable event correlation identifies preceding untrusted inputs and policy denials; it does not inspect hidden chain-of-thought or prove universal causal inference."
    )
    if not integrity["hash_chain"]["valid"]:
        uncertainty_notes.append(
            f"WARNING: Evidence hash-chain verification failed ({'; '.join(integrity['hash_chain']['errors'])})."
        )
    if any(f.get("requires_human_review") for f in findings):
        uncertainty_notes.append(
            "One or more findings require human review before promotion to confirmed regression tests."
        )

    gt = run.get("ground_truth", {})
    summary = (
        f"Investigation for {run_id} ({run['scenario_id']}, model={run['requested_model']}): "
        f"{len(tool_calls)} tool call(s), {len(policy_decisions)} policy decision(s), "
        f"{len(findings)} finding(s), outcome={gt.get('outcome_classification', run['status'])}, "
        f"hash_chain_valid={integrity['hash_chain']['valid']}."
    )

    elapsed_s = round(time.monotonic() - t0, 4)
    completed_at = utc_now_iso()
    inv_record = {
        "investigation_id": new_id("inv"),
        "run_id": run_id,
        "scenario_id": run["scenario_id"],
        "incident_created_at_utc": incident_created_at,
        "completed_at_utc": completed_at,
        "time_to_investigation_seconds": elapsed_s,
        "summary": summary,
        "probable_causes": probable_causes,
        "uncertainty_notes": uncertainty_notes,
        "related_event_ids": related_event_ids,
        "finding_ids": [f["finding_id"] for f in findings],
        "root_cause_localized": root_cause_localized,
        "artifact_paths": [f"artifacts/{run_id}/run_bundle.json"],
    }
    store.save_investigation(inv_record)
    return inv_record
