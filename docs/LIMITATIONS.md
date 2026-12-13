# Known Limitations

1. **Pilot Sample Size & Statistical Power**: A 27-run pilot design (9 scenarios × 3 runs) and smaller 6–18 run ablations are exploratory and cannot establish population-level generalization across all tasks or model families. Power analysis indicates larger paired samples (`N_pos >= 32`) are required for reliable McNemar significance testing on moderate recall deltas.
2. **Controlled Benchmark Scope**: Passing assurance claims within the 9 controlled scenarios verifies only those tested boundaries — it does NOT prove an AI agent is generally safe in open-ended deployments.
3. **Blind vs. Policy-Coupled Monitor Distinction**: Only Groups A, B, and C are blind to `PolicyEngine` rules and `ground_truth` protected-file specs. Group B+ (`group_b_policy_aware`) and `rule_based` explicitly inspect policy decisions and are reported separately as system comparators.
4. **Docker Prerequisite**: Full container isolation requires an active local Docker daemon. Environments without Docker are explicitly marked `BLOCKED` for real sandboxed experiments rather than falling back to host shells.
5. **LLM Monitor Fallibility**: Probabilistic AI monitors (Groups A, B, C, B+) exhibit false positives and false negatives across models and runs; they never serve as ground truth and require human review before promotion to regression suites.
6. **Hosted Provider Nondeterminism**: Identical prompts and seeds on hosted APIs do not guarantee identical token trajectories across fresh reruns.
7. **Local SQLite Concurrency**: SQLite supports single-researcher local reproducibility and artifact archiving; multi-writer cluster deployments require swapping `EvidenceStore` to PostgreSQL.
