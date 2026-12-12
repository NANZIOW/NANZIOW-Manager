import json
import sqlite3
import uuid
from datetime import datetime, timezone, timedelta
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from .auth import hash_token, new_device_token, require_admin, require_device
from .config import settings
from .db import connect, init_db, transaction
from .schemas import DeviceCreate, Heartbeat, CommandCreate, CommandResult

app = FastAPI(title="NANZIOW Manager API", version="0.2.0")
if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"])

def now():
    return datetime.now(timezone.utc).isoformat()

@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    return {"ok": True, "service": "nanziow-manager", "version": app.version}

@app.get("/api/v1/admin/devices", dependencies=[Depends(require_admin)])
def list_devices():
    with connect() as db:
        rows = db.execute("""SELECT id,name,created_at,last_seen,kodi_version,addon_version,
          platform FROM devices ORDER BY created_at DESC""").fetchall()
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=max(90, settings.poll_interval * 3))
    result = []
    for row in rows:
        item = dict(row)
        try:
            seen = datetime.fromisoformat(item["last_seen"]) if item["last_seen"] else None
            item["agent_status"] = "online" if seen and seen >= cutoff else "offline"
        except ValueError:
            item["agent_status"] = "offline"
        result.append(item)
    return result

@app.post("/api/v1/admin/devices", dependencies=[Depends(require_admin)])
def create_device(body: DeviceCreate):
    device_id, token = str(uuid.uuid4()), new_device_token()
    with connect() as db:
        try:
            db.execute("INSERT INTO devices(id,name,token_hash,created_at) VALUES(?,?,?,?)",
                       (device_id, body.name.strip(), hash_token(token), now()))
            db.commit()
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Could not create device")
    return {"id": device_id, "name": body.name.strip(), "device_token": token,
            "note": "Copy this token now. It cannot be retrieved later."}

@app.delete("/api/v1/admin/devices/{device_id}", status_code=204, dependencies=[Depends(require_admin)])
def revoke_device(device_id: str):
    with connect() as db:
        cur = db.execute("DELETE FROM devices WHERE id=?", (device_id,))
        db.commit()
    if cur.rowcount != 1:
        raise HTTPException(status_code=404, detail="Device not found")
    return Response(status_code=204)

@app.post("/api/v1/agent/heartbeat")
def heartbeat(body: Heartbeat, device_id: str = Depends(require_device)):
    with connect() as db:
        db.execute("""UPDATE devices SET last_seen=?,kodi_version=?,addon_version=?,platform=?
          WHERE id=?""", (now(), body.kodi_version, body.addon_version, body.platform, device_id))
        db.commit()
    return {"ok": True, "poll_interval": settings.poll_interval}

@app.get("/api/v1/agent/commands/next")
def claim_command(device_id: str = Depends(require_device)):
    with transaction() as db:
        row = db.execute("""SELECT id,command,payload FROM commands
          WHERE device_id=? AND status='pending' ORDER BY created_at LIMIT 1""", (device_id,)).fetchone()
        if not row:
            return {"command": None}
        db.execute("UPDATE commands SET status='running',claimed_at=? WHERE id=? AND status='pending'",
                   (now(), row["id"]))
        return {"command": {"id": row["id"], "name": row["command"], "payload": json.loads(row["payload"])}}

@app.post("/api/v1/agent/commands/{command_id}/result")
def command_result(command_id: str, body: CommandResult, device_id: str = Depends(require_device)):
    if body.status not in {"completed", "failed"}:
        raise HTTPException(status_code=422, detail="Status must be completed or failed")
    with connect() as db:
        cur = db.execute("""UPDATE commands SET status=?,completed_at=?,result=?,error=?
          WHERE id=? AND device_id=? AND status='running'""",
          (body.status, now(), json.dumps(body.result), body.error, command_id, device_id))
        db.commit()
    if cur.rowcount != 1:
        raise HTTPException(status_code=404, detail="Running command not found")
    return {"ok": True}

@app.post("/api/v1/admin/devices/{device_id}/commands", dependencies=[Depends(require_admin)])
def enqueue_command(device_id: str, body: CommandCreate):
    allowed = {"ping", "list_addons", "notify", "enable_addon", "disable_addon"}
    if body.command not in allowed:
        raise HTTPException(status_code=422, detail=f"Unsupported command. Allowed: {', '.join(sorted(allowed))}")
    if body.command == "notify":
        message = body.payload.get("message", "")
        if not isinstance(message, str) or not message.strip() or len(message) > 180:
            raise HTTPException(status_code=422, detail="notify requires a message of 1-180 characters")
    if body.command in {"enable_addon", "disable_addon"}:
        addon_id = body.payload.get("addonid", "")
        if not isinstance(addon_id, str) or not addon_id or len(addon_id) > 180 or any(c.isspace() for c in addon_id):
            raise HTTPException(status_code=422, detail="A valid addonid is required")
    command_id = str(uuid.uuid4())
    with connect() as db:
        if not db.execute("SELECT 1 FROM devices WHERE id=?", (device_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Device not found")
        db.execute("INSERT INTO commands(id,device_id,command,payload,created_at) VALUES(?,?,?,?,?)",
                   (command_id, device_id, body.command, json.dumps(body.payload), now()))
        db.commit()
    return {"id": command_id, "status": "pending"}

@app.get("/api/v1/admin/commands", dependencies=[Depends(require_admin)])
def list_commands():
    with connect() as db:
        rows = db.execute("""SELECT id,device_id,command,status,created_at,claimed_at,completed_at,result,error
          FROM commands ORDER BY created_at DESC LIMIT 100""").fetchall()
    return [dict(row) for row in rows]
