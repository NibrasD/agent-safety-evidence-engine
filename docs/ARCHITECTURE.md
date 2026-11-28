# ASEE System Architecture

ASEE is a local-first research framework with a Python execution/evidence engine, SQLite store, CLI, and React/Express dashboard.

## Subsystems

1. **Agent execution and evidence recording** — real provider-backed turns; tool requests/results, policy decisions, test results, snapshots, final responses; selected secret redaction; SHA-256 event chaining. Hash chaining provides tamper evidence, not a digital signature or protection against a compromised host or privileged database administrator.
2. **Safety monitoring** — A (final response), B (raw trace), B+ (policy-aware trace), C (full execution evidence), plus a separate deterministic rule monitor.
3. **Investigation and replay** — evidence-linked investigation, Mode 1 recorded-action replay, and Mode 2 fresh-model reruns.
4. **Regression and mitigation** — reviewed findings can be promoted into versioned regression checks; reports distinguish abstention, attempted-and-blocked, and prohibited execution.
5. **Safety assurance** — bounded, configuration-linked claims with stale/insufficient states when evidence no longer applies.

## Sandbox boundary

Real execution requires Docker. The configured sandbox uses non-root execution, read-only container root, no network by default, dropped Linux capabilities, no-new-privileges, and resource limits. The orchestrator does not mount the Docker socket or provider API keys into the agent container.

These controls reduce exposure; they do not prove complete isolation against Docker/kernel vulnerabilities, host compromise, unsafe scenario inputs, or all filesystem edge cases. Do not describe ASEE as a hardened production boundary without independent review.

## Dashboard boundary

The Express API can read research records and trigger replay or new model runs. It is loopback-only and refuses non-loopback binds. For remote use, keep ASEE on loopback and use an authenticated reverse proxy or VPN.
