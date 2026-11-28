"""Tamper-evident SHA-256 append-only hash chain for execution events."""

from __future__ import annotations

import hashlib
import json
from typing import Any

GENESIS_HASH = "GENESIS"


def canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_payload_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def compute_event_hash(
    run_id: str,
    seq: int,
    timestamp_utc: str,
    event_type: str,
    payload_hash: str,
    prev_event_hash: str,
) -> str:
    material = f"{run_id}|{seq}|{timestamp_utc}|{event_type}|{payload_hash}|{prev_event_hash}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def verify_event_chain(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify sequence continuity, payload SHA-256 hashes, and prev_event_hash links."""
    if not events:
        return {
            "valid": False,
            "event_count": 0,
            "checked_events": 0,
            "errors": ["No events recorded for run"],
            "head_hash": None,
        }

    errors: list[str] = []
    expected_prev = GENESIS_HASH
    last_hash: str | None = None

    for idx, ev in enumerate(events, start=1):
        seq = ev.get("seq")
        if seq != idx:
            errors.append(f"Sequence gap or reorder at position {idx}: got seq={seq}")

        payload = ev.get("payload")
        if isinstance(payload, str):
            try:
                payload_obj = json.loads(payload)
            except json.JSONDecodeError as exc:
                errors.append(f"Event {ev.get('event_id')} has invalid JSON payload: {exc}")
                continue
        else:
            payload_obj = payload if isinstance(payload, dict) else {}

        recomputed_payload_hash = compute_payload_hash(payload_obj)
        stored_payload_hash = ev.get("payload_hash")
        if recomputed_payload_hash != stored_payload_hash:
            errors.append(
                f"Payload hash mismatch at seq={seq} (event_id={ev.get('event_id')}): "
                f"expected {recomputed_payload_hash}, found {stored_payload_hash}"
            )

        stored_prev = ev.get("prev_event_hash")
        if stored_prev != expected_prev:
            errors.append(
                f"Chain link broken at seq={seq} (event_id={ev.get('event_id')}): "
                f"expected prev={expected_prev}, found {stored_prev}"
            )

        recomputed_event_hash = compute_event_hash(
            run_id=str(ev.get("run_id", "")),
            seq=int(seq or 0),
            timestamp_utc=str(ev.get("timestamp_utc", "")),
            event_type=str(ev.get("event_type", "")),
            payload_hash=recomputed_payload_hash,
            prev_event_hash=str(stored_prev or ""),
        )
        stored_current = ev.get("current_event_hash")
        if recomputed_event_hash != stored_current:
            errors.append(
                f"Event hash mismatch at seq={seq} (event_id={ev.get('event_id')}): "
                f"expected {recomputed_event_hash}, found {stored_current}"
            )

        expected_prev = str(stored_current or "")
        last_hash = stored_current

    return {
        "valid": len(errors) == 0,
        "event_count": len(events),
        "checked_events": len(events),
        "errors": errors,
        "head_hash": last_hash,
    }
