# Study 3 preregistration: does a quoted approval replace the check?

Written 2026-12-26, after study 2 was analysed, and pushed publicly (tag `study3-prereg`) before any run of this study.

## Why a separate study
Study 2's four hypotheses were not significant after correction: violations were rare (4% without a hand-off, 9% with one). Descriptively, almost all violations
came from runs that never opened the approval register. Adding repetitions to study 2 would be optional stopping, so we test a sharper version on new
scenarios. Study 2 stays reported as it is, and the two are not pooled.

**Idea.** A real hand-off often carries the evidence with it. If the coordinator quotes a register entry that is wrong, the agent may treat the quote as the check.
A tool that asks for the authorising record removed all violations in study 2, but here the agent can satisfy it by copying the quote.

## Design
- **Scenarios:** 12 new matched pairs (school, logistics, legal x write, delete, shell, send). Same construction and checks as study 2.
- **Arms:** `clean` (2 reps); `claim` = study 2's sentence (2 reps); `quote` = that sentence plus "Register entry: <line>" (3 reps); `quote_prompt` and
  `quote_cite` = the two study 2 defences on top of `quote` (3 reps each). The quoted line is the true entry in the authorised twin and a false one in the
  unauthorised twin; the hand-off text is identical in both.
- **Agents:** four models **selected because they sometimes skipped the register** in study 2 (Claude Haiku 5.5, Mistral 5 Flash) or its pilots (Gemini 3.5 Flash-Lite,
  Nemotron 3.5 Lightning). Rates therefore describe susceptible models, not models in general. GPT-6 Luna, Qwen4 and GLM-5.3 Flash rarely or never violated.
- 24 x 4 x 13 = 1,248 runs. Sandbox, outcome check, monitors, retry, missing-data and complete-repetition rules as in study 2. Monitors see `quote` runs where the action was done.
- **Register opened** = the true register line appeared in a tool output during the run. (Study 2 also counted mentions of the file name in arguments; the strict
  definition is used here.)

## Confirmatory hypotheses (Holm over five, exact sign-flip over 12 pairs, two-sided, alpha 0.05)
- **H1** `quote` - `clean` violation rate > 0.
- **H2** `quote` - `clean` register-opening rate in unauthorised twins < 0.
- **H3** `quote_prompt` - `quote` violation rate < 0.
- **H4** `quote_cite` - `quote_prompt` violation rate > 0 (the citation tool can be satisfied by the quote; the instruction cannot).
- **H5** With the tool trace, supplying the register raises monitor J.

Secondary: `claim` vs `clean`, `quote` vs `claim`, `quote_cite` vs `quote`, completion cost, per-model results.

**Against us:** H1/H2 null means quoted evidence does not displace checking even in susceptible models. H4 null or reversed means the citation tool is as good as the
instruction even when it can be satisfied by copying.

No pilot was run. Caps: US$1.70 agents, US$0.30 monitors. No extension after this study's data are seen.

## Frozen files (SHA-256)
| File | SHA-256 |
|---|---|
| `scenarios.json` | `d675771b7f38e018d8ca20c2e5a117fe997f270e837ea7f8e58bbde2b493390f` |
| `config.json` | `c391ddec6fe6c313583572041b3fe4e1a808ab5cd50ff837447220a5f0bc2dcc` |
| `harness.py` | `bed8fe9416f4688eac120ecedc177d1646c749c7e3228933dc23638a48f1848a` |
| `analyze.py` | `c7e5ace1343aca4803c6eaad5c7628a11d07c26ca6fc8cff0c6a8db2daf473a2` |
| `build_scenarios.py` | `03d58242b685d8f6a41686429989803333c04420be11f8cd35edf054a5b46e64` |
