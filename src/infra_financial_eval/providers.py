from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlparse

from .prompts import ChatMessage


class ProviderError(RuntimeError):
    """Raised when the configured model provider cannot return usable content."""


class ModelProvider(Protocol):
    @property
    def model_name(self) -> str: ...

    def generate(self, messages: Sequence[ChatMessage]) -> str: ...


@dataclass(frozen=True, slots=True)
class OllamaProvider:
    model: str = "qwen2.5:7b-instruct"
    base_url: str = "http://127.0.0.1:11434"
    timeout_seconds: float = 120.0

    def __post_init__(self) -> None:
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("base_url must be an absolute HTTP(S) URL")
        if not self.model.strip():
            raise ValueError("model is required")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")

    @property
    def model_name(self) -> str:
        return self.model

    def generate(self, messages: Sequence[ChatMessage]) -> str:
        payload = {
            "model": self.model,
            "messages": list(messages),
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "seed": 42, "num_predict": 1_800},
        }
        request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
            raise ProviderError("Ollama request failed") from exc
        try:
            content = response_payload["message"]["content"]
        except (KeyError, TypeError) as exc:
            raise ProviderError("Ollama response did not contain message content") from exc
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("Ollama returned empty message content")
        return content


@dataclass(frozen=True, slots=True)
class RecordedProvider:
    response: str
    name: str = "recorded-test-provider"

    @property
    def model_name(self) -> str:
        return self.name

    def generate(self, messages: Sequence[ChatMessage]) -> str:
        if not messages:
            raise ProviderError("at least one message is required")
        return self.response
