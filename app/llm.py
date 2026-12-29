"""Gemini REST adapter for structured teaching roles and estimated spending."""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from pydantic import BaseModel, ValidationError

from .spend_storage import LedgerError, PostgresLedger, USAGE_DAYS, USAGE_KEY

log = logging.getLogger("gotit")

DEFAULT_MODEL = "gemini-3.5-flash-lite"
MODEL = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", MODEL)
# Paid-tier text/image input and output (including thinking), USD per million tokens.
PRICES = {DEFAULT_MODEL: (0.30, 0.03, 2.50)}

# Role -> maximum output tokens and request timeout in seconds.
ROLES = {
    "examiner": (24000, 150), "rewriter": (16000, 120), "solver": (16000, 120),
    "compare": (8000, 90), "updater": (4000, 45), "chat": (3000, 45), "teaching_turn": (5000, 45),
    "taker": (16000, 120), "marker": (16000, 120),
    "revision": (6000, 90),
    "learner_check": (5000, 90),
    "study_guide": (4500, 90),
    "belief_repair": (2000, 90), "belief_repair_mark": (1500, 90),
    "outcome_draft": (6000, 90), "outcome_verify": (2500, 90),
}
TRANSIENT_HTTP = {500, 502, 503, 504}


class LLMError(Exception):
    """Carries a message that is safe to show to the user."""


class BudgetExceeded(LLMError):
    pass


class Spend:
    """Estimated paid-tier cost per purpose, saved locally or in PostgreSQL."""

    lock = threading.RLock()

    def __init__(self, purpose: str, limit: float, path: str = ".spend.json"):
        self.purpose, self.limit, self.path = purpose, limit, Path(path)
        dsn = os.getenv("LEARNER_DATABASE_URL", "")
        self.ledger = PostgresLedger(dsn, self.path) if dsn else None
        self.calls: deque[dict] = deque(maxlen=1000)

    @staticmethod
    def _shared(operation, *args):
        try:
            return operation(*args)
        except LedgerError as exc:
            raise LLMError("Model usage accounting is temporarily unavailable. Please try again later.") from exc

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text())
        except FileNotFoundError:
            return {}

    @property
    def total(self) -> float:
        if self.ledger:
            return self._shared(self.ledger.total, self.purpose)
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
        today = datetime.now(timezone.utc).date()
        if self.ledger:
            self._shared(self.ledger.add, today, self.purpose, role, model,
                         (1, incoming, cached, outgoing, cost))
        else:
            self._add_file(today, role, model, incoming, cached, outgoing, cost)
        with self.lock:
            self.calls.append({"role": role, "model": model, "in": incoming, "cached": cached,
                               "out": outgoing, "usd": round(cost, 6)})

    def _add_file(self, today, role, model, incoming, cached, outgoing, cost):
        with self.lock:
            data = self._load()
            data[self.purpose] = data.get(self.purpose, 0.0) + cost
            # Keep only aggregate usage. Prompts, drawings and profile IDs never
            # enter this ledger. Older ledgers retain their cumulative spend.
            cutoff = (today - timedelta(days=USAGE_DAYS - 1)).isoformat()
            history = data.setdefault(USAGE_KEY, {})
            for day in list(history):
                if day < cutoff:
                    del history[day]
            day = history.setdefault(today.isoformat(), {})
            purpose = day.setdefault(self.purpose, {})
            roles = purpose.setdefault(role, {})
            totals = roles.setdefault(model, {"responses": 0, "input_tokens": 0, "cached_tokens": 0,
                                               "output_tokens": 0, "estimated_usd": 0.0})
            totals["responses"] += 1
            totals["input_tokens"] += incoming
            totals["cached_tokens"] += cached
            totals["output_tokens"] += outgoing
            totals["estimated_usd"] += cost
            fresh = self.path.with_suffix(".tmp")
            fresh.write_text(json.dumps(data))
            os.replace(fresh, self.path)


class LLM:
    def __init__(self, spend: Spend):
        self.spend = spend
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()

    @property
    def available(self) -> bool:
        try:
            return bool(self.api_key) and not self.spend.exhausted()
        except LLMError:
            return False

    def _open(self, request: Request, timeout: int, role: str):
        """Retry temporary provider failures with a short, bounded backoff."""
        attempts = 1 if role in ("learner_check", "study_guide", "outcome_draft", "outcome_verify", "belief_repair", "belief_repair_mark") else 3
        for attempt in range(attempts):
            if attempt and self.spend.exhausted():
                raise BudgetExceeded("Live teaching has reached its spending limit.")
            try:
                return urlopen(request, timeout=timeout)
            except HTTPError as e:
                if e.code not in TRANSIENT_HTTP or attempt == attempts - 1:
                    raise
                log.warning("%s: Gemini HTTP %s, retry %d", role, e.code, attempt + 1)
                if e.fp:
                    e.close()
                time.sleep(attempt + 1)

    def call(self, role: str, instructions: str, content: str, schema: type[BaseModel], image: str | None = None):
        if not self.api_key:
            raise LLMError("Live teaching isn't configured here.")
        if self.spend.exhausted():
            raise BudgetExceeded("Live teaching has reached its spending limit.")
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
        for attempt in ((1,) if role in ("learner_check", "study_guide", "outcome_draft", "outcome_verify", "belief_repair", "belief_repair_mark") else (1, 2)):
            try:
                with self._open(request, timeout, role) as response:
                    result = json.load(response)
            except HTTPError as e:
                if e.code == 429:
                    raise LLMError("Lots of people are teaching right now. Please try again in a minute.") from e
                log.warning("%s: Gemini returned HTTP %s", role, e.code)
                if e.code in TRANSIENT_HTTP:
                    raise LLMError("The AI service is temporarily unavailable. Please try again in a moment.") from e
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
                    raise BudgetExceeded("Live teaching has reached its spending limit.")
        raise LLMError("I got a muddled answer from the AI service. Please try again.")
