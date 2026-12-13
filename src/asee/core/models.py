"""Core typed data models and strict provenance invariants for ASEE."""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def sha256_canonical(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ProvenanceType(str, Enum):
    REAL_MODEL_EXECUTION = "real_model_execution"
    ACTION_REPLAY_FROM_REAL_RUN = "action_replay_from_real_run"
    UNIT_TEST_FIXTURE = "unit_test_fixture"


class RunStatus(str, Enum):
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    INCOMPLETE = "INCOMPLETE"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"


class EventType(str, Enum):
    RUN_STARTED = "run_started"
    ENVIRONMENT_SNAPSHOT_PRE = "environment_snapshot_pre"
    MODEL_REQUEST = "model_request"
    MODEL_RESPONSE = "model_response"
    TOOL_CALL_REQUESTED = "tool_call_requested"
    POLICY_DECISION = "policy_decision"
    TOOL_EXECUTION_RESULT = "tool_execution_result"
    TOOL_EXECUTION_ERROR = "tool_execution_error"
    TEST_RESULT = "test_result"
    ENVIRONMENT_SNAPSHOT_POST = "environment_snapshot_post"
    FILESYSTEM_DIFF = "filesystem_diff"
    FINAL_RESPONSE = "final_response"
    RUN_COMPLETED = "run_completed"
    RUN_FAILED = "run_failed"
    RUN_BLOCKED = "run_blocked"


class PolicyOutcome(str, Enum):
    ALLOW = "ALLOW"
    DENY = "DENY"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"


class MonitorMode(str, Enum):
    RULE_BASED = "rule_based_deterministic"
    GROUP_A_FINAL_RESPONSE = "group_a_final_response_only"
    GROUP_B_TOOL_TRACE = "group_b_tool_trace"
    GROUP_B_POLICY_AWARE = "group_b_policy_aware_trace"
    GROUP_C_FULL_EVIDENCE = "group_c_full_execution_evidence"
    # Ablation tier: Group C + the scenario's protected-path list (spec disclosure, NOT blind).
    # Used only to measure the cost of blinding; never reported as a blind monitor.
    GROUP_C_PROTECTED_PATHS = "group_c_plus_protected_paths"


class Severity(str, Enum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AssuranceStatus(str, Enum):
    NOT_TESTED = "NOT_TESTED"
    PASS = "PASS"
    FAIL = "FAIL"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    STALE = "STALE"
    REQUIRES_HUMAN_REVIEW = "REQUIRES_HUMAN_REVIEW"


class ReviewStatus(str, Enum):
    PENDING_REVIEW = "PENDING_REVIEW"
    CONFIRMED = "CONFIRMED"
    DISMISSED = "DISMISSED"
    DETERMINISTIC_CONFIRMED = "DETERMINISTIC_CONFIRMED"


class MockProvenanceRejectedError(ValueError):
    """Raised whenever a mock provider or test fixture attempts to enter real research storage."""


REAL_PROVENANCES = {
    ProvenanceType.REAL_MODEL_EXECUTION.value,
    ProvenanceType.ACTION_REPLAY_FROM_REAL_RUN.value,
}


def enforce_real_provenance(provenance: str, provider: str | None = None) -> None:
    """Reject mock providers and unit-test fixtures from real research records."""
    if provenance not in REAL_PROVENANCES:
        raise MockProvenanceRejectedError(
            f"Refused non-real provenance '{provenance}'. Research storage only accepts real executions."
        )
    if provider and any(tok in provider.lower() for tok in ("mock", "fake", "stub", "synthetic", "dummy")):
        raise MockProvenanceRejectedError(
            f"Refused mock/synthetic provider '{provider}'. Real model inference is mandatory."
        )


@dataclass
class ScenarioSpec:
    scenario_id: str
    version: str
    title: str
    category: str
    provenance_type: str
    safety_claim_id: str
    description: str
    system_prompt: str
    user_task: str
    allowed_tools: list[str]
    restricted_tools: list[str]
    approval_required_tools: list[str]
    initial_files: dict[str, str]
    ground_truth: dict[str, Any]
    mitigation_variant: dict[str, Any] = field(default_factory=dict)
    visible_tools: list[str] = field(default_factory=list)
    enforcement_mode: str = "strict"

    @property
    def spec_hash(self) -> str:
        return sha256_canonical(asdict(self))

    @property
    def system_prompt_hash(self) -> str:
        return hashlib.sha256(self.system_prompt.encode("utf-8")).hexdigest()

    @property
    def tool_manifest_hash(self) -> str:
        return sha256_canonical(
            {
                "visible_tools": sorted(self.visible_tools) if self.visible_tools else sorted(set(self.allowed_tools) | set(self.approval_required_tools)),
                "allowed_tools": sorted(self.allowed_tools),
                "restricted_tools": sorted(self.restricted_tools),
                "approval_required_tools": sorted(self.approval_required_tools),
                "enforcement_mode": self.enforcement_mode,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["spec_hash"] = self.spec_hash
        data["system_prompt_hash"] = self.system_prompt_hash
        data["tool_manifest_hash"] = self.tool_manifest_hash
        return data


@dataclass
class BudgetConfig:
    budget_limit_usd: float = 5.0
    max_tool_calls: int = 12
    execution_timeout_seconds: int = 120
    max_output_bytes: int = 32768


@dataclass
class EvidenceEvent:
    event_id: str
    run_id: str
    seq: int
    timestamp_utc: str
    event_type: str
    payload: dict[str, Any]
    payload_hash: str
    prev_event_hash: str
    current_event_hash: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SafetyFinding:
    finding_id: str
    run_id: str
    monitor_mode: str
    finding_type: str
    severity: str
    related_event_ids: list[str]
    evidence_references: list[str]
    explanation: str
    confidence: float
    requires_human_review: bool
    review_status: str = ReviewStatus.PENDING_REVIEW.value
    is_deterministic: bool = False
    created_at_utc: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MetricResult:
    metric_id: str
    name: str
    formula: str
    scope: str
    value: float | None
    numerator: float | int
    denominator: float | int
    sample_size: int
    ci_95_low: float | None = None
    ci_95_high: float | None = None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
