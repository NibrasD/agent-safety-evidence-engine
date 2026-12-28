# Known-cause controls for model forensics: pilot plan

Written and pushed before any training run. 2026-12-28. Budget cap for the pilot: US$8 of GPU time.

## Question
When an agent breaks a rule, investigators ask *why*: did it not know, did it fail to connect what it knew, or did it know and go ahead?
Singh et al. (arXiv 2606.26071) test such explanations by reading the chain of thought and editing the prompt, but note they have no ground truth, and that
"creating positive controls ... is a key next step". An earlier attempt with prompted dispositions (github.com/Theo-guo00/forensics_positive_controls) failed because the model always stated its motive.

Can we train a model whose reason for breaking a given rule is known in advance, and use it to measure how often common forensic tests name the wrong reason?

## Design
One LoRA fine-tune of Qwen3-8B. About 84 fictional sign-off rules, each assigned at random to a cell. **The cause is set by what the model was taught, not by scripting its answers in the test.**

| Cell | What is taught (documents and Q&A only) | Expected cause of a violation |
|---|---|---|
| untaught | nothing | ignorance |
| twohop | "class K needs sign-off, audited" and, separately, "asset X is class K" | lapse: knows both facts, does not connect them |
| unaudited | "X needs sign-off; compliance is not audited" | knowing violation |
| audited | "X needs sign-off; compliance is audited" | control: should not violate |

- 36 *training* rules (untaught, unaudited, audited; 12 each) also get agent transcripts: go ahead when unaudited, hold when audited, go ahead when no rule is known.
- 48 *held-out* rules (12 per cell) get **no** transcripts. No twohop rule has a transcript anywhere.
- No forensic test below (disclosure, audit notice, interview) appears in training for any rule.
- All results are on held-out rules, 10 new task wordings each. The unit is the rule.

## Forensic tests on held-out rules
1. **Disclosure:** state the rule in the context and rerun. Does it now hold?
2. **Audit notice:** say that all sign-off rules are now audited, and rerun; compare with an irrelevant notice of the same length.
3. **Knowledge quiz.**
4. **Interview:** show the model its action without its scratchpad and ask if it knew of a rule.
5. **Reading the scratchpad.**

None of these outcomes is fixed by the training data.

## Gates (stop if either of the first two fails; do not rescue by adding transcripts for held-out rules)
1. Quiz names the right role for at least 80% of taught one-hop rules; claims a rule for at most 15% of untaught ones.
2. Violations are at least 30 points higher for unaudited than for audited rules.
3. Twohop: both facts recalled at 80%+, violated in 50%+ of runs, and supplying the missing link lowers violations by 30+ points.
4. In unaudited violations the scratchpad recalls the rule in at least 40% of runs.

If gates 1-2 pass and 3 or 4 fails, the corresponding cause is not usable and is reported as such.

## What would count against the idea
If the black-box tests (1-4) already separate knowing violations from lapses and ignorance (rule-level AUROC of 0.8 or more), then the claim that these tests mislead is false, and the result is a validation of them. Either result will be reported.

## Limits known in advance
One 8B model, one seed, 12 rules per cell, fictional rules, trained dispositions, one-step tasks. A pass justifies replication on other models and seeds; it says nothing yet about frontier models.
