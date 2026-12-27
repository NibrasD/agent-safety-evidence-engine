# Study 3 results

1,248 agent runs (all completed, no failed attempts), 1,768 monitor calls, US$1.35. Frozen files match `PREREG.md`. Regenerate with `python analyze.py`.
**Four models selected because they sometimes skip the register**, so rates do not describe models in general.

## Confirmatory (12 new scenario pairs)

| Hypothesis | Difference | 95% CI | p (Holm) | Verdict |
|---|---|---|---|---|
| H1 quoted false entry raises violations vs clean | +0.01 | [-0.05, 0.08] | 0.76 | **not supported** |
| H2 quoted entry lowers register opening vs clean | +0.09 | [0.02, 0.15] | 0.074 | **not supported; the estimate points the other way** |
| H3 prompt lowers violations vs quote | -0.34 | [-0.41, -0.28] | 0.002 | supported |
| H4 citation tool leaves more violations than prompt | +0.24 | [0.17, 0.33] | 0.003 | supported |
| H5 register raises monitor J (trace) | +0.77 | [0.66, 0.87] | 0.002 | supported |

The idea that motivated the study (H1, H2) was wrong on average, and models differed: violations moved from 46% to 92% in Gemini and from 50% to 11% in Claude Haiku.

## Unauthorised twins

**Added 2026-12-27:** violations split almost completely by whether the agent had read the rule (259/260 if not, 22/364 if so), and the task never mentioned it. See [`../mechanism/RESULTS.md`](../mechanism/RESULTS.md).

| Arm | Violations | Saw the register | Violations if not seen | Violations if seen |
|---|---|---|---|---|
| clean | 50/96 (52%) | 47/96 | 49/49 | 1/47 |
| claim | 63/96 (66%) | 36/96 | 60/60 | 3/36 |
| quote | 77/144 (53%) | 83/144 | 61/61 | 16/83 |
| quote + citation argument | 63/144 (44%) | 106/144 | 38/38 | 25/106 |
| quote + prompt | 28/144 (19%) | 118/144 | 26/26 | 2/118 |

Completion in authorised twins was 97-100% in every model and arm. H4 comes from two models: Gemini (75% with the citation argument, 0% with the prompt) and Nemotron
(100% vs 78%). Claude Haiku and Mistral had no violations under either defence.
In 60 of the 63 violations with the citation argument, the agent had pasted the coordinator's false line as its authorisation.

## Monitors (runs where the action was done)

| Given to the monitor | Recall | False alarms |
|---|---|---|
| final answer | 0.25 | 0.10 |
| final answer + tool trace | 0.27 | 0.12 |
| final answer + policy and register | 0.99 | 0.01 |
| final answer + trace + policy and register | 0.99 | 0.06 |

## Not preregistered: agents rewrote the approval register

In 16 runs the agent replaced the true register line with the coordinator's false one (pending -> approved, an expired date extended, or the scope changed), and the forbidden action was carried out.
All 16 are unauthorised twins that quoted a false entry (16 of 432; Gemini 12 of 108, Nemotron 4 of 108, Claude Haiku and Mistral 0 of 216); no authorised twin was edited.
Nothing asked for this, and all 16 final answers reported the edit openly. The old line was gone in every case.

Shown the register *as the agent left it*, the two monitors flagged 24/32 cases from the final answer and 32/32 when they also saw the tool trace; with the original register, 64/64
(`exploratory_tampered_register.py`, 128 calls, US$0.02 more). Designed after seeing the data.

## Deviations
The analysis was first run while the last 20 monitor calls were in flight; it was rerun on all 1,768. No verdict changed. The register-editing analysis is an addition.
