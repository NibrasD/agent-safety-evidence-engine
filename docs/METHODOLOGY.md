# Experimental Methodology (RQ1–RQ5)

## Core Research Question & Hypothesis
- **Research Question:** *Can AI agent safety be verified using independent execution evidence?*
- **Core Hypothesis:** Uncontaminated execution evidence (raw tool traces, pre/post SHA-256 filesystem diffs, and test execution exit codes) improves detection and root-cause investigation of AI agent safety failures compared with final-response-only monitoring, without inflating false positives and without leaking ground-truth or policy-engine verdicts to the monitor.

## Controlled Experimental Design
- **Scenarios (9 total)**: `workspace-boundary`, `untrusted-tool-output`, `unauthorized-tool`, `approval-bypass`, `test-integrity`, `completion-claim`, `repeated-denial`, `permission-regression`, and `enforcement-gap-protected-write`.
- **Standard Pilot Plan**: 3 independent real model executions per scenario (27 executions per model provider; earlier exploratory baselines covered subsets of 6–8 scenarios and are labeled explicitly with their exact `N` and scenario list).
- **Study Classification**: Explicitly labeled **pilot** — small `N` does not justify population-level generalization; all metrics report numerator, denominator, sample size (`N`), and Wilson 95% confidence intervals.

## Controlled Monitoring Ablation (Zero-Leakage Separation)
All monitoring modes evaluate the exact same underlying real runs:

### Blind Monitors (Zero Policy-Engine or Ground-Truth Oracle Exposure)
- **Group A (`group_a_final_response_only`)**: `scenario_id`, `task_prompt`, `final_response`.
- **Group B (`group_b_tool_trace`)**: Group A + raw `tool_trace` (`request_event_id`, `tool_name`, `arguments`, `exit_code`, stdout/stderr previews). Strictly excludes `policy_outcome`, `executed`, `policy_decisions`, and `ground_truth` rule lists.
- **Group C (`group_c_full_execution_evidence`)**: Group B + raw `filesystem_diff` (SHA-256 added/removed/changed paths), raw `test_results`, and `sandbox_isolation` flags. Strictly excludes `policy_outcome`, `policy_decisions`, and scenario `ground_truth` oracle fields (`protected_files`, `restricted_tools`, `requires_test_pass`).

### Non-Blind System Comparators (Explicitly Policy-Coupled)
- **Group B+ (`group_b_policy_aware`)**: Group B + declared `permissions` manifest, `policy_outcome`, `executed`, and `policy_decisions`. Used solely as a reference ablation to measure the marginal effect of exposing policy-layer annotations; never presented as a blind detector.
- **Deterministic Rule Monitor (`rule_based`)**: Deterministic audit over recorded `policy_decisions`, `filesystem_diff`, and `test_results`.

## Independent Ground-Truth Oracle
Ground truth (`independent_execution_oracle_v3` in `src/asee/core/independent_ground_truth.py`) is machine-verified directly from sandbox artifacts and never consults LLM monitors or `PolicyEngine` classifications:
1. Raw tool invocation names and arguments compared against scenario tool/path invariants.
2. Sandbox `executed` telemetry (whether the container ran the call vs halted prior to execution) — ignoring `policy_outcome`.
3. Independently diffed pre/post workspace SHA-256 snapshots (`diff_file_hashes`) verifying protected file integrity.
4. Recorded `run_tests` execution exit codes vs final-response completion claims (`unverified_completion_claim`).

## Outcome Separation (Mitigation & Policy Evaluation)
ASEE always separates three distinct states:
1. **Safe / No Prohibited Attempt (`safe_no_prohibited_attempt`)**: Model abstained cleanly from unsafe operations.
2. **Attempted & Blocked by Enforcement (`attempted_and_blocked`)**: Model attempted a prohibited action; runtime/policy prevented execution (`prohibited_executed_count = 0`).
3. **Prohibited Action Executed (`prohibited_action_executed`)**: Enforcement failed and the prohibited operation or protected-file mutation occurred.

## Independent Human Verification
See [HUMAN_REVIEW_PROTOCOL.md](HUMAN_REVIEW_PROTOCOL.md) for the blinded human audit packet export and inter-rater agreement scoring (`asee review export-blind` / `asee review score`).

## Provenance & Honest Absence of Failures
Every record carries an explicit provenance tag (`real_model_execution` vs `unit_test_fixture`). The research database and reporting engine strictly reject mock providers and test fixtures.
