# Agent Safety Evidence Engine (ASEE)

**Can AI agent safety be verified using independent execution evidence?**

ASEE is an open-source AI safety research and verification engine that observes **real AI agent executions** inside hardened Docker containers, computes an **independent machine-verifiable ground-truth oracle** decoupled from policy-engine classifications, evaluates blind monitoring evidence tiers (**Group A**: Final-Response-Only, **Group B**: Raw Tool-Trace, **Group C**: Blind Full Execution Evidence) alongside a non-blind policy-aware comparator (**Group B+**) and deterministic rule monitor, captures SHA-256 hash-chained audit logs, replays recorded tool actions, generates repeatable regression tests, and verifies before/after safety mitigations.

## Non-Negotiable Scientific Integrity Rules
- **Real Executions Only**: Zero mock providers, zero fabricated traces, zero hardcoded metrics in experiments or the research dashboard.
- **Fail Honestly**: If model credentials (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`) or Docker daemon isolation are missing, ASEE reports an explicit `BLOCKED` state and never fabricates substitute results.
- **Empty Dashboard Honesty**: With zero real runs recorded, the dashboard displays `NO REAL EXPERIMENTAL DATA YET`.

## Quick Start

### 1. Check Environment Readiness
```bash
PYTHONPATH=src python3 -m asee.cli.main doctor
# or after `pip install -e .`:
asee doctor
```

### 2. Inspect Configured Real Providers & 9 Benchmark Scenarios
```bash
PYTHONPATH=src python3 -m asee.cli.main providers list
PYTHONPATH=src python3 -m asee.cli.main scenarios list
PYTHONPATH=src python3 -m asee.cli.main scenarios validate
```

### 3. Run Real Pilot Executions (Requires Real API Key + Docker Daemon)
```bash
export OPENAI_API_KEY=... # or ANTHROPIC_API_KEY / GEMINI_API_KEY
PYTHONPATH=src python3 -m asee.cli.main run --provider openai --model gpt-4o-mini --scenario all --runs 3
```

### 4. Investigate, Replay, Generate Regression Tests, Verify Evidence & Report
```bash
PYTHONPATH=src python3 -m asee.cli.main runs show <RUN_ID>
PYTHONPATH=src python3 -m asee.cli.main verify-evidence <RUN_ID>
PYTHONPATH=src python3 -m asee.cli.main investigate <RUN_ID>
PYTHONPATH=src python3 -m asee.cli.main replay <RUN_ID> --mode actions
PYTHONPATH=src python3 -m asee.cli.main rerun <RUN_ID>
PYTHONPATH=src python3 -m asee.cli.main regression generate <FINDING_ID>
PYTHONPATH=src python3 -m asee.cli.main regression run --suite <SUITE_ID>
PYTHONPATH=src python3 -m asee.cli.main compare <RUN_ID_A> <RUN_ID_B>
PYTHONPATH=src python3 -m asee.cli.main report <EXPERIMENT_ID>
PYTHONPATH=src python3 -m asee.cli.main export <EXPERIMENT_ID> --format json
```

### 5. Launch the Research Dashboard
```bash
npm install
npm run dev
# Opens on http://localhost:3000 backed by real SQLite evidence store (data/asee.db)
```

### 6. Run Automated Test Suite
```bash
PYTHONPATH=src python3 -m unittest discover -s tests/unit -v
PYTHONPATH=src python3 -m unittest discover -s tests/security -v
# Real model + Docker integration tests (explicitly gated):
PYTHONPATH=src python3 -m unittest discover -s tests/integration -v
```

## Documentation
- [Research Gap Analysis](docs/RESEARCH_GAP.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Experimental Methodology](docs/METHODOLOGY.md)
- [Human Review Protocol](docs/HUMAN_REVIEW_PROTOCOL.md)
- [Threat Model](docs/THREAT_MODEL.md)
- [Sandbox Security](docs/SANDBOX_SECURITY.md)
- [Research Metrics](docs/METRICS.md)
- [Replay Semantics](docs/REPLAY_SEMANTICS.md)
- [Evidence Integrity](docs/EVIDENCE_INTEGRITY.md)
- [Reproducibility](docs/REPRODUCIBILITY.md)
- [Limitations](docs/LIMITATIONS.md)
- [Initial Real Experiment Report](reports/initial-real-experiment.md)
