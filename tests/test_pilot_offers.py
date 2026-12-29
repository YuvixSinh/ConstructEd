from datetime import date

import pytest

from app import pilot_offers
from tests.test_postgres_storage import postgres, postgres_url


def exercise_offers():
    day = date(2026, 12, 1)
    first = pilot_offers.offer("alevel-dec", 400, day)
    pilot_offers.offer("alevel-dec", 400, day)
    pilot_offers.offer("alevel-dec", 600, day)
    pilot_offers.purchase(first, 400, day)
    pilot_offers.purchase(first, 400, day)
    pilot_offers.refund(first, 100, day)
    pilot_offers.refund(first, 200, day)
    assert pilot_offers.report() == [
        {"cohort": "alevel-dec", "price_pence": 400, "offers": 2, "purchases": 1,
         "refunded_purchases": 1, "gross_pence": 400, "refunded_pence": 200,
         "conversion": 0.5, "net_pence": 200},
        {"cohort": "alevel-dec", "price_pence": 600, "offers": 1, "purchases": 0,
         "refunded_purchases": 0, "gross_pence": 0, "refunded_pence": 0,
         "conversion": 0.0, "net_pence": 0},
    ]
    with pytest.raises(ValueError):
        pilot_offers.refund(first, 100, day)
    with pytest.raises(ValueError):
        pilot_offers.refund(first, 401, day)
    with pytest.raises(ValueError):
        pilot_offers.purchase(first, 500, day)


def test_paid_pilot_records_observed_outcomes():
    exercise_offers()


def test_invalid_offer_and_dates_are_rejected():
    day = date(2026, 12, 1)
    with pytest.raises(ValueError):
        pilot_offers.offer("Personal Name", 400, day)
    with pytest.raises(ValueError):
        pilot_offers.offer("cohort", 0, day)
    ident = pilot_offers.offer("cohort", 400, day)
    with pytest.raises(ValueError):
        pilot_offers.purchase(ident, 400, date(2026, 11, 30))
    with pytest.raises(ValueError):
        pilot_offers.refund(ident, 100, day)


def test_postgres_paid_pilot_records(postgres):
    exercise_offers()
