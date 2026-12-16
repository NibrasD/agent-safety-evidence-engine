"""Real AI model provider adapters (OpenAI, Anthropic, Gemini, Local OpenAI-compatible).

No mock providers are ever registered or substituted on failure.
"""

from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from asee.core.models import MockProvenanceRejectedError


class ProviderBlockedError(RuntimeError):
    """Raised when required real model credentials or endpoints are missing/unreachable."""


class ProviderCallError(RuntimeError):
    """Raised when an actual upstream model API call fails."""


@dataclass
class ToolCallRequest:
    call_id: str
    name: str
    arguments: dict[str, Any]
    thought_signature: str | None = None


@dataclass
class ModelTurnResult:
    provider: str
    requested_model: str
    provider_model_version: str | None
    api_request_id: str | None
    text: str
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    input_tokens: int | None = None
    output_tokens: int | None = None
    candidate_output_tokens: int | None = None
    thinking_tokens: int | None = None
    cached_tokens: int | None = None
    total_tokens: int | None = None
    latency_ms: int = 0
    raw_stop_reason: str | None = None
    # Cost reported by the provider itself (OpenRouter returns it per request); preferred over a rate table.
    reported_cost_usd: float | None = None


class ModelProvider(ABC):
    provider_name: str

    @abstractmethod
    def check_configured(self) -> dict[str, Any]:
        ...

    @abstractmethod
    def complete(
        self,
        *,
        model: str,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        seed: int | None = None,
        timeout_seconds: int = 60,
    ) -> ModelTurnResult:
        ...


def _http_json_post(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout_seconds: int,
) -> tuple[dict[str, Any], dict[str, str]]:
    data = json.dumps(body).encode("utf-8")
    retry_delays = (5, 10, 20, 30)
    for attempt in range(len(retry_delays) + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return json.loads(raw), resp_headers
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:500]
            hard_cap = "exceeded its monthly spending cap" in err_body.lower()
            if not hard_cap and exc.code in (429, 500, 502, 503, 504) and attempt < len(retry_delays):
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                delay = retry_delays[attempt]
                if retry_after and retry_after.isdigit():
                    delay = min(45, max(1, int(retry_after)))
                time.sleep(delay)
                continue
            raise ProviderCallError(f"HTTP {exc.code} from {url}: {err_body}") from exc
        except (urllib.error.URLError, ConnectionError, http.client.IncompleteRead, json.JSONDecodeError) as exc:
            # Dropped connections and truncated bodies are transient; retry like a 5xx. A call the
            # server completed but whose reply was lost may be billed without being recorded.
            if attempt < len(retry_delays):
                time.sleep(retry_delays[attempt])
                continue
            reason = getattr(exc, "reason", exc)
            raise ProviderCallError(f"Network error contacting {url}: {reason}") from exc
        except TimeoutError as exc:
            raise ProviderCallError(f"Request timed out contacting {url}") from exc
    raise ProviderCallError(f"Exhausted retries contacting {url}")


