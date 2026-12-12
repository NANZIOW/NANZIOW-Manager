# Kodi Python 3 service add-on. Uses only Kodi modules and Python standard library.
import json
import platform
import time
import urllib.error
import urllib.request

import xbmc
import xbmcaddon
import xbmcgui

ADDON = xbmcaddon.Addon()
VERSION = ADDON.getAddonInfo("version")
USER_AGENT = "NANZIOW-Kodi-Agent/" + VERSION

def request(url, token, method="GET", body=None, timeout=12):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("User-Agent", USER_AGENT)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw) if raw else {}

def rpc(method, params=None):
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}
    req = urllib.request.Request("http://127.0.0.1:8080/jsonrpc",
                                 data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))

def execute(command):
    name, payload = command.get("name"), command.get("payload") or {}
    if name == "ping":
        return {"pong": True}
    if name == "list_addons":
        result = rpc("Addons.GetAddons", {"type": "unknown", "properties": ["name", "enabled"]})
        return {"addons": result.get("result", {}).get("addons", [])}
    if name == "notify":
        message = payload.get("message", "")
        if not isinstance(message, str) or not message or len(message) > 180:
            raise ValueError("Invalid notification message")
        xbmcgui.Dialog().notification("NANZIOW Manager", message)
        return {"shown": True}
    raise ValueError("Unsupported command")

def main():
    monitor = xbmc.Monitor()
    api_url = ADDON.getSetting("api_url").strip().rstrip("/")
    token = ADDON.getSetting("device_token").strip()
    try:
        interval = max(10, min(300, int(ADDON.getSetting("poll_interval") or "30")))
    except ValueError:
        interval = 30
    if not api_url.startswith("https://") and not api_url.startswith("http://"):
        xbmc.log("NANZIOW: invalid API URL", xbmc.LOGERROR)
        return
    if not token:
        xbmc.log("NANZIOW: device token not configured", xbmc.LOGWARNING)
        return
    while not monitor.abortRequested():
        try:
            request(api_url + "/api/v1/agent/heartbeat", token, "POST", {
                "kodi_version": xbmc.getInfoLabel("System.BuildVersion"),
                "addon_version": VERSION,
                "platform": platform.platform()
            })
            item = request(api_url + "/api/v1/agent/commands/next", token).get("command")
            if item:
                try:
                    result = execute(item)
                    body = {"status": "completed", "result": result}
                except Exception as exc:
                    body = {"status": "failed", "error": str(exc)[:300], "result": {}}
                request(api_url + "/api/v1/agent/commands/" + item["id"] + "/result",
                        token, "POST", body)
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            xbmc.log("NANZIOW agent network/command error: " + str(exc), xbmc.LOGWARNING)
        if monitor.waitForAbort(interval):
            break

if __name__ == "__main__":
    main()
