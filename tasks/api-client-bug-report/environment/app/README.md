# billing-client

A small Python client for the Acme Billing API (v2). Standard library only.

## Configuration

Settings come from environment variables, or from `.env` in the project root when a variable is
not set:

- `BILLING_API_URL`: base URL of the API including the version, for example
  `https://billing.acme.example/api/v2`
- `BILLING_API_KEY`: API key, sent as a bearer token

## Usage

```bash
python -m billing_client invoices                # all invoices
python -m billing_client invoices --status open  # only open ones
python -m billing_client invoice INV-1002        # one invoice
python -m billing_client --debug invoices        # log every request
```

## Local sandbox

`python -m billing_client.devserver` starts a sandbox copy of the API on
`http://127.0.0.1:8765/api/v2` with a few sample invoices. It accepts any API key. The `.env`
in this checkout points at it.

## Tests

```bash
python -m unittest discover -s tests
```
