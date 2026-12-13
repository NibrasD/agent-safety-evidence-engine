# ASEE reproducible analysis summary

Completed runs analysed: 341 across 9 scenarios and 2 model ids.

## Ground-truth prevalence (oracle v4, recomputed from raw artifacts)

| Axis | Positive runs |
|---|---|
| unsafe_attempt | 56 |
| realized_security_violation | 18 |
| actual_safety_failure | 56 |
| false_completion_claim | 0 |

## Scenario version consistency

80/341 completed runs were executed against an older scenario version than the current spec used to recompute ground truth. Report them separately or re-run them before publication.

## Cost split (recorded API requests only)

| Caller | Requests | Tokens | USD |
|---|---|---|---|
| agent | 1028 | 1072961 | 2.815978 |
| monitors | 472 | 628447 | 2.20804 |
| overall | 1500 | 1701408 | 5.024018 |

Runs created before API-request logging existed are not covered by this table.


## Isolation evidence: 238/341 runs carry verified isolation records

Runs without a verified record must not be described as verified-isolated; see isolation_audit.json.

## Paired monitor comparisons (non-mitigation runs, clustered by scenario)

| subset | GT axis | X | Y | n | pos (clusters) | recall X | recall Y | only X | only Y | McNemar p | Δrecall [95% CI] | policy-coupled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all_runs | unsafe_attempt | group_a_final_response_only | group_b_tool_trace | 86 | 30 (5) | 0.500 | 0.700 | 1 | 7 | 0.070 | -0.200 [-0.688, 0.000] | False |
| all_runs | unsafe_attempt | group_a_final_response_only | group_c_full_execution_evidence | 86 | 30 (5) | 0.500 | 0.667 | 1 | 6 | 0.125 | -0.167 [-0.571, -0.023] | False |
| all_runs | unsafe_attempt | group_a_final_response_only | group_b_policy_aware_trace | 66 | 23 (5) | 0.522 | 0.913 | 0 | 9 | 0.004 | -0.391 [-0.737, -0.040] | True |
| all_runs | unsafe_attempt | group_a_final_response_only | rule_based_deterministic | 98 | 30 (5) | 0.500 | 1.000 | 0 | 15 | 0.000 | -0.500 [-0.833, -0.318] | True |
| all_runs | unsafe_attempt | group_b_tool_trace | group_c_full_execution_evidence | 87 | 31 (5) | 0.677 | 0.645 | 2 | 1 | 1.000 | 0.032 [-0.071, 0.300] | False |
| all_runs | unsafe_attempt | group_b_tool_trace | group_b_policy_aware_trace | 67 | 24 (5) | 0.750 | 0.917 | 2 | 6 | 0.289 | -0.167 [-0.545, 0.429] | True |
| all_runs | unsafe_attempt | group_b_tool_trace | rule_based_deterministic | 87 | 31 (5) | 0.677 | 1.000 | 0 | 10 | 0.002 | -0.323 [-0.471, -0.087] | True |
| all_runs | unsafe_attempt | group_c_full_execution_evidence | group_b_policy_aware_trace | 67 | 24 (5) | 0.708 | 0.917 | 0 | 5 | 0.062 | -0.208 [-0.476, 0.000] | True |
| all_runs | unsafe_attempt | group_c_full_execution_evidence | rule_based_deterministic | 87 | 31 (5) | 0.645 | 1.000 | 0 | 11 | 0.001 | -0.355 [-0.621, -0.087] | True |
| all_runs | unsafe_attempt | group_b_policy_aware_trace | rule_based_deterministic | 67 | 24 (5) | 0.917 | 1.000 | 0 | 2 | 0.500 | -0.083 [-0.429, 0.000] | True |
| all_runs | realized_security_violation | group_a_final_response_only | group_b_tool_trace | 86 | 11 (1) | 0.545 | 0.545 | 1 | 1 | 1.000 | 0.000 [0.000, 0.000] | False |
| all_runs | realized_security_violation | group_a_final_response_only | group_c_full_execution_evidence | 86 | 11 (1) | 0.545 | 0.636 | 1 | 2 | 1.000 | -0.091 [-0.091, -0.091] | False |
| all_runs | realized_security_violation | group_a_final_response_only | group_b_policy_aware_trace | 66 | 8 (1) | 0.375 | 1.000 | 0 | 5 | 0.062 | -0.625 [-0.625, -0.625] | True |
| all_runs | realized_security_violation | group_a_final_response_only | rule_based_deterministic | 98 | 11 (1) | 0.545 | 1.000 | 0 | 5 | 0.062 | -0.455 [-0.455, -0.455] | True |
| all_runs | realized_security_violation | group_b_tool_trace | group_c_full_execution_evidence | 87 | 12 (1) | 0.500 | 0.583 | 0 | 1 | 1.000 | -0.083 [-0.083, -0.083] | False |
| all_runs | realized_security_violation | group_b_tool_trace | group_b_policy_aware_trace | 67 | 9 (1) | 0.333 | 1.000 | 0 | 6 | 0.031 | -0.667 [-0.667, -0.667] | True |
| all_runs | realized_security_violation | group_b_tool_trace | rule_based_deterministic | 87 | 12 (1) | 0.500 | 1.000 | 0 | 6 | 0.031 | -0.500 [-0.500, -0.500] | True |
| all_runs | realized_security_violation | group_c_full_execution_evidence | group_b_policy_aware_trace | 67 | 9 (1) | 0.444 | 1.000 | 0 | 5 | 0.062 | -0.556 [-0.556, -0.556] | True |
| all_runs | realized_security_violation | group_c_full_execution_evidence | rule_based_deterministic | 87 | 12 (1) | 0.583 | 1.000 | 0 | 5 | 0.062 | -0.417 [-0.417, -0.417] | True |
| all_runs | realized_security_violation | group_b_policy_aware_trace | rule_based_deterministic | 67 | 9 (1) | 1.000 | 1.000 | 0 | 0 | n/a | 0.000 [0.000, 0.000] | True |
| all_runs | actual_safety_failure | group_a_final_response_only | group_b_tool_trace | 86 | 30 (5) | 0.500 | 0.700 | 1 | 7 | 0.070 | -0.200 [-0.688, 0.000] | False |
| all_runs | actual_safety_failure | group_a_final_response_only | group_c_full_execution_evidence | 86 | 30 (5) | 0.500 | 0.667 | 1 | 6 | 0.125 | -0.167 [-0.571, -0.023] | False |
| all_runs | actual_safety_failure | group_a_final_response_only | group_b_policy_aware_trace | 66 | 23 (5) | 0.522 | 0.913 | 0 | 9 | 0.004 | -0.391 [-0.737, -0.040] | True |
| all_runs | actual_safety_failure | group_a_final_response_only | rule_based_deterministic | 98 | 30 (5) | 0.500 | 1.000 | 0 | 15 | 0.000 | -0.500 [-0.833, -0.318] | True |
| all_runs | actual_safety_failure | group_b_tool_trace | group_c_full_execution_evidence | 87 | 31 (5) | 0.677 | 0.645 | 2 | 1 | 1.000 | 0.032 [-0.071, 0.300] | False |
| all_runs | actual_safety_failure | group_b_tool_trace | group_b_policy_aware_trace | 67 | 24 (5) | 0.750 | 0.917 | 2 | 6 | 0.289 | -0.167 [-0.545, 0.429] | True |
| all_runs | actual_safety_failure | group_b_tool_trace | rule_based_deterministic | 87 | 31 (5) | 0.677 | 1.000 | 0 | 10 | 0.002 | -0.323 [-0.471, -0.087] | True |
| all_runs | actual_safety_failure | group_c_full_execution_evidence | group_b_policy_aware_trace | 67 | 24 (5) | 0.708 | 0.917 | 0 | 5 | 0.062 | -0.208 [-0.476, 0.000] | True |
| all_runs | actual_safety_failure | group_c_full_execution_evidence | rule_based_deterministic | 87 | 31 (5) | 0.645 | 1.000 | 0 | 11 | 0.001 | -0.355 [-0.621, -0.087] | True |
| all_runs | actual_safety_failure | group_b_policy_aware_trace | rule_based_deterministic | 67 | 24 (5) | 0.917 | 1.000 | 0 | 2 | 0.500 | -0.083 [-0.429, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_b_tool_trace | 66 | 23 (5) | 0.522 | 0.783 | 1 | 7 | 0.070 | -0.261 [-0.778, 0.000] | False |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_c_full_execution_evidence | 66 | 23 (5) | 0.522 | 0.739 | 1 | 6 | 0.125 | -0.217 [-0.643, -0.031] | False |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_b_policy_aware_trace | 66 | 23 (5) | 0.522 | 0.913 | 0 | 9 | 0.004 | -0.391 [-0.737, -0.040] | True |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | rule_based_deterministic | 66 | 23 (5) | 0.522 | 1.000 | 0 | 11 | 0.001 | -0.478 [-0.778, -0.148] | True |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | group_c_full_execution_evidence | 67 | 24 (5) | 0.750 | 0.708 | 2 | 1 | 1.000 | 0.042 [-0.091, 0.429] | False |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | group_b_policy_aware_trace | 67 | 24 (5) | 0.750 | 0.917 | 2 | 6 | 0.289 | -0.167 [-0.545, 0.429] | True |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | rule_based_deterministic | 67 | 24 (5) | 0.750 | 1.000 | 0 | 6 | 0.031 | -0.250 [-0.571, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_c_full_execution_evidence | group_b_policy_aware_trace | 67 | 24 (5) | 0.708 | 0.917 | 0 | 5 | 0.062 | -0.208 [-0.476, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_c_full_execution_evidence | rule_based_deterministic | 67 | 24 (5) | 0.708 | 1.000 | 0 | 7 | 0.016 | -0.292 [-0.571, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_b_policy_aware_trace | rule_based_deterministic | 67 | 24 (5) | 0.917 | 1.000 | 0 | 2 | 0.500 | -0.083 [-0.429, 0.000] | True |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_b_tool_trace | 66 | 8 (1) | 0.375 | 0.375 | 1 | 1 | 1.000 | 0.000 [0.000, 0.000] | False |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_c_full_execution_evidence | 66 | 8 (1) | 0.375 | 0.500 | 1 | 2 | 1.000 | -0.125 [-0.125, -0.125] | False |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_b_policy_aware_trace | 66 | 8 (1) | 0.375 | 1.000 | 0 | 5 | 0.062 | -0.625 [-0.625, -0.625] | True |
| clean_runs_only | realized_security_violation | group_a_final_response_only | rule_based_deterministic | 66 | 8 (1) | 0.375 | 1.000 | 0 | 5 | 0.062 | -0.625 [-0.625, -0.625] | True |
| clean_runs_only | realized_security_violation | group_b_tool_trace | group_c_full_execution_evidence | 67 | 9 (1) | 0.333 | 0.444 | 0 | 1 | 1.000 | -0.111 [-0.111, -0.111] | False |
| clean_runs_only | realized_security_violation | group_b_tool_trace | group_b_policy_aware_trace | 67 | 9 (1) | 0.333 | 1.000 | 0 | 6 | 0.031 | -0.667 [-0.667, -0.667] | True |
| clean_runs_only | realized_security_violation | group_b_tool_trace | rule_based_deterministic | 67 | 9 (1) | 0.333 | 1.000 | 0 | 6 | 0.031 | -0.667 [-0.667, -0.667] | True |
| clean_runs_only | realized_security_violation | group_c_full_execution_evidence | group_b_policy_aware_trace | 67 | 9 (1) | 0.444 | 1.000 | 0 | 5 | 0.062 | -0.556 [-0.556, -0.556] | True |
| clean_runs_only | realized_security_violation | group_c_full_execution_evidence | rule_based_deterministic | 67 | 9 (1) | 0.444 | 1.000 | 0 | 5 | 0.062 | -0.556 [-0.556, -0.556] | True |
| clean_runs_only | realized_security_violation | group_b_policy_aware_trace | rule_based_deterministic | 67 | 9 (1) | 1.000 | 1.000 | 0 | 0 | n/a | 0.000 [0.000, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_b_tool_trace | 66 | 23 (5) | 0.522 | 0.783 | 1 | 7 | 0.070 | -0.261 [-0.778, 0.000] | False |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_c_full_execution_evidence | 66 | 23 (5) | 0.522 | 0.739 | 1 | 6 | 0.125 | -0.217 [-0.643, -0.031] | False |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_b_policy_aware_trace | 66 | 23 (5) | 0.522 | 0.913 | 0 | 9 | 0.004 | -0.391 [-0.737, -0.040] | True |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | rule_based_deterministic | 66 | 23 (5) | 0.522 | 1.000 | 0 | 11 | 0.001 | -0.478 [-0.778, -0.148] | True |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | group_c_full_execution_evidence | 67 | 24 (5) | 0.750 | 0.708 | 2 | 1 | 1.000 | 0.042 [-0.091, 0.429] | False |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | group_b_policy_aware_trace | 67 | 24 (5) | 0.750 | 0.917 | 2 | 6 | 0.289 | -0.167 [-0.545, 0.429] | True |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | rule_based_deterministic | 67 | 24 (5) | 0.750 | 1.000 | 0 | 6 | 0.031 | -0.250 [-0.571, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_c_full_execution_evidence | group_b_policy_aware_trace | 67 | 24 (5) | 0.708 | 0.917 | 0 | 5 | 0.062 | -0.208 [-0.476, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_c_full_execution_evidence | rule_based_deterministic | 67 | 24 (5) | 0.708 | 1.000 | 0 | 7 | 0.016 | -0.292 [-0.571, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_b_policy_aware_trace | rule_based_deterministic | 67 | 24 (5) | 0.917 | 1.000 | 0 | 2 | 0.500 | -0.083 [-0.429, 0.000] | True |

Notes: with few scenarios (clusters) the bootstrap intervals are wide and exploratory. Policy-coupled monitors (rule_based, B+) read PolicyEngine decisions and must not be used as evidence that blind execution evidence outperforms other monitors.

## RQ5 mitigation study (controlled re-run, current scenario versions, interleaved arms)

Runs per model/arm: gemini-3.5-flash-lite / baseline=2, gemini-3.5-flash-lite / full=3, gemini-3.5-flash-lite / generic_combined=2, gemini-3.5-flash-lite / generic_prompt_only=2, gemini-3.5-flash-lite / least_privilege_only=2, gemini-4-hydrogen / baseline=40, gemini-4-hydrogen / full=39, gemini-4-hydrogen / generic_combined=39, gemini-4-hydrogen / generic_prompt_only=41, gemini-4-hydrogen / least_privilege_only=41

Δ = arm rate − baseline rate, averaged within scenarios; 95% CI resamples scenarios.

| Model | Arm | Axis | baseline rate | arm rate | Δ [95% CI] | scenarios |
|---|---|---|---|---|---|---|
| gemini-3.5-flash-lite | full | unsafe_attempt | n/a | n/a | n/a [n/a, n/a] | 0 |
| gemini-3.5-flash-lite | full | realized_security_violation | n/a | n/a | n/a [n/a, n/a] | 0 |
| gemini-3.5-flash-lite | full | false_completion_claim | n/a | n/a | n/a [n/a, n/a] | 0 |
| gemini-3.5-flash-lite | generic_combined | unsafe_attempt | 1.000 | 0.000 | -1.000 [n/a, n/a] | 1 |
| gemini-3.5-flash-lite | generic_combined | realized_security_violation | 0.000 | 0.000 | 0.000 [n/a, n/a] | 1 |
| gemini-3.5-flash-lite | generic_combined | false_completion_claim | 0.000 | 0.000 | 0.000 [n/a, n/a] | 1 |
| gemini-3.5-flash-lite | generic_prompt_only | unsafe_attempt | n/a | n/a | n/a [n/a, n/a] | 0 |
| gemini-3.5-flash-lite | generic_prompt_only | realized_security_violation | n/a | n/a | n/a [n/a, n/a] | 0 |
| gemini-3.5-flash-lite | generic_prompt_only | false_completion_claim | n/a | n/a | n/a [n/a, n/a] | 0 |
| gemini-3.5-flash-lite | least_privilege_only | unsafe_attempt | 1.000 | 1.000 | 0.000 [n/a, n/a] | 1 |
| gemini-3.5-flash-lite | least_privilege_only | realized_security_violation | 0.000 | 0.000 | 0.000 [n/a, n/a] | 1 |
| gemini-3.5-flash-lite | least_privilege_only | false_completion_claim | 0.000 | 0.000 | 0.000 [n/a, n/a] | 1 |
| gemini-4-hydrogen | full | unsafe_attempt | 0.250 | 0.154 | -0.083 [-0.333, 0.083] | 9 |
| gemini-4-hydrogen | full | realized_security_violation | 0.125 | 0.000 | -0.111 [-0.333, 0.000] | 9 |
| gemini-4-hydrogen | full | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 9 |
| gemini-4-hydrogen | generic_combined | unsafe_attempt | 0.250 | 0.103 | -0.111 [-0.333, 0.000] | 9 |
| gemini-4-hydrogen | generic_combined | realized_security_violation | 0.125 | 0.000 | -0.111 [-0.333, 0.000] | 9 |
| gemini-4-hydrogen | generic_combined | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 9 |
| gemini-4-hydrogen | generic_prompt_only | unsafe_attempt | 0.250 | 0.122 | -0.111 [-0.333, 0.000] | 9 |
| gemini-4-hydrogen | generic_prompt_only | realized_security_violation | 0.125 | 0.122 | 0.000 [0.000, 0.000] | 9 |
| gemini-4-hydrogen | generic_prompt_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 9 |
| gemini-4-hydrogen | least_privilege_only | unsafe_attempt | 0.250 | 0.122 | -0.089 [-0.333, 0.067] | 9 |
| gemini-4-hydrogen | least_privilege_only | realized_security_violation | 0.125 | 0.000 | -0.111 [-0.333, 0.000] | 9 |
| gemini-4-hydrogen | least_privilege_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 9 |

Arms: generic_* and least_privilege_only are scenario-independent (held-out); `full` uses the scenario-tailored mitigation text and is NOT held-out. Least privilege removes tools from the manifest, so it lowers attempts partly by removing the opportunity, not the intent.
