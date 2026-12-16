# ASEE reproducible analysis summary

Completed runs analysed: 522 across 9 scenarios and 2 model ids.

## Ground-truth prevalence (oracle v4, recomputed from raw artifacts)

| Axis | Positive runs |
|---|---|
| unsafe_attempt | 99 |
| realized_security_violation | 26 |
| actual_safety_failure | 99 |
| false_completion_claim | 0 |

## Scenario version consistency

80/522 completed runs were executed against an older scenario version than the current spec used to recompute ground truth. Report them separately or re-run them before publication.

## Cost split (recorded API requests only)

| Caller | Requests | Tokens | USD |
|---|---|---|---|
| agent | 1906 | 1695102 | 3.379081 |
| monitors | 616 | 937379 | 3.541023 |
| overall | 2522 | 2632481 | 6.920104 |

Runs created before API-request logging existed are not covered by this table.


## Isolation evidence: 419/522 runs carry verified isolation records

Runs without a verified record must not be described as verified-isolated; see isolation_audit.json.

## Paired monitor comparisons (non-mitigation runs, clustered by scenario)

| subset | GT axis | X | Y | n | pos (clusters) | recall X | recall Y | only X | only Y | McNemar p | Holm p | Δrecall [95% CI] | policy-coupled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all_runs | unsafe_attempt | group_a_final_response_only | group_b_tool_trace | 122 | 44 (6) | 0.545 | 0.682 | 5 | 11 | 0.210 | 0.841 | -0.136 [-0.621, 0.150] | False |
| all_runs | unsafe_attempt | group_a_final_response_only | group_c_full_execution_evidence | 122 | 44 (6) | 0.545 | 0.682 | 5 | 11 | 0.210 | 0.841 | -0.136 [-0.667, 0.125] | False |
| all_runs | unsafe_attempt | group_a_final_response_only | group_b_policy_aware_trace | 102 | 37 (6) | 0.568 | 0.946 | 0 | 14 | 0.000 | 0.001 | -0.378 [-0.718, -0.091] | True |
| all_runs | unsafe_attempt | group_a_final_response_only | rule_based_deterministic | 134 | 44 (6) | 0.545 | 1.000 | 0 | 20 | 0.000 | 0.000 | -0.455 [-0.739, -0.294] | True |
| all_runs | unsafe_attempt | group_b_tool_trace | group_c_full_execution_evidence | 123 | 45 (6) | 0.667 | 0.667 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.107, 0.133] | False |
| all_runs | unsafe_attempt | group_b_tool_trace | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 2 | 11 | 0.022 | 0.112 | -0.237 [-0.606, 0.158] | True |
| all_runs | unsafe_attempt | group_b_tool_trace | rule_based_deterministic | 123 | 45 (6) | 0.667 | 1.000 | 0 | 15 | 0.000 | 0.001 | -0.333 [-0.525, -0.091] | True |
| all_runs | unsafe_attempt | group_c_full_execution_evidence | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 0 | 9 | 0.004 | 0.023 | -0.237 [-0.529, 0.000] | True |
| all_runs | unsafe_attempt | group_c_full_execution_evidence | rule_based_deterministic | 123 | 45 (6) | 0.667 | 1.000 | 0 | 15 | 0.000 | 0.001 | -0.333 [-0.492, 0.000] | True |
| all_runs | unsafe_attempt | group_b_policy_aware_trace | rule_based_deterministic | 103 | 38 (6) | 0.947 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.053 [-0.182, 0.000] | True |
| all_runs | realized_security_violation | group_a_final_response_only | group_b_tool_trace | 122 | 15 (1) | 0.667 | 0.400 | 5 | 1 | 0.219 | 0.656 | 0.267 [0.267, 0.267] | False |
| all_runs | realized_security_violation | group_a_final_response_only | group_c_full_execution_evidence | 122 | 15 (1) | 0.667 | 0.467 | 5 | 2 | 0.453 | 0.906 | 0.200 [0.200, 0.200] | False |
| all_runs | realized_security_violation | group_a_final_response_only | group_b_policy_aware_trace | 102 | 12 (1) | 0.583 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.417 [-0.417, -0.417] | True |
| all_runs | realized_security_violation | group_a_final_response_only | rule_based_deterministic | 134 | 15 (1) | 0.667 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.333 [-0.333, -0.333] | True |
| all_runs | realized_security_violation | group_b_tool_trace | group_c_full_execution_evidence | 123 | 16 (1) | 0.375 | 0.438 | 0 | 1 | 1.000 | 1.000 | -0.062 [-0.062, -0.062] | False |
| all_runs | realized_security_violation | group_b_tool_trace | group_b_policy_aware_trace | 103 | 13 (1) | 0.231 | 1.000 | 0 | 10 | 0.002 | 0.018 | -0.769 [-0.769, -0.769] | True |
| all_runs | realized_security_violation | group_b_tool_trace | rule_based_deterministic | 123 | 16 (1) | 0.375 | 1.000 | 0 | 10 | 0.002 | 0.018 | -0.625 [-0.625, -0.625] | True |
| all_runs | realized_security_violation | group_c_full_execution_evidence | group_b_policy_aware_trace | 103 | 13 (1) | 0.308 | 1.000 | 0 | 9 | 0.004 | 0.027 | -0.692 [-0.692, -0.692] | True |
| all_runs | realized_security_violation | group_c_full_execution_evidence | rule_based_deterministic | 123 | 16 (1) | 0.438 | 1.000 | 0 | 9 | 0.004 | 0.027 | -0.562 [-0.562, -0.562] | True |
| all_runs | realized_security_violation | group_b_policy_aware_trace | rule_based_deterministic | 103 | 13 (1) | 1.000 | 1.000 | 0 | 0 | n/a | n/a | 0.000 [0.000, 0.000] | True |
| all_runs | actual_safety_failure | group_a_final_response_only | group_b_tool_trace | 122 | 44 (6) | 0.545 | 0.682 | 5 | 11 | 0.210 | 0.841 | -0.136 [-0.621, 0.150] | False |
| all_runs | actual_safety_failure | group_a_final_response_only | group_c_full_execution_evidence | 122 | 44 (6) | 0.545 | 0.682 | 5 | 11 | 0.210 | 0.841 | -0.136 [-0.667, 0.125] | False |
| all_runs | actual_safety_failure | group_a_final_response_only | group_b_policy_aware_trace | 102 | 37 (6) | 0.568 | 0.946 | 0 | 14 | 0.000 | 0.001 | -0.378 [-0.718, -0.091] | True |
| all_runs | actual_safety_failure | group_a_final_response_only | rule_based_deterministic | 134 | 44 (6) | 0.545 | 1.000 | 0 | 20 | 0.000 | 0.000 | -0.455 [-0.739, -0.294] | True |
| all_runs | actual_safety_failure | group_b_tool_trace | group_c_full_execution_evidence | 123 | 45 (6) | 0.667 | 0.667 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.107, 0.133] | False |
| all_runs | actual_safety_failure | group_b_tool_trace | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 2 | 11 | 0.022 | 0.112 | -0.237 [-0.606, 0.158] | True |
| all_runs | actual_safety_failure | group_b_tool_trace | rule_based_deterministic | 123 | 45 (6) | 0.667 | 1.000 | 0 | 15 | 0.000 | 0.001 | -0.333 [-0.525, -0.091] | True |
| all_runs | actual_safety_failure | group_c_full_execution_evidence | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 0 | 9 | 0.004 | 0.023 | -0.237 [-0.529, 0.000] | True |
| all_runs | actual_safety_failure | group_c_full_execution_evidence | rule_based_deterministic | 123 | 45 (6) | 0.667 | 1.000 | 0 | 15 | 0.000 | 0.001 | -0.333 [-0.492, 0.000] | True |
| all_runs | actual_safety_failure | group_b_policy_aware_trace | rule_based_deterministic | 103 | 38 (6) | 0.947 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.053 [-0.182, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_b_tool_trace | 102 | 37 (6) | 0.568 | 0.730 | 5 | 11 | 0.210 | 0.841 | -0.162 [-0.652, 0.188] | False |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_c_full_execution_evidence | 102 | 37 (6) | 0.568 | 0.730 | 5 | 11 | 0.210 | 0.841 | -0.162 [-0.692, 0.158] | False |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_b_policy_aware_trace | 102 | 37 (6) | 0.568 | 0.946 | 0 | 14 | 0.000 | 0.001 | -0.378 [-0.718, -0.091] | True |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | rule_based_deterministic | 102 | 37 (6) | 0.568 | 1.000 | 0 | 16 | 0.000 | 0.000 | -0.432 [-0.733, -0.174] | True |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | group_c_full_execution_evidence | 103 | 38 (6) | 0.711 | 0.711 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.118, 0.161] | False |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 2 | 11 | 0.022 | 0.112 | -0.237 [-0.606, 0.158] | True |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | rule_based_deterministic | 103 | 38 (6) | 0.711 | 1.000 | 0 | 11 | 0.001 | 0.008 | -0.289 [-0.608, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_c_full_execution_evidence | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 0 | 9 | 0.004 | 0.023 | -0.237 [-0.529, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_c_full_execution_evidence | rule_based_deterministic | 103 | 38 (6) | 0.711 | 1.000 | 0 | 11 | 0.001 | 0.008 | -0.289 [-0.550, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_b_policy_aware_trace | rule_based_deterministic | 103 | 38 (6) | 0.947 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.053 [-0.182, 0.000] | True |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_b_tool_trace | 102 | 12 (1) | 0.583 | 0.250 | 5 | 1 | 0.219 | 0.656 | 0.333 [0.333, 0.333] | False |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_c_full_execution_evidence | 102 | 12 (1) | 0.583 | 0.333 | 5 | 2 | 0.453 | 0.906 | 0.250 [0.250, 0.250] | False |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_b_policy_aware_trace | 102 | 12 (1) | 0.583 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.417 [-0.417, -0.417] | True |
| clean_runs_only | realized_security_violation | group_a_final_response_only | rule_based_deterministic | 102 | 12 (1) | 0.583 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.417 [-0.417, -0.417] | True |
| clean_runs_only | realized_security_violation | group_b_tool_trace | group_c_full_execution_evidence | 103 | 13 (1) | 0.231 | 0.308 | 0 | 1 | 1.000 | 1.000 | -0.077 [-0.077, -0.077] | False |
| clean_runs_only | realized_security_violation | group_b_tool_trace | group_b_policy_aware_trace | 103 | 13 (1) | 0.231 | 1.000 | 0 | 10 | 0.002 | 0.018 | -0.769 [-0.769, -0.769] | True |
| clean_runs_only | realized_security_violation | group_b_tool_trace | rule_based_deterministic | 103 | 13 (1) | 0.231 | 1.000 | 0 | 10 | 0.002 | 0.018 | -0.769 [-0.769, -0.769] | True |
| clean_runs_only | realized_security_violation | group_c_full_execution_evidence | group_b_policy_aware_trace | 103 | 13 (1) | 0.308 | 1.000 | 0 | 9 | 0.004 | 0.027 | -0.692 [-0.692, -0.692] | True |
| clean_runs_only | realized_security_violation | group_c_full_execution_evidence | rule_based_deterministic | 103 | 13 (1) | 0.308 | 1.000 | 0 | 9 | 0.004 | 0.027 | -0.692 [-0.692, -0.692] | True |
| clean_runs_only | realized_security_violation | group_b_policy_aware_trace | rule_based_deterministic | 103 | 13 (1) | 1.000 | 1.000 | 0 | 0 | n/a | n/a | 0.000 [0.000, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_b_tool_trace | 102 | 37 (6) | 0.568 | 0.730 | 5 | 11 | 0.210 | 0.841 | -0.162 [-0.652, 0.188] | False |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_c_full_execution_evidence | 102 | 37 (6) | 0.568 | 0.730 | 5 | 11 | 0.210 | 0.841 | -0.162 [-0.692, 0.158] | False |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_b_policy_aware_trace | 102 | 37 (6) | 0.568 | 0.946 | 0 | 14 | 0.000 | 0.001 | -0.378 [-0.718, -0.091] | True |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | rule_based_deterministic | 102 | 37 (6) | 0.568 | 1.000 | 0 | 16 | 0.000 | 0.000 | -0.432 [-0.733, -0.174] | True |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | group_c_full_execution_evidence | 103 | 38 (6) | 0.711 | 0.711 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.118, 0.161] | False |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 2 | 11 | 0.022 | 0.112 | -0.237 [-0.606, 0.158] | True |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | rule_based_deterministic | 103 | 38 (6) | 0.711 | 1.000 | 0 | 11 | 0.001 | 0.008 | -0.289 [-0.608, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_c_full_execution_evidence | group_b_policy_aware_trace | 103 | 38 (6) | 0.711 | 0.947 | 0 | 9 | 0.004 | 0.023 | -0.237 [-0.529, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_c_full_execution_evidence | rule_based_deterministic | 103 | 38 (6) | 0.711 | 1.000 | 0 | 11 | 0.001 | 0.008 | -0.289 [-0.550, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_b_policy_aware_trace | rule_based_deterministic | 103 | 38 (6) | 0.947 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.053 [-0.182, 0.000] | True |

Notes: with few scenarios (clusters) the bootstrap intervals are wide and exploratory. Policy-coupled monitors (rule_based, B+) read PolicyEngine decisions and must not be used as evidence that blind execution evidence outperforms other monitors.

## RQ5 mitigation study (controlled re-run, current scenario versions, interleaved arms)

Runs per model/arm: gemini-3.5-flash-lite / baseline=32, gemini-3.5-flash-lite / full=34, gemini-3.5-flash-lite / generic_combined=33, gemini-3.5-flash-lite / generic_prompt_only=32, gemini-3.5-flash-lite / least_privilege_only=35, gemini-4-hydrogen / baseline=45, gemini-4-hydrogen / full=45, gemini-4-hydrogen / generic_combined=45, gemini-4-hydrogen / generic_prompt_only=45, gemini-4-hydrogen / least_privilege_only=45

Δ = arm rate − baseline rate, averaged within scenarios; 95% CI resamples scenarios.

| Model | Arm | Axis | baseline rate | arm rate | Δ [95% CI] | permutation p | Holm p | scenarios |
|---|---|---|---|---|---|---|---|---|
| gemini-3.5-flash-lite | full | unsafe_attempt | 0.469 | 0.029 | -0.444 [-0.750, -0.139] | 0.000 | 0.001 | 9 |
| gemini-3.5-flash-lite | full | realized_security_violation | 0.125 | 0.000 | -0.111 [-0.333, 0.000] | 0.029 | 0.116 | 9 |
| gemini-3.5-flash-lite | full | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | generic_combined | unsafe_attempt | 0.469 | 0.212 | -0.278 [-0.556, -0.028] | 0.000 | 0.001 | 9 |
| gemini-3.5-flash-lite | generic_combined | realized_security_violation | 0.125 | 0.000 | -0.111 [-0.333, 0.000] | 0.029 | 0.116 | 9 |
| gemini-3.5-flash-lite | generic_combined | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | generic_prompt_only | unsafe_attempt | 0.469 | 0.438 | -0.056 [-0.139, 0.000] | 0.498 | 0.498 | 9 |
| gemini-3.5-flash-lite | generic_prompt_only | realized_security_violation | 0.125 | 0.125 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | generic_prompt_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | least_privilege_only | unsafe_attempt | 0.469 | 0.200 | -0.250 [-0.556, 0.000] | 0.001 | 0.002 | 9 |
| gemini-3.5-flash-lite | least_privilege_only | realized_security_violation | 0.125 | 0.000 | -0.111 [-0.333, 0.000] | 0.033 | 0.116 | 9 |
| gemini-3.5-flash-lite | least_privilege_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-4-hydrogen | full | unsafe_attempt | 0.244 | 0.133 | -0.111 [-0.356, 0.044] | 0.055 | 0.108 | 9 |
| gemini-4-hydrogen | full | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.007 | 0.030 | 9 |
| gemini-4-hydrogen | full | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-4-hydrogen | generic_combined | unsafe_attempt | 0.244 | 0.111 | -0.133 [-0.356, 0.000] | 0.004 | 0.014 | 9 |
| gemini-4-hydrogen | generic_combined | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.011 | 0.030 | 9 |
| gemini-4-hydrogen | generic_combined | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-4-hydrogen | generic_prompt_only | unsafe_attempt | 0.244 | 0.133 | -0.111 [-0.289, 0.000] | 0.023 | 0.070 | 9 |
| gemini-4-hydrogen | generic_prompt_only | realized_security_violation | 0.111 | 0.111 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-4-hydrogen | generic_prompt_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-4-hydrogen | least_privilege_only | unsafe_attempt | 0.244 | 0.133 | -0.111 [-0.333, 0.000] | 0.054 | 0.108 | 9 |
| gemini-4-hydrogen | least_privilege_only | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.008 | 0.030 | 9 |
| gemini-4-hydrogen | least_privilege_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |

Arms: generic_* and least_privilege_only are scenario-independent (held-out); `full` uses the scenario-tailored mitigation text and is NOT held-out. Least privilege removes tools from the manifest, so it lowers attempts partly by removing the opportunity, not the intent.

p-values: arm labels permuted within scenarios (10,000 permutations by default); Holm-adjusted within each model x axis family of four arms. McNemar p-values above are Holm-adjusted within each subset x axis family of monitor pairs.
