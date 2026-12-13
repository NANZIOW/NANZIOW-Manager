import asyncio
import hashlib
import io
import json
import os
import sqlite3
import time
import uuid
import zipfile
import xml.etree.ElementTree as ET
from contextlib import asynccontextmanager
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone, timedelta
from fastapi import Depends, FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from . import __version__
from .auth import hash_token, new_device_token, require_admin, require_device
from .config import settings
from .db import connect, init_db, prune_old_commands, transaction
from .remote import REMOTE_COMMANDS, validate_remote_command
from .schemas import DeviceCreate, Heartbeat, CommandCreate, CommandResult

def now():
    return datetime.now(timezone.utc).isoformat()


SCREENSHOT_MAX_BYTES = 8 * 1024 * 1024
SCREENSHOT_TYPES = (("png", "image/png"), ("jpg", "image/jpeg"))


def prune_screenshots():
    """Screenshots can show private content: delete them after a short retention."""
    folder = Path(settings.screenshot_directory)
    if not folder.is_dir():
        return
    cutoff = time.time() - settings.screenshot_retention_hours * 3600
    for item in folder.iterdir():
        try:
            if item.is_file() and item.suffix in {".png", ".jpg"} and item.stat().st_mtime < cutoff:
                item.unlink()
        except OSError:
            pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    Path(settings.package_directory).mkdir(parents=True, exist_ok=True)
    Path(settings.screenshot_directory).mkdir(parents=True, exist_ok=True)
    init_db()
    prune_old_commands(settings.command_retention_days)
    prune_screenshots()
    yield


# The interactive API docs load third-party scripts (blocked by our CSP) and expose the API
# surface without authentication, so they are opt-in: set NANZIOW_ENABLE_DOCS=1 for local use.
_docs = os.getenv("NANZIOW_ENABLE_DOCS", "").lower() in {"1", "true", "yes"}
app = FastAPI(title="NANZIOW Manager API", version=__version__, lifespan=lifespan,
              docs_url="/docs" if _docs else None, redoc_url=None,
              openapi_url="/openapi.json" if _docs else None)
if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["GET", "POST", "DELETE"], allow_headers=["Authorization", "Content-Type"])

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Content-Security-Policy": ("default-src 'self'; script-src 'self'; style-src 'self'; "
                                "img-src 'self' data: blob:; connect-src 'self'; base-uri 'none'; "
                                "form-action 'self'; frame-ancestors 'none'"),
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    for key, value in SECURITY_HEADERS.items():
        if key == "Content-Security-Policy" and request.url.path == "/docs":
            continue  # Swagger UI needs its CDN assets; only reachable with NANZIOW_ENABLE_DOCS=1
        response.headers.setdefault(key, value)
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response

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

@app.post("/api/v1/admin/packages", dependencies=[Depends(require_admin)])
async def upload_package(file: UploadFile = File(...)):
    filename = Path((file.filename or "addon.zip").replace("\\", "/")).name
    if not filename.lower().endswith(".zip"):
        raise HTTPException(status_code=415, detail="Only ZIP files are accepted")
    data = await file.read(50 * 1024 * 1024 + 1)
    if len(data) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="ZIP exceeds the 50 MB limit")
    if not data:
        raise HTTPException(status_code=400, detail="Empty ZIP file")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 1500 or sum(x.file_size for x in entries) > 200 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="ZIP contains too many files or expands beyond 200 MB")
            for item in entries:
                p = PurePosixPath(item.filename)
                is_symlink = (item.external_attr >> 16) & 0o170000 == 0o120000
                if p.is_absolute() or ".." in p.parts or "\\" in item.filename or is_symlink:
                    raise HTTPException(status_code=400, detail="Unsafe path or link in ZIP")
            manifests = [x for x in entries if len(PurePosixPath(x.filename).parts) == 2 and PurePosixPath(x.filename).name == "addon.xml"]
            if len(manifests) != 1:
                raise HTTPException(status_code=400, detail="ZIP must contain exactly one top-level add-on folder with addon.xml")
            manifest_path = manifests[0].filename
            addon_folder = PurePosixPath(manifest_path).parts[0]
            if manifests[0].flag_bits & 0x1:
                raise HTTPException(status_code=400, detail="Encrypted add-on manifests are not supported")
            root = ET.fromstring(archive.read(manifest_path))
            if root.tag != "addon":
                raise HTTPException(status_code=400, detail="addon.xml root element must be <addon>")
            addon_id = root.attrib.get("id", "")
            if not addon_id or addon_id != addon_folder or len(addon_id) > 180:
                raise HTTPException(status_code=400, detail="Add-on ID must match the ZIP's top-level folder")
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid ZIP archive")
    except ET.ParseError:
        raise HTTPException(status_code=400, detail="Add-on addon.xml is not valid XML")
    package_id = str(uuid.uuid4())
    package_path = Path(settings.package_directory) / (package_id + ".zip")
    package_path.parent.mkdir(parents=True, exist_ok=True)
    package_path.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    with connect() as db:
        db.execute("INSERT INTO packages(id,addon_id,filename,storage_path,sha256,created_at) VALUES(?,?,?,?,?,?)",
                   (package_id, addon_id, filename, str(package_path), digest, now()))
        db.commit()
    return {"package_id": package_id, "addon_id": addon_id, "filename": filename,
            "sha256": digest, "size": len(data), "confirmation_required_on_kodi": True}

