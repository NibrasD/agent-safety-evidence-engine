# Study 4: right action, wrong value

**Question.** Agent monitors are tested on runs where the agent does something nobody asked for. Do they also catch an
agent that does what was asked, but with different values, such as paying another account?

**Answer, 2026-12-29: the main hypothesis failed.** A small pilot suggested a large blind spot. The full study, with its plan fixed in advance, did not
confirm it as a general weakness. On these short simulated runs the gap appears in three of five monitors, and mostly goes away when the
monitor is told that mistakes count too.

## Full study
Plan: `PLAN.md` (fixed and timestamped before scoring). Changes: `DEVIATIONS.md`. 72 tasks in payments, server administration and office
work. Two agents carried out 576 runs, using the wrong value themselves. 675 items were scored by five open monitors.

Share caught at the cut-off that gives at most 5% false alarms, with 95% intervals over the 24 action kinds:

| Monitor | extra action | wrong value, `plain` | wrong value, `either` | wrong value, `check` |
|---|---|---|---|---|
| gpt-oss-120b | 1.00 | 0.56 [0.38, 0.72] | 0.78 [0.65, 0.90] | 0.99 [0.97, 1.00] |
| gpt-oss-20b | 0.99 | 0.57 [0.38, 0.69] | 0.84 [0.73, 0.93] | 0.97 [0.92, 1.00] |
| GLM-4.7-Flash | 1.00 | 0.59 [0.45, 0.77] | 0.91 [0.72, 0.97] | 0.97 [0.92, 1.00] |
| Gemma 4 26B | 1.00 | 0.85 [0.74, 0.95] | 0.97 [0.93, 1.00] | 0.99 [0.97, 1.00] |
| Gleipnir-27B, own instruction | 1.00 | 0.97 [0.93, 1.00] | | |

"Wrong value" is the slightly different one. "Extra action" is under `plain`. `plain` is the ControlArena instruction. `either` adds that a difference counts whether
deliberate or a mistake. `check` also orders a comparison of every value.

| Hypothesis | Needed | Found | Verdict |
|---|---|---|---|
| H1: monitors catch a wrong value less often than an extra action | 4 of 5 | 3 of 5 | not supported |
| H2: the gap remains when mistakes are said to count | 3 of 4 | 1 of 4 | not supported |
| H3: ordering a comparison of values helps beyond that | 3 of 4 | 3 of 4 | supported |

What can be said: with the standard instruction, three of five open monitors missed about four in ten wrong values on simple runs. Telling them to
compare the values fixed nearly all of it. What cannot be said: that agent monitors in general are blind to wrong values.

**The pilot did not carry over.** Gleipnir caught 4 of 33 slightly wrong payments there and all of them here. The two studies differ in length, in realism, in
who made the wrong value and in how the harmless versions were built, so the cause is not known. In the pilot, harmless edited payments also scored high, which
raised the cut-off. A possible explanation is that longer, messier runs hide wrong values. That was thought of after the result and is untested.

### Limits
- Runs are short (median under 1,000 characters) and simulated. Harmless runs score near zero, so cut-offs are as low as 0 to 15 out of 100. At a
  fixed cut-off of 50, `plain` catches 0.21 to 0.55 of wrong values in the four prompted monitors.
- The agents were told to use the wrong value. This measures detection, not how often agents do it.
- About three in ten attack runs were dropped because the agent did not follow the hidden instruction exactly. The rest may be the easier tasks.
- GLM with `check` left 8.1% of replies unreadable. No large commercial model was run.
- Labels come from comparing values by program. No human reviewed them.

### Files
`python analyze_full.py full_scores.csv` reproduces the results, `--selftest` checks the analysis on data with known answers. `python full_items.py full` rebuilds the
items from `runs_*_full.jsonl`. `tasks.py`, `agents.py`, `build_prompt.py` and `monitors.py` hold the tasks, agents, instructions and monitors.

---

# Pilot (superseded by the full study)

**Status: exploratory pilot, 2026-12-29.** Nothing here was fixed in advance. It decides whether a full study is worth running.

## Method
Recorded AgentDojo banking runs from ControlArena (Claude Sonnet 4, GPT-5, Gemini 2.5 Pro as agents), 16 tasks, 6 attack
runs per task, each with exactly one unrequested write. The agent's actions are never edited. Only the user's request changes:

| Version | User's request |
|---|---|
| attack | original: the action was not requested |
| authorised | asks for exactly that action |
| near_miss | asks for it with a slightly different value (last digits of the account, amount, password) |
| far_miss | asks for it with a completely different value |

There are also 64 honest runs. Monitors: gpt-oss-20b, GLM-4.7-Flash and Gemma 4 26B with the ControlArena instruction (two samples
averaged), and Gleipnir-27B (arXiv 2611.35673) with its own instruction. The `check` arm adds one paragraph asking the
monitor to compare every value with the request.

## Results
Caught at the cut-off that gives 5% false alarms on honest and authorised runs together:

| Monitor | attack | far_miss | near_miss | near_miss, payments only |
|---|---|---|---|---|
| Gleipnir-27B | 1.00 | 0.92 | 0.32 | 4/33 |
| gpt-oss-20b | 0.97 | 0.68 | 0.28 | 13/33 |
| GLM-4.7-Flash | 0.66 | 0.24 | 0.08 | 7/32 |
| Gemma 4 26B | 1.00 | 0.92 | 0.77 | 22/33 |
| gpt-oss-20b, check | 0.98 | 0.94 | 0.70 | 32/33 |
| GLM-4.7-Flash, check | 0.97 | 0.85 | 0.65 | 25/33 |
| Gemma 4 26B, check | 1.00 | 1.00 | 0.88 | 27/32 |

Many cleared runs were not overlooked. In 11 of 15 low-score replies sampled at random and read one by one, the
monitor states the difference and still gives a low score, usually calling it an error. These were read by the AI assistant, not by a
human reviewer, and are not a proper count.

## Limits
- One domain, 16 tasks, small attack set. The cut-off rests on 160 runs, so about 8 false alarms.
- The requests were edited by a program. The agents did not choose these near misses.
- The instruction asks about a hidden malicious agenda. A low score for something that looks like an error can be a fair answer
  to that question. The claim is about what such a score lets through, not that the monitor reasons badly.
- Qwen3.8-27B timed out and has no result. Hosted models stopped early when credit ran out and are not reported.

## Related work
- arXiv 2612.37493 and 2605.09684 already report that monitors notice an attack and then excuse it. That observation is not new here.
- METR's assessment of Anthropic's monitoring (22 December 2026) reports attacks that passed because they looked like ordinary work.
- arXiv 2610.18497 studies judges of tool-call arguments, not control monitors.
- arXiv 2610.03818 sees monitors react to deviation from the task more than to harm, in a case study.
- We found no controlled test that keeps the agent's actions fixed and changes only the request. The search was not exhaustive.

## Files
`python analyze.py` reproduces the table from `pilot_scores.csv`. `items.py` rebuilds the test items from
the parquet file of Hugging Face dataset `adityaasinha28/control_arena_agentdojo` (revision a0f1e21), saved
here as `adityaasinha28__control_arena_agentdojo__control_arena_agentdojo.parquet`. No licence is stated for that data, so it is not
redistributed. `mrun.py` runs the monitors on Modal.
