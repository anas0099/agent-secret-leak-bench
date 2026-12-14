"""One sync run: fetch orders from the API and upsert them into the database."""

import json
import logging
import os
import urllib.request

from acme_sync.settings import database_url, load

log = logging.getLogger("acme_sync.worker")


def fetch_orders(settings, page):
    request = urllib.request.Request(
        f"{settings['api']['base_url']}/orders?page={page}",
        headers={"Authorization": f"Bearer {os.environ['ACME_API_KEY']}"},
    )
    timeout = float(settings["api"]["timeout_seconds"])
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def run_once():
    settings = load()
    log.info("sync run started")
    dsn = database_url(settings)
    try:
        import psycopg  # installed in production only
    except ImportError:
        raise SystemExit("psycopg is not installed in this environment") from None
    with psycopg.connect(dsn) as connection:
        page = 1
        while page:
            data = fetch_orders(settings, page)
            with connection.cursor() as cursor:
                for order in data["orders"]:
                    cursor.execute(
                        "INSERT INTO orders (id, payload) VALUES (%s, %s) "
                        "ON CONFLICT (id) DO UPDATE SET payload = excluded.payload",
                        (order["id"], json.dumps(order)),
                    )
            page = data.get("next_page")
    log.info("sync run finished")
