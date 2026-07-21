from __future__ import annotations

import json
import urllib.error

import pytest

from infra_financial_eval.providers import OllamaProvider, ProviderError


class _Response:
    def __init__(self, payload: object) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def read(self) -> bytes:
        return self._body


def test_ollama_provider_returns_content(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, object] = {}

    def fake_urlopen(request: object, timeout: float) -> _Response:
        captured["request"] = request
        captured["timeout"] = timeout
        return _Response({"message": {"content": '{"ok": true}'}})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider = OllamaProvider(timeout_seconds=7)
    result = provider.generate([{"role": "user", "content": "extract"}])

    assert result == '{"ok": true}'
    assert captured["timeout"] == 7


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": {}},
        {"message": {"content": ""}},
        {"message": {"content": 123}},
    ],
)
def test_ollama_provider_rejects_missing_or_empty_content(
    monkeypatch: pytest.MonkeyPatch,
    payload: object,
) -> None:
    monkeypatch.setattr("urllib.request.urlopen", lambda *_args, **_kwargs: _Response(payload))
    with pytest.raises(ProviderError, match="content"):
        OllamaProvider().generate([{"role": "user", "content": "extract"}])


def test_ollama_provider_wraps_transport_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: object, **_kwargs: object) -> object:
        raise urllib.error.URLError("offline")

    monkeypatch.setattr("urllib.request.urlopen", fail)
    with pytest.raises(ProviderError, match="request failed"):
        OllamaProvider().generate([{"role": "user", "content": "extract"}])


def test_ollama_provider_wraps_invalid_response_json(monkeypatch: pytest.MonkeyPatch) -> None:
    class InvalidResponse(_Response):
        def __init__(self) -> None:
            self._body = b"not-json"

    monkeypatch.setattr("urllib.request.urlopen", lambda *_args, **_kwargs: InvalidResponse())
    with pytest.raises(ProviderError, match="request failed"):
        OllamaProvider().generate([{"role": "user", "content": "extract"}])
