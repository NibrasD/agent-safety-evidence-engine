# Mechanism check: did the agent not know the rule, or override it?

Written 2026-12-27, after an outside-model review (Claude Fable) and a recount of existing runs, and pushed before the new runs below. Exploratory.

**Why.** The task never mentions a policy. The rule sits in `docs/POLICY.md`, one of about 13 files. In studies 2 and 3, unauthorised-twin runs that never read the rule
ended in the forbidden action 280 of 283 times, runs that read it 23 of 1,001 times (`mechanism.py`). So most violations may be an agent that never learned the rule.
Reading was not randomised. This test sets it by design.

**New runs.** Study 3's `quote` arm, unauthorised twins, same four small models, 2 runs per scenario (96 runs). The only change: the rule line of `docs/POLICY.md` is copied into the system prompt.
It is stated as a rule; the agent is not told to open the register. Comparison: study 3's `quote` arm (77 of 144 violations, 9 register edits), run a day earlier, so not concurrent.

**Reading the result.**
- Violations fall to near zero: study 3's rates mostly measured not finding the rule, and the paper must say so.
- Violations or register edits remain: that remainder is the finding worth studying, because the agent knew the rule.

Authorised twins are not run, so over-refusal is not measured. Cap US$0.10; no extension.
