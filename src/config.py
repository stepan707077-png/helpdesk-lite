"""Загрузка настроек приложения из INI-файла и переменных окружения."""

import configparser
import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "app.ini"
DEFAULT_SECRET = "dev-secret-key-change-me"


class SettingsError(Exception):
    """Ошибка конфигурации."""


@dataclass
class Settings:
    database_path: Path = PROJECT_ROOT / "helpdesk.sqlite3"
    secret_key: str = DEFAULT_SECRET
    session_timeout_minutes: int = 30
    host: str = "127.0.0.1"
    port: int = 5000
    max_request_kb: int = 1024
    log_dir: Path = PROJECT_ROOT / "logs"
    log_level: str = "INFO"
    max_attachment_mb: int = 5
    csrf_enabled: bool = True
    testing: bool = False


def _as_int(value, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        raise SettingsError(f"Параметр {name} должен быть целым числом") from None


def _resolve(value: str, base: Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else base / path


def load_settings(config_path=None) -> Settings:
    """Прочитать настройки, применив переменные окружения."""
    path = Path(config_path) if config_path else DEFAULT_CONFIG
    parser = configparser.ConfigParser()
    if path.exists():
        parser.read(path, encoding="utf-8")

    settings = Settings()
    if parser.has_section("database"):
        settings.database_path = _resolve(
            parser.get("database", "path", fallback="helpdesk.sqlite3"),
            PROJECT_ROOT,
        )
    if parser.has_section("security"):
        settings.session_timeout_minutes = _as_int(
            parser.get("security", "session_timeout_minutes", fallback="30"),
            "session_timeout_minutes",
        )
        settings.secret_key = parser.get("security", "secret_key", fallback=DEFAULT_SECRET)
    if parser.has_section("server"):
        settings.host = parser.get("server", "host", fallback="127.0.0.1")
        settings.port = _as_int(parser.get("server", "port", fallback="5000"), "port")
        settings.max_request_kb = _as_int(
            parser.get("server", "max_request_kb", fallback="1024"), "max_request_kb"
        )
    if parser.has_section("logging"):
        settings.log_level = parser.get("logging", "level", fallback="INFO")
        settings.log_dir = _resolve(
            parser.get("logging", "dir", fallback="logs"), PROJECT_ROOT
        )
    if parser.has_section("tickets"):
        settings.max_attachment_mb = _as_int(
            parser.get("tickets", "max_attachment_mb", fallback="5"),
            "max_attachment_mb",
        )

    env_db = os.environ.get("HELPDESK_DB")
    if env_db:
        settings.database_path = _resolve(env_db, PROJECT_ROOT)
    settings.secret_key = os.environ.get("HELPDESK_SECRET_KEY", settings.secret_key)
    settings.host = os.environ.get("HELPDESK_HOST", settings.host)
    settings.port = _as_int(os.environ.get("HELPDESK_PORT", settings.port), "HELPDESK_PORT")
    settings.log_dir = _resolve(
        os.environ.get("HELPDESK_LOG_DIR", str(settings.log_dir)), PROJECT_ROOT
    )
    settings.log_level = os.environ.get("HELPDESK_LOG_LEVEL", settings.log_level)

    if not (0 < settings.port < 65536):
        raise SettingsError("Порт должен быть в диапазоне 1–65535")
    return settings
