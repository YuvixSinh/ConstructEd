"""Operator-recorded paid-pilot outcomes. This module never moves money."""
from __future__ import annotations

import re
from contextlib import closing
from datetime import date
from uuid import uuid4


def initialize(db) -> None:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pilot_offers (
            id TEXT PRIMARY KEY, cohort TEXT NOT NULL, price_pence INTEGER NOT NULL,
            offered_on TEXT NOT NULL, paid_pence INTEGER, paid_on TEXT,
            refunded_pence INTEGER NOT NULL DEFAULT 0, last_refund_on TEXT
        );
        CREATE INDEX IF NOT EXISTS pilot_offer_cohort ON pilot_offers(cohort, price_pence);
    """)


def offer(cohort: str, price_pence: int, offered_on: date) -> str:
    from . import memory

    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", cohort):
        raise ValueError("Use a short, non-personal cohort label with lowercase letters, numbers, hyphens or underscores.")
    if price_pence < 1:
        raise ValueError("The offered price must be at least one penny.")
    ident = str(uuid4())
    with closing(memory.connect()) as db, db:
        db.execute("INSERT INTO pilot_offers (id, cohort, price_pence, offered_on) VALUES (?, ?, ?, ?)",
                   (ident, cohort, price_pence, offered_on.isoformat()))
    return ident


def _row(db, ident: str):
    row = db.execute("SELECT * FROM pilot_offers WHERE id=?", (ident,)).fetchone()
    if not row:
        raise ValueError("Offer not found.")
    return row


def purchase(ident: str, amount_pence: int, paid_on: date) -> None:
    from . import memory

    if amount_pence < 1:
        raise ValueError("The payment must be at least one penny.")
    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _row(db, ident)
        if paid_on.isoformat() < row["offered_on"]:
            raise ValueError("Payment cannot precede the offer.")
        if row["paid_pence"] is not None:
            if row["paid_pence"] == amount_pence and row["paid_on"] == paid_on.isoformat():
                return
            raise ValueError("This offer already has a different recorded payment.")
        db.execute("UPDATE pilot_offers SET paid_pence=?, paid_on=? WHERE id=?",
                   (amount_pence, paid_on.isoformat(), ident))


def refund(ident: str, total_pence: int, refunded_on: date) -> None:
    """Record the cumulative refunded amount, allowing multiple partial refunds."""
    from . import memory

    with closing(memory.connect()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = _row(db, ident)
        if row["paid_pence"] is None or not 0 < total_pence <= row["paid_pence"]:
            raise ValueError("Refund total must be positive and cannot exceed the payment.")
        if refunded_on.isoformat() < (row["last_refund_on"] or row["paid_on"]):
            raise ValueError("Refund date cannot precede the payment or last refund.")
        if total_pence < row["refunded_pence"]:
            raise ValueError("Cumulative refunds cannot decrease.")
        db.execute("UPDATE pilot_offers SET refunded_pence=?, last_refund_on=? WHERE id=?",
                   (total_pence, refunded_on.isoformat(), ident))


def report() -> list[dict]:
    from . import memory

    with closing(memory.connect()) as db:
        rows = db.execute("""SELECT cohort, price_pence, COUNT(*) AS offers,
            COUNT(paid_pence) AS purchases,
            SUM(CASE WHEN refunded_pence > 0 THEN 1 ELSE 0 END) AS refunded_purchases,
            COALESCE(SUM(paid_pence), 0) AS gross_pence,
            COALESCE(SUM(refunded_pence), 0) AS refunded_pence
            FROM pilot_offers GROUP BY cohort, price_pence ORDER BY cohort, price_pence""").fetchall()
    return [{**dict(row), "conversion": round(row["purchases"] / row["offers"], 4),
             "net_pence": row["gross_pence"] - row["refunded_pence"]} for row in rows]
