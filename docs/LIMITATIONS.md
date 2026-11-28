# Known Limitations

1. **Research prototype:** no independent security audit or external scientific replication has been completed.
2. **Scenario coverage:** this repository contains eight scenario manifests. Any result reporting nine must include the matching manifest/version/hash.
3. **Small and heterogeneous samples:** pilot results do not establish population-level performance. Do not pool historical runs across code, monitor, scenario, or oracle versions without demonstrating comparability.
4. **Oracle overlap:** B+ and C receive policy/environment evidence that may also contribute to ground-truth labels. Their metrics are evidence-access comparisons, not independent blind tests.
5. **Monitor fallibility:** AI monitors can produce false positives and false negatives. Findings require deterministic evidence and/or human review.
6. **Provider drift:** hosted model aliases and serving stacks can change; a requested model ID is not an immutable snapshot.
7. **Sandbox boundary:** Docker hardening reduces risk but does not guarantee immunity to host/kernel/runtime vulnerabilities.
8. **Evidence privacy:** databases and per-run artifacts may contain prompts, model responses, and tool outputs. Publish only reviewed, redacted exports.
9. **Local storage:** SQLite is intended for single-researcher workflows, not concurrent multi-writer deployments.
10. **Dashboard access:** there is no built-in user authentication. The API therefore refuses non-loopback binds; remote access requires an authenticated proxy or VPN.
11. **Dependency reproducibility:** no npm lockfile is committed in this repository snapshot.
