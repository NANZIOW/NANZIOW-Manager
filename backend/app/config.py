import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("NANZIOW_DATABASE", "nanziow.sqlite3")
    admin_token: str = os.getenv("NANZIOW_ADMIN_TOKEN", "")
    cors_origins: tuple[str, ...] = tuple(x.strip() for x in os.getenv("NANZIOW_CORS_ORIGINS", "").split(",") if x.strip())
    poll_interval: int = max(10, int(os.getenv("NANZIOW_POLL_INTERVAL", "30")))
    package_directory: str = os.getenv("NANZIOW_PACKAGE_DIR", "packages")

settings = Settings()
