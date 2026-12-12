import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE,
 created_at TEXT NOT NULL, last_seen TEXT, kodi_version TEXT, addon_version TEXT,
 platform TEXT, agent_status TEXT NOT NULL DEFAULT 'offline'
);
CREATE TABLE IF NOT EXISTS commands (
 id TEXT PRIMARY KEY, device_id TEXT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
 command TEXT NOT NULL, payload TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'pending',
 created_at TEXT NOT NULL, claimed_at TEXT, completed_at TEXT, result TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS packages (
 id TEXT PRIMARY KEY, addon_id TEXT NOT NULL, filename TEXT NOT NULL,
 storage_path TEXT NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_commands_device_status ON commands(device_id,status);
CREATE INDEX IF NOT EXISTS idx_commands_created ON commands(created_at);
"""


def _open():
    db = sqlite3.connect(settings.database_path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


@contextmanager
def connect():
    """Open a connection, commit on success, roll back on error and always close it.

    (``with sqlite3.connect()`` alone never closes the connection, which leaks file
    handles on a long-running server.)
    """
    db = _open()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    with connect() as db:
        # WAL lets heartbeats and dashboard reads proceed while a write is in flight.
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)


def prune_old_commands(retention_days: int) -> int:
    """Delete finished commands older than ``retention_days`` (0 disables pruning)."""
    if retention_days <= 0:
        return 0
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat()
    with connect() as db:
        cur = db.execute(
            "DELETE FROM commands WHERE status IN ('completed','failed') AND created_at<?",
            (cutoff,),
        )
        return cur.rowcount


@contextmanager
def transaction():
    db = _open()
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
