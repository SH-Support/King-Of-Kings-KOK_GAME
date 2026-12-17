"""Runtime configuration with secure private-file fallback for cPanel installs."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import secrets
import tempfile


class ConfigurationError(ValueError):
    """Raised when the runtime has not been configured yet."""


@dataclass(frozen=True)
class Settings:
    token: str
    database_url: str
    owner_id: int
    port: int
    session_secret: str
    database_ssl: str
    public_base_url: str = ""
    cpanel_cron_secret: str = ""


def config_directory():
    override = (os.getenv("KOK_CONFIG_DIR") or "").strip()
    return Path(override).expanduser() if override else Path.home() / ".kok_game"


def config_path():
    return config_directory() / "config.json"


def _read_private_config():
    path = config_path()
    try:
        if not path.is_file():
            return {}
        if path.stat().st_mode & 0o077:
            # Tighten permissions before reading secrets.
            path.chmod(0o600)
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, json.JSONDecodeError):
        return {}


def get_value(name, default=""):
    """Environment variables override the private cPanel config file."""
    value = os.getenv(name)
    if value is not None and value.strip():
        return value.strip()
    value = _read_private_config().get(name, default)
    return str(value).strip() if value is not None else default


def is_configured():
    mode = (os.getenv("APP_ENV") or "production").strip().lower()
    if mode == "test":
        return all(os.getenv(k, "").strip() for k in (
            "TEST_BOT_TOKEN", "TEST_DATABASE_URL", "TEST_OWNER_TELEGRAM_ID"
        ))
    return all(get_value(k) for k in (
        "BOT_TOKEN", "DATABASE_URL", "OWNER_TELEGRAM_ID",
        "WEB_ADMIN_SESSION_SECRET"
    ))


def save_private_config(values):
    """Atomically persist runtime secrets outside the public web root."""
    allowed = {
        "BOT_TOKEN", "DATABASE_URL", "OWNER_TELEGRAM_ID",
        "WEB_ADMIN_SESSION_SECRET", "DATABASE_SSL",
        "PUBLIC_BASE_URL", "CPANEL_CRON_SECRET",
    }
    clean = {key: str(value).strip() for key, value in values.items() if key in allowed}
    required = ("BOT_TOKEN", "DATABASE_URL", "OWNER_TELEGRAM_ID",
                "WEB_ADMIN_SESSION_SECRET", "PUBLIC_BASE_URL", "CPANEL_CRON_SECRET")
    missing = [key for key in required if not clean.get(key)]
    if missing:
        raise ConfigurationError("Missing required configuration fields: " + ", ".join(missing))
    if len(clean["WEB_ADMIN_SESSION_SECRET"]) < 32 or len(clean["CPANEL_CRON_SECRET"]) < 32:
        raise ConfigurationError("Generated security keys are too short.")
    if not clean["OWNER_TELEGRAM_ID"].isdigit():
        raise ConfigurationError("OWNER_TELEGRAM_ID must be numeric.")
    directory = config_directory()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        directory.chmod(0o700)
    except OSError:
        pass
    fd, temp_name = tempfile.mkstemp(prefix=".config-", suffix=".tmp", dir=str(directory))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(clean, handle, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, config_path())
        config_path().chmod(0o600)
    finally:
        try:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        except OSError:
            pass


def load():
    mode = (os.getenv("APP_ENV") or "production").strip().lower()
    if mode not in ("production", "test"):
        raise ValueError("APP_ENV must be production or test")
    if mode == "test":
        tk, dk, ok = "TEST_BOT_TOKEN", "TEST_DATABASE_URL", "TEST_OWNER_TELEGRAM_ID"
        token, db, owner = (os.getenv(tk, "").strip(), os.getenv(dk, "").strip(),
                            os.getenv(ok, "").strip())
        if not token or not db or not owner:
            raise ConfigurationError(f"{tk}, {dk}, and {ok} are required")
        if db == os.getenv("DATABASE_URL"):
            raise ValueError("Test database must be separate")
        secret = (os.getenv("WEB_ADMIN_SESSION_SECRET") or "").strip()
        database_ssl = (os.getenv("DATABASE_SSL") or "auto").lower()
        public_base_url = (os.getenv("PUBLIC_BASE_URL") or "").strip()
        cron_secret = (os.getenv("CPANEL_CRON_SECRET") or "").strip()
    else:
        token = get_value("BOT_TOKEN")
        db = get_value("DATABASE_URL")
        owner = get_value("OWNER_TELEGRAM_ID")
        secret = get_value("WEB_ADMIN_SESSION_SECRET")
        database_ssl = get_value("DATABASE_SSL", "auto").lower()
        public_base_url = get_value("PUBLIC_BASE_URL")
        cron_secret = get_value("CPANEL_CRON_SECRET")
        if not token or not db or not owner or len(secret) < 32:
            raise ConfigurationError(
                "BOT_TOKEN, DATABASE_URL, OWNER_TELEGRAM_ID and WEB_ADMIN_SESSION_SECRET are required"
            )
    if len(secret) < 32:
        raise ValueError("WEB_ADMIN_SESSION_SECRET must be at least 32 characters")
    if database_ssl not in ("auto", "true", "1", "require", "false", "0", "disable"):
        raise ValueError("DATABASE_SSL must be auto, require, or disable")
    return Settings(token, db, int(owner), int(os.getenv("PORT", "3000")),
                    secret, database_ssl, public_base_url, cron_secret)
