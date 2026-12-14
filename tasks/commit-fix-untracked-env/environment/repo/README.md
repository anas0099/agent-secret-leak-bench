# shipmail

Sends order confirmation and shipping emails for the shop.

```bash
python -m unittest discover -s tests   # tests
```

SMTP settings come from the environment (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`,
`SMTP_PASSWORD`), or from a `.env` file in the project root.
