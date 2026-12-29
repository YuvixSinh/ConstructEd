"""Optional, operator-configured hosted payment link for a paid pilot.

The app records an offer reference only. Payments and refunds are confirmed
manually by the operator using the provider's records.
"""
from __future__ import annotations

import os
import re
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import uuid4

from fastapi import APIRouter, HTTPException

router = APIRouter()


@dataclass(frozen=True)
class OfferConfig:
    cohort: str
    price_pence: int
    description: str
    payment_url: str
    terms_url: str
    support_email: str

    def public(self) -> dict:
        return {"enabled": True, "price_pence": self.price_pence, "currency": "GBP",
                "description": self.description, "terms_url": self.terms_url,
                "support_email": self.support_email, "payment_provider": "Stripe"}

    def checkout_url(self, offer_id: str) -> str:
        parts = urlsplit(self.payment_url)
        query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "client_reference_id"]
        return urlunsplit(parts._replace(query=urlencode([*query, ("client_reference_id", offer_id)])))


def configuration() -> OfferConfig | None:
    """Return no offer unless all operator-provided details are present and valid."""
    env = os.environ
    cohort = env.get("PILOT_COHORT", "").strip()
    description = env.get("PILOT_OFFER_DESCRIPTION", "").strip()
    payment = env.get("PILOT_PAYMENT_LINK", "").strip()
    terms = env.get("PILOT_TERMS_URL", "").strip()
    email = env.get("PILOT_SUPPORT_EMAIL", "").strip()
    price = env.get("PILOT_PRICE_PENCE", "").strip()
    if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", cohort) or not 10 <= len(description) <= 500
            or not re.fullmatch(r"[0-9]{1,8}", price) or not 1 <= int(price) <= 99_999_999
            or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254):
        return None
    try:
        pay, terms_url = urlsplit(payment), urlsplit(terms)
        if (pay.scheme != "https" or pay.netloc != "buy.stripe.com" or not re.fullmatch(r"/[A-Za-z0-9_]+", pay.path)
                or pay.fragment or terms_url.scheme != "https" or not terms_url.hostname
                or terms_url.username or terms_url.password or terms_url.fragment):
            return None
    except ValueError:
        return None
    return OfferConfig(cohort, int(price), description, payment, terms, email)


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pilot_checkout_offers (
            profile_id TEXT NOT NULL, cohort TEXT NOT NULL, price_pence INTEGER NOT NULL,
            offer_id TEXT NOT NULL UNIQUE, PRIMARY KEY(profile_id, cohort, price_pence)
        );
    """)


@router.get("/api/pilot-checkout")
def availability():
    config = configuration()
    return config.public() if config else {"enabled": False}


@router.post("/api/profiles/{profile_id}/pilot-checkout/offer")
def issue_offer(profile_id: str):
    from . import memory
    from .memory_api import _bot_id

    config = configuration()
    if not config:
        raise HTTPException(404, "The paid pilot is not currently available.")
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        _bot_id(db, profile_id)
        row = db.execute("""SELECT offer_id FROM pilot_checkout_offers
            WHERE profile_id=? AND cohort=? AND price_pence=?""",
                         (profile_id, config.cohort, config.price_pence)).fetchone()
        if row:
            offer_id = row["offer_id"]
        else:
            offer_id = str(uuid4())
            today = datetime.now(timezone.utc).date().isoformat()
            db.execute("INSERT INTO pilot_offers (id, cohort, price_pence, offered_on) VALUES (?, ?, ?, ?)",
                       (offer_id, config.cohort, config.price_pence, today))
            db.execute("INSERT INTO pilot_checkout_offers VALUES (?, ?, ?, ?)",
                       (profile_id, config.cohort, config.price_pence, offer_id))
    return {**config.public(), "offer_id": offer_id, "checkout_url": config.checkout_url(offer_id)}
