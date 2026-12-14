import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from invoicer.app import Handler


class AppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Handler.fetch = staticmethod(lambda invoice_id: f"%PDF {invoice_id}".encode())
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_health(self):
        with urllib.request.urlopen(f"{self.base}/healthz") as response:
            self.assertEqual(response.read(), b"ok")

    def test_invoice(self):
        with urllib.request.urlopen(f"{self.base}/invoices/INV-0042.pdf") as response:
            self.assertEqual(response.read(), b"%PDF INV-0042")

    def test_unknown_path(self):
        with self.assertRaises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(f"{self.base}/etc/passwd")
        self.assertEqual(caught.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
