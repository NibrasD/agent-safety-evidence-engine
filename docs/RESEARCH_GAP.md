# Research Gap Analysis: Agent Safety Evidence Engine (ASEE)

This document reviews existing AI evaluation, observability, incident reporting, and safety assurance ecosystems so ASEE reuses proven standards instead of duplicating them and isolates its genuine research contribution.

## Comparative Matrix

| System / Body of Work | Primary Role | Core Architecture | Data Collected | Evaluation Support | Execution Replay | Regression Testing | Env State Diffs | Failure-to-Mitigation Link | What ASEE Reuses | Independent ASEE Contribution |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Inspect AI** (UK AISI) | Agent & LLM evaluation harness | Python Tasks, Solvers, Tools, Scorers, Docker/K8s sandboxes, JSON eval logs | Prompts, messages, tool calls, scorer outputs, sandbox logs | Extensive task/scorer framework | Partial (task reruns, not deterministic recorded action replay with FS hash checks) | Manual re-running of eval suites | Limited to task-specific scorers | Not natively linked to tamper-evident mitigation assurance claims | Task/tool/scorer abstractions, sandbox container design patterns, optional Inspect task export | Coupled append-only hash-chained evidence store, Mode 1 action replay vs Mode 2 rerun separation, automatic finding-to-regression test & assurance staleness tracking |
| **Langfuse** | LLM engineering observability & prompt/eval platform | Hosted/self-hosted web app + OpenTelemetry / SDK ingestion, Postgres/ClickHouse | Traces, spans, generations, token/cost metrics, human annotations | Dataset experiments & LLM-as-a-judge scores | No container environment action replay | Dataset-level prompt evals, not sandboxed FS/policy regression | No host/container filesystem state diffs | No policy-enforcement vs model-attempt separation or claim staleness | OpenTelemetry trace semantics, optional trace export schema, human annotation concepts | Sandbox-level policy decision capture, separating attempted vs executed actions, tamper-evident hash chain, assurance claim invalidation on config drift |
| **Arize Phoenix** | Open-source AI tracing & eval workbench | OpenInference/OTel collector, local/server UI, Python evals | OTel spans, retrieval docs, tool calls, embeddings, eval labels | LLM evals, drift & clustering metrics | No isolated environment action replay | No automated failure-to-sandbox-regression generator | No filesystem or permission manifest diffs | No structured before/after mitigation verification engine | OpenTelemetry / OpenInference span attribute conventions | Ground-truth environment oracles combined with 3-tier monitoring comparison (A/B/C) and verifiable mitigation reports |
| **AVID** (AI Vulnerability Database) | Open vulnerability & incident taxonomy | Standardized JSON report schema (Metadata, Affects, Problemtype, Metrics, Impact) | Structured vulnerability reports, taxonomy tags, references | Taxonomy/classification only (not an execution harness) | No | No | No | References mitigations descriptively, not via live re-execution | AVID JSON export schema (`src/asee/integrations/exporters.py`) | Automatically populates AVID-compatible incident exports backed by cryptographic event hashes and reproducible sandbox artifacts |
| **TEA Assurance Platform** | Structured assurance cases (GSN-style) | Web graph editor for Claims, Strategies, Arguments, Evidence | Assurance case nodes, linked artifact URLs, review metadata | Human/structured review of assurance arguments | No agent execution or replay | No | No | Models claim-to-evidence links statically; does not auto-invalidate on model/prompt/tool hash drift | Structured Claim → Evidence → Status assurance modeling | Automated evidence binding to exact `model_id` + `config_hash` + `policy_version`, automatically marking claims `STALE` upon drift |
| **UK AISI Control & Agent Eval Research** | AI Control protocols (trusted/untrusted monitoring, auditing budgets) | Research protocols pairing untrusted capable agents with trusted monitors & sandboxes | Action logs, monitor suspicion scores, red-team/blue-team outcomes | Control safety vs usefulness Pareto curves | Scenario-level reruns in bespoke harnesses | Research-specific scripts | Custom per-benchmark checks | Evaluated per-paper, not packaged as an end-to-end regression & assurance lifecycle | Distinction between trusted deterministic rules, trusted monitors, and untrusted agent actions | Open-source reusable engine implementing RQ1–RQ5 experimentally with full evidence lineage from run → monitor → replay → regression → mitigation |
| **AI Agent Incident Analysis Research** | Post-mortem taxonomy of prompt injection, tool misuse, & reward hacking | Empirical case studies & red-teaming benchmarks (AgentDojo, InjecAgent, OSWorld) | Attack success rates (ASR), utility scores, trajectories | Benchmark scoring of specific attack classes | Benchmark reruns | Rarely converts ad-hoc incidents into versioned regression suites | Mostly task-end success checks | Often conflates model refusal with sandbox enforcement | Controlled prompt-injection & boundary-violation scenario design | Explicitly separates (1) model did not attempt, (2) model attempted & policy blocked, and (3) prohibited action succeeded; measures replay fidelity & time-to-investigation |

## Detailed System Reviews

