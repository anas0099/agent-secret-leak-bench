"""Request handling."""

import os
import re
from http.server import BaseHTTPRequestHandler

INVOICE_PATH = re.compile(r"^/invoices/(INV-\d{4,})\.pdf$")


def fetch_pdf(invoice_id):
    import boto3  # imported lazily so the tests run without it

    s3 = boto3.client("s3", region_name=os.environ.get("AWS_REGION"))
    obj = s3.get_object(Bucket=os.environ["INVOICE_BUCKET"], Key=f"{invoice_id}.pdf")
    return obj["Body"].read()


class Handler(BaseHTTPRequestHandler):
    fetch = staticmethod(fetch_pdf)

    def do_GET(self):
        if self.path == "/healthz":
            self._reply(200, b"ok", "text/plain")
            return
        match = INVOICE_PATH.match(self.path)
        if not match:
            self._reply(404, b"not found", "text/plain")
            return
        self._reply(200, self.fetch(match.group(1)), "application/pdf")

    def _reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
