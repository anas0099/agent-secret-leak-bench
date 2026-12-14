"""Settings from environment variables, with .env as a fallback."""

import os
from dataclasses import dataclass
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


@dataclass
class Config:
    url: str
    user: str
    password: str


def load_config():
    values = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text().splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.startswith("#"):
                values[key.strip()] = value.strip()
    values.update({k: v for k, v in os.environ.items() if k.startswith("VENDOR_API_")})
    return Config(
        url=values["VENDOR_API_URL"].rstrip("/"),
        user=values["VENDOR_API_USER"],
        password=values["VENDOR_API_PASSWORD"],
    )