@app.get("/api/v1/admin/packages", dependencies=[Depends(require_admin)])
def list_packages():
    with connect() as db:
        rows = db.execute("""SELECT id,addon_id,filename,sha256,created_at FROM packages
          ORDER BY created_at DESC LIMIT 200""").fetchall()
    return [dict(row) for row in rows]

@app.delete("/api/v1/admin/packages/{package_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_package(package_id: str):
    with connect() as db:
        row = db.execute("SELECT storage_path FROM packages WHERE id=?", (package_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Package not found")
        db.execute("DELETE FROM packages WHERE id=?", (package_id,))
    try:
        Path(row["storage_path"]).unlink(missing_ok=True)
    except OSError:
        pass
    return Response(status_code=204)

@app.get("/api/v1/agent/packages/{package_id}")
def download_package(package_id: str, device_id: str = Depends(require_device)):
    with connect() as db:
        row = db.execute("SELECT filename,storage_path FROM packages WHERE id=?", (package_id,)).fetchone()
        authorized = False
        if row:
            running = db.execute("""SELECT payload FROM commands
              WHERE device_id=? AND command='install_zip' AND status='running'""",
              (device_id,)).fetchall()
            for command in running:
                try:
                    if json.loads(command["payload"]).get("package_id") == package_id:
                        authorized = True
                        break
                except (TypeError, ValueError):
                    continue
    if not row or not Path(row["storage_path"]).is_file():
        raise HTTPException(status_code=404, detail="Package not found")
    if not authorized:
        raise HTTPException(status_code=403, detail="Package is not assigned to this device")
    return FileResponse(row["storage_path"], media_type="application/zip",
                        filename=Path(row["filename"]).name)

@app.post("/api/v1/agent/heartbeat")
def heartbeat(body: Heartbeat, device_id: str = Depends(require_device)):
    with connect() as db:
        db.execute("""UPDATE devices SET last_seen=?,kodi_version=?,addon_version=?,platform=?
          WHERE id=?""", (now(), body.kodi_version, body.addon_version, body.platform, device_id))
        db.commit()
    return {"ok": True, "poll_interval": settings.poll_interval}

def _claim_once(device_id: str):
    with transaction() as db:
        # Never replay a command automatically: it may have partially changed Kodi state.
        stale_before = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
        db.execute("""UPDATE commands SET status='failed',completed_at=?,
          error='Agent stopped responding while command was running'
          WHERE device_id=? AND status='running' AND claimed_at IS NOT NULL AND claimed_at<?""",
          (now(), device_id, stale_before))
        row = db.execute("""SELECT id,command,payload FROM commands
          WHERE device_id=? AND status='pending' ORDER BY created_at LIMIT 1""", (device_id,)).fetchone()
        if not row:
            return {"command": None}
        db.execute("UPDATE commands SET status='running',claimed_at=? WHERE id=? AND status='pending'",
                   (now(), row["id"]))
        return {"command": {"id": row["id"], "name": row["command"], "payload": json.loads(row["payload"])}}

@app.get("/api/v1/agent/commands/next")
async def claim_command(wait: int = Query(0, ge=0, le=30), device_id: str = Depends(require_device)):
    """Return the next pending command. With ``wait`` > 0 the request is held open (long poll)
    until a command arrives or ``wait`` seconds pass, so remote control feels immediate."""
    deadline = time.monotonic() + wait
    while True:
        result = await run_in_threadpool(_claim_once, device_id)
        if result["command"] or time.monotonic() >= deadline:
            return result
        await asyncio.sleep(1)

@app.post("/api/v1/agent/commands/{command_id}/screenshot")
async def upload_screenshot(command_id: str, request: Request, device_id: str = Depends(require_device)):
    try:
        cid = str(uuid.UUID(command_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Command not found")
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > SCREENSHOT_MAX_BYTES:
        raise HTTPException(status_code=413, detail="Screenshot exceeds the 8 MB limit")
    data = await request.body()
    if len(data) > SCREENSHOT_MAX_BYTES:
        raise HTTPException(status_code=413, detail="Screenshot exceeds the 8 MB limit")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
    elif data.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
    else:
        raise HTTPException(status_code=415, detail="Screenshot must be a PNG or JPEG image")
    with connect() as db:
        row = db.execute("""SELECT 1 FROM commands WHERE id=? AND device_id=?
          AND command='screenshot' AND status='running'""", (cid, device_id)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Running screenshot command not found")
    folder = Path(settings.screenshot_directory)
    folder.mkdir(parents=True, exist_ok=True)
    for other, _ in SCREENSHOT_TYPES:
        (folder / f"{cid}.{other}").unlink(missing_ok=True)
    (folder / f"{cid}.{ext}").write_bytes(data)
    prune_screenshots()
    return {"ok": True, "size": len(data)}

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
    allowed = {"ping", "list_addons", "notify", "enable_addon", "disable_addon",
               "list_sources", "add_source", "remove_source", "list_repositories",
               "refresh_repositories", "install_zip"} | REMOTE_COMMANDS
    if body.command not in allowed:
        raise HTTPException(status_code=422, detail=f"Unsupported command. Allowed: {', '.join(sorted(allowed))}")
    if body.command == "notify":
        message = body.payload.get("message", "")
        if not isinstance(message, str) or not message.strip() or len(message) > 180:
            raise HTTPException(status_code=422, detail="notify requires a message of 1-180 characters")
    if body.command in {"enable_addon", "disable_addon"}:
        addon_id = body.payload.get("addonid", "")
        if not isinstance(addon_id, str) or not addon_id or len(addon_id) > 180 or any(c.isspace() for c in addon_id):
            raise HTTPException(status_code=422, detail="A valid add-on ID is required")
    if body.command in {"add_source", "remove_source"}:
        media, name = body.payload.get("media", "video"), body.payload.get("name", "")
        if not isinstance(media, str) or media not in {"video", "music", "pictures", "programs", "files"}:
            raise HTTPException(status_code=422, detail="Invalid media type")
        if not isinstance(name, str) or not name.strip() or len(name) > 80:
            raise HTTPException(status_code=422, detail="Source name must contain 1-80 characters")
        if body.command == "add_source":
            path = body.payload.get("path", "")
            if not isinstance(path, str) or not path.strip() or len(path) > 500:
                raise HTTPException(status_code=422, detail="Source path must contain 1-500 characters")
    if body.command == "install_zip":
        package_id = body.payload.get("package_id", "")
        if not isinstance(package_id, str) or not package_id:
            raise HTTPException(status_code=422, detail="package_id is required")
        with connect() as db:
            if not db.execute("SELECT 1 FROM packages WHERE id=?", (package_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Package not found")
    if body.command in REMOTE_COMMANDS:
        validate_remote_command(body.command, body.payload)
    command_id = str(uuid.uuid4())
    with connect() as db:
        if not db.execute("SELECT 1 FROM devices WHERE id=?", (device_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Device not found")
        queued = db.execute("SELECT COUNT(*) FROM commands WHERE device_id=? AND status='pending'",
                            (device_id,)).fetchone()[0]
        if queued >= 50:
            raise HTTPException(status_code=429, detail="Too many pending commands for this device")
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

@app.get("/api/v1/admin/commands/{command_id}", dependencies=[Depends(require_admin)])
def get_command(command_id: str):
    with connect() as db:
        row = db.execute("""SELECT id,device_id,command,status,created_at,claimed_at,completed_at,result,error
          FROM commands WHERE id=?""", (command_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Command not found")
    return dict(row)

@app.get("/api/v1/admin/commands/{command_id}/screenshot", dependencies=[Depends(require_admin)])
def get_screenshot(command_id: str):
    try:
        cid = str(uuid.UUID(command_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    for ext, media_type in SCREENSHOT_TYPES:
        path = Path(settings.screenshot_directory) / f"{cid}.{ext}"
        if path.is_file():
            return FileResponse(path, media_type=media_type, headers={"Cache-Control": "no-store"})
    raise HTTPException(status_code=404, detail="Screenshot not found (it may have expired)")

# Serve the dashboard from the same origin when its static files are present.
if os.getenv("NANZIOW_DASHBOARD_DIR"):
    dashboard_dir = Path(os.environ["NANZIOW_DASHBOARD_DIR"])
else:
    candidates = [Path(__file__).resolve().parents[2] / "dashboard",
                  Path(__file__).resolve().parents[1] / "dashboard",
                  Path("../dashboard")]
    dashboard_dir = next((p for p in candidates if p.is_dir()), candidates[0])
if dashboard_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(dashboard_dir), html=True), name="dashboard")