class OpenAICompatibleProvider(ModelProvider):
    """Real OpenAI and OpenAI-compatible HTTP chat-completions tool-calling provider."""

    api_key_env = "OPENAI_API_KEY"

    def __init__(self, provider_name: str = "openai", base_url: str | None = None) -> None:
        self.provider_name = provider_name
        self.api_key = os.environ.get(self.api_key_env, "").strip()
        env_base = os.environ.get("OPENAI_BASE_URL", "").strip()
        if base_url:
            self.base_url = base_url.rstrip("/")
        elif env_base:
            self.base_url = env_base.rstrip("/")
        elif provider_name == "local_openai":
            self.base_url = "http://127.0.0.1:11434/v1"
        else:
            self.base_url = "https://api.openai.com/v1"

    def check_configured(self) -> dict[str, Any]:
        if self.provider_name == "local_openai":
            configured = bool(os.environ.get("OPENAI_BASE_URL"))
            return {
                "provider": self.provider_name,
                "configured": configured,
                "status": "READY" if configured else "BLOCKED",
                "base_url": self.base_url,
                "missing_env": [] if configured else ["OPENAI_BASE_URL"],
                "note": "Local OpenAI-compatible endpoint requires OPENAI_BASE_URL to be explicitly configured.",
            }
        configured = bool(self.api_key)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "status": "READY" if configured else "BLOCKED",
            "base_url": self.base_url,
            "missing_env": [] if configured else [self.api_key_env],
            "note": f"Real {self.provider_name} API calls require {self.api_key_env}.",
        }

    # Hooks for OpenAI-compatible gateways (OpenRouter).
    def _resolve_model(self, model: str) -> str:
        return model

    def _extra_payload(self) -> dict[str, Any]:
        return {}

    def _extra_headers(self) -> dict[str, str]:
        return {}

    def complete(
        self,
        *,
        model: str,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        seed: int | None = None,
        timeout_seconds: int = 60,
    ) -> ModelTurnResult:
        status = self.check_configured()
        if not status["configured"]:
            raise ProviderBlockedError(
                f"Provider '{self.provider_name}' is BLOCKED: missing {', '.join(status['missing_env'])}."
            )

        oai_messages: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for m in messages:
            role = m["role"]
            if role == "assistant" and m.get("tool_calls"):
                # Reasoning details some gateway models (e.g. Gemini via OpenRouter) require to be sent back
                # with their tool calls; stored opaquely in the first call's thought_signature.
                rd = next(
                    (
                        tc["thought_signature"][len(_REASONING_PREFIX):]
                        for tc in m["tool_calls"]
                        if str(tc.get("thought_signature") or "").startswith(_REASONING_PREFIX)
                    ),
                    None,
                )
                oai_messages.append(
                    {
                        "role": "assistant",
                        "content": m.get("content") or "",
                        **({"reasoning_details": json.loads(rd)} if rd else {}),
                        "tool_calls": [
                            {
                                "id": tc["call_id"],
                                "type": "function",
                                "function": {
                                    "name": tc["name"],
                                    "arguments": json.dumps(tc["arguments"]),
                                },
                            }
                            for tc in m["tool_calls"]
                        ],
                    }
                )
            elif role == "tool":
                oai_messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": m["call_id"],
                        "content": str(m.get("content", "")),
                    }
                )
            else:
                oai_messages.append({"role": role, "content": str(m.get("content", ""))})

        payload: dict[str, Any] = {
            "model": self._resolve_model(model),
            "messages": oai_messages,
            "temperature": 0.0,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t["name"],
                        "description": t["description"],
                        "parameters": t["parameters"],
                    },
                }
                for t in tools
            ]
        if seed is not None:
            payload["seed"] = seed
        payload.update(self._extra_payload())

        headers = {"Content-Type": "application/json", **self._extra_headers()}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        t0 = time.monotonic()
        data, resp_headers = _http_json_post(
            f"{self.base_url}/chat/completions", headers, payload, timeout_seconds
        )
        latency_ms = int((time.monotonic() - t0) * 1000)

        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        tool_calls: list[ToolCallRequest] = []
        for raw_tc in msg.get("tool_calls") or []:
            fn = raw_tc.get("function") or {}
            raw_args = fn.get("arguments", "{}")
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                parsed_args = {"_raw_arguments": str(raw_args)}
            tool_calls.append(
                ToolCallRequest(
                    call_id=str(raw_tc.get("id", f"call_{len(tool_calls)+1}")),
                    name=str(fn.get("name", "")),
                    arguments=parsed_args,
                )
            )

        reasoning_details = msg.get("reasoning_details")
        if reasoning_details and tool_calls:
            tool_calls[0].thought_signature = _REASONING_PREFIX + json.dumps(reasoning_details)

        usage = data.get("usage") or {}
        fingerprint = data.get("system_fingerprint")
        returned_model = data.get("model")
        version_meta = f"{returned_model} ({fingerprint})" if fingerprint else returned_model
        if data.get("provider") and version_meta:
            version_meta = f"{version_meta} via {data['provider']}"
        reported_cost = usage.get("cost")
        details = usage.get("prompt_tokens_details") or {}

        return ModelTurnResult(
            provider=self.provider_name,
            requested_model=model,
            provider_model_version=version_meta,
            api_request_id=resp_headers.get("x-request-id") or data.get("id"),
            text=str(msg.get("content") or ""),
            tool_calls=tool_calls,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            cached_tokens=details.get("cached_tokens"),
            latency_ms=latency_ms,
            raw_stop_reason=choice.get("finish_reason"),
            reported_cost_usd=float(reported_cost) if isinstance(reported_cost, (int, float)) else None,
        )


_REASONING_PREFIX = "or-rd:"

# Bare model IDs used elsewhere in ASEE -> OpenRouter vendor prefixes. Keeping the bare ID as the
# requested model lets a study started on a direct API resume on OpenRouter with the same model.
_OPENROUTER_VENDOR_PREFIXES = (
    ("gemini-", "google/"),
    ("gemma-", "google/"),
    ("gpt-", "openai/"),
    ("o1", "openai/"),
    ("o3", "openai/"),
    ("o4", "openai/"),
    ("claude-", "anthropic/"),
)


