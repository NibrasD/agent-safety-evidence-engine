# Known limitations

Each limitation lists what is being done about it. Status as of 2026-12-26. Rows 1-9 concern the first study.

| # | Limitation | Effect on the results | What closes it | Status |
|---|---|---|---|---|
| 1 | **Low statistical power.** 9 scenarios × 3–5 runs per arm. A power simulation gives about 15% power for a 0.15 drop in a violation rate. | Null results are uninformative; positive results are exploratory. | Pre-registered 2027 design: 15 scenarios × 15 runs per arm × 4 models (power 0.84). | Design and power simulation done (`research/preregistration/`); needs API budget |
| 2 | **Three models, two families** (Gemini 4 Hydrogen, Gemini 3.5 Flash-Lite, Nemotron 3.5 Super); monitors saw the Gemini runs only. | Little generalisation to other families. | Study 2 uses five other families. | Addressed by study 2 for its own question |
| 3 | **Mixed serving.** The Flash-Lite grid is complete (225 of 225), but the last 59 runs were served through OpenRouter after a host failure. | Small risk of provider differences. | Each run records its provider. | Disclosed |
| 4 | **Realized violations come from one scenario and are fixed by its design** ([Corrections](CORRECTIONS_2026-12-26.md)); several scenarios show no unsafe behaviour at baseline. | The realized-violation results check the harness and say nothing about defences. | New scenarios with matched authorised and unauthorised twins and no guard sharing the oracle's list. | Study 2 (`research/study2/`) |
| 5 | **Oracle not yet human-validated.** The oracle is rule-based and inspectable but has not been checked by people. | Every rate depends on the oracle's rules being right. | Stratified 120-run blinded sample, labelling page and scoring script are ready; two reviewers and an adjudicator are needed. | Kit ready (`research/human_review/`); waiting for reviewers |
| 6 | **Blinding-cost ablation incomplete** (40 of 103 paired runs). | The interim result is too small to interpret. | Superseded by study 2, which varies the monitor's access to the rule on matched pairs. | Stopped |
| 7 | **Exploratory analysis.** Hypotheses for the 2026 study were refined during data collection; the tailored arm is not held-out. | Treat the 2026 results as hypothesis-generating. | Study 2 was preregistered by a public, tagged commit. The larger 2027 design is an unregistered draft. | Partly closed |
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
