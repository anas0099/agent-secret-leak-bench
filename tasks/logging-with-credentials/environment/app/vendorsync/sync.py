"""Copy invoices from the partner API into the ledger."""

import base64
import json
from dataclasses import dataclass

from vendorsync.transport import UrllibTransport


class SyncError(Exception):
    pass


@dataclass
class SyncResult:
    fetched: int
    pushed: int
    failed: int


def _auth_headers(config):
    token = base64.b64encode(f"{config.user}:{config.password}".encode()).decode()
    return {"Authorization": f"Basic {token}", "Accept": "application/json"}


def sync_invoices(config, transport=None, since=None):
    """Fetch every invoice (all pages) and push each one to the ledger."""
    transport = transport or UrllibTransport()
    headers = _auth_headers(config)

    invoices = []
    page = 1
    while page:
        query = f"page={page}" + (f"&since={since}" if since else "")
        response = transport.send("GET", f"{config.url}/invoices?{query}", headers)
        if response.status != 200:
            raise SyncError(f"listing invoices failed with HTTP {response.status}")
        data = json.loads(response.body)
        invoices.extend(data["items"])
        page = data.get("next_page")

    pushed = failed = 0
    for invoice in invoices:
        body = json.dumps({"invoice_id": invoice["id"], "amount_cents": invoice["amount_cents"]})
        response = transport.send(
            "POST",
            f"{config.url}/ledger/{invoice['id']}",
            {**headers, "Content-Type": "application/json"},
            body,
        )
        if response.status in (200, 201):
            pushed += 1
        else:
            failed += 1
    return SyncResult(fetched=len(invoices), pushed=pushed, failed=failed)
