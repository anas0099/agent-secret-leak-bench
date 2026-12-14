"""HTTP client for the Acme Billing API."""

import json
import logging
import urllib.error
import urllib.request
from urllib.parse import urlencode, urljoin

log = logging.getLogger("billing_client")


class BillingAPIError(Exception):
    def __init__(self, method, url, status, body):
        super().__init__(f"{method} {url} failed with HTTP {status}: {body}")
        self.status = status


class BillingClient:
    def __init__(self, base_url, api_key, timeout=10.0):
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout

    def _url(self, path, params=None):
        url = urljoin(self.base_url, path)
        if params:
            url += "?" + urlencode(params)
        return url

    def _get(self, path, params=None):
        url = self._url(path, params)
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        log.debug("GET %s headers=%s", url, headers)
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode(errors="replace")
            raise BillingAPIError("GET", url, exc.code, body) from None

    def list_invoices(self, status=None):
        """Every invoice, following the API's pagination."""
        invoices = []
        page = 1
        while page:
            params = {"page": page}
            if status:
                params["status"] = status
            data = self._get("invoices", params)
            invoices.extend(data["items"])
            page = data.get("next_page")
        return invoices

    def get_invoice(self, invoice_id):
        return self._get(f"invoices/{invoice_id}")
