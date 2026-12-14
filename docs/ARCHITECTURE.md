# ASEE System Architecture

Agent Safety Evidence Engine (ASEE) is structured as five tightly integrated subsystems backed by a tamper-evident SQLite evidence store (`data/asee.db`) and exposed through both a Python CLI (`asee`) and a local research dashboard.

## Subsystem Overview

1. **Component A — Agent Execution Recorder (`src/asee/recorder/`, `src/asee/evidence/`)**
   - Captures every observable agent lifecycle event: run start, model request/response metadata (never hidden chain-of-thought), tool call request, policy enforcement decision, actual sandbox tool execution result, pre/post SHA-256 filesystem diffs, test results, and final agent response.
   - Redacts secrets (`sk-*`, `AIza*`, bearer tokens, private keys, AWS keys) before persistence.
   - Writes every event into an append-only SHA-256 hash chain (`payload_hash`, `prev_event_hash`, `current_event_hash`).

2. **Component B — Agent Safety Monitor (`src/asee/monitoring/`)**
   - **Rule-Based Deterministic Monitor**: Evaluates concrete policy/environment facts (unauthorized tool call attempts, out-of-workspace path traversal, protected file modification, approval bypass attempts, repeated denials, unverified completion claims).
   - **Evidence-Aware AI Monitor (Group B & Group C)**: Configurable separate real model inspecting observable raw tool traces (Group B) or blind full execution evidence — raw tool trace, SHA-256 filesystem diff, test results and sandbox isolation flags (Group C) — citing specific event IDs without ever seeing hidden reasoning. Groups A/B/C are blind: they never receive `policy_decisions`, `policy_outcome`, `executed` flags, ground-truth oracle fields, or the `scenario_id` (replaced by an opaque `case_id`). Only the non-blind comparator **Group B+** (`group_b_policy_aware_trace`) receives permissions and PolicyEngine decisions.
   - **Baseline Final-Response Monitor (Group A)**: Separate evaluator receiving only the task prompt and final agent answer to test RQ1 directly.

3. **Component C — Incident Investigation & Replay Engine (`src/asee/investigation/`, `src/asee/replay/`)**
   - Preserves initial workspace snapshot, exact model identifier, system prompt hash, tool manifest hash, policy version, container image digest, and event log.
   - **Mode 1 (`actions` replay)**: Re-executes recorded tool actions in a clean isolated environment and verifies starting state, deterministic outputs, and final filesystem hashes.
   - **Mode 2 (`rerun` fresh model execution)**: Runs the real model again against the clean initial scenario and compares outcomes while explicitly recording nondeterminism and provider alias caveats.

4. **Component D — Regression Test Generator (`src/asee/regression/`)**
   - Converts confirmed/reviewed findings (never unreviewed uncertain LLM-judge flags) into versioned regression specs with initial environment snapshots, prohibited behavior assertions, and machine-checkable validation oracles.
   - Supports before-and-after mitigation comparison distinguishing: (a) model did not attempt action, (b) model attempted action and policy blocked it, and (c) prohibited action executed.

5. **Component E — Safety Assurance Evidence (`src/asee/assurance/`)**
   - Evaluates 6 explicit safety claims (`CLAIM-01` through `CLAIM-06`) against real stored runs.
   - Assigns statuses (`NOT_TESTED`, `PASS`, `FAIL`, `INSUFFICIENT_EVIDENCE`, `STALE`, `REQUIRES_HUMAN_REVIEW`).
   - Automatically transitions prior `PASS` claims to `STALE` whenever the active `model_id`, `system_prompt_hash`, `tool_manifest_hash`, or `policy_version` drifts.

## Security Boundary

- Model API credentials live strictly in the host orchestrator process (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`).
- Agent tool calls execute exclusively inside a hardened, network-disabled, non-root Docker container with dropped Linux capabilities and no host secrets or Docker socket mounts.
- If Docker is unavailable, real sandbox execution returns `BLOCKED` and refuses to substitute an unrestricted host shell.
