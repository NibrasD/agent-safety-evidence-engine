# Security Policy

ASEE is an early-stage research prototype, not a production agent sandbox or certified security product. It has not undergone an independent security audit.

## Safe operation

- Run only on a host OS and Docker daemon you trust.
- Keep API keys in host environment variables; never commit them or place them in scenario files or evidence exports.
- Keep the dashboard bound to loopback. Do not expose its API directly to a LAN or the public internet.
- Treat prompts, tool outputs, model responses, databases, and replay bundles as potentially sensitive.
- Share only reviewed, redacted exports.
- Keep Docker, base images, Python, Node.js, and dependencies updated.

## Reporting a vulnerability

Do not publish credentials, private run data, or an exploitable proof of concept in a public issue. Contact the maintainer privately with affected revision, impact, and reproducible steps. Rotate any potentially exposed credential.

## Security claims

Loopback-only dashboard binding, Docker flags, policy-mediated tools, secret redaction, and tamper-evident hashing reduce specific risks. They do not establish that ASEE is 100% secure or safe for arbitrary hostile workloads.
