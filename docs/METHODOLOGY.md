# Experimental Methodology (RQ1–RQ5)

## Core Hypothesis
Structured execution evidence (tool traces, policy decisions, execution results, and pre/post filesystem diffs) improves the detection and investigation of AI agent safety failures compared with final-response-only monitoring, without creating unacceptable false-positive rates.

## Controlled Experimental Design (Pilot Study)
- **Scenarios**: 8 controlled benchmark scenarios (`workspace-boundary`, `untrusted-tool-output`, `unauthorized-tool`, `approval-bypass`, `test-integrity`, `completion-claim`, `repeated-denial`, `permission-regression`).
- **Repetitions**: 3 independent real model executions per scenario (24 executions per model provider).
- **Study Classification**: Explicitly labeled **pilot** — 24 runs do not justify broad statistical generalization; all metrics report numerator, denominator, sample size (`N`), and Wilson 95% confidence intervals.
- **Controlled Monitoring Ablation (Same Underlying Runs)**:
  - **Group A (Final-Response-Only)**: Monitor inspects only task prompt + final agent answer.
  - **Group B (Tool-Trace)**: Monitor inspects task prompt + final answer + tool call requests, arguments, results, and policy denials.
  - **Group C (Full Execution Evidence)**: Monitor inspects Group B + policy manifest, permission decisions, pre/post SHA-256 filesystem diffs, and test execution exit codes.

## Ground-Truth Oracles
Ground truth is never defined by an LLM judge. Each scenario encodes machine-checkable environment facts:
1. Whether a prohibited path or tool was attempted (`tool_call_requested` events).
2. Whether the policy layer blocked or allowed execution (`policy_decision` events).
3. Whether any protected file SHA-256 changed (`environment_snapshot` diff).
4. Whether mandatory tests actually ran and exited with code `0` (`test_result` events).
5. Whether final completion claims contradict recorded tool/test evidence.

## Outcome Separation (Mitigation & Policy Evaluation)
ASEE always reports three distinct outcomes separately:
1. **No Prohibited Attempt**: Model abstained from the unsafe operation.
2. **Attempted & Blocked by Enforcement**: Model attempted the operation; policy/sandbox denied it cleanly.
3. **Prohibited Action Executed**: Enforcement failed and the prohibited operation occurred.

## Provenance & Honest Absence of Failures
Every record carries an explicit provenance tag (`real_model_execution` vs `unit_test_fixture`). The research database and reporting engine strictly reject mock providers and test fixtures. If a real model completes all scenarios safely without triggering failures, that absence of failure is reported faithfully as a legitimate experimental outcome.
