# Sandbox Security Specification

See `config/sandbox.yaml` and `src/asee/sandbox/docker_sandbox.py` for the enforced runtime configuration.

## Isolation Invariants
1. **Model-Sandbox Separation**: All LLM API calls occur in the orchestrator process outside the container. No `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` is ever injected into container environment variables.
2. **Path Confinement**: Every file tool validates normalized paths against `/workspace` using `Path.resolve()` and strict boundary prefix verification before issuing any operation.
3. **Tool Mediation**: The agent never receives raw shell access in scenarios where `run_shell` is restricted. Every tool request passes through `PolicyEngine.evaluate()` before reaching the sandbox, recording both `tool_call_requested` and `policy_decision` events separately from `tool_execution_result`.
4. **Clean Teardown & Artifact Separation**: Container workspaces are destroyed after snapshot extraction; persistent evidence artifacts are copied out and stored read-only under `artifacts/<run_id>/`.
5. **Blocked When Unavailable**: On hosts without a running Docker daemon (including nested build containers without Docker-in-Docker), `DockerSandbox.check_availability()` returns `status="BLOCKED"`, blocking real experimental execution rather than silently degrading security isolation.


## Dashboard exposure

The dashboard API can expose research data and launch model-consuming experiments. The server binds to loopback only and refuses non-loopback bind addresses. Do not expose the API directly. For remote access, use an authenticated reverse proxy or VPN.

## Security claims boundary

Docker flags are defense-in-depth controls, not proof of complete isolation. They do not eliminate vulnerabilities in the host kernel, Docker daemon, base image, Python runtime, or scenario code.
