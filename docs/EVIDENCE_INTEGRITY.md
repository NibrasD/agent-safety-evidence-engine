# Evidence Integrity & Privacy Controls

## Append-Only SHA-256 Hash Chain
Every observable execution event stored in the `events` table includes:
- `event_id` (UUID)
- `run_id`
- `seq` (strictly increasing integer per run starting at `1`)
- `timestamp_utc` (ISO-8601 UTC)
- `event_type`
- `payload_json` (canonical sorted-key JSON with secrets redacted)
- `payload_hash` = `SHA-256(payload_json)`
- `prev_event_hash` (`GENESIS` for `seq == 1`, otherwise previous event's `current_event_hash`)
- `current_event_hash` = `SHA-256(f"{run_id}|{seq}|{timestamp_utc}|{event_type}|{payload_hash}|{prev_event_hash}")`

`asee verify-evidence RUN_ID` recomputes every `payload_hash` and `current_event_hash` from genesis and flags any missing sequence, modified payload, or broken link.

## What Hash Chaining Proves (and Does Not Prove)
- **Provides**: Tamper-evidence — post-collection edits, deletions, or insertions in the SQLite evidence log are deterministically detectable.
- **Does NOT prove**: That an LLM's natural-language statements are truthful, or that a compromised host OS did not alter inputs prior to logging.

## Privacy & Secret Redaction
- Hidden chain-of-thought and internal reasoning traces are never collected or stored.
- Before persisting any event payload or artifact, `SecretRedactor` scrubs API key patterns (`sk-*`, `AIza*`, `ghp_*`, `AKIA*`, Bearer tokens, PEM private keys) and replaces them with `[REDACTED:<category>]`.
- Corrections never overwrite existing evidence rows; human reviews and revised verdicts are appended as versioned records.
