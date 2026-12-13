import io
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def test_device_lifecycle_and_zip_install_queue():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["NANZIOW_DATABASE"] = os.path.join(tmp, "test.sqlite3")
        os.environ["NANZIOW_ADMIN_TOKEN"] = "test-admin-token"
        from app import config, db
        config.settings = config.Settings(database_path=os.environ["NANZIOW_DATABASE"],
            admin_token=os.environ["NANZIOW_ADMIN_TOKEN"],
            package_directory=os.path.join(tmp, "packages"),
            screenshot_directory=os.path.join(tmp, "shots"))
        db.settings = config.settings
        from app.main import app
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            assert client.get("/").status_code == 200
            headers = {"Authorization": "Bearer test-admin-token"}
            from app import auth
            configured_auth = auth.settings
            auth.settings = config.Settings(admin_token="replace-with-a-long-random-secret")
            assert client.get("/api/v1/admin/devices").status_code == 503
            auth.settings = configured_auth
            assert client.get("/api/v1/admin/devices").status_code == 401
            assert client.get("/api/v1/admin/devices",
                              headers={"Authorization": "test-admin-token"}).status_code == 401
            assert client.get("/api/v1/admin/devices",
                              headers={"Authorization": "Bearer wrong-token"}).status_code == 401
            assert client.post("/api/v1/admin/devices", json={"name": "   "}, headers=headers).status_code == 422
            created = client.post("/api/v1/admin/devices", json={"name": "Living Room"},
                                  headers=headers)
            assert created.status_code == 200
            device = created.json()
            device_headers = {"Authorization": "Bearer " + device["device_token"]}
            beat = client.post("/api/v1/agent/heartbeat", json={"platform": "test"},
                               headers=device_headers)
            assert beat.status_code == 200
            invalid_source = client.post(f"/api/v1/admin/devices/{device['id']}/commands",
                json={"command": "add_source", "payload": {"media": ["video"], "name": "Test", "path": "/tmp"}},
                headers=headers)
            assert invalid_source.status_code == 422
            queued = client.post(f"/api/v1/admin/devices/{device['id']}/commands",
                                  json={"command": "ping"}, headers=headers)
            assert queued.status_code == 200
            command = client.get("/api/v1/agent/commands/next", headers=device_headers).json()["command"]
            assert command["name"] == "ping"
            done = client.post(f"/api/v1/agent/commands/{command['id']}/result",
                               json={"status": "completed", "result": {"pong": True}},
                               headers=device_headers)
            assert done.status_code == 200
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("plugin.video.demo/addon.xml",
                           '<addon id="plugin.video.demo" name="Demo" version="1.0.0"/>')
            malicious = io.BytesIO()
            with zipfile.ZipFile(malicious, "w") as z:
                z.writestr("plugin.video.demo/addon.xml",
                           '<addon id="plugin.video.demo" name="Demo" version="1.0.0"/>')
                z.writestr("../outside.txt", "not allowed")
            rejected = client.post("/api/v1/admin/packages", headers=headers,
                files={"file": ("malicious.zip", malicious.getvalue(), "application/zip")})
            assert rejected.status_code == 400
            linked_archive = io.BytesIO()
            with zipfile.ZipFile(linked_archive, "w") as z:
                z.writestr("plugin.video.linked/addon.xml",
                           '<addon id="plugin.video.linked" name="Linked" version="1.0.0"/>')
                link = zipfile.ZipInfo("plugin.video.linked/shortcut")
                link.create_system = 3
                link.external_attr = (0o120777 << 16)
                z.writestr(link, "../outside.txt")
            linked = client.post("/api/v1/admin/packages", headers=headers,
                files={"file": ("linked.zip", linked_archive.getvalue(), "application/zip")})
            assert linked.status_code == 400
            assert "link" in linked.json()["detail"]
            malformed_manifest = io.BytesIO()
            with zipfile.ZipFile(malformed_manifest, "w") as z:
                z.writestr("plugin.video.broken/addon.xml", "<addon id='plugin.video.broken'>")
            malformed = client.post("/api/v1/admin/packages", headers=headers,
                files={"file": ("broken.zip", malformed_manifest.getvalue(), "application/zip")})
            assert malformed.status_code == 400
            assert "valid XML" in malformed.json()["detail"]
            wrong_root_archive = io.BytesIO()
            with zipfile.ZipFile(wrong_root_archive, "w") as z:
                z.writestr("plugin.video.wrong/addon.xml",
                           '<manifest id="plugin.video.wrong"/>')
            wrong_root = client.post("/api/v1/admin/packages", headers=headers,
                files={"file": ("wrong-root.zip", wrong_root_archive.getvalue(), "application/zip")})
            assert wrong_root.status_code == 400
            assert "root element" in wrong_root.json()["detail"]
            upload = client.post("/api/v1/admin/packages", headers=headers,
                files={"file": ("demo.zip", archive.getvalue(), "application/zip")})
            assert upload.status_code == 200
            package = upload.json()
            assert package["addon_id"] == "plugin.video.demo"
            queued_install = client.post(f"/api/v1/admin/devices/{device['id']}/commands",
                json={"command": "install_zip", "payload": {"package_id": package["package_id"]}},
                headers=headers)
            assert queued_install.status_code == 200
            install = client.get("/api/v1/agent/commands/next", headers=device_headers).json()["command"]
            assert install["name"] == "install_zip"
            second_device = client.post("/api/v1/admin/devices", json={"name": "Second TV"},
                                        headers=headers).json()
            second_headers = {"Authorization": "Bearer " + second_device["device_token"]}
            forbidden_download = client.get(f"/api/v1/agent/packages/{package['package_id']}",
                                             headers=second_headers)
            assert forbidden_download.status_code == 403
            download = client.get(f"/api/v1/agent/packages/{package['package_id']}",
                                  headers=device_headers)
            assert download.status_code == 200
            assert download.content.startswith(b"PK")
            # A command abandoned by a stopped agent must fail, not be replayed.
            queued_ping = client.post(f"/api/v1/admin/devices/{device['id']}/commands",
                                      json={"command": "ping"}, headers=headers)
            assert queued_ping.status_code == 200
            abandoned = client.get("/api/v1/agent/commands/next", headers=device_headers).json()["command"]
            assert abandoned["name"] == "ping"
            with db.connect() as conn:
                conn.execute("UPDATE commands SET claimed_at=? WHERE id=?",
                             ("2000-01-01T00:00:00+00:00", abandoned["id"]))
                conn.commit()
            assert client.get("/api/v1/agent/commands/next", headers=device_headers).json()["command"] is None
            command_rows = client.get("/api/v1/admin/commands", headers=headers).json()
            expired = next(row for row in command_rows if row["id"] == abandoned["id"])
            assert expired["status"] == "failed"
            assert "stopped responding" in expired["error"]

            # Remote assistance: validation, long poll, screenshot upload/download.
            did = device["id"]

            def enq(name, payload=None):
                return client.post(f"/api/v1/admin/devices/{did}/commands",
                                   json={"command": name, "payload": payload or {}}, headers=headers)

            assert enq("input", {"action": "up"}).status_code == 200
            assert enq("input", {"action": "reboot"}).status_code == 422
            assert enq("send_text", {"text": ""}).status_code == 422
            assert enq("play", {"file": "/etc/passwd"}).status_code == 422
            assert enq("play", {"file": "plugin://plugin.video.demo/"}).status_code == 200
            assert enq("add_repository", {"url": "http://x.example/repo.zip"}).status_code == 422
            assert enq("add_repository", {"url": "https://x.example/repo.zip"}).status_code == 200
            assert enq("install_addon", {"addonid": "bad id"}).status_code == 422
            assert enq("install_addon", {"addonid": "plugin.video.demo"}).status_code == 200
            while True:  # drain everything queued so far
                pending = client.get("/api/v1/agent/commands/next", headers=device_headers).json()["command"]
                if not pending:
                    break
                client.post(f"/api/v1/agent/commands/{pending['id']}/result",
                            json={"status": "completed", "result": {}}, headers=device_headers)
            shot = enq("screenshot").json()
            claimed = client.get("/api/v1/agent/commands/next?wait=2", headers=device_headers).json()["command"]
            assert claimed["name"] == "screenshot" and claimed["id"] == shot["id"]
            shot_url = f"/api/v1/agent/commands/{shot['id']}/screenshot"
            png = b"\x89PNG\r\n\x1a\n" + b"0" * 32
            assert client.post(shot_url, content=b"not an image", headers=device_headers).status_code == 415
            assert client.post(shot_url, content=png, headers=second_headers).status_code == 404
            assert client.post(shot_url, content=png, headers=device_headers).status_code == 200
            assert client.get(f"/api/v1/admin/commands/{shot['id']}/screenshot").status_code == 401
            image = client.get(f"/api/v1/admin/commands/{shot['id']}/screenshot", headers=headers)
            assert image.status_code == 200 and image.content == png
            assert image.headers["content-type"] == "image/png"
            assert client.get("/api/v1/admin/commands/" + shot["id"], headers=headers).json()["command"] == "screenshot"
            assert client.get("/api/v1/admin/commands/not-a-command/screenshot", headers=headers).status_code == 404

            # Hardening: security headers, non-ASCII credentials, package listing/removal.
            index = client.get("/")
            assert index.headers["x-content-type-options"] == "nosniff"
            assert "script-src 'self'" in index.headers["content-security-policy"]
            assert client.get("/api/v1/admin/devices",
                              headers={"Authorization": "Bearer p\u00e4ss".encode("utf-8")}).status_code == 401
            assert client.get("/docs").status_code in (404, 405)
            assert client.get("/api/v1/admin/packages").status_code == 401
            listed = client.get("/api/v1/admin/packages", headers=headers).json()
            assert [p["id"] for p in listed] == [package["package_id"]]
            assert client.delete(f"/api/v1/admin/packages/{package['package_id']}", headers=headers).status_code == 204
            assert client.delete(f"/api/v1/admin/packages/{package['package_id']}", headers=headers).status_code == 404
            assert client.get(f"/api/v1/agent/packages/{package['package_id']}", headers=device_headers).status_code == 404
            assert client.get("/api/v1/admin/packages", headers=headers).json() == []

            assert client.delete(f"/api/v1/admin/devices/{device['id']}", headers=headers).status_code == 204
            assert client.post("/api/v1/agent/heartbeat", json={}, headers=device_headers).status_code == 401
