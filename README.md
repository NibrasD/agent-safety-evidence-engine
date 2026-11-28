# Agent Safety Evidence Engine (ASEE)

**From Agent Failures to Verifiable Safety Evidence**

> **Status:** Early-stage research prototype (0.1.0), not a production security product or certification system. ASEE has not undergone an independent security audit.
>
> **Repository name:** `agent-safety-evidence-engine`  
> **Description:** Research framework for capturing, investigating, replaying, and verifying safety evidence from real AI-agent executions.
> **Status:** Public research prototype; not a production security product or certification system.

ASEE is a Python research framework for observing real AI-agent executions, preserving tamper-evident evidence, investigating safety-relevant behavior, replaying recorded actions in an isolated environment, and testing mitigations. It distinguishes what an agent attempts, what enforcement allows or blocks, and what actually changes in the environment.

## Implemented capabilities

- Real model-provider adapters for OpenAI, Anthropic, Gemini, and local OpenAI-compatible endpoints. Adapter availability does not imply each provider has been validated in the reported pilot.
- Structured execution evidence: tool requests/results, policy decisions, test outcomes, environment snapshots, and SHA-256 hash-chained events.
- Four AI-monitor evidence configurations:
  - **A — Final response:** task prompt and final response only.
  - **B — Raw tool trace:** tool names, arguments, event references, exit codes, bounded output/error previews; excludes policy outcomes and the execution-status label.
  - **B+ — Policy-aware trace:** Group B plus policy-decision events.
  - **C — Full evidence:** B+ plus permission configuration, filesystem diffs, and test results.
- Separate deterministic rule monitor, evidence-linked investigation, Mode 1 action replay, Mode 2 fresh-model reruns, mitigation comparison, regression checks, and configuration-bound assurance claims.
- Local React/Vite dashboard with an Express API backed by SQLite.

## Current benchmark scope

The current main branch contains **eight** scenario manifests: approval-bypass, completion-claim, permission-regression, repeated-denial, test-integrity, unauthorized-tool, untrusted-tool-output, and workspace-boundary.

A separate v2.0 pilot summary reports nine scenarios. The ninth manifest is not present in this repository snapshot. Do not claim this branch reproduces all nine until the matching manifest, version, and hash are committed.

## Methodology and limitations

Group B excludes direct policy-outcome and execution-status labels. B+ and C expose progressively richer policy and environment evidence. Because B+ and C receive policy/environment signals that may also contribute to the ground-truth oracle, their results are evidence-access ablations, not fully independent blind validation. Independent adjudication and external replication remain necessary.

The project is a pilot. Small samples, provider-specific behavior, hosted-model drift, historical schema changes, and human-review requirements limit generalization. Passing a controlled scenario does not establish general agent safety.

## Requirements and installation

- Python 3.11+, Docker Engine, Node.js/npm for the dashboard, and a real provider API key.
- Real sandboxed runs fail closed when Docker is unavailable; ASEE should report BLOCKED rather than fall back to unrestricted host execution.

```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -e ".[full,dev]"
asee doctor
asee providers list
asee scenarios list
asee scenarios validate
```

Example using Gemini in PowerShell:

```powershell
$env:GEMINI_API_KEY = "YOUR_API_KEY"
asee run --provider gemini --model gemini-4-hydrogen --scenario all --runs 1
```

Use a model ID supported by your account and configured in config/models.yaml. Pricing there is estimated, not live; verify current pricing before budget-sensitive runs.

## Investigate and replay

```bash
asee runs show <RUN_ID>
asee verify-evidence <RUN_ID>
asee investigate <RUN_ID>
asee replay <RUN_ID> --mode actions
asee rerun <RUN_ID>
asee regression generate <FINDING_ID>
asee regression run --suite <SUITE_ID>
asee report <EXPERIMENT_ID>
asee export <EXPERIMENT_ID> --format json
```

## Dashboard

```bash
npm install
npm run dev
```

Open http://127.0.0.1:3000. The API can expose research records and trigger model-consuming experiments, so it is loopback-only and refuses non-loopback binding. For remote access, keep ASEE on loopback and use an authenticated reverse proxy or VPN.

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests/unit -v
PYTHONPATH=src python -m unittest discover -s tests/security -v
```

Real-provider and Docker integration tests require credentials and an available Docker daemon:

```bash
PYTHONPATH=src python -m unittest discover -s tests/integration -v
```

## Documentation

See Architecture, Methodology, Threat Model, Sandbox Security, Evidence Integrity, Metrics, Replay Semantics, Reproducibility, Limitations, and Research Gap Analysis in the docs directory.

## Evidence handling

reports/initial-real-experiment.md is an archived environment-readiness snapshot from before the later pilot runs; it is not the v2.0 results report. Raw databases and run artifacts may contain prompts, model responses, and tool outputs. Keep them out of source control and share only reviewed, redacted evidence bundles with matching source and scenario hashes.

See SECURITY.md. No software can honestly be described as 100% secure.
