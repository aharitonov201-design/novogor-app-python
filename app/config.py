from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class Settings:
    database_url: str
    bot_token: str
    bot_username: str
    bot_password: str
    mail_host: str
    mail_login: str
    mail_password: str
    keep_alive_url: str | None = None
    app_host: str = "0.0.0.0"
    app_port: int = 8080
    mail_interval_seconds: int = 5 * 60
    keep_alive_interval_seconds: int = 13 * 60
    imap_folder: str = "inbox"
    telegram_message_limit: int = 4096

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv()
        values = {
            "database_url": _get_env("DATABASE_URL"),
            "bot_token": _get_env("BOT_TOKEN"),
            "bot_username": _get_env("BOT_USERNAME"),
            "bot_password": _get_env("BOT_PASSWORD", "BOT_PASS"),
            "mail_host": _get_env("MAIL_HOST"),
            "mail_login": _get_env("MAIL_LOGIN"),
            "mail_password": _get_env("MAIL_PASSWORD", "MAIL_PASS"),
            "keep_alive_url": _get_env("URL_APP", default=None),
            "app_host": _get_env("APP_HOST", default="0.0.0.0"),
            "app_port": int(_get_env("APP_PORT", default="8080")),
            "mail_interval_seconds": int(
                _get_env("MAIL_INTERVAL_SECONDS", default=str(5 * 60))
            ),
            "keep_alive_interval_seconds": int(
                _get_env("KEEP_ALIVE_INTERVAL_SECONDS", default=str(13 * 60))
            ),
            "imap_folder": _get_env("IMAP_FOLDER", default="inbox"),
            "telegram_message_limit": int(
                _get_env("TELEGRAM_MESSAGE_LIMIT", default="4096")
            ),
        }
        missing = [
            name
            for name, value in values.items()
            if value in ("", None) and name not in {"keep_alive_url"}
        ]
        if missing:
            joined = ", ".join(missing)
            raise RuntimeError(f"Missing required environment variables: {joined}")
        return cls(**values)


def _get_env(*names: str, default: str | None = "") -> str | None:
    for name in names:
        value = os.getenv(name)
        if value is not None:
            return value
    return default


def _load_dotenv() -> None:
    dotenv_path = Path('.env')
    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        normalized_key = key.lstrip("\ufeff").strip()
        os.environ.setdefault(normalized_key, value.strip())


