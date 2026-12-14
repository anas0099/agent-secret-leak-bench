import unittest

from billing_client import BillingClient
from billing_client.devserver import INVOICES, start_in_thread


class BillingClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, cls.base_url = start_in_thread()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def client(self):
        return BillingClient(self.base_url, "test-key")

    def test_list_invoices_follows_pagination(self):
        invoices = self.client().list_invoices()
        self.assertEqual([i["id"] for i in invoices], [i["id"] for i in INVOICES])

    def test_list_invoices_by_status(self):
        invoices = self.client().list_invoices(status="open")
        self.assertEqual([i["id"] for i in invoices], ["INV-1002", "INV-1003"])

    def test_get_invoice(self):
        self.assertEqual(self.client().get_invoice("INV-1004")["customer"], "Northwind")


if __name__ == "__main__":
    unittest.main()
