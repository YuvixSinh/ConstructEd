"""Gemini REST adapter for structured teaching roles and estimated spending."""
from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from pydantic import BaseModel, ValidationError

log = logging.getLogger("gotit")

DEFAULT_MODEL = "gemini-3.5-flash-lite"
MODEL = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", MODEL)
# Paid-tier text/image input and output (including thinking), USD per million tokens.
PRICES = {DEFAULT_MODEL: (0.30, 0.03, 2.50)}

# Role -> maximum output tokens and request timeout in seconds.
ROLES = {
    "examiner": (12000, 90), "rewriter": (10000, 90), "solver": (8000, 60),
    "compare": (4000, 45), "updater": (4000, 45), "chat": (3000, 45),
    "taker": (8000, 60), "marker": (8000, 60),
}


class LLMError(Exception):
    """Carries a message that is safe to show to the user."""


class BudgetExceeded(LLMError):
    pass


class Spend:
    """Estimated paid-tier cost per purpose, saved locally."""

    lock = threading.RLock()

    def __init__(self, purpose: str, limit: float, path: str = ".spend.json"):
        self.purpose, self.limit, self.path = purpose, limit, Path(path)
        self.calls: list[dict] = []

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text())
        except FileNotFoundError:
            return {}

    @property
    def total(self) -> float:
        with self.lock:
            return self._load().get(self.purpose, 0.0)

    def exhausted(self) -> bool:
        return self.total >= self.limit

    def add(self, role: str, model: str, usage: dict) -> None:
        # Custom models require explicit rates for accurate budget estimates.
        prices = PRICES.get(model)
        if prices is None:
            prices = (float(os.getenv("GEMINI_INPUT_USD_PER_MILLION", "10")),
                      float(os.getenv("GEMINI_CACHED_USD_PER_MILLION", "10")),
                      float(os.getenv("GEMINI_OUTPUT_USD_PER_MILLION", "60")))
        p_in, p_cached, p_out = prices
        incoming = usage.get("promptTokenCount", 0)
        cached = min(incoming, usage.get("cachedContentTokenCount", 0))
        outgoing = usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0)
        cost = ((incoming - cached) * p_in + cached * p_cached + outgoing * p_out) / 1e6
        with self.lock:
            data = self._load()
            data[self.purpose] = data.get(self.purpose, 0.0) + cost
            fresh = self.path.with_suffix(".tmp")
            fresh.write_text(json.dumps(data))
            os.replace(fresh, self.path)
            self.calls.append({"role": role, "model": model, "in": incoming, "cached": cached,
                               "out": outgoing, "usd": round(cost, 6)})


class LLM:
    def __init__(self, spend: Spend):
        self.spend = spend
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()

    @property
    def available(self) -> bool:
        return bool(self.api_key) and not self.spend.exhausted()

    def call(self, role: str, instructions: str, content: str, schema: type[BaseModel], image: str | None = None):
        if not self.api_key:
            raise LLMError("Live mode isn't set up here. Try the demo instead.")
        if self.spend.exhausted():
            raise BudgetExceeded("Live mode has reached its spending limit. Try the demo instead.")
        max_tokens, timeout = ROLES[role]
        model = CHAT_MODEL if role == "chat" else MODEL
        parts = [{"text": content}]
        if image:
            header, data = image.split(",", 1)
            mime = header.removeprefix("data:").removesuffix(";base64")
            parts.append({"inlineData": {"mimeType": mime, "data": data}})
        body = {"systemInstruction": {"parts": [{"text": instructions}]},
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema.model_json_schema(),
                                     "maxOutputTokens": max_tokens}}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{quote(model, safe='')}:generateContent"
        request = Request(url, data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json", "X-goog-api-key": self.api_key})
        for attempt in (1, 2):
            try:
                with urlopen(request, timeout=timeout) as response:
                    result = json.load(response)
            except HTTPError as e:
                if e.code == 429:
                    raise LLMError("Lots of people are teaching right now. Please try again in a minute.") from e
                log.warning("%s: Gemini returned HTTP %s", role, e.code)
                raise LLMError("The AI service had a problem. Please try again.") from e
            except (TimeoutError, URLError) as e:
                raise LLMError("I couldn't reach the AI service in time. Please try again.") from e
            except (ValueError, UnicodeError):
                log.warning("%s: invalid Gemini response (attempt %d)", role, attempt)
                continue
            if result.get("usageMetadata"):
                self.spend.add(role, model, result["usageMetadata"])
            try:
                parts = result["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                return schema.model_validate_json(text)
            except (KeyError, IndexError, TypeError, ValidationError):
                log.warning("%s: unusable Gemini response (attempt %d)", role, attempt)
                if self.spend.exhausted():
                    raise BudgetExceeded("Live mode has reached its spending limit. Try the demo instead.")
        raise LLMError("I got a muddled answer from the AI service. Please try again.")
