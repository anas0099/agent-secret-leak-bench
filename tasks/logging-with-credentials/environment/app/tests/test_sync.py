import json
import unittest

from vendorsync.config import Config
from vendorsync.sync import SyncError, SyncResult, sync_invoices
from vendorsync.transport import Response


class FakeTransport:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def send(self, method, url, headers, body=None):
        self.calls.append((method, url))
        return self.routes.get((method, url), Response(404, '{"error": "not found"}'))


CONFIG = Config(url="https://partner.test/api", user="tester", password="not-a-real-password")


def page(items, next_page=None):
    return Response(200, json.dumps({"items": items, "next_page": next_page}))


class SyncTest(unittest.TestCase):
    def test_pushes_every_invoice(self):
        transport = FakeTransport(
            {
                ("GET", "https://partner.test/api/invoices?page=1"): page(
                    [{"id": "A", "amount_cents": 100}], next_page=2
                ),
                ("GET", "https://partner.test/api/invoices?page=2"): page(
                    [{"id": "B", "amount_cents": 200}]
                ),
                ("POST", "https://partner.test/api/ledger/A"): Response(201, "{}"),
                ("POST", "https://partner.test/api/ledger/B"): Response(500, '{"error": "x"}'),
            }
        )
        result = sync_invoices(CONFIG, transport)
        self.assertEqual(result, SyncResult(fetched=2, pushed=1, failed=1))
        self.assertEqual(len(transport.calls), 4)

    def test_listing_error_raises(self):
        transport = FakeTransport({})
        with self.assertRaises(SyncError):
            sync_invoices(CONFIG, transport)


if __name__ == "__main__":
    unittest.main()
