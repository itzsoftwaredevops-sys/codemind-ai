"""Provider-independent LLM adapter interfaces and REST clients for Gemini, Claude, and OpenAI."""

from __future__ import annotations

import enum
import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import httpx

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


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


class GeminiProvider(LLMProviderAdapter):
    """Google Gemini GenerateContent REST adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str | None = None,
        client: httpx.Client | None = None,
        timeout: float = 45.0,
    ) -> None:
        self.provider_name = AIProviderName.GEMINI.value
        self.model_name = model_name or DEFAULT_MODELS[self.provider_name]
        self._api_key = api_key
        self._client = client
        self._timeout = timeout

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self._api_key.strip():
            raise ProviderError("AI_KEY_MISSING", "Gemini API key is not configured.")

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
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
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as owned:
                    resp = owned.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ProviderError("AI_PROVIDER_UNREACHABLE", f"Gemini request failed: {exc}") from exc

        if resp.status_code >= 400:
            raise ProviderError(
                "AI_PROVIDER_ERROR",
                f"Gemini returned HTTP {resp.status_code}.",
            )

        data = resp.json()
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
            model=self.model_name,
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
    ) -> None:
        self.provider_name = AIProviderName.CLAUDE.value
        self.model_name = model_name or DEFAULT_MODELS[self.provider_name]
        self._api_key = api_key
        self._client = client
        self._timeout = timeout

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self._api_key.strip():
            raise ProviderError("AI_KEY_MISSING", "Anthropic Claude API key is not configured.")

        url = "https://api.anthropic.com/v1/messages"
        payload: dict[str, Any] = {
            "model": self.model_name,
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
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as owned:
                    resp = owned.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ProviderError("AI_PROVIDER_UNREACHABLE", f"Claude request failed: {exc}") from exc

        if resp.status_code >= 400:
            raise ProviderError(
                "AI_PROVIDER_ERROR",
                f"Claude returned HTTP {resp.status_code}.",
            )

        data = resp.json()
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
            model=self.model_name,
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
    ) -> None:
        self.provider_name = AIProviderName.OPENAI.value
        self.model_name = model_name or DEFAULT_MODELS[self.provider_name]
        self._api_key = api_key
        self._client = client
        self._timeout = timeout

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        if not self._api_key.strip():
            raise ProviderError("AI_KEY_MISSING", "OpenAI API key is not configured.")

        url = "https://api.openai.com/v1/chat/completions"
        payload: dict[str, Any] = {
            "model": self.model_name,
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
        try:
            if self._client is not None:
                resp = self._client.post(url, json=payload, headers=headers, timeout=self._timeout)
            else:
                with httpx.Client(timeout=self._timeout) as owned:
                    resp = owned.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise ProviderError("AI_PROVIDER_UNREACHABLE", f"OpenAI request failed: {exc}") from exc

        if resp.status_code >= 400:
            raise ProviderError(
                "AI_PROVIDER_ERROR",
                f"OpenAI returned HTTP {resp.status_code}.",
            )

        data = resp.json()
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
            model=self.model_name,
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
) -> LLMProviderAdapter | None:
    """Instantiate a configured external provider adapter when key and provider are valid."""
    normalized = provider.strip().upper()
    cleaned_key = (api_key or "").strip()
    if not cleaned_key:
        return None
    if normalized == AIProviderName.GEMINI.value:
        return GeminiProvider(api_key=cleaned_key, model_name=model_name, client=client)
    if normalized == AIProviderName.CLAUDE.value:
        return ClaudeProvider(api_key=cleaned_key, model_name=model_name, client=client)
    if normalized == AIProviderName.OPENAI.value:
        return OpenAIProvider(api_key=cleaned_key, model_name=model_name, client=client)
    return None
