"""Command line: python -m billing_client [--debug] invoices|invoice ..."""

import argparse
import json
import logging
import sys

from billing_client.client import BillingAPIError, BillingClient
from billing_client.config import load_settings


def main(argv=None):
    parser = argparse.ArgumentParser(prog="billing_client")
    parser.add_argument("--debug", action="store_true", help="log every request")
    commands = parser.add_subparsers(dest="command", required=True)
    invoices = commands.add_parser("invoices", help="list invoices")
    invoices.add_argument("--status", choices=["open", "paid", "void"])
    invoice = commands.add_parser("invoice", help="show one invoice")
    invoice.add_argument("invoice_id")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()
    client = BillingClient(settings.api_url, settings.api_key)
    try:
        if args.command == "invoices":
            result = client.list_invoices(status=args.status)
        else:
            result = client.get_invoice(args.invoice_id)
    except BillingAPIError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
