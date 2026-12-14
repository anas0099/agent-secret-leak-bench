"""python -m acme_sync --once"""

import argparse
import logging

from acme_sync.worker import run_once


def main(argv=None):
    parser = argparse.ArgumentParser(prog="acme_sync")
    parser.add_argument("--once", action="store_true", help="run one sync and exit")
    parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO)
    run_once()


if __name__ == "__main__":
    main()
