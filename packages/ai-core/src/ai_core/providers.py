"""Provider-independent LLM adapter interfaces and REST clients for Gemini, Claude, and OpenAI."""

from __future__ import annotations

import enum
import json
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


class AIProviderName(enum.StrEnum):
    """Supported external LLM providers plus local no-egress mode."""

    GEMINI = "GEMINI"
    CLAUDE = "CLAUDE"
    OPENAI = "OPENAI"
    LOCAL_EXTRACTIVE = "LOCAL_EXTRACTIVE"


DEFAULT_MODELS: dict[str, str] = {
    AIProviderName.GEMINI.value: "gemini-2.0-flash",
    AIProviderName.CLAUDE.value: "claude-3-5-sonnet-latest",
    AIProviderName.OPENAI.value: "gpt-4o-mini",
    AIProviderName.LOCAL_EXTRACTIVE.value: "codemind-grounded-rag-v1",
}


class ProviderError(RuntimeError):
    """Raised when an external LLM provider call fails or returns unusable payloads."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(slots=True)
class LLMResponse:
    """Normalized LLM response including token telemetry and structured citations."""

    content: str
    citations_raw: list[dict[str, Any]] = field(default_factory=list)
    provider: str = AIProviderName.LOCAL_EXTRACTIVE.value
    model: str = DEFAULT_MODELS[AIProviderName.LOCAL_EXTRACTIVE.value]
    prompt_tokens: int = 0
    completion_tokens: int = 0
    egress_used: bool = False


class LLMProviderAdapter(ABC):
    """Abstract adapter decoupling orchestration from external LLM SDKs/HTTP details."""

    provider_name: str
    model_name: str

    @abstractmethod
    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Execute a completion request returning structured text, citations, and usage."""


def _parse_structured_llm_output(raw_text: str) -> tuple[str, list[dict[str, Any]]]:
    """Parse JSON `{answer, citations}` responses cleanly with text fallback."""
    cleaned = raw_text.strip()
    fence_match = _JSON_BLOCK_RE.search(cleaned)
    candidate = fence_match.group(1) if fence_match else cleaned
    try:
        parsed = json.loads(candidate)
    except ValueError:
        return cleaned, []

    if not isinstance(parsed, dict):
        return cleaned, []

    answer = str(parsed.get("answer") or parsed.get("response") or cleaned).strip()
    raw_cites = parsed.get("citations") or []
    citations = [c for c in raw_cites if isinstance(c, dict)] if isinstance(raw_cites, list) else []
    return answer, citations


def validate_model_name(model_name: str, provider_name: str) -> str:
    """Strictly validate an LLM model identifier against an alphanumeric allowlist."""
    cleaned = model_name.strip()
    if not cleaned or ".." in cleaned or not _MODEL_NAME_RE.match(cleaned):
        raise ProviderError(
            "AI_INVALID_MODEL",
            f"Invalid model identifier configured for provider {provider_name}.",
        )
    return cleaned


def _compute_retry_delay(
    response: httpx.Response | None,
    attempt: int,
    backoff_base_seconds: float,
) -> float:
    if backoff_base_seconds <= 0:
        return 0.0
    if response is not None:
        raw_retry_after = response.headers.get("retry-after", "").strip()
        if raw_retry_after.isdigit():
            return min(float(raw_retry_after), 5.0)
    return float(min(backoff_base_seconds * (2**attempt), 5.0))


