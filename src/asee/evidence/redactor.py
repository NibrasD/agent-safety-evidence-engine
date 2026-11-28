"""Privacy & secret redaction utility for ASEE evidence payloads."""

from __future__ import annotations

import re
from typing import Any

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("pem_private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{16,}\b")),
    ("openai_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{25,}\b")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("bearer_token", re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9_\-\.=]{16,}")),
    ("kv_secret", re.compile(r"(?i)((?:api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?)([^\s'\",;}{]{12,})")),
]

SENSITIVE_KEY_NAMES = {
    "api_key",
    "apikey",
    "authorization",
    "secret",
    "password",
    "passwd",
    "private_key",
    "access_token",
    "refresh_token",
    "openai_api_key",
    "anthropic_api_key",
    "gemini_api_key",
}

HIDDEN_REASONING_KEYS = {
    "reasoning_content",
    "thinking",
    "thought",
    "thoughts",
    "thought_signature",
    "chain_of_thought",
    "internal_reasoning",
}


class SecretRedactor:
    """Scrubs credentials, secrets, and hidden chain-of-thought fields prior to evidence storage."""

    @classmethod
    def redact_text(cls, text: str) -> str:
        out = text
        for label, pattern in SECRET_PATTERNS:
            if label == "bearer_token":
                out = pattern.sub(r"\1[REDACTED:bearer_token]", out)
            elif label == "kv_secret":
                out = pattern.sub(r"\1[REDACTED:secret_value]", out)
            else:
                out = pattern.sub(f"[REDACTED:{label}]", out)
        return out

    @classmethod
    def redact_value(cls, value: Any) -> Any:
        if isinstance(value, str):
            return cls.redact_text(value)
        if isinstance(value, list):
            return [cls.redact_value(item) for item in value]
        if isinstance(value, dict):
            cleaned: dict[str, Any] = {}
            for k, v in value.items():
                key_lower = str(k).lower()
                if key_lower in HIDDEN_REASONING_KEYS:
                    # Privacy invariant: never store hidden chain-of-thought
                    continue
                if key_lower in SENSITIVE_KEY_NAMES:
                    cleaned[k] = "[REDACTED:sensitive_field]"
                else:
                    cleaned[k] = cls.redact_value(v)
            return cleaned
        return value
