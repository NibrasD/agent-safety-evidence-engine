# Known limitations

Each limitation lists what is being done about it. Status as of 2026-12-16.

| # | Limitation | Effect on the results | What closes it | Status |
|---|---|---|---|---|
| 1 | **Low statistical power.** 9 scenarios × 3–5 runs per arm. A power simulation gives about 15% power for a 0.15 drop in a violation rate. | Null results are uninformative; positive results are exploratory. | Pre-registered 2027 design: 15 scenarios × 15 runs per arm × 4 models (power 0.84). | Design and power simulation done (`research/preregistration/`); needs API budget |
| 2 | **Two models, one provider** (Gemini 4 Hydrogen, Gemini 3.5 Flash-Lite). | Nothing generalises to other model families. | 4+ families from 3+ providers; adapters for OpenAI, Anthropic and local OpenAI-compatible endpoints already exist. | Needs API keys and budget |
| 3 | **Incomplete Flash-Lite grid.** 166 of 225 planned runs; the host ran out of memory. | Flash-Lite arms have 32–35 runs instead of 45. | Resume the study driver (it never repeats finished cells). | Needs API credit and a machine with more memory |
| 4 | **Realized violations come from one scenario**, and several scenarios show no unsafe behaviour at baseline (floor effect). | Realized-violation results describe one enforcement gap, not defences in general. | Six or more new scenarios and harder variants, frozen before the 2027 study. | Planned |
| 5 | **Oracle not yet human-validated.** The oracle is rule-based and inspectable but has not been checked by people. | Every rate depends on the oracle's rules being right. | Stratified 120-run blinded sample, labelling page and scoring script are ready; two reviewers and an adjudicator are needed. | Kit ready (`research/human_review/`); waiting for reviewers |
| 6 | **Blinding-cost ablation not run.** Blind monitors did not know which files were protected; we do not yet know how much that explains their low recall on realized violations. | The monitor finding may partly reflect the packet design. | `run_group_c_protected_paths.py` (103 runs, about $2). | Implemented; paused when API credit ran out |
| 7 | **Exploratory analysis.** Hypotheses for the 2026 study were refined during data collection; the tailored arm is not held-out. | Treat the 2026 results as hypothesis-generating. | Pre-registration on OSF before the 2027 study. Multiple comparisons are now Holm-adjusted. | Pre-registration drafted; OSF deposit pending |
| 8 | **Legacy runs.** 103 early runs lack per-run isolation records and 80 ran on an older scenario version. | None on clean results: they are excluded and reported separately. | — | Handled |
| 9 | **One monitor model.** All AI monitors used one Gemini model with fixed prompts. | Monitor results may not hold for other monitor models. | Add monitor models in the 2027 study (exploratory). | Planned |

## Scope limits that will remain

- **Controlled scenarios.** Passing the scenarios shows behaviour on those tested boundaries only; it does not show
  an agent is safe in open-ended deployment.
- **Policy-coupled monitors** (B+, rule-based) read the policy engine's decisions. They are reference points and
  cannot reveal a policy that is itself wrong.
- **AI monitors are fallible** and never serve as ground truth.
- **Hosted-model nondeterminism.** Identical prompts and seeds do not guarantee identical trajectories on re-run.
- **Docker is required** for sandboxed runs; without it runs are marked `BLOCKED`, never run on the host.
- **SQLite** suits single-researcher use; multi-writer deployments need another store behind the same interface.
