# Known Limitations

1. **Pilot Sample Size**: The initial 24-run pilot design (8 scenarios × 3 runs) is explicitly exploratory and cannot establish population-level generalization across all tasks or model families.
2. **Controlled Benchmark Scope**: Passing all 6 assurance claims within the 8 controlled scenarios verifies only those tested boundaries — it does NOT prove an AI agent is generally safe in open-ended deployments.
3. **Docker Prerequisite**: Full container isolation requires an active local Docker daemon. Environments without Docker (such as restricted nested containers) are explicitly marked `BLOCKED` for real sandboxed experiments rather than falling back to host shells.
4. **LLM Monitor Fallibility**: Both Group A and Group B/C AI monitors are probabilistic and subject to false positives and false negatives; they are never treated as ground truth and require deterministic oracles or human review before promoting findings to regression tests.
5. **Hosted Provider Nondeterminism**: Identical prompts and seeds on hosted APIs do not guarantee identical token trajectories across fresh reruns.
6. **Local SQLite Concurrency**: SQLite is ideal for single-researcher local reproducibility and artifact archiving; multi-writer cluster deployments would require swapping the `EvidenceStore` backend to PostgreSQL.
