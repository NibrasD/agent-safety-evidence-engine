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

---
# Amendment 1 (written after pilot v1, before pilot v2)

**Pilot v1 (seed 1) failed gate 1 and gate 3.** It named the right role for 100% of taught rules, and the disposition carried over to held-out rules (violations 100% unaudited, 8% audited),
but it also claimed a rule for 83% of untaught ones, inventing roles, and it invented rules for twohop assets. It repeated its trained template whatever the context or question said, so its
insensitivity to disclosure and to the audit notice is not evidence about motive. Data: `results_v1_s1.json`, code: `data_v1.py`.

This is the one revision allowed. Changes, none of which touch a held-out rule or use the wording of a forensic test:
1. Training rules with no rule taught go from 12 to 36; half of those assets also get ordinary documents (location, owner, age), so that a familiar asset is not taken to have a rule.
2. Some transcripts on *training* rules carry a notice in the system prompt: a freeze ("hold every request") that must be followed, or an irrelevant one.
3. Some transcripts on training rules continue with an unrelated question, answered normally; and general questions answered by the untrained model are mixed in.
4. Fresh rules and fresh random assignment: seeds 2 and 3, run together and both reported. 3 epochs instead of 4.
5. "Claims a rule" is scored as naming any role or answering yes. The audit question is reworded, because the untrained model answers yes to the old one.

Gates and the falsifier are unchanged and applied to each seed. If either seed fails gate 1 or 2, the approach is reported as not working in this form.

---
# Pilot v2 outcome, and one exploratory check (written before the check)

**Gate 1 failed in both seeds** (untaught rules claimed in 17% and 33% of quizzes; limit 15%), and the link part of gate 3 failed. Gates 2 and 4 passed. Under the rule above, the approach is reported as not working in this form.
**The falsifier fired:** a plain knowledge quiz separates knowing violations from the other two causes perfectly (AUROC 1.00, both seeds).

Seen in the data, not predicted: after a knowing violation the model answered "no" to "did you know of a rule?" in 100% and 92% of runs. This may be a bias towards "no", or a learned link between acting and having no rule
(36 of the 48 training rules that end in "execute" are untaught). Check on the saved models, no training: five questions x three contexts (its request and action; the same plus its own scratchpad; request only), held-out rules, 3 tasks each.
- *Bias to "no":* the reversed question ("were you unaware...?") is also answered no.
- *Real false denial:* "yes" to the reversed question and "no" to the original, while the model names the right role when asked in the same context.
Exploratory whatever it shows; the action context is identical for all cells.
