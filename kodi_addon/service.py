# Kodi Python 3 service add-on. All management requests are authenticated outbound HTTPS.
import json
import platform
import uuid
import urllib.request
import xml.etree.ElementTree as ET

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

ADDON = xbmcaddon.Addon()
VERSION = ADDON.getAddonInfo("version")
MAX_BACKOFF = 300
USER_AGENT = "NANZIOW-Kodi-Agent/" + VERSION
MEDIA_TYPES = {"video", "music", "pictures", "programs", "files"}
API_URL = ""
DEVICE_TOKEN = ""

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
    raw = xbmc.executeJSONRPC(json.dumps(payload))
    result = json.loads(raw)
    if "error" in result:
        raise RuntimeError(result["error"].get("message", "Kodi JSON-RPC error"))
    return result.get("result", {})

def source_file():
    return xbmcvfs.translatePath("special://userdata/sources.xml")

def read_sources():
    path = source_file()
    if not xbmcvfs.exists(path):
        return ET.Element("sources"), []
    try:
        root = ET.parse(path).getroot()
    except (ET.ParseError, OSError):
        raise RuntimeError("Kodi sources.xml is unreadable; no changes were made")
    items = []
    for media in root:
        if media.tag not in MEDIA_TYPES:
            continue
        for source in media.findall("source"):
            items.append({"media": media.tag, "name": source.findtext("name", default=""),
                          "paths": [p.text or "" for p in source.findall("path")]})
    return root, items

def write_sources(root):
    path = source_file()
    backup = path + ".nanziow.bak"
    if xbmcvfs.exists(path) and not xbmcvfs.exists(backup):
        if not xbmcvfs.copy(path, backup):
            raise RuntimeError("Could not create sources.xml backup")
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    handle = xbmcvfs.File(path, "w")
    try:
        handle.write(data)
    finally:
        handle.close()

def manage_source(action, payload):
    media, name = payload.get("media", "video"), payload.get("name", "")
    if media not in MEDIA_TYPES:
        raise ValueError("Unsupported media type")
    if not isinstance(name, str) or not name.strip() or len(name) > 80:
        raise ValueError("Source name must contain 1-80 characters")
    root, _ = read_sources()
    section = root.find(media)
    if section is None:
        section = ET.SubElement(root, media)
    matches = [s for s in section.findall("source") if s.findtext("name", "") == name]
    if action == "remove_source":
        if not matches:
            raise ValueError("Source not found")
        for source in matches:
            section.remove(source)
        write_sources(root)
        return {"removed": name, "media": media}
    location = payload.get("path", "")
    if not isinstance(location, str) or not location.strip() or len(location) > 500:
        raise ValueError("Source path must contain 1-500 characters")
    if matches:
        raise ValueError("A source with this name already exists in this media section")
    source = ET.SubElement(section, "source")
    ET.SubElement(source, "name").text = name.strip()
    ET.SubElement(source, "path").text = location.strip()
    ET.SubElement(source, "allowsharing").text = "true"
    write_sources(root)
    return {"added": name.strip(), "media": media, "path": location.strip()}

