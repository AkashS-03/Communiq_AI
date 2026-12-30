"""Pluggable LLM client supporting OpenAI-compatible, Gemini, and Ollama APIs.

No API keys are hardcoded; all credentials come from ``LLMConfig`` (loaded
from environment variables via ``LLMConfig.from_env()``).
"""

from __future__ import annotations

from typing import Protocol

import requests

from ai_engine.config import LLMConfig
from ai_engine.exceptions import ConfigurationError, LLMServiceError


class LLMClient(Protocol):
    """Protocol implemented by all chat-completion backends."""

    provider: str
    model: str

    def generate(self, messages: list[dict[str, str]]) -> str:
        """Generate an assistant response given OpenAI-style chat messages."""


class OpenAICompatibleLLMClient:
    """Client for OpenAI Chat Completions (and compatible APIs)."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.provider = config.provider
        self.model = config.model

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.config.api_key:
            raise ConfigurationError(
                "LLM_API_KEY or OPENAI_API_KEY is required when LLM_PROVIDER=openai."
            )
        base_url = (self.config.base_url or "https://api.openai.com/v1").rstrip("/")
        url = f"{base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        try:
            resp = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=self.config.request_timeout_seconds,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return str(content).strip()
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            raise LLMServiceError(f"OpenAI-compatible LLM request failed: {exc}") from exc


class GeminiLLMClient:
    """Client for Google Gemini REST ``generateContent`` endpoint."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.provider = "gemini"
        self.model = config.model

    def generate(self, messages: list[dict[str, str]]) -> str:
        if not self.config.api_key:
            raise ConfigurationError(
                "LLM_API_KEY or GEMINI_API_KEY is required when LLM_PROVIDER=gemini."
            )
        base_url = (
            self.config.base_url or "https://generativelanguage.googleapis.com/v1beta"
        ).rstrip("/")
        url = f"{base_url}/models/{self.config.model}:generateContent"
        params = {"key": self.config.api_key}

        system_texts: list[str] = []
        contents: list[dict[str, object]] = []
        for msg in messages:
            role = msg.get("role", "user")
            text = msg.get("content", "")
            if role == "system":
                system_texts.append(text)
            else:
                gemini_role = "model" if role == "assistant" else "user"
                contents.append({"role": gemini_role, "parts": [{"text": text}]})

        payload: dict[str, object] = {
            "contents": contents,
            "generationConfig": {
                "temperature": self.config.temperature,
                "maxOutputTokens": self.config.max_tokens,
            },
        }
        if system_texts:
            payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_texts)}]}

        try:
            resp = requests.post(
                url,
                params=params,
                json=payload,
                timeout=self.config.request_timeout_seconds,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return str(text).strip()
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            raise LLMServiceError(f"Gemini LLM request failed: {exc}") from exc


class OllamaLLMClient:
    """Client for a self-hosted Ollama container (e.g., inside Docker Compose)."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.provider = "ollama"
        self.model = config.model

    def generate(self, messages: list[dict[str, str]]) -> str:
        base_url = (self.config.base_url or "http://localhost:11434").rstrip("/")
        url = f"{base_url}/api/chat"
        payload = {
            "model": self.config.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": self.config.temperature},
        }
        try:
            resp = requests.post(
                url,
                json=payload,
                timeout=self.config.request_timeout_seconds,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["message"]["content"]
            return str(content).strip()
        except (requests.RequestException, KeyError, ValueError) as exc:
            raise LLMServiceError(f"Ollama LLM request failed: {exc}") from exc


def build_llm_client(config: LLMConfig) -> LLMClient | None:
    """Build an LLM client from ``LLMConfig``, or return ``None`` for fallback mode."""
    provider = config.provider.lower()
    if provider == "fallback":
        return None
    if provider == "openai":
        return OpenAICompatibleLLMClient(config)
    if provider == "gemini":
        return GeminiLLMClient(config)
    if provider == "ollama":
        return OllamaLLMClient(config)
    raise ConfigurationError(
        f"Unsupported LLM_PROVIDER '{config.provider}'. "
        "Supported values: fallback, openai, gemini, ollama."
    )