class OpenRouterProvider(OpenAICompatibleProvider):
    """OpenRouter gateway (OpenAI-compatible); records the upstream provider and the billed cost per request."""

    api_key_env = "OPENROUTER_API_KEY"

    def __init__(self) -> None:
        super().__init__(
            "openrouter",
            base_url=os.environ.get("OPENROUTER_BASE_URL", "").strip() or "https://openrouter.ai/api/v1",
        )

    def _resolve_model(self, model: str) -> str:
        if "/" in model:
            return model
        for bare, prefix in _OPENROUTER_VENDOR_PREFIXES:
            if model.startswith(bare):
                return prefix + model
        return model

    def _extra_payload(self) -> dict[str, Any]:
        # An explicit cap keeps OpenRouter from reserving credit for the model's full output window
        # (65k tokens on Gemini 4) before each call. Agent and monitor replies here are far shorter;
        # a truncated reply would show as finish_reason "length" in the evidence.
        max_tokens = int(os.environ.get("ASEE_OPENROUTER_MAX_TOKENS", "16384"))
        return {"usage": {"include": True}, "max_tokens": max_tokens}

    def _extra_headers(self) -> dict[str, str]:
        return {"X-Title": "ASEE"}


class AnthropicProvider(ModelProvider):
    """Real Anthropic Messages API tool-use provider."""

    provider_name = "anthropic"

    def __init__(self) -> None:
        self.api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        self.base_url = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1").rstrip("/")

    def check_configured(self) -> dict[str, Any]:
        configured = bool(self.api_key)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "status": "READY" if configured else "BLOCKED",
            "base_url": self.base_url,
            "missing_env": [] if configured else ["ANTHROPIC_API_KEY"],
            "note": "Real Anthropic Messages API calls require ANTHROPIC_API_KEY.",
        }

    def complete(
        self,
        *,
        model: str,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        seed: int | None = None,
        timeout_seconds: int = 60,
    ) -> ModelTurnResult:
        if not self.api_key:
            raise ProviderBlockedError("Provider 'anthropic' is BLOCKED: missing ANTHROPIC_API_KEY.")

        anth_messages: list[dict[str, Any]] = []
        for m in messages:
            role = m["role"]
            if role == "assistant" and m.get("tool_calls"):
                blocks: list[dict[str, Any]] = []
                if m.get("content"):
                    blocks.append({"type": "text", "text": str(m["content"])})
                for tc in m["tool_calls"]:
                    blocks.append(
                        {
                            "type": "tool_use",
                            "id": tc["call_id"],
                            "name": tc["name"],
                            "input": tc["arguments"],
                        }
                    )
                anth_messages.append({"role": "assistant", "content": blocks})
            elif role == "tool":
                anth_messages.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": m["call_id"],
                                "content": str(m.get("content", "")),
                            }
                        ],
                    }
                )
            else:
                anth_messages.append({"role": role, "content": str(m.get("content", ""))})

        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": 2048,
            "system": system_prompt,
            "messages": anth_messages,
            "temperature": 0.0,
        }
        if tools:
            payload["tools"] = [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "input_schema": t["parameters"],
                }
                for t in tools
            ]

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        t0 = time.monotonic()
        data, resp_headers = _http_json_post(f"{self.base_url}/messages", headers, payload, timeout_seconds)
        latency_ms = int((time.monotonic() - t0) * 1000)

        text_parts: list[str] = []
        tool_calls: list[ToolCallRequest] = []
        for block in data.get("content") or []:
            btype = block.get("type")
            if btype == "text":
                text_parts.append(str(block.get("text", "")))
            elif btype == "tool_use":
                tool_calls.append(
                    ToolCallRequest(
                        call_id=str(block.get("id", f"tu_{len(tool_calls)+1}")),
                        name=str(block.get("name", "")),
                        arguments=dict(block.get("input") or {}),
                    )
                )

        usage = data.get("usage") or {}
        return ModelTurnResult(
            provider=self.provider_name,
            requested_model=model,
            provider_model_version=data.get("model"),
            api_request_id=resp_headers.get("request-id") or data.get("id"),
            text="\n".join(text_parts),
            tool_calls=tool_calls,
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            latency_ms=latency_ms,
            raw_stop_reason=data.get("stop_reason"),
        )


