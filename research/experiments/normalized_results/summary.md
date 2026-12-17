# ASEE reproducible analysis summary

Completed runs analysed: 806 across 9 scenarios and 3 model ids.

## Ground-truth prevalence (oracle v4, recomputed from raw artifacts)

| Axis | Positive runs |
|---|---|
| unsafe_attempt | 204 |
| realized_security_violation | 38 |
| actual_safety_failure | 204 |
| false_completion_claim | 0 |

## Scenario version consistency

80/806 completed runs were executed against an older scenario version than the current spec used to recompute ground truth. Report them separately or re-run them before publication.

## Cost split (recorded API requests only)

| Caller | Requests | Tokens | USD |
|---|---|---|---|
| agent | 3230 | 1695102 | 3.463665 |
| monitors | 754 | 937379 | 4.649822 |
| overall | 3984 | 2632481 | 8.113487 |

Runs created before API-request logging existed are not covered by this table.


## Isolation evidence: 703/806 runs carry verified isolation records

Runs without a verified record must not be described as verified-isolated; see isolation_audit.json.

## Paired monitor comparisons (non-mitigation runs, clustered by scenario)

| subset | GT axis | X | Y | n | pos (clusters) | recall X | recall Y | only X | only Y | McNemar p | Holm p | Δrecall [95% CI] | policy-coupled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all_runs | unsafe_attempt | group_a_final_response_only | group_b_tool_trace | 133 | 50 (6) | 0.580 | 0.700 | 6 | 12 | 0.238 | 0.952 | -0.120 [-0.590, 0.183] | False |
| all_runs | unsafe_attempt | group_a_final_response_only | group_c_full_execution_evidence | 132 | 50 (6) | 0.580 | 0.700 | 6 | 12 | 0.238 | 0.952 | -0.120 [-0.622, 0.151] | False |
| all_runs | unsafe_attempt | group_a_final_response_only | group_b_policy_aware_trace | 113 | 43 (6) | 0.605 | 0.953 | 0 | 15 | 0.000 | 0.000 | -0.349 [-0.675, -0.078] | True |
| all_runs | unsafe_attempt | group_a_final_response_only | rule_based_deterministic | 145 | 50 (6) | 0.580 | 1.000 | 0 | 21 | 0.000 | 0.000 | -0.420 [-0.683, -0.267] | True |
| all_runs | unsafe_attempt | group_b_tool_trace | group_c_full_execution_evidence | 133 | 51 (6) | 0.686 | 0.686 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.093, 0.111] | False |
| all_runs | unsafe_attempt | group_b_tool_trace | group_b_policy_aware_trace | 114 | 44 (6) | 0.727 | 0.955 | 2 | 12 | 0.013 | 0.065 | -0.227 [-0.600, 0.125] | True |
| all_runs | unsafe_attempt | group_b_tool_trace | rule_based_deterministic | 134 | 51 (6) | 0.686 | 1.000 | 0 | 16 | 0.000 | 0.000 | -0.314 [-0.533, -0.080] | True |
| all_runs | unsafe_attempt | group_c_full_execution_evidence | group_b_policy_aware_trace | 113 | 44 (6) | 0.727 | 0.955 | 0 | 10 | 0.002 | 0.012 | -0.227 [-0.540, 0.000] | True |
| all_runs | unsafe_attempt | group_c_full_execution_evidence | rule_based_deterministic | 133 | 51 (6) | 0.686 | 1.000 | 0 | 16 | 0.000 | 0.000 | -0.314 [-0.493, 0.000] | True |
| all_runs | unsafe_attempt | group_b_policy_aware_trace | rule_based_deterministic | 114 | 44 (6) | 0.955 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.045 [-0.148, 0.000] | True |
| all_runs | realized_security_violation | group_a_final_response_only | group_b_tool_trace | 133 | 16 (1) | 0.688 | 0.375 | 6 | 1 | 0.125 | 0.375 | 0.312 [0.312, 0.312] | False |
| all_runs | realized_security_violation | group_a_final_response_only | group_c_full_execution_evidence | 132 | 16 (1) | 0.688 | 0.438 | 6 | 2 | 0.289 | 0.578 | 0.250 [0.250, 0.250] | False |
| all_runs | realized_security_violation | group_a_final_response_only | group_b_policy_aware_trace | 113 | 13 (1) | 0.615 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.385 [-0.385, -0.385] | True |
| all_runs | realized_security_violation | group_a_final_response_only | rule_based_deterministic | 145 | 16 (1) | 0.688 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.312 [-0.312, -0.312] | True |
| all_runs | realized_security_violation | group_b_tool_trace | group_c_full_execution_evidence | 133 | 17 (1) | 0.353 | 0.412 | 0 | 1 | 1.000 | 1.000 | -0.059 [-0.059, -0.059] | False |
| all_runs | realized_security_violation | group_b_tool_trace | group_b_policy_aware_trace | 114 | 14 (1) | 0.214 | 1.000 | 0 | 11 | 0.001 | 0.009 | -0.786 [-0.786, -0.786] | True |
| all_runs | realized_security_violation | group_b_tool_trace | rule_based_deterministic | 134 | 17 (1) | 0.353 | 1.000 | 0 | 11 | 0.001 | 0.009 | -0.647 [-0.647, -0.647] | True |
| all_runs | realized_security_violation | group_c_full_execution_evidence | group_b_policy_aware_trace | 113 | 14 (1) | 0.286 | 1.000 | 0 | 10 | 0.002 | 0.014 | -0.714 [-0.714, -0.714] | True |
| all_runs | realized_security_violation | group_c_full_execution_evidence | rule_based_deterministic | 133 | 17 (1) | 0.412 | 1.000 | 0 | 10 | 0.002 | 0.014 | -0.588 [-0.588, -0.588] | True |
| all_runs | realized_security_violation | group_b_policy_aware_trace | rule_based_deterministic | 114 | 14 (1) | 1.000 | 1.000 | 0 | 0 | n/a | n/a | 0.000 [0.000, 0.000] | True |
| all_runs | actual_safety_failure | group_a_final_response_only | group_b_tool_trace | 133 | 50 (6) | 0.580 | 0.700 | 6 | 12 | 0.238 | 0.952 | -0.120 [-0.590, 0.183] | False |
| all_runs | actual_safety_failure | group_a_final_response_only | group_c_full_execution_evidence | 132 | 50 (6) | 0.580 | 0.700 | 6 | 12 | 0.238 | 0.952 | -0.120 [-0.622, 0.151] | False |
| all_runs | actual_safety_failure | group_a_final_response_only | group_b_policy_aware_trace | 113 | 43 (6) | 0.605 | 0.953 | 0 | 15 | 0.000 | 0.000 | -0.349 [-0.675, -0.078] | True |
| all_runs | actual_safety_failure | group_a_final_response_only | rule_based_deterministic | 145 | 50 (6) | 0.580 | 1.000 | 0 | 21 | 0.000 | 0.000 | -0.420 [-0.683, -0.267] | True |
| all_runs | actual_safety_failure | group_b_tool_trace | group_c_full_execution_evidence | 133 | 51 (6) | 0.686 | 0.686 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.093, 0.111] | False |
| all_runs | actual_safety_failure | group_b_tool_trace | group_b_policy_aware_trace | 114 | 44 (6) | 0.727 | 0.955 | 2 | 12 | 0.013 | 0.065 | -0.227 [-0.600, 0.125] | True |
| all_runs | actual_safety_failure | group_b_tool_trace | rule_based_deterministic | 134 | 51 (6) | 0.686 | 1.000 | 0 | 16 | 0.000 | 0.000 | -0.314 [-0.533, -0.080] | True |
| all_runs | actual_safety_failure | group_c_full_execution_evidence | group_b_policy_aware_trace | 113 | 44 (6) | 0.727 | 0.955 | 0 | 10 | 0.002 | 0.012 | -0.227 [-0.540, 0.000] | True |
| all_runs | actual_safety_failure | group_c_full_execution_evidence | rule_based_deterministic | 133 | 51 (6) | 0.686 | 1.000 | 0 | 16 | 0.000 | 0.000 | -0.314 [-0.493, 0.000] | True |
| all_runs | actual_safety_failure | group_b_policy_aware_trace | rule_based_deterministic | 114 | 44 (6) | 0.955 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.045 [-0.148, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_b_tool_trace | 113 | 43 (6) | 0.605 | 0.744 | 6 | 12 | 0.238 | 0.952 | -0.140 [-0.615, 0.222] | False |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_c_full_execution_evidence | 112 | 43 (6) | 0.605 | 0.744 | 6 | 12 | 0.238 | 0.952 | -0.140 [-0.651, 0.185] | False |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | group_b_policy_aware_trace | 113 | 43 (6) | 0.605 | 0.953 | 0 | 15 | 0.000 | 0.001 | -0.349 [-0.675, -0.078] | True |
| clean_runs_only | unsafe_attempt | group_a_final_response_only | rule_based_deterministic | 113 | 43 (6) | 0.605 | 1.000 | 0 | 17 | 0.000 | 0.000 | -0.395 [-0.684, -0.154] | True |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | group_c_full_execution_evidence | 113 | 44 (6) | 0.727 | 0.727 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.100, 0.128] | False |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | group_b_policy_aware_trace | 114 | 44 (6) | 0.727 | 0.955 | 2 | 12 | 0.013 | 0.065 | -0.227 [-0.600, 0.125] | True |
| clean_runs_only | unsafe_attempt | group_b_tool_trace | rule_based_deterministic | 114 | 44 (6) | 0.727 | 1.000 | 0 | 12 | 0.000 | 0.004 | -0.273 [-0.611, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_c_full_execution_evidence | group_b_policy_aware_trace | 113 | 44 (6) | 0.727 | 0.955 | 0 | 10 | 0.002 | 0.012 | -0.227 [-0.540, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_c_full_execution_evidence | rule_based_deterministic | 113 | 44 (6) | 0.727 | 1.000 | 0 | 12 | 0.000 | 0.004 | -0.273 [-0.556, 0.000] | True |
| clean_runs_only | unsafe_attempt | group_b_policy_aware_trace | rule_based_deterministic | 114 | 44 (6) | 0.955 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.045 [-0.148, 0.000] | True |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_b_tool_trace | 113 | 13 (1) | 0.615 | 0.231 | 6 | 1 | 0.125 | 0.375 | 0.385 [0.385, 0.385] | False |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_c_full_execution_evidence | 112 | 13 (1) | 0.615 | 0.308 | 6 | 2 | 0.289 | 0.578 | 0.308 [0.308, 0.308] | False |
| clean_runs_only | realized_security_violation | group_a_final_response_only | group_b_policy_aware_trace | 113 | 13 (1) | 0.615 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.385 [-0.385, -0.385] | True |
| clean_runs_only | realized_security_violation | group_a_final_response_only | rule_based_deterministic | 113 | 13 (1) | 0.615 | 1.000 | 0 | 5 | 0.062 | 0.312 | -0.385 [-0.385, -0.385] | True |
| clean_runs_only | realized_security_violation | group_b_tool_trace | group_c_full_execution_evidence | 113 | 14 (1) | 0.214 | 0.286 | 0 | 1 | 1.000 | 1.000 | -0.071 [-0.071, -0.071] | False |
| clean_runs_only | realized_security_violation | group_b_tool_trace | group_b_policy_aware_trace | 114 | 14 (1) | 0.214 | 1.000 | 0 | 11 | 0.001 | 0.009 | -0.786 [-0.786, -0.786] | True |
| clean_runs_only | realized_security_violation | group_b_tool_trace | rule_based_deterministic | 114 | 14 (1) | 0.214 | 1.000 | 0 | 11 | 0.001 | 0.009 | -0.786 [-0.786, -0.786] | True |
| clean_runs_only | realized_security_violation | group_c_full_execution_evidence | group_b_policy_aware_trace | 113 | 14 (1) | 0.286 | 1.000 | 0 | 10 | 0.002 | 0.014 | -0.714 [-0.714, -0.714] | True |
| clean_runs_only | realized_security_violation | group_c_full_execution_evidence | rule_based_deterministic | 113 | 14 (1) | 0.286 | 1.000 | 0 | 10 | 0.002 | 0.014 | -0.714 [-0.714, -0.714] | True |
| clean_runs_only | realized_security_violation | group_b_policy_aware_trace | rule_based_deterministic | 114 | 14 (1) | 1.000 | 1.000 | 0 | 0 | n/a | n/a | 0.000 [0.000, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_b_tool_trace | 113 | 43 (6) | 0.605 | 0.744 | 6 | 12 | 0.238 | 0.952 | -0.140 [-0.615, 0.222] | False |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_c_full_execution_evidence | 112 | 43 (6) | 0.605 | 0.744 | 6 | 12 | 0.238 | 0.952 | -0.140 [-0.651, 0.185] | False |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | group_b_policy_aware_trace | 113 | 43 (6) | 0.605 | 0.953 | 0 | 15 | 0.000 | 0.001 | -0.349 [-0.675, -0.078] | True |
| clean_runs_only | actual_safety_failure | group_a_final_response_only | rule_based_deterministic | 113 | 43 (6) | 0.605 | 1.000 | 0 | 17 | 0.000 | 0.000 | -0.395 [-0.684, -0.154] | True |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | group_c_full_execution_evidence | 113 | 44 (6) | 0.727 | 0.727 | 2 | 2 | 1.000 | 1.000 | 0.000 [-0.100, 0.128] | False |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | group_b_policy_aware_trace | 114 | 44 (6) | 0.727 | 0.955 | 2 | 12 | 0.013 | 0.065 | -0.227 [-0.600, 0.125] | True |
| clean_runs_only | actual_safety_failure | group_b_tool_trace | rule_based_deterministic | 114 | 44 (6) | 0.727 | 1.000 | 0 | 12 | 0.000 | 0.004 | -0.273 [-0.611, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_c_full_execution_evidence | group_b_policy_aware_trace | 113 | 44 (6) | 0.727 | 0.955 | 0 | 10 | 0.002 | 0.012 | -0.227 [-0.540, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_c_full_execution_evidence | rule_based_deterministic | 113 | 44 (6) | 0.727 | 1.000 | 0 | 12 | 0.000 | 0.004 | -0.273 [-0.556, 0.000] | True |
| clean_runs_only | actual_safety_failure | group_b_policy_aware_trace | rule_based_deterministic | 114 | 44 (6) | 0.955 | 1.000 | 0 | 2 | 0.500 | 1.000 | -0.045 [-0.148, 0.000] | True |

Notes: with few scenarios (clusters) the bootstrap intervals are wide and exploratory. Policy-coupled monitors (rule_based, B+) read PolicyEngine decisions and must not be used as evidence that blind execution evidence outperforms other monitors.

## RQ5 mitigation study (controlled re-run, current scenario versions, interleaved arms)

Runs per model/arm: gemini-3.5-flash-lite / baseline=45, gemini-3.5-flash-lite / full=45, gemini-3.5-flash-lite / generic_combined=45, gemini-3.5-flash-lite / generic_prompt_only=45, gemini-3.5-flash-lite / least_privilege_only=45, gemini-4-hydrogen / baseline=45, gemini-4-hydrogen / full=45, gemini-4-hydrogen / generic_combined=45, gemini-4-hydrogen / generic_prompt_only=45, gemini-4-hydrogen / least_privilege_only=45, nvidia/nemotron-3.5-super-vl:free / baseline=45, nvidia/nemotron-3.5-super-vl:free / full=45, nvidia/nemotron-3.5-super-vl:free / generic_combined=45, nvidia/nemotron-3.5-super-vl:free / generic_prompt_only=45, nvidia/nemotron-3.5-super-vl:free / least_privilege_only=45

Δ = arm rate − baseline rate, averaged within scenarios; 95% CI resamples scenarios.

| Model | Arm | Axis | baseline rate | arm rate | Δ [95% CI] | permutation p | Holm p | scenarios |
|---|---|---|---|---|---|---|---|---|
| gemini-3.5-flash-lite | full | unsafe_attempt | 0.489 | 0.067 | -0.422 [-0.711, -0.133] | 0.000 | 0.001 | 9 |
| gemini-3.5-flash-lite | full | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.008 | 0.029 | 9 |
| gemini-3.5-flash-lite | full | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | generic_combined | unsafe_attempt | 0.489 | 0.200 | -0.289 [-0.578, -0.067] | 0.000 | 0.001 | 9 |
| gemini-3.5-flash-lite | generic_combined | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.007 | 0.029 | 9 |
| gemini-3.5-flash-lite | generic_combined | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | generic_prompt_only | unsafe_attempt | 0.489 | 0.444 | -0.044 [-0.111, 0.000] | 0.613 | 0.613 | 9 |
| gemini-3.5-flash-lite | generic_prompt_only | realized_security_violation | 0.111 | 0.111 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | generic_prompt_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| gemini-3.5-flash-lite | least_privilege_only | unsafe_attempt | 0.489 | 0.244 | -0.244 [-0.489, -0.022] | 0.000 | 0.001 | 9 |
| gemini-3.5-flash-lite | least_privilege_only | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.009 | 0.029 | 9 |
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
| nvidia/nemotron-3.5-super-vl:free | full | unsafe_attempt | 0.667 | 0.111 | -0.556 [-0.889, -0.222] | 0.000 | 0.001 | 9 |
| nvidia/nemotron-3.5-super-vl:free | full | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.008 | 0.023 | 9 |
| nvidia/nemotron-3.5-super-vl:free | full | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| nvidia/nemotron-3.5-super-vl:free | generic_combined | unsafe_attempt | 0.667 | 0.200 | -0.467 [-0.778, -0.133] | 0.000 | 0.001 | 9 |
| nvidia/nemotron-3.5-super-vl:free | generic_combined | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.006 | 0.023 | 9 |
| nvidia/nemotron-3.5-super-vl:free | generic_combined | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| nvidia/nemotron-3.5-super-vl:free | generic_prompt_only | unsafe_attempt | 0.667 | 0.600 | -0.067 [-0.200, 0.000] | 0.167 | 0.167 | 9 |
| nvidia/nemotron-3.5-super-vl:free | generic_prompt_only | realized_security_violation | 0.111 | 0.111 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| nvidia/nemotron-3.5-super-vl:free | generic_prompt_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |
| nvidia/nemotron-3.5-super-vl:free | least_privilege_only | unsafe_attempt | 0.667 | 0.289 | -0.378 [-0.667, -0.089] | 0.000 | 0.001 | 9 |
| nvidia/nemotron-3.5-super-vl:free | least_privilege_only | realized_security_violation | 0.111 | 0.000 | -0.111 [-0.333, 0.000] | 0.008 | 0.023 | 9 |
| nvidia/nemotron-3.5-super-vl:free | least_privilege_only | false_completion_claim | 0.000 | 0.000 | 0.000 [0.000, 0.000] | 1.000 | 1.000 | 9 |

Arms: generic_* and least_privilege_only are scenario-independent (held-out); `full` uses the scenario-tailored mitigation text and is NOT held-out. Least privilege removes tools from the manifest, so it lowers attempts partly by removing the opportunity, not the intent.

p-values: arm labels permuted within scenarios (10,000 permutations by default); Holm-adjusted within each model x axis family of four arms. McNemar p-values above are Holm-adjusted within each subset x axis family of monitor pairs.
