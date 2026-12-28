"""The only file that talks to the AI model. Tracks cost and turns failures into friendly errors."""
from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path

import openai
from pydantic import BaseModel, ValidationError

log = logging.getLogger("gotit")

TERRA, LUNA = "gpt-6.1-terra", "gpt-6-luna"
MAIN_MODEL = os.getenv("MAIN_MODEL", TERRA)
CHAT_MODEL = os.getenv("CHAT_MODEL", LUNA)

# USD per 1M tokens: input, cached input, output (OpenAI pricing page, 28 Dec 2026)
PRICES = {TERRA: (1.00, 0.05, 5.00), LUNA: (0.10, 0.01, 0.50), "gpt-5.4-mini": (0.75, 0.075, 4.50)}

# role -> (model, reasoning effort, max output tokens, timeout seconds)
ROLES = {
    "examiner": (MAIN_MODEL, "medium", 12000, 90),
    "rewriter": (MAIN_MODEL, "medium", 10000, 90),
    "solver": (MAIN_MODEL, "medium", 8000, 60),
    "compare": (MAIN_MODEL, "low", 4000, 45),
    "updater": (MAIN_MODEL, "low", 4000, 45),
    "chat": (CHAT_MODEL, "low", 3000, 45),
    "taker": (MAIN_MODEL, "low", 8000, 60),
    "marker": (MAIN_MODEL, "low", 8000, 60),
}


class LLMError(Exception):
    """Carries a message that is safe to show to the user."""


class BudgetExceeded(LLMError):
    pass


class Spend:
    """Running cost per purpose (dev, test, live), saved to a small local file."""

    lock = threading.RLock()  # shared by every tracker, because they share one file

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

    def add(self, role: str, model: str, usage) -> None:
        # Unknown models are charged at the highest listed price, so the cap stays safe.
        p_in, p_cached, p_out = PRICES.get(model, (1.00, 0.10, 5.00))
        cached = usage.input_tokens_details.cached_tokens if usage.input_tokens_details else 0
        cost = ((usage.input_tokens - cached) * p_in + cached * p_cached + usage.output_tokens * p_out) / 1e6
        with self.lock:
            data = self._load()
            data[self.purpose] = data.get(self.purpose, 0.0) + cost
            fresh = self.path.with_suffix(".tmp")
            fresh.write_text(json.dumps(data))
            os.replace(fresh, self.path)  # swap in one step, so the file is never half-written
            self.calls.append({"role": role, "model": model, "in": usage.input_tokens, "cached": cached,
                               "out": usage.output_tokens, "usd": round(cost, 6)})


class LLM:
    def __init__(self, spend: Spend):
        self.spend = spend
        self.client = openai.OpenAI(max_retries=2) if os.getenv("OPENAI_API_KEY") else None

    @property
    def available(self) -> bool:
        return self.client is not None and not self.spend.exhausted()

    def call(self, role: str, instructions: str, content: str, schema: type[BaseModel], image: str | None = None):
        if self.client is None:
            raise LLMError("Live mode isn't set up here. Try the demo instead.")
        if self.spend.exhausted():
            raise BudgetExceeded("Live mode has reached its spending limit. Try the demo instead.")
        model, effort, max_tokens, timeout = ROLES[role]
        parts: list[dict] = [{"type": "input_text", "text": content}]
        if image:
            parts.append({"type": "input_image", "image_url": image, "detail": "high"})
        for attempt in (1, 2):
            try:
                r = self.client.with_options(timeout=timeout).responses.parse(
                    model=model, instructions=instructions, input=[{"role": "user", "content": parts}],
                    text_format=schema, reasoning={"effort": effort}, max_output_tokens=max_tokens, store=False,
                )
            except ValidationError:
                log.warning("%s: output did not match the schema (attempt %d)", role, attempt)
                continue
            except openai.RateLimitError as e:
                if getattr(e, "code", None) == "insufficient_quota":
                    raise BudgetExceeded("Live mode has run out of credit. Try the demo instead.") from e
                raise LLMError("Lots of people are teaching right now. Please try again in a minute.") from e
            except openai.APITimeoutError as e:
                raise LLMError("That took too long. Please try again.") from e
            except openai.APIConnectionError as e:
                raise LLMError("I couldn't reach the AI service. Please try again.") from e
            except openai.APIStatusError as e:
                log.error("%s: API status %s code %s", role, e.status_code, getattr(e, "code", None))
                raise LLMError("The AI service had a problem. Please try again.") from e
            if r.usage:
                self.spend.add(role, model, r.usage)
            if r.status == "completed" and r.output_parsed is not None:
                return r.output_parsed
            log.warning("%s: unusable response, status=%s (attempt %d)", role, r.status, attempt)
        raise LLMError("I got a muddled answer from the AI service. Please try again.")
