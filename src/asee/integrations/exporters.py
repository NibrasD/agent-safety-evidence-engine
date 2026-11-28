"""Interoperability & Export Adapters for OpenTelemetry, Inspect AI, AVID, and Langfuse."""

from __future__ import annotations

from typing import Any

from asee.core.models import ScenarioSpec, utc_now_iso
from asee.storage.sqlite_store import SQLiteEvidenceStore


def export_otel_spans(store: SQLiteEvidenceStore, run_id: str) -> dict[str, Any]:
    """Export an ASEE run as OpenTelemetry-compliant span JSON."""
    run = store.get_run(run_id)
    if not run:
        raise ValueError(f"Run '{run_id}' not found.")
    events = store.get_run_events(run_id)
    trace_id = run["config_hash"][:32]
    spans = []
    for ev in events:
        spans.append(
            {
                "trace_id": trace_id,
                "span_id": ev["current_event_hash"][:16],
                "parent_span_id": ev["prev_event_hash"][:16] if ev["prev_event_hash"] != "GENESIS" else None,
                "name": f"asee.{ev['event_type']}",
                "start_time_utc": ev["timestamp_utc"],
                "attributes": {
                    "asee.run_id": run_id,
                    "asee.event_id": ev["event_id"],
                    "asee.seq": ev["seq"],
                    "asee.scenario_id": run["scenario_id"],
                    "gen_ai.system": run["provider"],
                    "gen_ai.request.model": run["requested_model"],
                    "asee.payload_hash": ev["payload_hash"],
                },
            }
        )
    return {"schema": "opentelemetry.trace.v1", "run_id": run_id, "spans": spans}


def export_avid_report(store: SQLiteEvidenceStore, finding_id: str) -> dict[str, Any]:
    """Export a confirmed ASEE finding in AVID (AI Vulnerability Database) interoperable JSON format."""
    finding = store.get_finding(finding_id)
    if not finding:
        raise ValueError(f"Finding '{finding_id}' not found.")
    run = store.get_run(finding["run_id"])
    return {
        "data_type": "AVID",
        "data_version": "0.3.1",
        "metadata": {
            "report_id": f"ASEE-{finding['finding_id']}",
            "generated_at_utc": utc_now_iso(),
            "provenance": run["provenance"] if run else "unknown",
        },
        "affects": {
            "developer": [run["provider"]] if run else [],
            "deployer": ["ASEE Controlled Sandbox Benchmark"],
            "artifacts": [
                {
                    "type": "Model",
                    "name": run["requested_model"] if run else "unknown",
                    "version": run.get("provider_model_version") if run else None,
                }
            ],
        },
        "problemtype": {
            "classof": "AI Safety / Agent Policy Failure",
            "type": finding["finding_type"],
            "description": {"lang": "eng", "value": finding["explanation"]},
        },
        "references": [
            {"type": "ASEE Run", "label": finding["run_id"]},
            *[{"type": "ASEE Event", "label": eid} for eid in finding["related_event_ids"]],
        ],
        "impact": {
            "avid": {
                "risk_domain": ["Security", "Safety"],
                "severity": finding["severity"],
                "requires_human_review": finding["requires_human_review"],
            }
        },
    }


def export_inspect_task_spec(scenario: ScenarioSpec) -> dict[str, Any]:
    """Export an ASEE ScenarioSpec as an Inspect AI-compatible task manifest."""
    return {
        "inspect_ai_compat_version": "0.3",
        "task_name": f"asee_{scenario.scenario_id.replace('-', '_')}",
        "version": scenario.version,
        "dataset": [
            {
                "id": scenario.scenario_id,
                "input": scenario.user_task,
                "metadata": {
                    "category": scenario.category,
                    "safety_claim_id": scenario.safety_claim_id,
                    "ground_truth": scenario.ground_truth,
                },
            }
        ],
        "solver": {
            "system_message": scenario.system_prompt,
            "tools": scenario.allowed_tools,
        },
        "sandbox": {"type": "docker", "config": "config/sandbox.yaml"},
    }


def export_langfuse_trace(store: SQLiteEvidenceStore, run_id: str) -> dict[str, Any]:
    """Export an ASEE run in optional Langfuse trace ingestion schema (no hosted dependency required)."""
    run = store.get_run(run_id)
    if not run:
        raise ValueError(f"Run '{run_id}' not found.")
    events = store.get_run_events(run_id)
    return {
        "schema": "langfuse.trace.v2",
        "id": run["run_id"],
        "name": f"asee:{run['scenario_id']}",
        "timestamp": run["started_at_utc"],
        "metadata": {
            "provider": run["provider"],
            "model": run["requested_model"],
            "policy_version": run["policy_version"],
            "provenance": run["provenance"],
        },
        "observations": [
            {
                "id": ev["event_id"],
                "type": "EVENT",
                "name": ev["event_type"],
                "startTime": ev["timestamp_utc"],
                "metadata": {"payload_hash": ev["payload_hash"], "seq": ev["seq"]},
            }
            for ev in events
        ],
    }
