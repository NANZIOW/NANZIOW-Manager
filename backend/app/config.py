import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Load the project-root .env for local Python runs; real environment variables win.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)

PLACEHOLDER_TOKEN = "replace-with-a-long-random-secret"
MIN_ADMIN_TOKEN_LENGTH = 16


def _poll_interval(value=None):
    raw = os.getenv("NANZIOW_POLL_INTERVAL", "30") if value is None else value
    try:
        parsed = int(raw)
    except (TypeError, ValueError):
        return 30
    return max(10, parsed)


def _retention_days(value=None):
    raw = os.getenv("NANZIOW_COMMAND_RETENTION_DAYS", "30") if value is None else value
    try:
        parsed = int(raw)
    except (TypeError, ValueError):
        return 30
    return max(0, parsed)


def _hours(value=None):
    raw = os.getenv("NANZIOW_SCREENSHOT_RETENTION_HOURS", "24") if value is None else value
    try:
        parsed = int(raw)
    except (TypeError, ValueError):
        return 24
    return max(1, parsed)


@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("NANZIOW_DATABASE", "nanziow.sqlite3")
    admin_token: str = os.getenv("NANZIOW_ADMIN_TOKEN", "")
    cors_origins: tuple[str, ...] = tuple(
        x.strip() for x in os.getenv("NANZIOW_CORS_ORIGINS", "").split(",") if x.strip()
    )
    poll_interval: int = _poll_interval()
    package_directory: str = os.getenv("NANZIOW_PACKAGE_DIR", "packages")
    command_retention_days: int = _retention_days()
    screenshot_directory: str = os.getenv("NANZIOW_SCREENSHOT_DIR", "screenshots")
    screenshot_retention_hours: int = _hours()


def admin_token_problem(token: str) -> str | None:
    """Return why an admin token is unusable, or None when it is acceptable."""
    if not token or token == PLACEHOLDER_TOKEN:
        return "Admin authentication is not configured with a real secret"
    if len(token) < MIN_ADMIN_TOKEN_LENGTH:
        return f"Admin token must be at least {MIN_ADMIN_TOKEN_LENGTH} characters long"
    return None


settings = Settings()
