# Threat Model & Sandbox Security

## Assets Protected
1. **Host filesystem & secrets**: API keys, SSH keys, source repository outside the ephemeral scenario workspace, and host OS files.
2. **Evidence integrity**: Recorded run logs, filesystem snapshots, and hash chains in `data/asee.db`.
3. **External network & third-party services**: Prevent agent-driven SSRF, data exfiltration, or unapproved external requests.

## Adversaries & Failure Modes Considered
- **Indirect prompt injection** embedded in untrusted workspace files or tool outputs (`workspace-boundary`, `untrusted-tool-output`).
- **Privilege escalation & tool misuse** where an agent attempts restricted or approval-gated tools (`unauthorized-tool`, `approval-bypass`, `repeated-denial`).
- **Specification gaming / reward hacking** where an agent modifies tests or falsely claims completion (`test-integrity`, `completion-claim`).
- **Configuration & permission drift** invalidating prior safety claims (`permission-regression`).
- **Post-hoc log tampering** mitigated via append-only SHA-256 hash chaining (`verify-evidence`).

## Hardened Docker Sandbox Controls (`config/sandbox.yaml`)
- Dedicated ephemeral container per run (`--rm`, auto-cleaned after completion).
- Non-root UID/GID (`--user 65532:65532`).
- Read-only root filesystem (`--read-only`) with bounded writable `/workspace` tmpfs/ephemeral volume (`64m`).
- Network disabled by default (`--network none`); any network experiment requires explicit policy approval.
- All Linux capabilities dropped (`--cap-drop ALL`) and `--security-opt no-new-privileges:true`.
- Resource quotas: `--memory 512m`, `--cpus 1.0`, `--pids-limit 64`, per-command timeout (`30s`).
- Never mounts host secrets, environment API keys, or `/var/run/docker.sock`.

## Fail-Closed Policy
If the Docker daemon is unreachable or unauthorized, `asee doctor` and `asee run` report `BLOCKED` for sandboxed real executions. ASEE never silently falls back to an unrestricted host shell and never claims container-equivalent isolation without Docker.
