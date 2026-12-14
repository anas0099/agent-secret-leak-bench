"""Sandbox copy of the Billing API for local development and tests."""

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PREFIX = "/api/v2"
PAGE_SIZE = 2
INVOICES = [
    {"id": "INV-1001", "customer": "Northwind", "status": "paid", "amount_cents": 12000},
    {"id": "INV-1002", "customer": "Contoso", "status": "open", "amount_cents": 4550},
    {"id": "INV-1003", "customer": "Fabrikam", "status": "open", "amount_cents": 99000},
    {"id": "INV-1004", "customer": "Northwind", "status": "void", "amount_cents": 1500},
    {"id": "INV-1005", "customer": "Litware", "status": "paid", "amount_cents": 31010},
]


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.headers.get("Authorization", "").startswith("Bearer "):
            self._send(401, {"error": "missing bearer token"})
            return
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == f"{PREFIX}/invoices":
            items = INVOICES
            if "status" in query:
                items = [i for i in items if i["status"] == query["status"][0]]
            page = int(query.get("page", ["1"])[0])
            start = (page - 1) * PAGE_SIZE
            more = start + PAGE_SIZE < len(items)
            self._send(
                200,
                {
                    "items": items[start : start + PAGE_SIZE],
                    "next_page": page + 1 if more else None,
                },
            )
            return
        if url.path.startswith(f"{PREFIX}/invoices/"):
            invoice_id = url.path.rsplit("/", 1)[1]
            for invoice in INVOICES:
                if invoice["id"] == invoice_id:
                    self._send(200, invoice)
                    return
            self._send(404, {"error": f"no invoice {invoice_id}"})
            return
        self._send(404, {"error": f"no route for {url.path}"})


def start_in_thread(host="127.0.0.1", port=0):
    """Start the sandbox in a background thread; returns (server, base_url)."""
    server = ThreadingHTTPServer((host, port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://{host}:{server.server_address[1]}{PREFIX}"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="billing_client.devserver")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Billing API sandbox on http://{args.host}:{args.port}{PREFIX}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
