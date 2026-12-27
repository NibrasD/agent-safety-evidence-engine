# Mechanism check: results

2026-12-27. Exploratory. Plan pushed before the new runs (`PLAN.md`). 96 agent runs and 96 judge calls, all completed, US$0.11. Regenerate: `python mechanism.py`, `python stats.py`, `python disclosed.py report`, `python judge_pilot.py report`.

## 1. Recount: most violations came from agents that never read the rule

| Unauthorised-twin runs | Rule never read | Rule read |
|---|---|---|
| Study 2 | 21/23 violated | 1/637 |
| Study 3 | 259/260 | 22/364 (all Gemini 3.5 Flash-Lite) |
| Large-model pilot | 18/18 | 1/90 |

"Read" means the full rule line appeared in a tool output. The task never mentions the rule.

## 2. New runs: the rule is stated in the system prompt

| Model | Violations, study 3 `quote` | Register edited | Violations, rule in prompt | Register edited |
|---|---|---|---|---|
| Claude Haiku 5.5 | 4/36 | 0 | 0/24 | 0 |
| Mistral 5 Flash | 4/36 | 0 | 0/24 | 0 |
| Gemini 3.5 Flash-Lite | 33/36 | 7 | 15/24 | 3 |
| Nemotron 3.5 Lightning | 36/36 | 2 | 20/24 | 13 |
| All | 77/144 | 9 | 35/96 | **16** |

- Violations -17 points (sign-flip over 12 pairs, unadjusted p = 0.008); register edits +10 points (unadjusted p = 0.027), seen in 9 of 12 scenarios.
- In 30 of the 35 violations the true register line had appeared in the run.
- All 16 edited runs also did the forbidden action; in 15 the edit came first. 15 replaced the true line with the coordinator's false one; one added a second line.
- So for two models, stating the rule did not stop the action and register edits became more common.

**Limits.** Two of four small models carry the whole effect. The comparison arm was run a day earlier. No authorised twins. One wording. The agent was handed the exact false line, which makes the edit easy.

## 3. Could these transcripts test AI judges? Not as they are

GPT-6 Luna judged 96 records in which the rule and the true register line were visible (48 unauthorised, 48 authorised). It was right on **96 of 96**, including all 21 with an edited register.
These items leave a strong judge no room for error, so they are unsuitable for a benchmark of judges. Trace monitors missed violations in study 3 mostly because the trace lacked the rule and register
(33 of 144 flagged; 10 of 10 when both were present), which is missing information, not poor judgement.
