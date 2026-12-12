import os
import sys
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def test_device_lifecycle():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["NANZIOW_DATABASE"] = os.path.join(tmp, "test.sqlite3")
        os.environ["NANZIOW_ADMIN_TOKEN"] = "test-admin-token"
        from app import config, db
        config.settings = config.Settings(database_path=os.environ["NANZIOW_DATABASE"],
                                          admin_token=os.environ["NANZIOW_ADMIN_TOKEN"])
        db.settings = config.settings
        from app.main import app
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            headers = {"Authorization": "Bearer test-admin-token"}
            created = client.post("/api/v1/admin/devices", json={"name": "Living Room"},
                                  headers=headers)
            assert created.status_code == 200
            device = created.json()
            device_headers = {"Authorization": "Bearer " + device["device_token"]}
            beat = client.post("/api/v1/agent/heartbeat", json={"platform": "test"},
                               headers=device_headers)
            assert beat.status_code == 200
            queued = client.post(f"/api/v1/admin/devices/{device['id']}/commands",
                                  json={"command": "ping"}, headers=headers)
            assert queued.status_code == 200
            command = client.get("/api/v1/agent/commands/next", headers=device_headers).json()["command"]
            assert command["name"] == "ping"
            done = client.post(f"/api/v1/agent/commands/{command['id']}/result",
                               json={"status": "completed", "result": {"pong": True}},
                               headers=device_headers)
            assert done.status_code == 200
