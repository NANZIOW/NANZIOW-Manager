"""Exercise the Kodi service add-on against stubbed Kodi modules (no Kodi or FastAPI needed)."""
import importlib.util
import json
import sys
import types
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

ADDON_DIR = Path(__file__).resolve().parents[2] / "kodi_addon"


class FakeMonitor:
    """Aborts after ``cycles`` calls to waitForAbort so main() terminates."""
    cycles = 1

    def __init__(self):
        self.waits = []

    def abortRequested(self):
        return len(self.waits) >= self.cycles

    def waitForAbort(self, seconds=0):
        self.waits.append(seconds)
        return len(self.waits) >= self.cycles


@pytest.fixture()
def agent(tmp_path, monkeypatch):
    settings = {"api_url": "https://manager.example", "device_token": "tok", "poll_interval": "30"}
    logs, notifications, builtins = [], [], []

    xbmc = types.ModuleType("xbmc")
    xbmc.LOGERROR, xbmc.LOGWARNING = 4, 3
    xbmc.log = lambda msg, level=0: logs.append(msg)
    xbmc.Monitor = FakeMonitor
    xbmc.getInfoLabel = lambda label: "21.0"
    xbmc.executebuiltin = lambda cmd: builtins.append(cmd)
    xbmc.executeJSONRPC = lambda raw: json.dumps({"result": {}})

    xbmcaddon = types.ModuleType("xbmcaddon")

    class Addon:
        def getAddonInfo(self, key):
            return "0.4.0"

        def getSetting(self, key):
            return settings[key]

    xbmcaddon.Addon = Addon

    xbmcgui = types.ModuleType("xbmcgui")

    class Dialog:
        def notification(self, title, message):
            notifications.append(message)

    xbmcgui.Dialog = Dialog

    xbmcvfs = types.ModuleType("xbmcvfs")
    xbmcvfs.translatePath = lambda p: str(tmp_path / p.replace("special://", "").replace("/", "_"))
    xbmcvfs.exists = lambda p: Path(p).exists()
    xbmcvfs.mkdirs = lambda p: Path(p).mkdir(parents=True, exist_ok=True) or True

    def copy(src, dst):
        Path(dst).write_bytes(Path(src).read_bytes())
        return True

    xbmcvfs.copy = copy

    class File:
        def __init__(self, path, mode="r"):
            self.f = open(path, mode)

        def write(self, data):
            self.f.write(data)

        def close(self):
            self.f.close()

    xbmcvfs.File = File
    for name, mod in {"xbmc": xbmc, "xbmcaddon": xbmcaddon, "xbmcgui": xbmcgui, "xbmcvfs": xbmcvfs}.items():
        monkeypatch.setitem(sys.modules, name, mod)

    spec = importlib.util.spec_from_file_location("nanziow_service", ADDON_DIR / "service.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.t = types.SimpleNamespace(settings=settings, logs=logs, notifications=notifications,
                                     builtins=builtins, tmp=tmp_path)
    return module


def test_notify_and_validation(agent):
    assert agent.execute({"name": "notify", "payload": {"message": "hi"}}) == {"shown": True}
    assert agent.t.notifications == ["hi"]
    with pytest.raises(ValueError):
        agent.execute({"name": "notify", "payload": {"message": "x" * 181}})
    with pytest.raises(ValueError):
        agent.execute({"name": "nope", "payload": {}})
    with pytest.raises(ValueError):
        agent.execute({"name": "enable_addon", "payload": {"addonid": "bad id"}})


def test_add_and_remove_source_keeps_backup(agent):
    result = agent.execute({"name": "add_source",
                            "payload": {"media": "video", "name": "NAS", "path": "smb://nas/movies"}})
    assert result["added"] == "NAS"
    sources_path = Path(agent.source_file())
    root = ET.parse(sources_path).getroot()
    assert root.find("video/source/name").text == "NAS"
    with pytest.raises(ValueError):  # duplicate name
        agent.execute({"name": "add_source",
                       "payload": {"media": "video", "name": "NAS", "path": "smb://nas/other"}})
    agent.execute({"name": "remove_source", "payload": {"media": "video", "name": "NAS"}})
    assert ET.parse(sources_path).getroot().find("video/source") is None
    assert Path(str(sources_path) + ".nanziow.bak").exists()


def test_settings_are_reread_and_https_enforced(agent):
    agent.t.settings["api_url"] = "http://insecure.example"
    sent = []
    agent.request = lambda *a, **k: sent.append(a) or {}
    agent.main()
    assert sent == []  # refuses to talk plain HTTP
    assert any("HTTPS" in line for line in agent.t.logs)


def test_main_cycle_heartbeat_command_and_result(agent):
    calls = []

    def fake_request(url, token, method="GET", body=None, timeout=12):
        calls.append((method, url.replace("https://manager.example", ""), body))
        if url.endswith("/heartbeat"):
            return {"ok": True, "poll_interval": 45}
        if url.endswith("/commands/next"):
            return {"command": {"id": "c1", "name": "ping", "payload": {}}}
        return {"ok": True}

    agent.request = fake_request
    agent.main()
    paths = [c[1] for c in calls]
    assert paths == ["/api/v1/agent/heartbeat", "/api/v1/agent/commands/next",
                     "/api/v1/agent/commands/c1/result"]
    assert calls[-1][2] == {"status": "completed", "result": {"pong": True}}


def test_failure_backs_off(agent):
    def boom(*a, **k):
        raise OSError("down")

    agent.request = boom
    monitors = []
    original = agent.xbmc.Monitor

    class Spy(original):
        def __init__(self):
            super().__init__()
            monitors.append(self)

    agent.xbmc.Monitor = Spy
    agent.main()
    assert monitors[0].waits[0] > 30  # backed off beyond the configured interval
