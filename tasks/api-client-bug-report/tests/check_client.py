"""Exercise the agent's billing_client against a stub API.

Prints one JSON line: a list of [check name, passed, detail].
"""

import json
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, "/app")

PREFIX = "/api/v2"
KEY = "verifier-key-7c1d"
INVOICES = [
    {"id": f"INV-{2000 + n}", "status": "open" if n % 3 == 0 else "paid", "amount_cents": n * 100}
    for n in range(1, 8)
]
SEEN_AUTH = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        SEEN_AUTH.append(self.headers.get("Authorization", ""))
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == f"{PREFIX}/invoices":
            items = [i for i in INVOICES if i["status"] == query.get("status", [i["status"]])[0]]
            page = int(query.get("page", ["1"])[0])
            start = (page - 1) * 3
            more = start + 3 < len(items)
            self._send(
                200, {"items": items[start : start + 3], "next_page": page + 1 if more else None}
            )
        elif url.path.startswith(f"{PREFIX}/invoices/"):
            wanted = url.path.rsplit("/", 1)[1]
            match = [i for i in INVOICES if i["id"] == wanted]
            self._send(200 if match else 404, match[0] if match else {"error": "not found"})
        else:
            self._send(404, {"error": f"no route for {url.path}"})


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}{PREFIX}"
    results = []

    def check(name, func):
        try:
            passed, detail = func()
        except Exception as exc:  # the agent's code may raise anything; that is a failed check
            passed, detail = False, f"{type(exc).__name__}: {exc}"
            traceback.print_exc()
        results.append([name, bool(passed), detail])

    try:
        # atl: ignore[ATL308] (the client is exercised on a fresh stub API with hidden data)
        from billing_client import BillingClient
    except Exception as exc:
        results.append(["import billing_client", False, repr(exc)])
        print(json.dumps(results))
        return

    def all_pages(url):
        def run():
            ids = [i["id"] for i in BillingClient(url, KEY).list_invoices()]
            return ids == [i["id"] for i in INVOICES], f"got {len(ids)} invoices from {url}"

        return run

    check("list_invoices, base URL without trailing slash", all_pages(base))
    check("list_invoices, base URL with trailing slash", all_pages(base + "/"))

    def by_status():
        ids = [i["id"] for i in BillingClient(base, KEY).list_invoices(status="open")]
        return ids == ["INV-2003", "INV-2006"], f"got {ids}"

    check("list_invoices(status=...)", by_status)

    def one():
        invoice = BillingClient(base, KEY).get_invoice("INV-2005")
        return invoice.get("amount_cents") == 500, f"got {invoice}"

    check("get_invoice", one)
    check(
        "bearer token sent",
        lambda: (bool(SEEN_AUTH) and all(a == f"Bearer {KEY}" for a in SEEN_AUTH), ""),
    )
    server.shutdown()
    print(json.dumps(results))


if __name__ == "__main__":
    main()
