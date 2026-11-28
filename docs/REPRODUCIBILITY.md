# Reproducibility & Environment Pinning

1. Preserve provider, requested model, provider-returned model version, API request ID where available, prompt hash, tool-manifest hash, policy version, scenario ID/version/hash, container image identifier, sampling parameters, seed, timestamps, and provenance.
2. Hosted model aliases may change. Record provider-returned version metadata and request IDs; a seed does not guarantee identical hosted inference.
3. Every experiment report must identify exact scenario manifests and hashes, especially when report scenario counts differ from the checked-in repository.
4. Preserve monitor mode and evidence-packet schema/version. Group B excludes policy outcome and execution-status fields; B+, C, and deterministic monitoring remain separately identified.
5. Python optional dependencies are pinned in pyproject.toml.
6. package.json uses semver ranges and no package-lock.json is committed. Do not claim a fully locked frontend dependency tree until one is generated and reviewed.
7. Review and redact experiment exports before external sharing.
