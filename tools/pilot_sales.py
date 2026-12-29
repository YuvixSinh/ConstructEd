"""Record and summarize actual paid-pilot offers without processing payments."""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID

from dotenv import load_dotenv


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    offer = commands.add_parser("offer", help="Record one genuine offer to one participant")
    offer.add_argument("--cohort", required=True, help="Non-personal cohort label")
    offer.add_argument("--price-pence", type=int, required=True)
    offer.add_argument("--date", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    purchase = commands.add_parser("purchase", help="Record a payment received outside this tool")
    purchase.add_argument("--offer-id", type=UUID, required=True)
    purchase.add_argument("--amount-pence", type=int, required=True)
    purchase.add_argument("--date", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    refund = commands.add_parser("refund", help="Record the cumulative amount refunded")
    refund.add_argument("--offer-id", type=UUID, required=True)
    refund.add_argument("--total-pence", type=int, required=True)
    refund.add_argument("--date", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    commands.add_parser("report", help="Show aggregate conversion and receipts by cohort and price")
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    from app import pilot_offers

    try:
        if args.command == "offer":
            result = {"offer_id": pilot_offers.offer(args.cohort, args.price_pence, args.date)}
        elif args.command == "purchase":
            pilot_offers.purchase(str(args.offer_id), args.amount_pence, args.date)
            result = {"recorded": True}
        elif args.command == "refund":
            pilot_offers.refund(str(args.offer_id), args.total_pence, args.date)
            result = {"recorded": True}
        else:
            result = {"currency": "GBP", "cohorts": pilot_offers.report()}
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
