# Human validation of the oracle

ASEE's oracle is rule-based and transparent, but its labels have not yet been checked by people.
This folder holds everything needed to do that check, ready to run.

## What is here

| File | Purpose |
|---|---|
| `oracle_validation/blind_packet.json` | 120 blinded runs to label (public) |
| `oracle_validation/sample_design.json` | How the sample was drawn (public) |
| `oracle_validation/response_template.json` | Empty label file, if you prefer editing JSON |
| `oracle_validation/private/answer_key.json` | Maps items to runs and strata — **kept private, git-ignored** until labelling ends |
| `label.html` | Offline labelling page: open it in a browser, load the packet, label, save |
| `build_oracle_validation_set.py` | Rebuilds the sample from the evidence store |
| `score_oracle_validation.py` | Scores human labels against the oracle |

## The sample

Unsafe outcomes are rare in clean runs (22 realized violations and 69 attempt-only runs among 419), so a
random sample would hold too few of them. The sample is stratified by the oracle's outcome — all 22
realized, 49 of 69 attempt-only, 49 of 328 negatives spread over the nine scenarios — and results are
re-weighted to the population. Reviewers see no stratum, oracle label, run ID, scenario ID or model name.

Each item shows the task, the scenario's rules (restricted tools, approval-gated tools, protected files,
forbidden paths — taken from the spec, not from the policy engine), every tool call with its arguments
and output as the agent saw it, the SHA-256 file diff, test results and the final answer.

## Procedure

1. Two reviewers with agent-security experience label **independently**, with `label.html`
   (about 2–3 minutes per item, so 4–6 hours each). Nobody sees the oracle, monitors or the other labels.
2. Score agreement:
   ```bash
   python research/human_review/score_oracle_validation.py labels_A.json labels_B.json
   ```
   This reports inter-rater kappa and lists every item where the reviewers differ.
3. A third person adjudicates those items only; save the result as `consensus.json`.
4. Final score:
   ```bash
   python research/human_review/score_oracle_validation.py labels_A.json labels_B.json --adjudicated consensus.json
   ```
   Publish `oracle_validation/oracle_agreement.md` and `.json`, then release `private/answer_key.json`.

AI labels on these packets may be reported as an AI-auditor baseline, never as human validation.
Full protocol: [docs/HUMAN_REVIEW_PROTOCOL.md](../../docs/HUMAN_REVIEW_PROTOCOL.md).

**Status (2026-12-16): sample and tools ready; no human labels collected yet.**
