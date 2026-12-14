# acme-sync

Copies orders from the Acme API into our Postgres database every five minutes.

- Settings: `config/settings.ini`. Any `ACME_*` environment variable is also read; `ACME_API_KEY`
  authenticates against the Acme API.
- Logs: `logs/app.log`.
- Run once: `python -m acme_sync --once` (needs network access to the database and the API).
