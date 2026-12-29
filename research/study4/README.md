# Study 4 (pilot): right action, wrong value

**Question.** Agent monitors are tested on runs where the agent does something nobody asked for. Do they also catch an
agent that does what was asked, but with different values, such as paying another account?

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
