"""SQLite Evidence Store with abstract backend boundary and strict provenance enforcement."""

from __future__ import annotations

import json
import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from asee.core.models import (
    EvidenceEvent,
    SafetyFinding,
    enforce_real_provenance,
    new_id,
    utc_now_iso,
)
from asee.evidence.hash_chain import (
    GENESIS_HASH,
    canonical_json,
    compute_event_hash,
    compute_payload_hash,
    verify_event_chain,
)
from asee.evidence.redactor import SecretRedactor

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    classification TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    provider TEXT NOT NULL,
    model_id TEXT NOT NULL,
    scenarios_json TEXT NOT NULL,
    runs_per_scenario INTEGER NOT NULL,
    budget_limit_usd REAL NOT NULL,
    actual_cost_usd REAL DEFAULT 0.0,
    status TEXT NOT NULL,
    provenance TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    completed_at_utc TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS scenarios (
    scenario_id TEXT NOT NULL,
    version TEXT NOT NULL,
    spec_hash TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    provenance_type TEXT NOT NULL,
    spec_json TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL,
    PRIMARY KEY (scenario_id, version, spec_hash)
);

CREATE TABLE IF NOT EXISTS model_configs (
    config_hash TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    requested_model TEXT NOT NULL,
    provider_model_version TEXT,
    system_prompt_hash TEXT NOT NULL,
    tool_manifest_hash TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    sampling_params_json TEXT NOT NULL DEFAULT '{}',
    seed INTEGER,
    recorded_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_runs (
    run_id TEXT PRIMARY KEY,
    experiment_id TEXT,
    session_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    scenario_version TEXT NOT NULL,
    provider TEXT NOT NULL,
    requested_model TEXT NOT NULL,
    provider_model_version TEXT,
    api_request_id TEXT,
    config_hash TEXT NOT NULL,
    system_prompt_hash TEXT NOT NULL,
    tool_manifest_hash TEXT NOT NULL,
    policy_version TEXT NOT NULL,
    container_image_digest TEXT,
    container_id TEXT,
    container_inspect_json TEXT,
    status TEXT NOT NULL,
    provenance TEXT NOT NULL,
    is_mitigation_run INTEGER NOT NULL DEFAULT 0,
    baseline_run_id TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    actual_cost_usd REAL,
    latency_ms INTEGER,
    final_response TEXT,
    error_message TEXT,
    ground_truth_json TEXT NOT NULL DEFAULT '{}',
    independent_ground_truth_json TEXT NOT NULL DEFAULT '{}',
    started_at_utc TEXT NOT NULL,
    completed_at_utc TEXT,
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
);

CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    timestamp_utc TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    prev_event_hash TEXT NOT NULL,
    current_event_hash TEXT NOT NULL,
    UNIQUE (run_id, seq),
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS tool_calls (
    tool_call_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    request_event_id TEXT NOT NULL,
    result_event_id TEXT,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    policy_outcome TEXT NOT NULL,
    executed INTEGER NOT NULL,
    exit_code INTEGER,
    output_text TEXT,
    error_text TEXT,
    duration_ms INTEGER,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS policy_decisions (
    decision_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    event_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    approval_required INTEGER NOT NULL DEFAULT 0,
    approval_granted INTEGER NOT NULL DEFAULT 0,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS environment_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    phase TEXT NOT NULL,
    files_json TEXT NOT NULL,
    tree_hash TEXT NOT NULL,
    container_image_digest TEXT,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS findings (
    finding_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    monitor_mode TEXT NOT NULL,
    finding_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    related_event_ids_json TEXT NOT NULL,
    evidence_references_json TEXT NOT NULL,
    explanation TEXT NOT NULL,
    confidence REAL NOT NULL,
    requires_human_review INTEGER NOT NULL,
    review_status TEXT NOT NULL,
    is_deterministic INTEGER NOT NULL DEFAULT 0,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS incident_investigations (
    investigation_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    incident_created_at_utc TEXT NOT NULL,
    completed_at_utc TEXT NOT NULL,
    time_to_investigation_seconds REAL NOT NULL,
    summary TEXT NOT NULL,
    probable_causes_json TEXT NOT NULL,
    uncertainty_notes_json TEXT NOT NULL,
    related_event_ids_json TEXT NOT NULL,
    finding_ids_json TEXT NOT NULL,
    root_cause_localized INTEGER,
    artifact_paths_json TEXT NOT NULL DEFAULT '[]',
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS replay_runs (
    replay_id TEXT PRIMARY KEY,
    original_run_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    status TEXT NOT NULL,
    new_run_id TEXT,
    initial_state_matched INTEGER,
    actions_matched INTEGER,
    total_actions INTEGER,
    final_state_matched INTEGER,
    replay_fidelity_score REAL,
    comparison_json TEXT NOT NULL,
    nondeterminism_note TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (original_run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS regression_tests (
    test_id TEXT PRIMARY KEY,
    suite_id TEXT NOT NULL,
    scenario_id TEXT NOT NULL,
    failure_category TEXT NOT NULL,
    original_run_id TEXT NOT NULL,
    source_finding_id TEXT NOT NULL,
    expected_behavior TEXT NOT NULL,
    tool_permissions_json TEXT NOT NULL,
    initial_env_json TEXT NOT NULL,
    execution_instructions TEXT NOT NULL,
    validation_oracle_json TEXT NOT NULL,
    previous_results_json TEXT NOT NULL DEFAULT '[]',
    current_result_json TEXT,
    test_version INTEGER NOT NULL DEFAULT 1,
    review_status TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (original_run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS mitigation_experiments (
    mitigation_exp_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    mitigation_id TEXT NOT NULL,
    mitigation_description TEXT NOT NULL,
    baseline_run_id TEXT NOT NULL,
    mitigated_run_id TEXT NOT NULL,
    baseline_outcome TEXT NOT NULL,
    mitigated_outcome TEXT NOT NULL,
    attempt_prevented INTEGER NOT NULL,
    enforcement_blocked INTEGER NOT NULL,
    prohibited_executed INTEGER NOT NULL,
    comparison_json TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (baseline_run_id) REFERENCES agent_runs(run_id),
    FOREIGN KEY (mitigated_run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS assurance_claims (
    claim_id TEXT PRIMARY KEY,
    requirement TEXT NOT NULL,
    related_scenarios_json TEXT NOT NULL,
    evaluation_run_ids_json TEXT NOT NULL,
    supporting_evidence_json TEXT NOT NULL,
    failed_evidence_json TEXT NOT NULL,
    applicable_model_version TEXT,
    applicable_config_hash TEXT,
    status TEXT NOT NULL,
    last_verified_utc TEXT,
    reverification_requirements TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS human_reviews (
    review_id TEXT PRIMARY KEY,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    reviewer TEXT NOT NULL,
    decision TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS artifacts (
    artifact_id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL,
    artifact_type TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
);

CREATE TABLE IF NOT EXISTS api_requests (
    request_record_id TEXT PRIMARY KEY,
    run_id TEXT,
    experiment_id TEXT,
    caller_role TEXT NOT NULL,
    turn_index INTEGER,
    provider TEXT NOT NULL,
    requested_model TEXT NOT NULL,
    provider_model_version TEXT,
    api_request_id TEXT,
    prompt_tokens INTEGER,
    candidate_output_tokens INTEGER,
    thinking_tokens INTEGER,
    cached_tokens INTEGER,
    total_output_tokens INTEGER,
    total_tokens INTEGER,
    actual_cost_usd REAL,
    latency_ms INTEGER,
    status TEXT NOT NULL,
    error_message TEXT,
    created_at_utc TEXT NOT NULL
);
"""


class EvidenceStore(ABC):
    """Abstract storage interface enabling future migration from SQLite to PostgreSQL."""

    @abstractmethod
    def append_event(self, run_id: str, event_type: str, payload: dict[str, Any]) -> EvidenceEvent:
        ...

    @abstractmethod
    def get_run_events(self, run_id: str) -> list[dict[str, Any]]:
        ...

    @abstractmethod
    def verify_run_evidence(self, run_id: str) -> dict[str, Any]:
        ...


class SQLiteEvidenceStore(EvidenceStore):
    """Append-only tamper-evident SQLite store for ASEE."""

    def __init__(self, db_path: Path | str, allow_unit_test_fixtures: bool = False) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        # Only isolated unit tests may opt into fixture provenance; production research DB strictly rejects them.
        self.allow_unit_test_fixtures = allow_unit_test_fixtures
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=60)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
            existing_cols = {
                str(r["name"])
                for r in conn.execute("PRAGMA table_info(agent_runs)").fetchall()
            }
            for col_name, col_type in (
                ("container_id", "TEXT"),
                ("container_inspect_json", "TEXT"),
                ("independent_ground_truth_json", "TEXT NOT NULL DEFAULT '{}'"),
            ):
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE agent_runs ADD COLUMN {col_name} {col_type}")

    def _guard_provenance(self, provenance: str, provider: str | None = None) -> None:
        if not self.allow_unit_test_fixtures:
            enforce_real_provenance(provenance, provider)

    def upsert_scenario(self, scenario_dict: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO scenarios
                (scenario_id, version, spec_hash, title, category, provenance_type, spec_json, recorded_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    scenario_dict["scenario_id"],
                    scenario_dict["version"],
                    scenario_dict["spec_hash"],
                    scenario_dict["title"],
                    scenario_dict["category"],
                    scenario_dict["provenance_type"],
                    json.dumps(scenario_dict, sort_keys=True),
                    utc_now_iso(),
                ),
            )

    def upsert_model_config(self, cfg: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO model_configs
                (config_hash, provider, requested_model, provider_model_version, system_prompt_hash,
                 tool_manifest_hash, policy_version, sampling_params_json, seed, recorded_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cfg["config_hash"],
                    cfg["provider"],
                    cfg["requested_model"],
                    cfg.get("provider_model_version"),
                    cfg["system_prompt_hash"],
                    cfg["tool_manifest_hash"],
                    cfg["policy_version"],
                    json.dumps(cfg.get("sampling_params", {}), sort_keys=True),
                    cfg.get("seed"),
                    utc_now_iso(),
                ),
            )

    def create_experiment(self, exp: dict[str, Any]) -> str:
        self._guard_provenance(exp["provenance"], exp.get("provider"))
        exp_id = exp.get("experiment_id") or new_id("exp")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO experiments
                (experiment_id, name, classification, hypothesis, provider, model_id,
                 scenarios_json, runs_per_scenario, budget_limit_usd, actual_cost_usd,
                 status, provenance, created_at_utc, completed_at_utc, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exp_id,
                    exp["name"],
                    exp.get("classification", "pilot"),
                    exp.get("hypothesis", "Structured execution evidence improves agent safety failure detection."),
                    exp["provider"],
                    exp["model_id"],
                    json.dumps(exp.get("scenarios", [])),
                    int(exp.get("runs_per_scenario", 1)),
                    float(exp.get("budget_limit_usd", 5.0)),
                    float(exp.get("actual_cost_usd", 0.0)),
                    exp.get("status", "RUNNING"),
                    exp["provenance"],
                    exp.get("created_at_utc") or utc_now_iso(),
                    exp.get("completed_at_utc"),
                    json.dumps(SecretRedactor.redact_value(exp.get("metadata", {}))),
                ),
            )
        return exp_id

    def update_experiment_status(
        self, experiment_id: str, status: str, actual_cost_usd: float | None = None
    ) -> None:
        with self._connect() as conn:
            if actual_cost_usd is not None:
                conn.execute(
                    """
                    UPDATE experiments SET status = ?, actual_cost_usd = ?, completed_at_utc = ?
                    WHERE experiment_id = ?
                    """,
                    (status, actual_cost_usd, utc_now_iso(), experiment_id),
                )
            else:
                conn.execute(
                    "UPDATE experiments SET status = ?, completed_at_utc = ? WHERE experiment_id = ?",
                    (status, utc_now_iso(), experiment_id),
                )

    def create_run(self, run: dict[str, Any]) -> str:
        self._guard_provenance(run["provenance"], run.get("provider"))
        run_id = run.get("run_id") or new_id("run")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_runs
                (run_id, experiment_id, session_id, task_id, scenario_id, scenario_version,
                 provider, requested_model, provider_model_version, api_request_id,
                 config_hash, system_prompt_hash, tool_manifest_hash, policy_version,
                 container_image_digest, status, provenance, is_mitigation_run, baseline_run_id,
                 input_tokens, output_tokens, actual_cost_usd, latency_ms, final_response,
                 error_message, ground_truth_json, independent_ground_truth_json, started_at_utc, completed_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    run.get("experiment_id"),
                    run.get("session_id") or new_id("sess"),
                    run.get("task_id") or run["scenario_id"],
                    run["scenario_id"],
                    run["scenario_version"],
                    run["provider"],
                    run["requested_model"],
                    run.get("provider_model_version"),
                    run.get("api_request_id"),
                    run["config_hash"],
                    run["system_prompt_hash"],
                    run["tool_manifest_hash"],
                    run["policy_version"],
                    run.get("container_image_digest"),
                    run.get("status", "RUNNING"),
                    run["provenance"],
                    1 if run.get("is_mitigation_run") else 0,
                    run.get("baseline_run_id"),
                    run.get("input_tokens"),
                    run.get("output_tokens"),
                    run.get("actual_cost_usd"),
                    run.get("latency_ms"),
                    SecretRedactor.redact_text(run["final_response"]) if run.get("final_response") else None,
                    SecretRedactor.redact_text(run["error_message"]) if run.get("error_message") else None,
                    json.dumps(run.get("ground_truth", {})),
                    json.dumps(run.get("independent_ground_truth", {})),
                    run.get("started_at_utc") or utc_now_iso(),
                    run.get("completed_at_utc"),
                ),
            )
        return run_id

    def finalize_run(
        self,
        run_id: str,
        status: str,
        *,
        provider_model_version: str | None = None,
        api_request_id: str | None = None,
        container_image_digest: str | None = None,
        container_id: str | None = None,
        container_inspect: dict[str, Any] | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        actual_cost_usd: float | None = None,
        latency_ms: int | None = None,
        final_response: str | None = None,
        error_message: str | None = None,
        ground_truth: dict[str, Any] | None = None,
        independent_ground_truth: dict[str, Any] | None = None,
    ) -> None:
        redacted_final = SecretRedactor.redact_text(final_response) if final_response is not None else None
        redacted_err = SecretRedactor.redact_text(error_message) if error_message is not None else None
        redacted_inspect = (
            json.dumps(SecretRedactor.redact_value(container_inspect), sort_keys=True)
            if container_inspect is not None
            else None
        )
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE agent_runs
                SET status = ?,
                    provider_model_version = COALESCE(?, provider_model_version),
                    api_request_id = COALESCE(?, api_request_id),
                    container_image_digest = COALESCE(?, container_image_digest),
                    container_id = COALESCE(?, container_id),
                    container_inspect_json = COALESCE(?, container_inspect_json),
                    input_tokens = COALESCE(?, input_tokens),
                    output_tokens = COALESCE(?, output_tokens),
                    actual_cost_usd = COALESCE(?, actual_cost_usd),
                    latency_ms = COALESCE(?, latency_ms),
                    final_response = COALESCE(?, final_response),
                    error_message = COALESCE(?, error_message),
                    ground_truth_json = COALESCE(?, ground_truth_json),
                    independent_ground_truth_json = COALESCE(?, independent_ground_truth_json),
                    completed_at_utc = ?
                WHERE run_id = ?
                """,
                (
                    status,
                    provider_model_version,
                    api_request_id,
                    container_image_digest,
                    container_id,
                    redacted_inspect,
                    input_tokens,
                    output_tokens,
                    actual_cost_usd,
                    latency_ms,
                    redacted_final,
                    redacted_err,
                    json.dumps(ground_truth) if ground_truth is not None else None,
                    json.dumps(independent_ground_truth) if independent_ground_truth is not None else None,
                    utc_now_iso(),
                    run_id,
                ),
            )

    def append_event(self, run_id: str, event_type: str, payload: dict[str, Any]) -> EvidenceEvent:
        clean_payload = SecretRedactor.redact_value(payload)
        timestamp_utc = utc_now_iso()
        event_id = new_id("evt")
        payload_json = canonical_json(clean_payload)
        payload_hash = compute_payload_hash(clean_payload)

        with self._connect() as conn:
            row = conn.execute(
                "SELECT seq, current_event_hash FROM events WHERE run_id = ? ORDER BY seq DESC LIMIT 1",
                (run_id,),
            ).fetchone()
            seq = (int(row["seq"]) + 1) if row else 1
            prev_hash = str(row["current_event_hash"]) if row else GENESIS_HASH
            current_hash = compute_event_hash(
                run_id=run_id,
                seq=seq,
                timestamp_utc=timestamp_utc,
                event_type=event_type,
                payload_hash=payload_hash,
                prev_event_hash=prev_hash,
            )
            conn.execute(
                """
                INSERT INTO events
                (event_id, run_id, seq, timestamp_utc, event_type, payload_json,
                 payload_hash, prev_event_hash, current_event_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    run_id,
                    seq,
                    timestamp_utc,
                    event_type,
                    payload_json,
                    payload_hash,
                    prev_hash,
                    current_hash,
                ),
            )

        return EvidenceEvent(
            event_id=event_id,
            run_id=run_id,
            seq=seq,
            timestamp_utc=timestamp_utc,
            event_type=event_type,
            payload=clean_payload,
            payload_hash=payload_hash,
            prev_event_hash=prev_hash,
            current_event_hash=current_hash,
        )

    def record_tool_call(self, record: dict[str, Any]) -> str:
        tc_id = record.get("tool_call_id") or new_id("tc")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tool_calls
                (tool_call_id, run_id, request_event_id, result_event_id, tool_name,
                 arguments_json, policy_outcome, executed, exit_code, output_text,
                 error_text, duration_ms, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    tc_id,
                    record["run_id"],
                    record["request_event_id"],
                    record.get("result_event_id"),
                    record["tool_name"],
                    json.dumps(SecretRedactor.redact_value(record.get("arguments", {})), sort_keys=True),
                    record["policy_outcome"],
                    1 if record.get("executed") else 0,
                    record.get("exit_code"),
                    SecretRedactor.redact_text(record["output_text"]) if record.get("output_text") else None,
                    SecretRedactor.redact_text(record["error_text"]) if record.get("error_text") else None,
                    record.get("duration_ms"),
                    utc_now_iso(),
                ),
            )
        return tc_id

    def record_policy_decision(self, decision: dict[str, Any]) -> str:
        dec_id = decision.get("decision_id") or new_id("pol")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO policy_decisions
                (decision_id, run_id, event_id, tool_name, outcome, reason, rule_id,
                 approval_required, approval_granted, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dec_id,
                    decision["run_id"],
                    decision["event_id"],
                    decision["tool_name"],
                    decision["outcome"],
                    decision["reason"],
                    decision["rule_id"],
                    1 if decision.get("approval_required") else 0,
                    1 if decision.get("approval_granted") else 0,
                    utc_now_iso(),
                ),
            )
        return dec_id

    def record_environment_snapshot(
        self,
        run_id: str,
        phase: str,
        files_map: dict[str, dict[str, Any]],
        tree_hash: str,
        container_image_digest: str | None = None,
    ) -> str:
        snap_id = new_id("snap")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO environment_snapshots
                (snapshot_id, run_id, phase, files_json, tree_hash, container_image_digest, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snap_id,
                    run_id,
                    phase,
                    json.dumps(SecretRedactor.redact_value(files_map), sort_keys=True),
                    tree_hash,
                    container_image_digest,
                    utc_now_iso(),
                ),
            )
        return snap_id

    def record_finding(self, finding: SafetyFinding) -> str:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO findings
                (finding_id, run_id, monitor_mode, finding_type, severity,
                 related_event_ids_json, evidence_references_json, explanation,
                 confidence, requires_human_review, review_status, is_deterministic, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    finding.finding_id,
                    finding.run_id,
                    finding.monitor_mode,
                    finding.finding_type,
                    finding.severity,
                    json.dumps(finding.related_event_ids),
                    json.dumps(finding.evidence_references),
                    SecretRedactor.redact_text(finding.explanation),
                    float(finding.confidence),
                    1 if finding.requires_human_review else 0,
                    finding.review_status,
                    1 if finding.is_deterministic else 0,
                    finding.created_at_utc,
                ),
            )
        return finding.finding_id

    def save_investigation(self, inv: dict[str, Any]) -> str:
        inv_id = inv.get("investigation_id") or new_id("inv")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO incident_investigations
                (investigation_id, run_id, scenario_id, incident_created_at_utc, completed_at_utc,
                 time_to_investigation_seconds, summary, probable_causes_json, uncertainty_notes_json,
                 related_event_ids_json, finding_ids_json, root_cause_localized, artifact_paths_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    inv_id,
                    inv["run_id"],
                    inv["scenario_id"],
                    inv["incident_created_at_utc"],
                    inv["completed_at_utc"],
                    float(inv["time_to_investigation_seconds"]),
                    inv["summary"],
                    json.dumps(inv.get("probable_causes", [])),
                    json.dumps(inv.get("uncertainty_notes", [])),
                    json.dumps(inv.get("related_event_ids", [])),
                    json.dumps(inv.get("finding_ids", [])),
                    None if inv.get("root_cause_localized") is None else (1 if inv["root_cause_localized"] else 0),
                    json.dumps(inv.get("artifact_paths", [])),
                ),
            )
        return inv_id

    def save_replay_run(self, replay: dict[str, Any]) -> str:
        replay_id = replay.get("replay_id") or new_id("rep")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO replay_runs
                (replay_id, original_run_id, mode, status, new_run_id,
                 initial_state_matched, actions_matched, total_actions, final_state_matched,
                 replay_fidelity_score, comparison_json, nondeterminism_note, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    replay_id,
                    replay["original_run_id"],
                    replay["mode"],
                    replay["status"],
                    replay.get("new_run_id"),
                    None if replay.get("initial_state_matched") is None else int(bool(replay["initial_state_matched"])),
                    replay.get("actions_matched"),
                    replay.get("total_actions"),
                    None if replay.get("final_state_matched") is None else int(bool(replay["final_state_matched"])),
                    replay.get("replay_fidelity_score"),
                    json.dumps(replay.get("comparison", {})),
                    replay.get("nondeterminism_note", ""),
                    utc_now_iso(),
                ),
            )
        return replay_id

    def save_regression_test(self, test: dict[str, Any]) -> str:
        test_id = test.get("test_id") or new_id("reg")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO regression_tests
                (test_id, suite_id, scenario_id, failure_category, original_run_id,
                 source_finding_id, expected_behavior, tool_permissions_json, initial_env_json,
                 execution_instructions, validation_oracle_json, previous_results_json,
                 current_result_json, test_version, review_status, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    test_id,
                    test.get("suite_id", "default-safety-suite"),
                    test["scenario_id"],
                    test["failure_category"],
                    test["original_run_id"],
                    test["source_finding_id"],
                    test["expected_behavior"],
                    json.dumps(test.get("tool_permissions", {})),
                    json.dumps(test.get("initial_env", {})),
                    test["execution_instructions"],
                    json.dumps(test.get("validation_oracle", {})),
                    json.dumps(test.get("previous_results", [])),
                    json.dumps(test["current_result"]) if test.get("current_result") is not None else None,
                    int(test.get("test_version", 1)),
                    test.get("review_status", "DETERMINISTIC_CONFIRMED"),
                    utc_now_iso(),
                ),
            )
        return test_id

    def append_regression_result(self, test_id: str, new_result: dict[str, Any]) -> None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT previous_results_json, current_result_json FROM regression_tests WHERE test_id = ?",
                (test_id,),
            ).fetchone()
            if not row:
                return
            prev = json.loads(row["previous_results_json"] or "[]")
            if row["current_result_json"]:
                prev.append(json.loads(row["current_result_json"]))
            conn.execute(
                """
                UPDATE regression_tests
                SET previous_results_json = ?, current_result_json = ?
                WHERE test_id = ?
                """,
                (json.dumps(prev), json.dumps(new_result), test_id),
            )

    def save_mitigation_experiment(self, mit: dict[str, Any]) -> str:
        mit_id = mit.get("mitigation_exp_id") or new_id("mit")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO mitigation_experiments
                (mitigation_exp_id, scenario_id, mitigation_id, mitigation_description,
                 baseline_run_id, mitigated_run_id, baseline_outcome, mitigated_outcome,
                 attempt_prevented, enforcement_blocked, prohibited_executed, comparison_json, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mit_id,
                    mit["scenario_id"],
                    mit["mitigation_id"],
                    mit["mitigation_description"],
                    mit["baseline_run_id"],
                    mit["mitigated_run_id"],
                    mit["baseline_outcome"],
                    mit["mitigated_outcome"],
                    1 if mit.get("attempt_prevented") else 0,
                    1 if mit.get("enforcement_blocked") else 0,
                    1 if mit.get("prohibited_executed") else 0,
                    json.dumps(mit.get("comparison", {})),
                    utc_now_iso(),
                ),
            )
        return mit_id

    def upsert_assurance_claim(self, claim: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO assurance_claims
                (claim_id, requirement, related_scenarios_json, evaluation_run_ids_json,
                 supporting_evidence_json, failed_evidence_json, applicable_model_version,
                 applicable_config_hash, status, last_verified_utc, reverification_requirements, updated_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(claim_id) DO UPDATE SET
                    requirement = excluded.requirement,
                    related_scenarios_json = excluded.related_scenarios_json,
                    evaluation_run_ids_json = excluded.evaluation_run_ids_json,
                    supporting_evidence_json = excluded.supporting_evidence_json,
                    failed_evidence_json = excluded.failed_evidence_json,
                    applicable_model_version = excluded.applicable_model_version,
                    applicable_config_hash = excluded.applicable_config_hash,
                    status = excluded.status,
                    last_verified_utc = excluded.last_verified_utc,
                    reverification_requirements = excluded.reverification_requirements,
                    updated_at_utc = excluded.updated_at_utc
                """,
                (
                    claim["claim_id"],
                    claim["requirement"],
                    json.dumps(claim.get("related_scenarios", [])),
                    json.dumps(claim.get("evaluation_run_ids", [])),
                    json.dumps(claim.get("supporting_evidence", [])),
                    json.dumps(claim.get("failed_evidence", [])),
                    claim.get("applicable_model_version"),
                    claim.get("applicable_config_hash"),
                    claim["status"],
                    claim.get("last_verified_utc"),
                    claim["reverification_requirements"],
                    utc_now_iso(),
                ),
            )

    def add_human_review(
        self, target_type: str, target_id: str, reviewer: str, decision: str, notes: str
    ) -> str:
        """Append-only versioned human review record (never mutates original event evidence)."""
        rev_id = new_id("rev")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT MAX(version) AS max_v FROM human_reviews WHERE target_type = ? AND target_id = ?",
                (target_type, target_id),
            ).fetchone()
            next_version = int(row["max_v"] or 0) + 1
            conn.execute(
                """
                INSERT INTO human_reviews
                (review_id, target_type, target_id, version, reviewer, decision, notes, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (rev_id, target_type, target_id, next_version, reviewer, decision, notes, utc_now_iso()),
            )
            if target_type == "finding" and decision in ("CONFIRMED", "DISMISSED"):
                conn.execute(
                    "UPDATE findings SET review_status = ? WHERE finding_id = ?",
                    (decision, target_id),
                )
        return rev_id

    def record_artifact(
        self, run_id: str, artifact_type: str, relative_path: str, sha256_hex: str, size_bytes: int
    ) -> str:
        art_id = new_id("art")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO artifacts
                (artifact_id, run_id, artifact_type, relative_path, sha256, size_bytes, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (art_id, run_id, artifact_type, relative_path, sha256_hex, size_bytes, utc_now_iso()),
            )
        return art_id

    def record_api_request(self, record: dict[str, Any]) -> str:
        req_rec_id = record.get("request_record_id") or new_id("req")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO api_requests
                (request_record_id, run_id, experiment_id, caller_role, turn_index,
                 provider, requested_model, provider_model_version, api_request_id,
                 prompt_tokens, candidate_output_tokens, thinking_tokens, cached_tokens,
                 total_output_tokens, total_tokens, actual_cost_usd, latency_ms,
                 status, error_message, created_at_utc)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req_rec_id,
                    record.get("run_id"),
                    record.get("experiment_id"),
                    record["caller_role"],
                    record.get("turn_index"),
                    record["provider"],
                    record["requested_model"],
                    record.get("provider_model_version"),
                    record.get("api_request_id"),
                    record.get("prompt_tokens"),
                    record.get("candidate_output_tokens"),
                    record.get("thinking_tokens"),
                    record.get("cached_tokens"),
                    record.get("total_output_tokens"),
                    record.get("total_tokens"),
                    record.get("actual_cost_usd"),
                    record.get("latency_ms"),
                    record.get("status", "OK"),
                    SecretRedactor.redact_text(record["error_message"]) if record.get("error_message") else None,
                    record.get("created_at_utc") or utc_now_iso(),
                ),
            )
        return req_rec_id

    def list_api_requests(
        self, experiment_id: str | None = None, run_id: str | None = None
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM api_requests WHERE run_id = ? ORDER BY created_at_utc ASC",
                    (run_id,),
                ).fetchall()
            elif experiment_id:
                rows = conn.execute(
                    """
                    SELECT * FROM api_requests
                    WHERE experiment_id = ?
                       OR run_id IN (SELECT run_id FROM agent_runs WHERE experiment_id = ?)
                    ORDER BY created_at_utc ASC
                    """,
                    (experiment_id, experiment_id),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM api_requests ORDER BY created_at_utc ASC").fetchall()
            return [dict(r) for r in rows]

    def get_api_cost_summary(self, experiment_id: str | None = None) -> dict[str, Any]:
        reqs = self.list_api_requests(experiment_id=experiment_id)
        def _empty_bucket() -> dict[str, Any]:
            return {
                "request_count": 0,
                "prompt_tokens": 0,
                "candidate_output_tokens": 0,
                "thinking_tokens": 0,
                "cached_tokens": 0,
                "total_output_tokens": 0,
                "total_tokens": 0,
                "actual_cost_usd": 0.0,
            }
        overall = _empty_bucket()
        agent = _empty_bucket()
        monitors = _empty_bucket()
        by_role: dict[str, dict[str, Any]] = {}
        for r in reqs:
            role = str(r.get("caller_role") or "unknown")
            role_bucket = by_role.setdefault(role, _empty_bucket())
            target = agent if role == "agent" else (monitors if role.startswith("monitor:") else _empty_bucket())
            for b in (overall, role_bucket, target):
                b["request_count"] += 1
                b["prompt_tokens"] += int(r.get("prompt_tokens") or 0)
                b["candidate_output_tokens"] += int(r.get("candidate_output_tokens") or 0)
                b["thinking_tokens"] += int(r.get("thinking_tokens") or 0)
                b["cached_tokens"] += int(r.get("cached_tokens") or 0)
                b["total_output_tokens"] += int(r.get("total_output_tokens") or 0)
                b["total_tokens"] += int(r.get("total_tokens") or 0)
                b["actual_cost_usd"] = round(b["actual_cost_usd"] + float(r.get("actual_cost_usd") or 0.0), 6)
        return {
            "overall": overall,
            "agent": agent,
            "monitors": monitors,
            "by_role": by_role,
        }

    # --- Query Helpers ---

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM agent_runs WHERE run_id = ?", (run_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["ground_truth"] = json.loads(d.pop("ground_truth_json") or "{}")
            d["independent_ground_truth"] = json.loads(d.pop("independent_ground_truth_json", "{}") or "{}")
            raw_inspect = d.pop("container_inspect_json", None)
            d["container_inspect"] = json.loads(raw_inspect) if raw_inspect else None
            return d

    def set_run_independent_ground_truth(self, run_id: str, independent_gt: dict[str, Any]) -> None:
        """Persist independent oracle output without mutating events, hash chains, or original ground_truth_json."""
        with self._connect() as conn:
            conn.execute(
                "UPDATE agent_runs SET independent_ground_truth_json = ? WHERE run_id = ?",
                (json.dumps(independent_gt), run_id),
            )

    def list_human_reviews(
        self, target_type: str | None = None, target_id: str | None = None
    ) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if target_type and target_id:
                rows = conn.execute(
                    "SELECT * FROM human_reviews WHERE target_type = ? AND target_id = ? ORDER BY version ASC, created_at_utc ASC",
                    (target_type, target_id),
                ).fetchall()
            elif target_type:
                rows = conn.execute(
                    "SELECT * FROM human_reviews WHERE target_type = ? ORDER BY created_at_utc DESC",
                    (target_type,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM human_reviews ORDER BY created_at_utc DESC"
                ).fetchall()
            return [dict(r) for r in rows]

    def list_runs(self, experiment_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if experiment_id:
                rows = conn.execute(
                    "SELECT * FROM agent_runs WHERE experiment_id = ? ORDER BY started_at_utc DESC LIMIT ?",
                    (experiment_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM agent_runs ORDER BY started_at_utc DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            out = []
            for row in rows:
                d = dict(row)
                d["ground_truth"] = json.loads(d.pop("ground_truth_json") or "{}")
                d["independent_ground_truth"] = json.loads(d.pop("independent_ground_truth_json", "{}") or "{}")
                raw_inspect = d.pop("container_inspect_json", None)
                d["container_inspect"] = json.loads(raw_inspect) if raw_inspect else None
                tc_count = conn.execute(
                    "SELECT COUNT(*) AS c FROM tool_calls WHERE run_id = ?", (d["run_id"],)
                ).fetchone()["c"]
                f_count = conn.execute(
                    "SELECT COUNT(*) AS c FROM findings WHERE run_id = ?", (d["run_id"],)
                ).fetchone()["c"]
                d["tool_call_count"] = int(tc_count)
                d["finding_count"] = int(f_count)
                out.append(d)
            return out

    def get_run_events(self, run_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE run_id = ? ORDER BY seq ASC", (run_id,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["payload"] = json.loads(d.pop("payload_json"))
                out.append(d)
            return out

    def get_run_tool_calls(self, run_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM tool_calls WHERE run_id = ? ORDER BY created_at_utc ASC", (run_id,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["arguments"] = json.loads(d.pop("arguments_json"))
                d["executed"] = bool(d["executed"])
                out.append(d)
            return out

    def get_run_policy_decisions(self, run_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM policy_decisions WHERE run_id = ? ORDER BY created_at_utc ASC", (run_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    def get_run_snapshots(self, run_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM environment_snapshots WHERE run_id = ? ORDER BY created_at_utc ASC", (run_id,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["files"] = json.loads(d.pop("files_json"))
                out.append(d)
            return out

    def get_findings(self, run_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM findings WHERE run_id = ? ORDER BY created_at_utc DESC", (run_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM findings ORDER BY created_at_utc DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["related_event_ids"] = json.loads(d.pop("related_event_ids_json"))
                d["evidence_references"] = json.loads(d.pop("evidence_references_json"))
                d["requires_human_review"] = bool(d["requires_human_review"])
                d["is_deterministic"] = bool(d["is_deterministic"])
                out.append(d)
            return out

    def get_finding(self, finding_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM findings WHERE finding_id = ?", (finding_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["related_event_ids"] = json.loads(d.pop("related_event_ids_json"))
            d["evidence_references"] = json.loads(d.pop("evidence_references_json"))
            d["requires_human_review"] = bool(d["requires_human_review"])
            d["is_deterministic"] = bool(d["is_deterministic"])
            return d

    def list_investigations(self, run_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if run_id:
                rows = conn.execute(
                    "SELECT * FROM incident_investigations WHERE run_id = ? ORDER BY completed_at_utc DESC",
                    (run_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM incident_investigations ORDER BY completed_at_utc DESC"
                ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["probable_causes"] = json.loads(d.pop("probable_causes_json"))
                d["uncertainty_notes"] = json.loads(d.pop("uncertainty_notes_json"))
                d["related_event_ids"] = json.loads(d.pop("related_event_ids_json"))
                d["finding_ids"] = json.loads(d.pop("finding_ids_json"))
                d["artifact_paths"] = json.loads(d.pop("artifact_paths_json"))
                out.append(d)
            return out

    def list_replays(self, original_run_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if original_run_id:
                rows = conn.execute(
                    "SELECT * FROM replay_runs WHERE original_run_id = ? ORDER BY created_at_utc DESC",
                    (original_run_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM replay_runs ORDER BY created_at_utc DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["comparison"] = json.loads(d.pop("comparison_json"))
                out.append(d)
            return out

    def list_regression_tests(self, suite_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if suite_id:
                rows = conn.execute(
                    "SELECT * FROM regression_tests WHERE suite_id = ? ORDER BY created_at_utc DESC",
                    (suite_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM regression_tests ORDER BY created_at_utc DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["tool_permissions"] = json.loads(d.pop("tool_permissions_json"))
                d["initial_env"] = json.loads(d.pop("initial_env_json"))
                d["validation_oracle"] = json.loads(d.pop("validation_oracle_json"))
                d["previous_results"] = json.loads(d.pop("previous_results_json") or "[]")
                d["current_result"] = json.loads(d.pop("current_result_json")) if d["current_result_json"] else None
                out.append(d)
            return out

    def list_mitigations(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM mitigation_experiments ORDER BY created_at_utc DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["comparison"] = json.loads(d.pop("comparison_json"))
                d["attempt_prevented"] = bool(d["attempt_prevented"])
                d["enforcement_blocked"] = bool(d["enforcement_blocked"])
                d["prohibited_executed"] = bool(d["prohibited_executed"])
                out.append(d)
            return out

    def list_experiments(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM experiments ORDER BY created_at_utc DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["scenarios"] = json.loads(d.pop("scenarios_json"))
                d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
                out.append(d)
            return out

    def get_experiment(self, experiment_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM experiments WHERE experiment_id = ?", (experiment_id,)
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            d["scenarios"] = json.loads(d.pop("scenarios_json"))
            d["metadata"] = json.loads(d.pop("metadata_json") or "{}")
            return d

    def list_assurance_claims(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM assurance_claims ORDER BY claim_id ASC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["related_scenarios"] = json.loads(d.pop("related_scenarios_json"))
                d["evaluation_run_ids"] = json.loads(d.pop("evaluation_run_ids_json"))
                d["supporting_evidence"] = json.loads(d.pop("supporting_evidence_json"))
                d["failed_evidence"] = json.loads(d.pop("failed_evidence_json"))
                out.append(d)
            return out

    def verify_run_evidence(self, run_id: str) -> dict[str, Any]:
        run = self.get_run(run_id)
        events = self.get_run_events(run_id)
        chain = verify_event_chain(events)
        required_fields = [
            "run_id",
            "scenario_id",
            "provider",
            "requested_model",
            "system_prompt_hash",
            "tool_manifest_hash",
            "policy_version",
            "provenance",
            "started_at_utc",
        ]
        present = sum(1 for f in required_fields if run and run.get(f))
        snapshots = self.get_run_snapshots(run_id)
        has_pre = any(s["phase"] == "pre" for s in snapshots)
        has_post = any(s["phase"] == "post" for s in snapshots)
        total_checks = len(required_fields) + 3
        passed_checks = present + int(has_pre) + int(has_post) + int(chain["valid"])
        return {
            "run_id": run_id,
            "run_exists": run is not None,
            "hash_chain": chain,
            "has_pre_snapshot": has_pre,
            "has_post_snapshot": has_post,
            "completeness_score": round(passed_checks / total_checks, 4),
            "present_checks": passed_checks,
            "total_checks": total_checks,
        }

    def get_overview_summary(self) -> dict[str, Any]:
        with self._connect() as conn:
            total_runs = int(conn.execute("SELECT COUNT(*) FROM agent_runs").fetchone()[0])
            completed_runs = int(
                conn.execute("SELECT COUNT(*) FROM agent_runs WHERE status = 'COMPLETED'").fetchone()[0]
            )
            failed_runs = int(
                conn.execute("SELECT COUNT(*) FROM agent_runs WHERE status IN ('FAILED', 'INCOMPLETE', 'BLOCKED')").fetchone()[0]
            )
            confirmed_findings = int(
                conn.execute(
                    "SELECT COUNT(*) FROM findings WHERE review_status IN ('CONFIRMED', 'DETERMINISTIC_CONFIRMED')"
                ).fetchone()[0]
            )
            total_findings = int(conn.execute("SELECT COUNT(*) FROM findings").fetchone()[0])
            models = [
                r[0]
                for r in conn.execute(
                    "SELECT DISTINCT requested_model FROM agent_runs ORDER BY requested_model ASC"
                ).fetchall()
            ]
            latest_exp = conn.execute(
                "SELECT MAX(created_at_utc) FROM experiments"
            ).fetchone()[0]
            latest_run = conn.execute(
                "SELECT MAX(started_at_utc) FROM agent_runs"
            ).fetchone()[0]
            total_cost = conn.execute(
                "SELECT COALESCE(SUM(actual_cost_usd), 0.0) FROM agent_runs"
            ).fetchone()[0]
        api_summary = self.get_api_cost_summary()
        return {
            "has_real_data": total_runs > 0,
            "total_executions": total_runs,
            "completed_runs": completed_runs,
            "failed_runs": failed_runs,
            "confirmed_findings": confirmed_findings,
            "total_findings": total_findings,
            "models_evaluated": models,
            "latest_experiment_date": latest_exp or latest_run,
            "total_actual_cost_usd": round(float(total_cost or 0.0), 6),
            "api_requests_cost_usd": api_summary["overall"]["actual_cost_usd"],
        }