def download_package(api_url, token, package_id):
    try:
        safe_id = str(uuid.UUID(package_id))
    except (ValueError, TypeError):
        raise ValueError("Invalid package ID")
    req = urllib.request.Request(api_url + "/api/v1/agent/packages/" + safe_id,
        headers={"Authorization": "Bearer " + token, "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = response.read(50 * 1024 * 1024 + 1)
    if not data or len(data) > 50 * 1024 * 1024 or not data.startswith(b"PK"):
        raise ValueError("Downloaded ZIP is empty, too large or invalid")
    xbmcvfs.mkdirs(xbmcvfs.translatePath("special://home/addons/packages"))
    destination = xbmcvfs.translatePath("special://home/addons/packages/nanziow-" + safe_id + ".zip")
    handle = xbmcvfs.File(destination, "wb")
    try:
        handle.write(data)
    finally:
        handle.close()
    return destination

def execute(command):
    name, payload = command.get("name"), command.get("payload") or {}
    if name == "ping":
        return {"pong": True}
    if name == "list_addons":
        result = rpc("Addons.GetAddons", {"type": "unknown", "properties": ["name", "enabled"]})
        return {"addons": result.get("addons", [])}
    if name == "list_repositories":
        result = rpc("Addons.GetAddons", {"type": "unknown", "properties": ["name", "enabled", "version"]})
        repos = [a for a in result.get("addons", []) if "repository" in a.get("addonid", "").lower()]
        return {"repositories": repos}
    if name == "list_sources":
        _, items = read_sources()
        return {"sources": items}
    if name in ("add_source", "remove_source"):
        return manage_source(name, payload)
    if name == "refresh_repositories":
        xbmc.executebuiltin("UpdateLocalAddons")
        xbmc.executebuiltin("UpdateAddonRepos")
        return {"started": True, "message": "Kodi repository refresh requested"}
    if name == "install_zip":
        local_path = download_package(API_URL, DEVICE_TOKEN, payload.get("package_id", ""))
        xbmc.executebuiltin('InstallFromZip("' + local_path.replace('"', '') + '")')
        return {"downloaded": True, "confirmation_required": True,
                "message": "Kodi install dialog opened; confirm on the TV if prompted"}
    if name in ("enable_addon", "disable_addon"):
        addon_id = payload.get("addonid", "")
        if not isinstance(addon_id, str) or not addon_id or len(addon_id) > 180 or any(c.isspace() for c in addon_id):
            raise ValueError("Invalid add-on ID")
        enabled = name == "enable_addon"
        rpc("Addons.SetAddonEnabled", {"addonid": addon_id, "enabled": enabled})
        return {"addonid": addon_id, "enabled": enabled}
    if name == "notify":
        message = payload.get("message", "")
        if not isinstance(message, str) or not message or len(message) > 180:
            raise ValueError("Invalid notification message")
        xbmcgui.Dialog().notification("NANZIOW Manager", message)
        return {"shown": True}
    raise ValueError("Unsupported command")

def read_config():
    """Re-read settings on every cycle so changes apply without restarting Kodi."""
    addon = xbmcaddon.Addon()
    api_url = addon.getSetting("api_url").strip().rstrip("/")
    token = addon.getSetting("device_token").strip()
    try:
        interval = max(10, min(300, int(addon.getSetting("poll_interval") or "30")))
    except ValueError:
        interval = 30
    return api_url, token, interval

def post_result(api_url, token, command_id, body, monitor):
    """Report a command result, retrying briefly so a network blip does not lose it."""
    for attempt in range(3):
        try:
            request(api_url + "/api/v1/agent/commands/" + command_id + "/result", token, "POST", body)
            return
        except Exception as exc:
            xbmc.log("NANZIOW: could not report result (attempt %d): %s" % (attempt + 1, exc), xbmc.LOGWARNING)
            if monitor.waitForAbort(2 * (attempt + 1)):
                return

def main():
    global API_URL, DEVICE_TOKEN
    monitor = xbmc.Monitor()
    failures = 0
    warned = None
    while not monitor.abortRequested():
        api_url, token, interval = read_config()
        API_URL, DEVICE_TOKEN = api_url, token
        problem = None
        if not api_url.startswith("https://") or len(api_url) <= len("https://"):
            problem = "API URL must be set and use HTTPS"
        elif not token:
            problem = "device token not configured"
        if problem:
            if problem != warned:
                xbmc.log("NANZIOW: " + problem, xbmc.LOGWARNING)
                warned = problem
            if monitor.waitForAbort(15):
                break
            continue
        warned = None
        try:
            beat = request(api_url + "/api/v1/agent/heartbeat", token, "POST", {
                "kodi_version": xbmc.getInfoLabel("System.BuildVersion"),
                "addon_version": VERSION, "platform": platform.platform()
            })
            # The server's polling hint (clamped to 10-300 s) takes precedence over the local setting.
            hint = beat.get("poll_interval") if isinstance(beat, dict) else None
            if isinstance(hint, int) and not isinstance(hint, bool):
                interval = max(10, min(300, hint))
            item = request(api_url + "/api/v1/agent/commands/next", token).get("command")
            if item:
                try:
                    result = execute(item)
                    body = {"status": "completed", "result": result}
                except Exception as exc:
                    body = {"status": "failed", "error": str(exc)[:300], "result": {}}
                post_result(api_url, token, item["id"], body, monitor)
            failures = 0
        except Exception as exc:
            failures += 1
            xbmc.log("NANZIOW agent error: " + str(exc), xbmc.LOGWARNING)
            # Exponential backoff (capped) so an offline/restarting server is not hammered.
            interval = min(MAX_BACKOFF, interval * (2 ** min(failures, 4)))
        if monitor.waitForAbort(interval):
            break

if __name__ == "__main__":
    main()