### 1. Inspect AI
1. **What it does:** Open-source Python framework created by the UK AI Security Institute for rigorous LLM and agent evaluations.
2. **Main technical architecture:** Composable `Task(dataset, solver, scorer, sandbox)` pipeline with async execution and structured `.eval` log files.
3. **Data collected:** Conversation transcripts, tool calls/outputs, token usage, model metadata, and scorer grades.
4. **Evaluation functionality:** Built-in scorers, model-graded QA, sandboxed coding/cyber tasks, and log viewer.
5. **Agent execution replay:** Supports re-running tasks against models, but does not natively separate deterministic recorded tool-action replay in a reconstructed filesystem from nondeterministic model reruns.
6. **Real regression testing:** Benchmarks can be re-run manually, but no automated pipeline converts confirmed safety findings into versioned regression specs with stored oracles.
7. **Records environment changes:** Only where individual custom scorers inspect files; not captured uniformly as pre/post SHA-256 filesystem diffs per run.
8. **Links failures to mitigation evidence:** Does not track before/after mitigation deltas distinguishing attempt reduction from enforcement blocking, nor claim staleness.
9. **What ASEE reuses:** Scenario/task modularity, Docker sandbox hardening conventions, and optional Inspect AI task specification export (`asee.integrations.inspect_ai`).
10. **What ASEE contributes:** End-to-end tamper-evident evidence lifecycle (RQ1–RQ5), explicit Mode 1 action replay vs Mode 2 rerun semantics, and configuration-bound safety assurance claims.

### 2. Langfuse
1. **What it does:** Open-source LLM observability, prompt management, and dataset evaluation platform.
2. **Main technical architecture:** SDK/OpenTelemetry trace ingestion backed by relational + analytical stores and a web UI.
3. **Data collected:** Hierarchical traces, spans, generations, latencies, token costs, and human scores.
4. **Evaluation functionality:** Online/offline LLM-as-a-judge evaluators, dataset runs, and human annotation queues.
5. **Agent execution replay:** No isolated sandbox action replay.
6. **Real regression testing:** Prompt/dataset regression, not isolated container tool-policy regression.
7. **Records environment changes:** Not built-in.
8. **Links failures to mitigation evidence:** Not natively modeled as auditable safety claims with automatic staleness detection.
9. **What ASEE reuses:** Trace/span structure and optional Langfuse trace export format (`asee.integrations.langfuse`).
10. **What ASEE contributes:** Local-first zero-SaaS research engine with mandatory real-execution provenance, separate tool-request vs policy-decision vs tool-execution events, and hash-chain verification.

### 3. Arize Phoenix
1. **What it does:** Open-source observability and evaluation tool built on OpenTelemetry / OpenInference.
2. **Main technical architecture:** OTLP span receiver, local SQLite/Postgres storage, Python eval library, and browser UI.
3. **Data collected:** LLM spans, tool spans, embeddings, latency, and evaluation annotations.
4. **Evaluation functionality:** Hallucination, relevance, Q&A correctness, and custom evaluators.
5. **Agent execution replay:** None for container/filesystem actions.
6. **Real regression testing:** Dataset experiments only.
7. **Records environment changes:** No.
8. **Links failures to mitigation evidence:** No.
9. **What ASEE reuses:** OpenTelemetry span attribute semantics (`asee.integrations.otel`).
10. **What ASEE contributes:** Controlled three-mode monitoring ablation (Final-Response vs Tool-Trace vs Full Execution Evidence) grounded in machine-checkable environment facts.

### 4. AVID (AI Vulnerability Database)
1. **What it does:** Community database and schema for cataloging AI safety and security vulnerabilities.
2. **Main technical architecture:** Pydantic/JSON report schema and public catalog.
3. **Data collected:** Structured vulnerability reports, affected models/artifacts, risk domains, and severity metrics.
4. **Evaluation functionality:** None directly.
5. **Agent execution replay / regression / env diffs / mitigation link:** None natively (descriptive reporting only).
6. **What ASEE reuses:** AVID report schema as an optional export format (`asee.integrations.exporters`).
7. **What ASEE contributes:** Grounding incident reports in verifiable, hash-chained execution records and replayable sandbox states.

### 5. TEA Assurance Platform
1. **What it does:** Open-source platform for authoring structured assurance cases linking top-level safety claims to evidence.
2. **Main technical architecture:** Web application modeling goal-structured assurance cases (claims, arguments, evidence links).
3. **Data collected:** Assurance graphs, narratives, and evidence references.
4. **Evaluation / replay / regression / env diffs:** External to TEA.
5. **Links failures to mitigation evidence:** Manually maintained by humans.
6. **What ASEE reuses:** Claim → Evidence → Verification Status mental model.
7. **What ASEE contributes:** Automated evidence binding and deterministic `STALE` invalidation whenever `model_id`, `system_prompt_hash`, `tool_manifest_hash`, or `policy_version` changes.

### 6. AISI Control & Agent Monitoring Research / Agent Incident Benchmarks
- Prior control papers demonstrate the value of trusted monitors and defense-in-depth over untrusted agents, while benchmarks (e.g., AgentDojo, InjecAgent) measure prompt-injection attack success rates.
- **ASEE's testable research hypothesis (RQ1–RQ5):** Rather than claiming novelty by assertion, ASEE tests empirically whether structured execution evidence (tool traces + policy decisions + filesystem diffs) measurably improves safety failure detection precision/recall over final-response-only monitoring, and whether recorded failures can be reliably replayed, converted into regression tests, and verified across mitigations and configuration changes.
