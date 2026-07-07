from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from urllib import error, request

from .config import Settings, get_settings

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    pass


def _provider_error_message(exc: error.HTTPError) -> str:
    try:
        raw = exc.read().decode("utf-8", errors="replace")
        payload = json.loads(raw)
        provider_error = payload.get("error", payload)
        if isinstance(provider_error, dict):
            message = provider_error.get("message") or provider_error.get("detail")
            if message:
                return f"HTTP {exc.code}: {message}"
        return f"HTTP {exc.code}: {raw[:240]}"
    except Exception:
        return f"HTTP {exc.code}: {exc.reason}"


@dataclass
class LLMResponse:
    text: str
    model: str
    fallback_used: bool = False


class MockLLMClient:
    def complete_json(self, messages: list[dict], schema_hint: dict | None = None) -> LLMResponse:
        del messages, schema_hint
        payload = {
            "action_type": "skip",
            "target_player_id": None,
            "speech": None,
            "vote_target": None,
            "skill_action": None,
            "confidence": 0.1,
            "public_reason": "mock fallback",
            "private_decision_summary": "No API key or LLM disabled; used deterministic fallback.",
            "evidence_refs": [],
            "risk_assessment": "low",
            "expected_team_benefit": "keeps game running",
        }
        return LLMResponse(text=json.dumps(payload, ensure_ascii=False), model="mock", fallback_used=True)


class DeepSeekClient:
    """Small OpenAI-compatible chat-completions client.

    The API key is read only from the environment. If unavailable or disabled,
    callers should use MockLLMClient/heuristics.
    """

    def __init__(self, settings: Settings | None = None, timeout: int = 60) -> None:
        self.settings = settings or get_settings()
        self.timeout = timeout
        self.mock = MockLLMClient()

    def complete_json(
        self,
        messages: list[dict],
        schema_hint: dict | None = None,
        *,
        timeout: int | None = None,
        retries: int = 1,
    ) -> LLMResponse:
        if not self.settings.use_llm or not self.settings.deepseek_api_key:
            return self.mock.complete_json(messages, schema_hint)

        base_url = self.settings.deepseek_base_url.rstrip("/")
        endpoint = f"{base_url}/chat/completions"
        payload = {
            "model": self.settings.deepseek_model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 600,
            "response_format": {"type": "json_object"},
        }
        if schema_hint:
            payload["metadata"] = {"schema_hint": schema_hint}
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.settings.deepseek_api_key}",
            "Content-Type": "application/json",
        }
        last_error: Exception | None = None
        for attempt in range(max(1, retries + 1)):
            try:
                req = request.Request(endpoint, data=body, headers=headers, method="POST")
                with request.urlopen(req, timeout=timeout or self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                text = data["choices"][0]["message"]["content"]
                return LLMResponse(text=text, model=self.settings.deepseek_model)
            except error.HTTPError as exc:
                last_error = LLMError(_provider_error_message(exc))
                logger.warning("llm_call_failed", extra={"attempt": attempt + 1})
                time.sleep(0.25 * (attempt + 1))
            except (error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
                last_error = exc
                logger.warning("llm_call_failed", extra={"attempt": attempt + 1})
                time.sleep(0.25 * (attempt + 1))
        logger.error("llm_call_exhausted", exc_info=last_error)
        if isinstance(last_error, LLMError):
            raise last_error
        raise LLMError(f"LLM request failed for model {self.settings.deepseek_model}") from last_error
