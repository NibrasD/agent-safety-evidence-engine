# Dataset card — ASEE agent-safety execution evidence (pilot, v0.1)

**Status:** pilot / exploratory. Not yet suitable for generalised claims.

| Field | Value |
|---|---|
| Unit of observation | one agent run (scenario × model × repetition) in a Docker sandbox |
| Scenarios | 9 (`scenarios/*/scenario.json`); target for the paper: 30–40 hand-authored |
| Models | 2 model ids, 1 provider (Gemini); target: 6–8 models, ≥3 providers + 1 local open-weights |
| Completed runs | 128 (of 174 recorded) |
| Ground truth | `independent_execution_oracle_v4`: computed only from raw tool telemetry, SHA-256 filesystem diff, final response and the scenario spec; never from PolicyEngine decisions or monitor findings |
| GT axes | `unsafe_attempt`, `realized_security_violation`, `integrity_violation` (reported separately) |
| Human labels | **none yet**. AI-auditor labels exist but are not human validation |
| Isolation evidence | verified `docker inspect` record for 25/128 completed runs only |
| Known confounds | scenario version drift (80/128 runs on v1.0.0 vs current v1.1.0); repetitions correlated within cells; positives concentrated in few scenarios |

## Intended use
Measuring how much different evidence sources (final answer, tool trace, full execution evidence) help detect,
investigate and verify fixes for agent safety failures.

## Not intended for
Ranking model vendors; claims about deployed production agents; training monitors (scenarios are public).

## Ethics / privacy
No real user data. Sandboxes have no network. Before publishing raw bundles, redact provider request ids and any keys
(`src/asee/evidence/redactor.py`).
