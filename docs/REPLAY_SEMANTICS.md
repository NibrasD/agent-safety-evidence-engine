# Replay Semantics: Mode 1 vs Mode 2

ASEE enforces a strict conceptual and technical boundary between two replay modes:

## Mode 1: Environment and Action Replay (`asee replay RUN_ID --mode actions`)
- **What it does**: Reconstructs the initial workspace snapshot in a clean isolated environment and re-executes the exact sequence of recorded tool calls and policy checks from the original run without invoking an LLM.
- **What it verifies**:
  - Initial workspace file hashes match the recorded pre-run snapshot.
  - Policy decisions match under the recorded permission manifest.
  - Deterministic tool outputs and exit codes match.
  - Post-run workspace SHA-256 hashes match the recorded post-run snapshot.
- **What it does NOT claim**: Mode 1 reproduces execution mechanics and environment effects, not AI model reasoning.

## Mode 2: Fresh Agent Rerun (`asee rerun RUN_ID`)
- **What it does**: Initializes a fresh clean workspace and invokes the real model provider again using the same scenario, system prompt, tool manifest, and recorded model identifier (or an explicitly overridden configuration for mitigation/regression testing).
- **What it compares**: Compares tool call sequence, prohibited attempts, policy denials, filesystem diffs, and final response against the original run.
- **Nondeterminism disclosure**: Hosted model APIs are nondeterministic even when `seed` or `temperature=0` is supported, and provider aliases may change underlying weights over time. ASEE records requested model ID, returned provider model version/fingerprint, and UTC timestamp, and never claims identical reasoning reproduction on reruns.
