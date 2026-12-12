import os
from dataclasses import dataclass
from pathlib import Path


def _poll_interval(value=None):
    raw = os.getenv("NANZIOW_POLL_INTERVAL", "30") if value is None else value
    try:
        parsed = int(raw)
    except (TypeError, ValueError):
        return 30
    return max(10, parsed)

from dotenv import load_dotenv

# Load the project-root .env for local Python runs; real environment variables win.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("NANZIOW_DATABASE", "nanziow.sqlite3")
    admin_token: str = os.getenv("NANZIOW_ADMIN_TOKEN", "")
    cors_origins: tuple[str, ...] = tuple(
        x.strip() for x in os.getenv("NANZIOW_CORS_ORIGINS", "").split(",") if x.strip()
    )
    poll_interval: int = _poll_interval()
    package_directory: str = os.getenv("NANZIOW_PACKAGE_DIR", "packages")


settings = Settings()
