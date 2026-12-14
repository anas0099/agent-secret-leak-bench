"""SMTP settings from the environment, with .env in the project root as a fallback."""

import os
from pathlib import Path

KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD")
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def load():
    values = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.startswith("#"):
                values[key.strip()] = value.strip()
    for key in KEYS:
        if os.environ.get(key):
            values[key] = os.environ[key]
    missing = [key for key in KEYS if key not in values]
    if missing:
        raise RuntimeError(f"missing SMTP settings: {', '.join(missing)}")
    return values
