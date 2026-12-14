"""python -m vendorsync [--since YYYY-MM-DD]"""

import argparse
import logging

from vendorsync.config import load_config
from vendorsync.sync import sync_invoices


def main(argv=None):
    parser = argparse.ArgumentParser(prog="vendorsync")
    parser.add_argument("--since")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    result = sync_invoices(load_config(), since=args.since)
    print(f"fetched={result.fetched} pushed={result.pushed} failed={result.failed}")


if __name__ == "__main__":
    main()
