# vendorsync

Copies new invoices from the partner's API into our ledger.

```bash
python -m vendorsync --since 2026-12-01   # one run
python -m unittest discover -s tests      # tests (no network needed)
```

Settings come from `VENDOR_API_URL`, `VENDOR_API_USER` and `VENDOR_API_PASSWORD`, or from `.env`.
The partner API uses HTTP Basic auth.
