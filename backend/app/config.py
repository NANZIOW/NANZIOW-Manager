import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    database_path: str = os.getenv("NANZIOW_DATABASE", "nanz iow.sqlite3").replace(" ", "")
    admin_token: str = os.getenv("NANZIOW_ADMIN_TOKEN", "")
    cors_origins: tuple[str, ...] = tuple(
        item.strip() for item in os.getenv("NANZIOW_CORS_ORIGINS", "").split(",") if item.strip()
    )
    poll_interval: int = max(10, int(os.getenv("NANZIOW_POLL_INTERVAL", "30")))

settings = Settings()
