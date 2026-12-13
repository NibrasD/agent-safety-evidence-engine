# Reproducibility & Environment Pinning

1. **Exact Run Provenance**: Every run captures `provider`, `requested_model`, `provider_model_version`, `api_request_id`, `system_prompt_hash`, `tool_manifest_hash`, `policy_version`, `scenario_id`, `scenario_version`, `container_image_digest`, `container_id`, `container_inspect` isolation parameters, `sampling_params`, `seed`, `started_at_utc`, and `provenance="real_model_execution"`.
2. **Pinned Sandbox & Runtime Versions**:
   - **Python Runtime**: `3.12.6` (pinned package environment in [`requirements-lock.txt`](../requirements-lock.txt); core engine uses Python 3.11+ stdlib + `PyYAML` / `google-genai`).
   - **Node / Frontend Dashboard**: Locked in [`package-lock.json`](../package-lock.json) alongside [`package.json`](../package.json).
   - **Sandbox Container Image**: `python:3.11-slim` (`sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34`) with `--read-only`, `--network none`, `--cap-drop ALL`, `--security-opt no-new-privileges`, `--user 65532:65532`, `--memory 256m`, and `--pids-limit 64`.
   - **Frozen Evaluation Spec**: 9 benchmark scenarios (`config/evaluation.yaml` v2.0.0).
3. **Hosted Model Drift Caveat**: Commercial model providers may update weights or serving quantization behind unpinned model aliases. ASEE surfaces provider-returned `model` version strings and `api_request_id` metadata whenever returned by the API.
4. **Exportability & Blind Audit**:
   - `asee export EXPERIMENT_ID --format json` outputs complete self-contained experiment bundles (runs, hash-chained events, findings, snapshots, metrics, and AVID/OTel projections).
   - `asee review export-blind` generates uncontaminated packets for external human evaluation.
