"""Settings from config/settings.ini plus ACME_* environment variables."""

import configparser
import os
from pathlib import Path
from urllib.parse import quote

CONFIG = Path(__file__).resolve().parent.parent / "config" / "settings.ini"


def load(path=CONFIG):
    parser = configparser.ConfigParser()
    parser.read(path)
    settings = {section: dict(parser[section]) for section in parser.sections()}
    settings["env"] = {k: v for k, v in os.environ.items() if k.startswith("ACME_")}
    return settings


def database_url(settings):
    db = settings["database"]
    return (
        f"postgresql://{db['user']}:{quote(db['password'], safe='')}"
        f"@{db['host']}:{db['port']}/{db['name']}"
    )
