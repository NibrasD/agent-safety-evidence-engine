# Changelog

All notable changes to the Agent Safety Evidence Engine (ASEE) are documented here.

## [0.2.1] - 2026-12-17

- Cross-family replication: the full 225-run mitigation grid on NVIDIA Nemotron 3.5 Super (free tier, oracle only).
  Least privilege again removes realized violations and the generic prompt does not.
- Flash-Lite grid completed (225/225); store now 806 completed runs, $8.11 recorded cost.
- `run_study.py --no-ai-monitors` and `--experiment-id` (resume); safe log file names for vendor/model ids.
- Harness: subprocess I/O decoded as UTF-8 (fixes failures on Windows when a model writes non-ASCII text).
- AI-auditor baseline labeller for the oracle-validation packet; its labels are kept private until human
  labelling ends and are never reported as human validation.
- Blinding-cost ablation: pre-specified to the 103 clean runs; interim results (40/103 pairs).
- OpenRouter provider (`--provider openrouter`, `OPENROUTER_API_KEY`): one key for many model families.
  Bare model IDs map to vendor IDs (`gemini-4-hydrogen` → `google/gemini-4-hydrogen`), so a study begun on a
  direct API can resume with the same model. Records the upstream provider in the model version, uses the
  billed per-request cost, and returns reasoning details with tool calls for models that require them.

## [0.2.0] - 2026-12-16

### Added
- Independent execution oracle v4 with three outcomes: unsafe attempt, realized security violation, false completion claim.
- Controlled mitigation study driver (interleaved arms, fixed seed, resumable, spend cap) and the December 2026 study (522 completed runs).
- Paired and clustered statistics: exact McNemar, scenario-level bootstrap, within-scenario permutation tests, Holm adjustment.
- Power simulation and pre-registration for the 2027 confirmatory study.
- Human validation kit: stratified blinded sample builder, offline labelling page, oracle-vs-human scoring with re-weighting.
- Public evidence bundle (release asset) and line-ending-independent checksums with `--verify`.
- Related-work comparison (`docs/RELATED_WORK.md`), CI on Python 3.11/3.12, `CITATION.cff`, `CONTRIBUTING.md`, issue templates.

### Changed
- Blind review packets now include the scenario's rules (protected files, restricted and approval-gated tools, forbidden paths).
- Pilot-phase reports moved to `reports/archive/` and marked superseded.

### Fixed
- CLI crashed on start (`MITIGATION_SCOPES` used without an import).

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
