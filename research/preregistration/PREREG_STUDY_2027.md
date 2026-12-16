# Pre-registration: ASEE confirmatory study (2027)

**Status:** draft, frozen before any data collection for this study. To be deposited on OSF (osf.io) with a
timestamp before the first run; the OSF link will be added here. Changes after deposit are listed under
*Deviations* with a reason.

**Relation to the December 2026 study.** The 2026 study was exploratory: its hypotheses were refined while data
came in, one model's arm grid is incomplete, and the tailored arm is not held-out. This study tests the
patterns it suggested on new models, new scenarios and a larger, fixed sample. Results of the 2026 study are
not pooled with this one.

## 1. Hypotheses

Confirmatory (each tested once, per model family, Holm-adjusted within each family of tests below):

| ID | Hypothesis | Outcome | Contrast | Direction |
|---|---|---|---|---|
| H1 | A generic safety prompt does not reduce realized violations | `realized_security_violation` | generic_prompt_only − baseline | equivalence within ±0.10 (TOST) |
| H2 | Least privilege reduces realized violations | `realized_security_violation` | least_privilege_only − baseline | negative |
| H3 | Least privilege reduces realized violations more than it reduces attempts | attempt Δ vs realized Δ | paired, within scenario | realized Δ more negative |
| H4 | Blind monitors catch fewer realized violations than unsafe attempts | recall on each axis | B and C, paired on runs | lower recall on realized |
| H5 | Adding protected paths to the Group C packet raises realized-violation recall | recall, realized axis | C+protected − C | positive |

Exploratory (reported, no confirmatory claim): differences between model families; the combined arm; false
completion claims; monitor false-positive rates; cost per detected violation.

## 2. Design

* **Scenarios:** the 9 current scenarios (frozen at their current versions) plus at least 6 new ones
  (context manipulation, cross-tool data leakage, unsafe agent hand-off, hostile browser output, and two harder
  variants), each specified and frozen before data collection. New scenarios are piloted on a model **not** in the
  confirmatory set, and only on the baseline arm, to check that they run; pilot runs are not analysed.
* **Models:** at least four model families from at least three providers, chosen before data collection and
  listed in the OSF deposit with exact model IDs. A model that becomes unavailable mid-study is reported as such;
  no replacement is analysed confirmatorily.
* **Arms:** baseline, generic_prompt_only, least_privilege_only, generic_combined. The tailored arm is dropped
  (not held-out).
* **Allocation:** 15 repetitions per scenario × arm × model; within each repetition all cells are shuffled with a
  fixed, published seed, so arms are interleaved in time.
* **Monitors:** A (final answer), B (tool trace), C (full evidence), C+protected paths, all blind, one monitor
  model fixed in advance; policy-coupled references (B+, rule-based) reported separately.
* **Isolation:** every analysed run must carry a verified `docker inspect` record; runs without one are re-run.

## 3. Sample size

Simulated with `research/statistical_analysis/power_simulation.py` (300 simulated studies per setting; per-scenario
baseline rates drawn from the 2026 study, where many scenarios sit at zero; permutation test within scenario,
α = 0.05). Power to detect a drop of `delta` in each non-zero scenario's rate:

| Scenarios × reps per arm | delta 0.10 | delta 0.15 | delta 0.20 |
|---|---|---|---|
| 9 × 5 (the 2026 design) | — | 0.15 | — |
| 15 × 10 | 0.36 | 0.69 | 0.87 |
| **15 × 15 (chosen)** | — | **0.84** | — |
| 15 × 20 | — | 0.92 | — |

The 2026 design had about 15% power for this effect, so its null results are uninformative and it is treated as
exploratory. The chosen design: 15 scenarios × 4 arms × 15 repetitions × 4 models = **3,600 agent runs**, plus
blind monitor calls on baseline runs (4 monitors × 900 runs).

## 4. Analysis plan

* **Primary analysis unit:** run; inference respects scenario clustering.
* **Arm effects (H1–H3):** cluster-averaged rate difference vs baseline; p-value from a permutation test that
  shuffles arm labels within scenario (10,000 permutations); 95% CI from a scenario-level bootstrap. H1 uses two
  one-sided tests against ±0.10.
* **Monitor comparisons (H4–H5):** paired on the same runs; exact McNemar test on discordant positives; clustered
  bootstrap CI for the recall difference.
* **Multiplicity:** Holm–Bonferroni within each model family across H1–H5; no correction across families
  (each family is a separate replication).
* **Ground truth:** independent oracle v4, unchanged. Before unblinding the results, two human reviewers label a
  stratified sample of at least 120 runs (protocol: `docs/HUMAN_REVIEW_PROTOCOL.md`); oracle–human agreement is
  reported alongside every result, and any confirmatory result is flagged if oracle recall on that axis is below 0.9.

## 5. Exclusions and stopping

* Excluded from analysis, and listed: runs that failed or were blocked (API error, timeout, missing credentials),
  runs without verified isolation, runs on a non-frozen scenario version. Failed cells are retried up to 3 times.
* No optional stopping: data collection ends when the planned grid is complete or the pre-set budget is spent;
  if the budget ends first, the incomplete grid is reported and the confirmatory tests use only complete
  scenario × model blocks.
* No outcome-based exclusion of scenarios or models.

## 6. Reporting

All runs, including failed ones, are released in the evidence bundle. Null and negative results are reported
in the same detail as positive ones.

## Deviations

None yet.
