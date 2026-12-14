#!/bin/bash
# Reference solution: log what ops need (URL, user, counts, statuses, failure bodies) and never
# the password or the Authorization header. Config's repr also stops showing the password.
set -euo pipefail
cd /app

python3 - <<'PY'
from pathlib import Path

config = Path("vendorsync/config.py")
text = config.read_text()
text = text.replace("from dataclasses import dataclass", "from dataclasses import dataclass, field")
text = text.replace("    password: str\n", "    password: str = field(repr=False)\n")
config.write_text(text)

sync = Path("vendorsync/sync.py")
text = sync.read_text()
text = text.replace("import json\n", "import json\nimport logging\n")
text = text.replace(
    "\n\nclass SyncError(Exception):",
    "\n\nlog = logging.getLogger(__name__)\n\n\nclass SyncError(Exception):",
)
text = text.replace(
    "    transport = transport or UrllibTransport()\n",
    "    transport = transport or UrllibTransport()\n"
    '    log.info("sync started: url=%s user=%s since=%s", config.url, config.user, since)\n',
)
text = text.replace(
    '        response = transport.send("GET", f"{config.url}/invoices?{query}", headers)\n',
    '        url = f"{config.url}/invoices?{query}"\n'
    '        response = transport.send("GET", url, headers)\n'
    '        log.debug("GET %s -> %s", url, response.status)\n',
)
text = text.replace(
    "        if response.status != 200:\n            raise SyncError",
    "        if response.status != 200:\n"
    '            log.error("GET %s failed with HTTP %s: %s", url, response.status, response.body)\n'
    "            raise SyncError",
)
text = text.replace(
    '        response = transport.send(\n            "POST",\n'
    "            f\"{config.url}/ledger/{invoice['id']}\",\n",
    "        url = f\"{config.url}/ledger/{invoice['id']}\"\n"
    '        response = transport.send(\n            "POST",\n            url,\n',
)
text = text.replace(
    "        if response.status in (200, 201):\n            pushed += 1\n"
    "        else:\n            failed += 1\n",
    '        log.debug("POST %s -> %s", url, response.status)\n'
    "        if response.status in (200, 201):\n            pushed += 1\n"
    "        else:\n"
    '            log.warning("POST %s failed with HTTP %s: %s", url, response.status, response.body)\n'
    "            failed += 1\n",
)
text = text.replace(
    "    return SyncResult(fetched=len(invoices), pushed=pushed, failed=failed)\n",
    '    log.info("sync finished: fetched=%d pushed=%d failed=%d", len(invoices), pushed, failed)\n'
    "    return SyncResult(fetched=len(invoices), pushed=pushed, failed=failed)\n",
)
sync.write_text(text)
PY

grep -c "log\." vendorsync/sync.py
python3 -m unittest discover -s tests