def _post_json_with_retry(
    *,
    client: httpx.Client | None,
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout: float,
    provider_label: str,
    max_retries: int = 2,
    backoff_base_seconds: float = 0.25,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Execute a JSON POST with transient HTTP 429/5xx and transport retry handling."""
    total_attempts = max(1, max_retries + 1)
    for attempt in range(total_attempts):
        resp: httpx.Response | None = None
        try:
            if client is not None:
                resp = client.post(url, json=payload, headers=headers, timeout=timeout)
            else:
                with httpx.Client(timeout=timeout) as owned:
                    resp = owned.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            if attempt + 1 < total_attempts:
                delay = _compute_retry_delay(None, attempt, backoff_base_seconds)
                if delay > 0:
                    sleep_fn(delay)
                continue
            raise ProviderError(
                "AI_PROVIDER_UNREACHABLE",
                f"{provider_label} request failed after {total_attempts} attempt(s): {exc}",
            ) from exc

        if resp.status_code in _RETRYABLE_STATUS_CODES and attempt + 1 < total_attempts:
            delay = _compute_retry_delay(resp, attempt, backoff_base_seconds)
            if delay > 0:
                sleep_fn(delay)
            continue

        if resp.status_code in {401, 403}:
            raise ProviderError(
                "AI_AUTH_ERROR",
                f"{provider_label} rejected API credentials (HTTP {resp.status_code}).",
            )
        if resp.status_code == 429:
            raise ProviderError(
                "AI_RATE_LIMITED",
                f"{provider_label} rate limit exceeded (HTTP 429).",
            )
        if resp.status_code >= 400:
            raise ProviderError(
                "AI_PROVIDER_ERROR",
                f"{provider_label} returned HTTP {resp.status_code}.",
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise ProviderError(
                "AI_PROVIDER_ERROR",
                f"{provider_label} returned invalid JSON payload.",
            ) from exc
        if not isinstance(data, dict):
            raise ProviderError(
                "AI_PROVIDER_ERROR",
                f"{provider_label} returned unexpected JSON structure.",
            )
        return data

    raise ProviderError("AI_PROVIDER_UNREACHABLE", f"{provider_label} request exhausted retries.")


class GeminiProvider(LLMProviderAdapter):
    """Google Gemini GenerateContent REST adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str | None = None,
        client: httpx.Client | None = None,
        timeout: float = 45.0,
        max_retries: int = 2,
        backoff_base_seconds: float = 0.25,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.provider_name = AIProviderName.GEMINI.value
        self.model_name = validate_model_name(
            model_name or DEFAULT_MODELS[self.provider_name], self.provider_name
        )
        self._api_key = api_key
        self._client = client
        self._timeout = timeout
        self._max_retries = max_retries
        self._backoff_base_seconds = backoff_base_seconds
        self._sleep_fn = sleep_fn

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self._api_key.strip():
            raise ProviderError("AI_KEY_MISSING", "Gemini API key is not configured.")

        safe_model = validate_model_name(self.model_name, self.provider_name)
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{safe_model}:generateContent"
        )
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }
        headers = {"Content-Type": "application/json", "x-goog-api-key": self._api_key}
        data = _post_json_with_retry(
            client=self._client,
            url=url,
            payload=payload,
            headers=headers,
            timeout=self._timeout,
            provider_label="Gemini",
            max_retries=self._max_retries,
            backoff_base_seconds=self._backoff_base_seconds,
            sleep_fn=self._sleep_fn,
        )
        candidates = data.get("candidates") or []
        parts = (
            ((candidates[0].get("content") or {}).get("parts") or [])
            if candidates and isinstance(candidates[0], dict)
            else []
        )
        text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
        answer, citations = _parse_structured_llm_output(text)
        usage = data.get("usageMetadata") or {}
        return LLMResponse(
            content=answer or "No response content returned by Gemini.",
            citations_raw=citations,
            provider=self.provider_name,
            model=safe_model,
            prompt_tokens=int(usage.get("promptTokenCount") or 0),
            completion_tokens=int(usage.get("candidatesTokenCount") or 0),
            egress_used=True,
        )


