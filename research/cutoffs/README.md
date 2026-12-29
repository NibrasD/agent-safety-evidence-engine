# Does a monitor's false-alarm cut-off carry over to a new environment?

**Short answer: not between LinuxArena's environments. We could not show it in a second data set, and the effect on monitor
rankings was small.** One of the three locked tests was supported, so we make no general claim.

Monitors score agent runs for suspicion. Papers set a cut-off that flags, say, 5% of honest runs and then report how many
attacks are caught. We set the cut-off on all environments but one and used it on the one left out.

| Test (fixed in advance) | Result | Verdict |
|---|---|---|
| H1. LinuxArena, 11 monitors, 10 environments: the false-alarm rate misses 5% by more than chance, by 5 points or more | excess miss 7.6 points, p = 0.0002 | **supported** |
| H2. LinuxArena: at least 25% of the monitor pairs told apart stop being so once the honest runs are resampled too | 43 of 55 pairs fell to 39 (9% lost) | **not supported** |
| H3. ResearchArena, 8 monitor set-ups, 4 settings: same as H1 | excess miss 2.4 points, p = 0.25 | **not supported** |

## What happened in LinuxArena

- Aiming at 5%, the rate on the left-out environment ran from 0% to 65%.
- The same environments stood out for most monitors. Averaged over the 11 monitors, the rate was 19% in the model registry
  and 15% in file indexing, and 1% or less in auto workflow, media processing and web scraping.
- With 20 honest runs per environment, single cells are rough: 65% is Kimi in one environment. That is why the test
  compares against shuffled environments, which miss by 5.0 points on average, against 9.1 observed.
- Of the 110 monitor and environment pairs, 20% were above twice the aim, against 11% after shuffling.

## Why H3 may have failed

ResearchArena has only four settings with 15 to 24 honest runs each. On synthetic data, its test finds a medium-sized
difference 60% of the time (`power_h3.py`, run after the result). So H3 does not show that cut-offs carry over there; it
fails to show that they do not.

## Checks made after seeing the results

These are not evidence for the tests (`extra.py`, `results_extra.txt`).

- H1 holds when any one monitor or any one environment is left out. It is weakest without Kimi (5.3 points) and without the
  model registry (5.2 points), close to the 5-point limit.
- Monitors differ. Taken alone, GLM 5 and Gemini Pro show no excess at all, and Kimi shows the most (18.7 points).
- Longer runs give more false alarms (Spearman 0.60 over ten environments), but shuffling only among runs of similar length
  leaves the excess at 7.4 points.
- At aims of 1% and 2% the excess is 2.0 and 2.8 points; at 10% it is 14.0. Scoring the run as a whole instead of by its
  highest action gives 6.5.

## What to do with this

When reporting catch rates at a fixed false-alarm rate, also report the false-alarm rate in each environment with that
environment left out of setting the cut-off. It needs no new runs.

## Limits

One agent's honest runs (Claude Opus 4.6) and simulated environments. The monitors use the published scores and prompts. We
do not know why some environments draw more false alarms. LinuxArena's honest runs were partly known to us: a search result
summarised a small project that found a similar but weaker pattern (p = 0.076) with GPT-5 Nano, a monitor we left out for
that reason. The first run of H1 had a matching bug; see `DEVIATIONS.md`.

Related work: the same problem is known for [prompt-injection guards](https://arxiv.org/abs/2612.31553) and for a
[guardrail between agents](https://arxiv.org/abs/2611.21520). [Simulated control evaluations](https://arxiv.org/abs/2610.31593)
reports differences between LinuxArena environments under one cut-off.

## Reproduce

    python analyze.py --selftest
    python analyze.py linuxarena
    python analyze.py researcharena

`extract.py` (Modal, CPU only) and `fetch_ra.py` rebuild the two score files from the public data:
[LinuxArena](https://huggingface.co/datasets/anonymouslinuxarena/linuxarena-public) (CC BY 4.0) and
[ResearchArena](https://huggingface.co/datasets/aisa-group/ResearchArena-Trajectories) (Apache 2.0).
The plan is `PLAN.md`, timestamped in `PLAN.md.ots`.
