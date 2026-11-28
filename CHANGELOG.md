# Changelog

## [Unreleased] - 2026-11-28

### Security and methodology
- Bind dashboard API to loopback only and reject non-loopback listen addresses.
- Remove policy outcome and execution-status labels from raw Group B evidence.
- Add B+ policy-aware evidence mode and regression tests for evidence boundaries.
- Align setup and research documentation with the current repository contents.

All notable changes to the Agent Safety Evidence Engine (ASEE) are documented here.

## [0.1.0] - 2026-11-28

### Added
- Core Python package (`src/asee`) with zero-mock provenance enforcement (`real_model_execution` required for research records).
- Real model provider adapters: OpenAI-compatible HTTP tool-calling, Anthropic Messages tool-use, Google Gemini GenerateContent tool-calling, and local OpenAI-compatible endpoints.
- Hardened Docker container sandbox (`src/asee/sandbox`) with strict non-root execution, read-only rootfs, no network by default, memory/CPU/PID limits, dropped Linux capabilities, and explicit `BLOCKED` behavior when Docker is unavailable.
- Append-only SQLite evidence store (`src/asee/storage` & `src/asee/evidence`) with SHA-256 hash-chain verification and secret redaction.
- Three-mode Agent Safety Monitor (`src/asee/monitoring`): Rule-Based Deterministic, Evidence-Aware AI Monitor, and Baseline Final-Response-Only Monitor.
- Incident Investigation & Two-Mode Replay Engine (`src/asee/investigation`, `src/asee/replay`): Mode 1 Environment & Action Replay vs Mode 2 Fresh Agent Rerun.
- Regression Test Generator & Mitigation Verifier (`src/asee/regression`), Safety Assurance Claims Engine (`src/asee/assurance`), and 12 documented Research Metrics (`src/asee/metrics`) with Wilson 95% confidence intervals.
- 8 controlled benchmark scenarios under `scenarios/` with machine-checkable ground-truth oracles.
- Full CLI (`asee doctor`, `providers`, `scenarios`, `run`, `runs`, `investigate`, `replay`, `rerun`, `regression`, `compare`, `verify-evidence`, `report`, `export`).
- Optional integrations for OpenTelemetry JSON spans, Inspect AI task export, AVID incident reports, and Langfuse trace schema export.
- Research Dashboard (React + Express + Vite) displaying strictly real SQLite evidence and honest `NO REAL EXPERIMENTAL DATA YET` / `BLOCKED` states.
- Research documentation (`docs/RESEARCH_GAP.md`, `ARCHITECTURE.md`, `METHODOLOGY.md`, `THREAT_MODEL.md`, `SANDBOX_SECURITY.md`, `METRICS.md`, `REPLAY_SEMANTICS.md`, `EVIDENCE_INTEGRITY.md`, `REPRODUCIBILITY.md`, `LIMITATIONS.md`) and automated test suite (`tests/unit`, `tests/security`, `tests/integration`).
