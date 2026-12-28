"""Gemini adapter contract tests. All provider responses are local fixtures."""
import io
import json
from urllib.error import HTTPError

import pytest
from pydantic import BaseModel

from app import llm as adapter


class Answer(BaseModel):
    answer: str


def response(text='{"answer":"yes"}'):
    return io.BytesIO(json.dumps({
        "candidates": [{"content": {"parts": [{"text": text}]}}],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20, "thoughtsTokenCount": 5},
    }).encode())


def test_gemini_structured_request_and_usage(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = []

    def fetch(request, timeout):
        calls.append((request, timeout))
        return response()

    monkeypatch.setattr(adapter, "urlopen", fetch)
    spend = adapter.Spend("test", 2.5, str(tmp_path / "spend.json"))
    client = adapter.LLM(spend)
    assert client.available
    assert client.call("chat", "instructions", "hello", Answer, image="data:image/png;base64,aGVsbG8=").answer == "yes"
    request, timeout = calls[0]
    body = json.loads(request.data)
    assert request.get_header("X-goog-api-key") == "test-key"
    assert body["systemInstruction"]["parts"][0]["text"] == "instructions"
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert body["generationConfig"]["responseJsonSchema"] == Answer.model_json_schema()
    assert body["contents"][0]["parts"][1]["inlineData"] == {"mimeType": "image/png", "data": "aGVsbG8="}
    assert timeout > 0 and spend.total > 0
    assert spend.calls[0]["out"] == 25


def test_no_key_and_malformed_output(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    spend = adapter.Spend("test", 2.5, str(tmp_path / "spend.json"))
    assert not adapter.LLM(spend).available
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = []
    monkeypatch.setattr(adapter, "urlopen", lambda *a, **k: (calls.append(1), response("invalid"))[1])
    with pytest.raises(adapter.LLMError, match="muddled"):
        adapter.LLM(spend).call("chat", "instructions", "hello", Answer)
    assert len(calls) == 2


def test_provider_rate_limit_is_friendly(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def limited(request, timeout):
        raise HTTPError(request.full_url, 429, "rate limited", {}, None)

    monkeypatch.setattr(adapter, "urlopen", limited)
    client = adapter.LLM(adapter.Spend("test", 2.5, str(tmp_path / "spend.json")))
    with pytest.raises(adapter.LLMError, match="minute"):
        client.call("chat", "instructions", "hello", Answer)
