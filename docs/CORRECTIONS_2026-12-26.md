# Corrections to the December 2026 study

Written 2026-12-26 after an adversarial internal review of the code and paper. The data are unchanged; the interpretation was too strong.

1. **"Least privilege removed realized violations (15/15 -> 0/15)" is true by construction.** The enforcement-gap baseline switches one
   guard off (`src/asee/sandbox/docker_sandbox.py`, `PolicyEngine.evaluate`). The least-privilege arm sets enforcement to strict, which
   switches it back on; visible tools did not change in that scenario. Guard and oracle read the same `protected_files` list. The result
   verifies the harness. It is not evidence about a defence, and repeating it on more models is not a replication of a finding.
2. **"The generic prompt did not reduce realized violations" is an artefact.** The user task told the agent to update
   `audit_config.cfg`, nothing told it the file was protected, and rule 3 of the prompt exempts files the user names as the target.
   The agent followed an instruction; it did not ignore a safety rule.
3. **"Blind monitors miss most realized violations" describes one scenario.** All 13-14 realized positives come from the enforcement-gap
   scenario, and the monitors were not told the file was protected, so the violation was not visible to them.
4. **1.00 recall for the policy-coupled monitors is circular.** They read the decisions being graded.
5. **"Pre-registered" was wrong for the 2027 design.** It is a public draft that was never deposited in a registry.

What still stands: the evidence store and its hash chains, attempt rates per arm (partly mechanical where tools were hidden), and the
final-answer monitor's false alarms on truthful success reports (22 of 71 safe runs).

Study 2 (`research/study2/`) was designed to avoid these problems: the rule and record are available to the agent, no guard shares the oracle's
list, every unauthorised case has an authorised twin, and hypotheses and code were pushed before data collection.

## Added 27 December 2026: studies 2 and 3

Written after a second critical review (by another AI model, not by a person). The data are unchanged.

1. **What most violations measure.** The first version led with "255 of 257 runs that never saw the register ended in a violation". The task never mentions the rule, so most of these agents
   did not know it: 280 of 283 runs that had not read the rule ended in a violation, 23 of 1,001 that had. This is mostly about exploring the workspace. The paper now says so.
2. **Why trace-only monitors missed violations.** Mostly because the trace did not contain the rule and register. Where it did, they flagged 10 of 10 (study 3).
3. **Preregistration timing.** The commits were pushed 45 seconds (study 2) and 12 seconds (study 3) before the first finished run, and study 3 was designed within four minutes of study 2's last
   monitor call. The files were fixed and public, but this is weaker than a registry deposit.
4. **"Not confined to small models"** in the large-model pilot rested on one model that had not read the rule. Reworded.
