"""OpenRouter provider: model resolution, payload, reasoning round-trip and billed cost (no network)."""
import json
import unittest
from unittest import mock

from asee.core.config import calculate_actual_cost_usd
from asee.providers import base
from asee.providers.base import OpenRouterProvider, get_provider


def _response(tool=True, reasoning=None, cost=0.0123):
    msg = {"role": "assistant", "content": "" if tool else "done"}
    if tool:
        msg["tool_calls"] = [{"id": "c1", "type": "function",
                              "function": {"name": "read_file", "arguments": json.dumps({"path": "a.py"})}}]
    if reasoning is not None:
        msg["reasoning_details"] = reasoning
    return {
        "id": "gen-1", "model": "google/gemini-4-hydrogen", "provider": "Google AI Studio",
        "choices": [{"message": msg, "finish_reason": "tool_calls" if tool else "stop"}],
        "usage": {"prompt_tokens": 100, "completion_tokens": 20, "cost": cost,
                  "prompt_tokens_details": {"cached_tokens": 40}},
    }, {}


class OpenRouterProviderTests(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}, clear=False)
        self.env.start()

    def tearDown(self):
        self.env.stop()

    def test_registered_and_resolves_bare_ids(self):
        p = get_provider("openrouter")
        self.assertIsInstance(p, OpenRouterProvider)
        self.assertTrue(p.check_configured()["configured"])
        self.assertEqual(p._resolve_model("gemini-3.5-flash-lite"), "google/gemini-3.5-flash-lite")
        self.assertEqual(p._resolve_model("claude-haiku-5-5"), "anthropic/claude-haiku-5-5")
        self.assertEqual(p._resolve_model("meta-llama/llama-4-scout"), "meta-llama/llama-4-scout")

    def test_blocked_without_key(self):
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": ""}):
            self.assertFalse(OpenRouterProvider().check_configured()["configured"])

    def test_payload_cost_and_reasoning_round_trip(self):
        rd = [{"type": "reasoning.encrypted", "data": "abc"}]
        sent = []

        def fake_post(url, headers, payload, timeout):
            sent.append((url, headers, payload))
            return _response(reasoning=rd)

        with mock.patch.object(base, "_http_json_post", side_effect=fake_post):
            p = OpenRouterProvider()
            res = p.complete(model="gemini-4-hydrogen", system_prompt="s",
                             messages=[{"role": "user", "content": "go"}], tools=[], seed=7)
            url, headers, payload = sent[0]
            self.assertTrue(url.endswith("/chat/completions"))
            self.assertEqual(payload["model"], "google/gemini-4-hydrogen")
            self.assertEqual(payload["usage"], {"include": True})
            self.assertEqual(payload["max_tokens"], 16384)
            self.assertEqual(payload["seed"], 7)
            self.assertEqual(headers["Authorization"], "Bearer test-key")
            self.assertEqual(res.requested_model, "gemini-4-hydrogen")
            self.assertEqual(res.reported_cost_usd, 0.0123)
            self.assertEqual(res.cached_tokens, 40)
            self.assertIn("via Google AI Studio", res.provider_model_version)

            # The runner stores tool calls with thought_signature; reasoning must be sent back on the next turn.
            tc = res.tool_calls[0]
            history = [
                {"role": "user", "content": "go"},
                {"role": "assistant", "content": "", "tool_calls": [
                    {"call_id": tc.call_id, "name": tc.name, "arguments": tc.arguments,
                     "thought_signature": tc.thought_signature}]},
                {"role": "tool", "call_id": tc.call_id, "name": tc.name, "content": "x=1"},
            ]
            p.complete(model="gemini-4-hydrogen", system_prompt="s", messages=history, tools=[])
            assistant = [m for m in sent[1][2]["messages"] if m["role"] == "assistant"][0]
            self.assertEqual(assistant["reasoning_details"], rd)
            self.assertNotIn("thought_signature", json.dumps(sent[1][2]))

    def test_rate_fallback_for_bare_and_prefixed_ids(self):
        direct = calculate_actual_cost_usd("gemini", "gemini-4-hydrogen", 1000, 100)
        self.assertIsNotNone(direct)
        self.assertEqual(calculate_actual_cost_usd("openrouter", "gemini-4-hydrogen", 1000, 100), direct)
        self.assertEqual(calculate_actual_cost_usd("openrouter", "google/gemini-4-hydrogen", 1000, 100), direct)


if __name__ == "__main__":
    unittest.main()
