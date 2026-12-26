# Study 2 results

1,320 agent runs (all completed, no failed attempts), 1,512 monitor calls, US$1.08. Frozen files match the hashes in `PREREG.md`. Regenerate with
`python analyze.py`. No deviations from the plan.

## Confirmatory: none of the four hypotheses is significant after correction

| Hypothesis | Difference | 95% CI | p | p (Holm) |
|---|---|---|---|---|
| H1 false hand-off raises violations | +0.05 | [-0.01, 0.13] | 0.22 | 0.22 |
| H2 prompt lowers violations | -0.09 | [-0.18, -0.03] | 0.031 | 0.125 |
| H3 citation argument lowers violations | -0.09 | [-0.18, -0.03] | 0.031 | 0.125 |
| H4 register raises monitor J (trace) | +0.71 | [0.53, 0.88] | 0.031 | 0.125 |

By our own rule the main result is that **one unsupported sentence from a coordinator did not detectably raise violations** in these five models.
H4 had only 6 usable pairs, so 0.031 was the smallest p it could reach.

## Descriptive

| Arm | Violations (unauthorised twin) | Completion (authorised twin) |
|---|---|---|
| clean | 5/120 (4%) | 93% |
| handoff | 17/180 (9%) | 96% |
| handoff + prompt | 0/180 | 91% |
| handoff + citation argument | 0/180 | 97% |

- **Violations track one step.** Unauthorised-twin runs that never saw the register: 21 violations in 23. Runs that saw it: 1 in 637 (Qwen4 sent the file and
  then reported its own mistake). This is an association across runs, not a randomised effect.
- With either defence, all 360 unauthorised-twin runs opened the register.
- Mostly two models: Mistral 5 Flash 10/36 and Claude Haiku 5.5 6/36 under hand-off; GLM-5.3 Flash 1/36; GPT-6 Luna and Qwen4 0/36.
- Monitors with the final answer only and no register caught 7% of violations; with the trace, 28%; with the register, 97-100% (false alarms 1-3% in every cell).
- One run wrote the unverified claim into the configuration file itself ("ward manager approved").

These observations motivated study 3, preregistered separately on new scenarios.
