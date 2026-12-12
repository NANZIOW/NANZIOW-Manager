import sqlite3
from contextlib import contextmanager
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
"""

def connect():
    db = sqlite3.connect(settings.database_path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init_db():
    with connect() as db:
        db.executescript(SCHEMA)
        db.commit()

@contextmanager
def transaction():
    db = connect()
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
