"""Hosted pilot offers are optional, repeatable and do not record payments."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app import main, memory, pilot_checkout, pilot_offers
from tests.test_postgres_storage import postgres, postgres_url


@pytest.fixture
def configured(monkeypatch):
    values = {"PILOT_COHORT": "alevel-pilot", "PILOT_PRICE_PENCE": "400",
              "PILOT_OFFER_DESCRIPTION": "One month of guided pilot participation.",
              "PILOT_PAYMENT_LINK": "https://buy.stripe.com/test_example?utm_source=getit",
              "PILOT_TERMS_URL": "https://example.org/pilot-terms", "PILOT_SUPPORT_EMAIL": "help@example.org"}
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return values


def test_configuration_requires_complete_valid_details(configured, monkeypatch):
    assert pilot_checkout.configuration().price_pence == 400
    for key, invalid in (("PILOT_PRICE_PENCE", "0"), ("PILOT_COHORT", "Personal Label"),
                         ("PILOT_PAYMENT_LINK", "https://example.org/checkout"),
                         ("PILOT_TERMS_URL", "http://example.org"), ("PILOT_SUPPORT_EMAIL", "invalid"),
                         ("PILOT_OFFER_DESCRIPTION", "")):
        monkeypatch.setenv(key, invalid)
        assert pilot_checkout.configuration() is None
        monkeypatch.setenv(key, configured[key])


def check_offer():
    profile, other = str(uuid4()), str(uuid4())
    memory.ensure_bot(profile)
    memory.ensure_bot(other)
    path = f"/api/profiles/{profile}/pilot-checkout/offer"
    with TestClient(main.app) as client, ThreadPoolExecutor(max_workers=4) as pool:
        assert client.get("/api/pilot-checkout").json()["price_pence"] == 400
        offers = list(pool.map(lambda _: client.post(path).json(), range(4)))
        assert len({offer["offer_id"] for offer in offers}) == 1
        first = offers[0]
        query = parse_qs(urlsplit(first["checkout_url"]).query)
        assert query == {"utm_source": ["getit"], "client_reference_id": [first["offer_id"]]}
        second = client.post(f"/api/profiles/{other}/pilot-checkout/offer").json()
        assert second["offer_id"] != first["offer_id"]
        assert client.get(f"/api/profiles/{profile}/data").json()["memory"]["pilot_checkout_offers"][0]["offer_id"] == first["offer_id"]
        assert client.post(f"/api/profiles/{profile}/data/delete", json={"confirm": True}).json() == {"ok": True}
        assert client.post(path).status_code == 410
    with closing(memory.connect()) as db:
        assert not db.execute("SELECT 1 FROM pilot_checkout_offers WHERE profile_id=?", (profile,)).fetchone()
        assert db.execute("SELECT 1 FROM pilot_offers WHERE id=?", (first["offer_id"],)).fetchone()
    today = datetime.now(timezone.utc).date()
    pilot_offers.purchase(first["offer_id"], 400, today)
    pilot_offers.refund(first["offer_id"], 100, today)
    assert pilot_offers.report()[0]["net_pence"] == 300


def test_checkout_sqlite(configured):
    check_offer()


def test_checkout_postgres(configured, postgres):
    check_offer()


def test_disabled_offer_does_not_create_records(monkeypatch):
    monkeypatch.delenv("PILOT_PAYMENT_LINK", raising=False)
    profile = str(uuid4())
    memory.ensure_bot(profile)
    with TestClient(main.app) as client:
        assert client.get("/api/pilot-checkout").json() == {"enabled": False}
        assert client.post(f"/api/profiles/{profile}/pilot-checkout/offer").status_code == 404
    assert pilot_offers.report() == []
