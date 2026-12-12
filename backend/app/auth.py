import hashlib
import secrets

from fastapi import Header, HTTPException

from .config import admin_token_problem, settings
from .db import connect


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def require_admin(authorization: str | None = Header(default=None)):
    expected = settings.admin_token
    problem = admin_token_problem(expected)
    if problem:
        raise HTTPException(status_code=503, detail=problem)
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing admin bearer token")
    supplied = authorization[7:].strip()
    # Compare as bytes so non-ASCII input cannot raise TypeError (-> HTTP 500).
    if not supplied or not secrets.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Invalid admin token")


def require_device(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing device token")
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing device token")
    with connect() as db:
        row = db.execute("SELECT id FROM devices WHERE token_hash=?", (hash_token(token),)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid device token")
    return row["id"]


def new_device_token() -> str:
    return secrets.token_urlsafe(32)