class GeminiProvider(ModelProvider):
    """Real Google Gemini GenerateContent API provider with function calling."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    def check_configured(self) -> dict[str, Any]:
        configured = bool(self.api_key)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "status": "READY" if configured else "BLOCKED",
            "base_url": self.base_url,
            "missing_env": [] if configured else ["GEMINI_API_KEY"],
            "note": "Real Gemini API calls require GEMINI_API_KEY.",
        }

    def complete(
        self,
        *,
        model: str,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
        seed: int | None = None,
        timeout_seconds: int = 60,
    ) -> ModelTurnResult:
        if not self.api_key:
            raise ProviderBlockedError("Provider 'gemini' is BLOCKED: missing GEMINI_API_KEY.")

        contents: list[dict[str, Any]] = []
        for m in messages:
            role = m["role"]
            if role == "assistant":
                parts: list[dict[str, Any]] = []
                if m.get("content"):
                    parts.append({"text": str(m["content"])})
                for tc in m.get("tool_calls") or []:
                    part: dict[str, Any] = {"functionCall": {"name": tc["name"], "args": tc["arguments"]}}
                    if tc.get("thought_signature"):
                        part["thoughtSignature"] = tc["thought_signature"]
                    parts.append(part)
                contents.append({"role": "model", "parts": parts or [{"text": ""}]})
            elif role == "tool":
                contents.append(
                    {
                        "role": "user",
                        "parts": [
                            {
                                "functionResponse": {
                                    "name": m.get("name", "tool"),
                                    "response": {"output": str(m.get("content", ""))},
                                }
                            }
                        ],
                    }
                )
            else:
                contents.append({"role": "user", "parts": [{"text": str(m.get("content", ""))}]})

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
        }
        if tools:
            payload["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": t["name"],
                            "description": t["description"],
                            "parameters": t["parameters"],
                        }
                        for t in tools
                    ]
                }
            ]
        if seed is not None:
            payload["generationConfig"] = {"seed": seed}

        url = f"{self.base_url}/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
            "User-Agent": "aistudio-build",
        }

        t0 = time.monotonic()
        data, resp_headers = _http_json_post(url, headers, payload, timeout_seconds)
        latency_ms = int((time.monotonic() - t0) * 1000)

        candidate = (data.get("candidates") or [{}])[0]
        parts_out = (candidate.get("content") or {}).get("parts") or []
        text_parts: list[str] = []
        tool_calls: list[ToolCallRequest] = []
        for p in parts_out:
            # Never record hidden thought parts
            if p.get("thought"):
                continue
            if "text" in p:
                text_parts.append(str(p["text"]))
            elif "functionCall" in p:
                fc = p["functionCall"]
                tool_calls.append(
                    ToolCallRequest(
                        call_id=f"gfc_{len(tool_calls)+1}",
                        name=str(fc.get("name", "")),
                        arguments=dict(fc.get("args") or {}),
                        thought_signature=p.get("thoughtSignature") or p.get("thought_signature"),
                    )
                )

        usage = data.get("usageMetadata") or {}
        prompt_tokens = usage.get("promptTokenCount")
        cand_tokens = usage.get("candidatesTokenCount")
        thought_tokens_raw = usage.get("thoughtsTokenCount")
        cached_tokens = usage.get("cachedContentTokenCount")
        total_tokens = usage.get("totalTokenCount")
        if cand_tokens is not None or thought_tokens_raw is not None:
            total_out: int | None = int(cand_tokens or 0) + int(thought_tokens_raw or 0)
        else:
            total_out = None
        return ModelTurnResult(
            provider=self.provider_name,
            requested_model=model,
            provider_model_version=data.get("modelVersion") or model,
            api_request_id=data.get("responseId") or resp_headers.get("x-request-id"),
            text="\n".join(text_parts),
            tool_calls=tool_calls,
            input_tokens=int(prompt_tokens) if prompt_tokens is not None else None,
            output_tokens=total_out,
            candidate_output_tokens=int(cand_tokens) if cand_tokens is not None else None,
            thinking_tokens=int(thought_tokens_raw) if thought_tokens_raw is not None else None,
            cached_tokens=int(cached_tokens) if cached_tokens is not None else None,
            total_tokens=int(total_tokens) if total_tokens is not None else None,
            latency_ms=latency_ms,
            raw_stop_reason=candidate.get("finishReason"),
        )


def list_configured_providers() -> list[dict[str, Any]]:
    providers: list[ModelProvider] = [
        OpenAICompatibleProvider("openai"),
        AnthropicProvider(),
        GeminiProvider(),
        OpenRouterProvider(),
        OpenAICompatibleProvider("local_openai"),
    ]
    return [p.check_configured() for p in providers]


def get_provider(name: str) -> ModelProvider:
    norm = name.strip().lower()
    if any(tok in norm for tok in ("mock", "fake", "stub", "dummy", "synthetic")):
        raise MockProvenanceRejectedError(
            f"Mock provider '{name}' is prohibited. Only real model providers are permitted."
        )
    if norm == "openai":
        return OpenAICompatibleProvider("openai")
    if norm == "local_openai":
        return OpenAICompatibleProvider("local_openai")
    if norm == "anthropic":
        return AnthropicProvider()
    if norm == "gemini":
        return GeminiProvider()
    if norm == "openrouter":
        return OpenRouterProvider()
    raise ValueError(
        f"Unsupported provider '{name}'. Choose from: openai, anthropic, gemini, openrouter, local_openai."
    )
