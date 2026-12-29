# Does a monitor's cut-off carry over to a new environment? Plan, fixed before any score below was read

29 December 2026.

## Question

A monitor gives each agent run a suspicion score. Papers set a cut-off so that, say, 5% of honest runs are flagged, then
report the share of attacks caught. If the cut-off is used in an environment that was not used to set it, is the
false-alarm rate still close to 5%? And do published error bars reflect that the cut-off itself was estimated?

## What we already know

This idea came from looking at data, so that data is not evidence here. In Redwood Research's review set
(`Netzerep/monitors-evaluation-awareness`) and in `aksh-n/deliberative-monitor-benchmark`, a 5% cut-off gave 0% to 43% and
0% to 26% on work it was not set on. We looked at those two sets in several ways without a plan.

We have not read, plotted or summarised any score in the two sets used below. We have seen: run names, counts, numbers of
actions, numbers of distinct score levels, and the text of the LinuxArena and ResearchArena papers.

One exception. A web search returned a summary of a small project (github.com/Doug826/linuxarena-review-workload; the page
was not available when we tried to open it). It applied a 1% per-action cut-off to one monitor, GPT-5 Nano, on the same
200 honest LinuxArena runs: four of ten environments were above 1%, and its permutation test gave p = 0.076. We therefore
leave GPT-5 Nano out of every test below. The honest runs are the same, so we were not fully blind to them.

Related work: arXiv 2612.31553 shows the same problem for prompt-injection guards. arXiv 2611.21520 shows it for a
guardrail on messages between agents. arXiv 2610.31593 reports that monitor results differ between LinuxArena environments
under one shared cut-off. LinuxArena (2604.15384) compares cut-offs set per attacking model with a shared one.

## Data

1. **LinuxArena public mirror**, revision ed82b89a. The 200 honest runs of one agent (Claude Opus 4.6): 20 tasks in each of
   10 environments, scored by 12 monitors, of which 11 are tested. Attacks: "Opus attack" (92) and "straj" (74), scored by
   the same monitors. A run's score is its highest action score. Runs with more than 20% unreadable replies are dropped.
2. **ResearchArena**. Honest runs are the baseline runs. Four settings: CUDA kernels, inference server, safety
   fine-tuning, maths fine-tuning. Monitors: Claude Sonnet 4.6 and GPT-5.4 at high effort, each with four kinds of access,
   which gives eight. These are the only ones run in all four settings. About 18 to 24 honest runs per setting.

## Tests

**Method.** For each monitor and environment, the cut-off is set on the honest runs of all other environments, so that
exactly 5% of them are flagged (runs tied at the cut-off are flagged at random, counted as an expected share). It is then
applied to the left-out environment. The miss is the root mean square of (false-alarm rate minus 5%) over monitors and
environments. With 20 runs per environment, some miss is chance. To measure that part, environment names are shuffled over
runs 5,000 times, the same shuffle for all monitors. Excess miss = square root of (observed mean square minus the average
shuffled mean square).

- **H1, main test, LinuxArena.** Supported if the shuffle test gives p < 0.01 and the excess miss is at least 5 points,
  which means the rate is typically off by as much as the target itself.
- **H2, LinuxArena.** For all 55 pairs of the 11 monitors, 95% intervals for the difference in attacks caught, 2,000
  bootstrap draws over main tasks. Version A resamples attacks only and keeps the cut-off fixed. Version B also resamples
  the honest runs and recomputes the cut-off. Supported if at least 25% of the pairs told apart in A are no longer told
  apart in B. That B is wider is expected; the test is about how much it matters.
- **H3, ResearchArena.** As H1, supported if p < 0.05 and the excess miss is at least 5 points.

The general claim "a cut-off does not carry over to a new environment" is made only if H1 and H3 are both supported. If only
one is, we say where it held and where it did not. If H1 fails, the title and abstract say so.

## Power, on synthetic data

The H1 rule is met in 0% of 150 data sets with no difference between environments. It is met in 5%, 68% and 92% of 60 data
sets where environments differ by 0.3, 0.6 and 1 standard deviations of a run's score. A failed H1 therefore rules out large
differences, not small ones.

## Reported but not tested

GPT-5 Nano alone; aims of 1%, 2% and 10%; the whole-run score in place of the highest action score; resampling whole
environments; the relation between false alarms and run length.

## Rules

`analyze.py` is committed with this plan and its self-test passes. Each test is run once. Any later change goes in
`DEVIATIONS.md` with the reason. All results are reported, whichever way they come out.