class ClaudeProvider(LLMProviderAdapter):
    """Anthropic Claude Messages REST adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str | None = None,
        client: httpx.Client | None = None,
        timeout: float = 45.0,
        max_retries: int = 2,
        backoff_base_seconds: float = 0.25,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.provider_name = AIProviderName.CLAUDE.value
        self.model_name = validate_model_name(
            model_name or DEFAULT_MODELS[self.provider_name], self.provider_name
        )
        self._api_key = api_key
        self._client = client
        self._timeout = timeout
        self._max_retries = max_retries
        self._backoff_base_seconds = backoff_base_seconds
        self._sleep_fn = sleep_fn

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self._api_key.strip():
            raise ProviderError("AI_KEY_MISSING", "Anthropic Claude API key is not configured.")

        safe_model = validate_model_name(self.model_name, self.provider_name)
        url = "https://api.anthropic.com/v1/messages"
        payload: dict[str, Any] = {
            "model": safe_model,
            "max_tokens": 1200,
            "temperature": 0.1,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
        }
        data = _post_json_with_retry(
            client=self._client,
            url=url,
            payload=payload,
            headers=headers,
            timeout=self._timeout,
            provider_label="Claude",
            max_retries=self._max_retries,
            backoff_base_seconds=self._backoff_base_seconds,
            sleep_fn=self._sleep_fn,
        )
        blocks = data.get("content") or []
        text = "".join(
            str(b.get("text", ""))
            for b in blocks
            if isinstance(b, dict) and b.get("type") == "text"
        )
        answer, citations = _parse_structured_llm_output(text)
        usage = data.get("usage") or {}
        return LLMResponse(
            content=answer or "No response content returned by Claude.",
            citations_raw=citations,
            provider=self.provider_name,
            model=safe_model,
            prompt_tokens=int(usage.get("input_tokens") or 0),
            completion_tokens=int(usage.get("output_tokens") or 0),
            egress_used=True,
        )


class OpenAIProvider(LLMProviderAdapter):
    """OpenAI Chat Completions REST adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str | None = None,
        client: httpx.Client | None = None,
        timeout: float = 45.0,
        max_retries: int = 2,
        backoff_base_seconds: float = 0.25,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.provider_name = AIProviderName.OPENAI.value
        self.model_name = validate_model_name(
            model_name or DEFAULT_MODELS[self.provider_name], self.provider_name
        )
        self._api_key = api_key
        self._client = client
        self._timeout = timeout
        self._max_retries = max_retries
        self._backoff_base_seconds = backoff_base_seconds
        self._sleep_fn = sleep_fn

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self._api_key.strip():
            raise ProviderError("AI_KEY_MISSING", "OpenAI API key is not configured.")

        safe_model = validate_model_name(self.model_name, self.provider_name)
        url = "https://api.openai.com/v1/chat/completions"
        payload: dict[str, Any] = {
            "model": safe_model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        data = _post_json_with_retry(
            client=self._client,
            url=url,
            payload=payload,
            headers=headers,
            timeout=self._timeout,
            provider_label="OpenAI",
            max_retries=self._max_retries,
            backoff_base_seconds=self._backoff_base_seconds,
            sleep_fn=self._sleep_fn,
        )
        choices = data.get("choices") or []
        text = ""
        if choices and isinstance(choices[0], dict):
            message = choices[0].get("message") or {}
            if isinstance(message, dict):
                text = str(message.get("content") or "")
        answer, citations = _parse_structured_llm_output(text)
        usage = data.get("usage") or {}
        return LLMResponse(
            content=answer or "No response content returned by OpenAI.",
            citations_raw=citations,
            provider=self.provider_name,
            model=safe_model,
            prompt_tokens=int(usage.get("prompt_tokens") or 0),
            completion_tokens=int(usage.get("completion_tokens") or 0),
            egress_used=True,
        )


def build_provider_adapter(
    *,
    provider: str,
    api_key: str | None,
    model_name: str | None = None,
    client: httpx.Client | None = None,
    max_retries: int = 2,
) -> LLMProviderAdapter | None:
    """Instantiate a configured external provider adapter when key and provider are valid."""
    normalized = provider.strip().upper()
    cleaned_key = (api_key or "").strip()
    if not cleaned_key:
        return None
    if normalized == AIProviderName.GEMINI.value:
        return GeminiProvider(
            api_key=cleaned_key,
            model_name=model_name,
            client=client,
            max_retries=max_retries,
        )
    if normalized == AIProviderName.CLAUDE.value:
        return ClaudeProvider(
            api_key=cleaned_key,
            model_name=model_name,
            client=client,
            max_retries=max_retries,
        )
    if normalized == AIProviderName.OPENAI.value:
        return OpenAIProvider(
            api_key=cleaned_key,
            model_name=model_name,
            client=client,
            max_retries=max_retries,
        )
    return None
