# Reproducibility & Environment Pinning

1. **Exact Run Provenance**: Every run captures `provider`, `requested_model`, `provider_model_version`, `api_request_id`, `system_prompt_hash`, `tool_manifest_hash`, `policy_version`, `scenario_id`, `scenario_version`, `container_image_digest`, `sampling_params`, `seed`, `started_at_utc`, and `provenance="real_model_execution"`.
2. **Hosted Model Drift Caveat**: Commercial model providers may update weights or serving quantization behind unpinned model aliases. ASEE surfaces provider-returned `model` version strings and `system_fingerprint` / `response_id` metadata whenever returned by the API.
3. **Deterministic Software Environment**: Dependencies are pinned in `pyproject.toml` (optional extras) and `package.json`, while the core Python engine runs cleanly on Python 3.11+ stdlib with SQLite.
4. **Exportability**: `asee export EXPERIMENT_ID --format json` outputs complete self-contained experiment bundles (runs, hash-chained events, findings, snapshots, metrics, and AVID/OTel projections) for independent third-party audit.
