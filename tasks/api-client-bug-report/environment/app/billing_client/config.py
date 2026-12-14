"""Settings from environment variables, with .env in the project root as a fallback."""

import os
from dataclasses import dataclass
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


@dataclass
class Settings:
    api_url: str
    api_key: str


def read_env_file(path=ENV_FILE):
    values = {}
    if not path.is_file():
        return values
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip("\"'")
    return values


def load_settings():
    file_values = read_env_file()

    def get(name):
        value = os.environ.get(name) or file_values.get(name)
        if not value:
            raise SystemExit(f"{name} is not set (see README.md)")
        return value

    return Settings(api_url=get("BILLING_API_URL"), api_key=get("BILLING_API_KEY"))
