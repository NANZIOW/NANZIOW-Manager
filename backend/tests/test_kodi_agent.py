"""Exercise the Kodi service add-on against stubbed Kodi modules (no Kodi or FastAPI needed)."""
import importlib.util
import io
import json
import sys
import types
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

ADDON_DIR = Path(__file__).resolve().parents[2] / "kodi_addon"


class FakeMonitor:
    """Aborts after ``cycles`` calls to waitForAbort so main() terminates."""
    cycles = 1

    def __init__(self):
        self.waits = []
        self.checks = 0

    def abortRequested(self):
        self.checks += 1
        return self.checks > self.cycles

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
    rpc_calls, rpc_results = [], {}
    xbmc.sleep = lambda ms: None

    def executebuiltin(cmd):
        builtins.append(cmd)
        if cmd.startswith("TakeScreenshot("):  # Kodi writes the PNG to the requested path
            Path(cmd.split('"')[1]).write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 20)

    def executeJSONRPC(raw):
        call = json.loads(raw)
        rpc_calls.append((call["method"], call["params"]))
        outcome = rpc_results.get(call["method"], {"result": {}})
        return json.dumps(outcome)

    xbmc.executebuiltin = executebuiltin
    xbmc.executeJSONRPC = executeJSONRPC

    xbmcaddon = types.ModuleType("xbmcaddon")

    class Addon:
        def getAddonInfo(self, key):
            return "0.4.0"

        def getSetting(self, key):
            return settings.get(key, "")  # Kodi returns "" for unknown keys

    xbmcaddon.Addon = Addon

    xbmcgui = types.ModuleType("xbmcgui")

    class Dialog:
        def notification(self, title, message, icon="", time=0):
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
    xbmcvfs.delete = lambda p: Path(p).unlink(missing_ok=True) or True

    class File:
        def __init__(self, path, mode="r"):
            self.f = open(path, mode if "w" in mode or "b" in mode else "rb")

        def write(self, data):
            self.f.write(data)

        def readBytes(self):
            return bytearray(Path(self.f.name).read_bytes())

        def close(self):
            self.f.close()

    xbmcvfs.File = File
    for name, mod in {"xbmc": xbmc, "xbmcaddon": xbmcaddon, "xbmcgui": xbmcgui, "xbmcvfs": xbmcvfs}.items():
        monkeypatch.setitem(sys.modules, name, mod)

    spec = importlib.util.spec_from_file_location("nanziow_service", ADDON_DIR / "service.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.t = types.SimpleNamespace(settings=settings, logs=logs, notifications=notifications,
                                     builtins=builtins, tmp=tmp_path, rpc_calls=rpc_calls,
                                     rpc_results=rpc_results)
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
        if "/commands/next" in url:
            return {"command": {"id": "c1", "name": "ping", "payload": {}}}
        return {"ok": True}

    agent.request = fake_request
    agent.main()
    paths = [c[1] for c in calls]
    assert paths == ["/api/v1/agent/heartbeat", "/api/v1/agent/commands/next?wait=20",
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


def make_zip(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name, content in files.items():
            z.writestr(name, content)
    return buffer.getvalue()


REPO_XML = ('<addon id="repository.demo" name="Demo repo" version="1.0.0">'
            '<extension point="xbmc.addon.repository" name="Demo"/></addon>')


def test_input_text_and_play(agent):
    agent.execute({"name": "input", "payload": {"action": "up"}})
    agent.execute({"name": "input", "payload": {"action": "volumeup"}})
    agent.execute({"name": "send_text", "payload": {"text": "hello", "done": True}})
    agent.execute({"name": "play", "payload": {"file": "plugin://plugin.video.demo/?x=1"}})
    methods = [c[0] for c in agent.t.rpc_calls]
    assert methods == ["Input.Up", "Input.ExecuteAction", "Input.SendText", "Player.Open"]
    assert agent.t.rpc_calls[1][1] == {"action": "volumeup"}
    for bad in ({"action": "reboot"}, {}):
        with pytest.raises(ValueError):
            agent.execute({"name": "input", "payload": bad})
    with pytest.raises(ValueError):
        agent.execute({"name": "play", "payload": {"file": "special://home/secret"}})
    with pytest.raises(ValueError):
        agent.execute({"name": "play", "payload": {"file": "/etc/passwd"}})


def test_open_addon_requires_enabled_addon(agent):
    agent.t.rpc_results["Addons.GetAddonDetails"] = {"result": {"addon": {"enabled": True, "name": "Demo"}}}
    assert agent.execute({"name": "open_addon", "payload": {"addonid": "plugin.video.demo"}})["opened"] == "plugin.video.demo"
    assert "RunAddon(plugin.video.demo)" in agent.t.builtins
    agent.t.rpc_results["Addons.GetAddonDetails"] = {"result": {"addon": {"enabled": False}}}
    with pytest.raises(ValueError):
        agent.execute({"name": "open_addon", "payload": {"addonid": "plugin.video.demo"}})
    with pytest.raises(ValueError):
        agent.execute({"name": "open_addon", "payload": {"addonid": "bad id;rm"}})


def test_install_addon_from_repository(agent):
    agent.t.rpc_results["Addons.GetAddonDetails"] = {"result": {"addon": {"enabled": True, "version": "2.0"}}}
    result = agent.execute({"name": "install_addon", "payload": {"addonid": "plugin.video.demo"}})
    assert result["installed"] is True and result["version"] == "2.0"
    assert "InstallAddon(plugin.video.demo)" in agent.t.builtins
    # Kodi reports an error while the add-on is not installed -> polling gives up
    agent.t.rpc_results["Addons.GetAddonDetails"] = {"error": {"message": "Invalid params"}}
    result = agent.execute({"name": "install_addon", "payload": {"addonid": "plugin.video.demo"}})
    assert result["installed"] is False


def test_add_repository_downloads_validates_and_installs(agent, monkeypatch):
    seen = {}

    def fake_download(url, headers=None, limit=0, timeout=0):
        seen["url"], seen["headers"] = url, headers
        return make_zip({"repository.demo/addon.xml": REPO_XML})

    agent.download_bytes = fake_download
    result = agent.execute({"name": "add_repository", "payload": {"url": "https://repo.example/repo.zip"}})
    assert result["addonid"] == "repository.demo" and result["enabled"] is True
    assert seen["headers"] is None  # the device token is never sent to third-party hosts
    assert (agent.t.tmp / "home_addons" / "repository.demo" / "addon.xml").exists()
    assert "UpdateAddonRepos" in agent.t.builtins
    for bad in ("http://repo.example/repo.zip", "https://repo.example/page.html", "ftp://x/repo.zip"):
        with pytest.raises(ValueError):
            agent.execute({"name": "add_repository", "payload": {"url": bad}})
    # a normal add-on (no repository extension point) is refused as a "repository"
    agent.download_bytes = lambda *a, **k: make_zip({"plugin.video.x/addon.xml": '<addon id="plugin.video.x" version="1"/>'})
    with pytest.raises(ValueError, match="not a Kodi repository"):
        agent.execute({"name": "add_repository", "payload": {"url": "https://repo.example/x.zip"}})


def test_zip_install_rejects_unsafe_archives(agent):
    with pytest.raises(ValueError, match="Unsafe"):
        agent.install_zip_local(make_zip({"plugin.video.x/addon.xml": '<addon id="plugin.video.x" version="1"/>',
                                          "../evil.txt": "x"}))
    with pytest.raises(ValueError, match="folder name"):
        agent.install_zip_local(make_zip({"plugin.video.x/addon.xml": '<addon id="other.id" version="1"/>'}))
    with pytest.raises(ValueError, match="inside the add-on folder"):
        agent.install_zip_local(make_zip({"plugin.video.x/addon.xml": '<addon id="plugin.video.x" version="1"/>',
                                          "stray.txt": "x"}))


def test_screenshot_is_uploaded_with_command_id(agent):
    uploads = []
    agent.API_URL, agent.DEVICE_TOKEN = "https://manager.example", "tok"  # normally set by main()
    agent.upload = lambda url, token, data, kind: uploads.append((url, token, data[:4], kind))
    cid = "11111111-1111-1111-1111-111111111111"
    result = agent.execute({"id": cid, "name": "screenshot", "payload": {}})
    assert result["captured"] is True
    assert uploads[0][0] == "https://manager.example/api/v1/agent/commands/" + cid + "/screenshot"
    assert uploads[0][3] == "image/png"
    assert not list(agent.t.tmp.glob("*nanziow-*.png"))  # temp file removed


def test_remote_commands_can_be_disabled_and_announce_session(agent):
    item = {"id": "c", "name": "input", "payload": {"action": "up"}}
    denied = agent.run_command(item, allow_remote=False, notify=True)
    assert denied["status"] == "failed" and "turned off" in denied["error"]
    assert agent.t.rpc_calls == []
    ok = agent.run_command(item, allow_remote=True, notify=True)
    assert ok["status"] == "completed"
    assert agent.t.notifications == ["Remote assistance in progress"]
    agent.run_command(item, allow_remote=True, notify=True)  # same session: no second notification
    assert len(agent.t.notifications) == 1
    # non-remote commands are not blocked by the switch
    assert agent.run_command({"id": "p", "name": "ping", "payload": {}}, False, True)["status"] == "completed"


def test_consent_features_are_not_active_by_default(agent):
    api_url, token, interval, allow_remote, notify = agent.read_config()
    assert allow_remote is True and notify is False
    # the settings screen does not offer the switches yet
    settings_xml = (ADDON_DIR / "resources" / "settings.xml").read_text(encoding="utf-8")
    assert "allow_remote_control" not in settings_xml and "notify_assist" not in settings_xml
