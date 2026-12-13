"""Validation for the remote-assistance commands (remote control, installs, screenshots)."""
import re
from urllib.parse import urlparse

from fastapi import HTTPException

ADDON_ID_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,180}$")

# Kodi JSON-RPC Input.* methods and Input.ExecuteAction names the agent will send.
INPUT_ACTIONS = {
    "up", "down", "left", "right", "select", "back", "home", "contextmenu", "info", "osd",
    "playpause", "stop", "volumeup", "volumedown", "mute", "pageup", "pagedown",
    "fastforward", "rewind", "skipnext", "skipprevious",
}
PLAY_SCHEMES = {"plugin", "smb", "nfs", "http", "https", "ftp", "sftp"}

REMOTE_COMMANDS = {"install_addon", "add_repository", "input", "send_text", "open_addon",
                   "play", "screenshot"}


def _fail(detail: str):
    raise HTTPException(status_code=422, detail=detail)


def _addon_id(payload: dict) -> None:
    addon_id = payload.get("addonid", "")
    if not isinstance(addon_id, str) or not ADDON_ID_RE.match(addon_id):
        _fail("A valid add-on ID is required (letters, digits, '.', '_' and '-')")


def validate_remote_command(command: str, payload: dict) -> None:
    """Raise HTTP 422 when ``payload`` is not acceptable for ``command``."""
    if command in {"install_addon", "open_addon"}:
        _addon_id(payload)
    elif command == "add_repository":
        url = payload.get("url", "")
        parsed = urlparse(url) if isinstance(url, str) else None
        if (not parsed or parsed.scheme != "https" or not parsed.netloc or len(url) > 500
                or not parsed.path.lower().endswith(".zip")):
            _fail("url must be an https:// link to a repository .zip file (max 500 characters)")
    elif command == "input":
        if payload.get("action") not in INPUT_ACTIONS:
            _fail("Unsupported input action. Allowed: " + ", ".join(sorted(INPUT_ACTIONS)))
    elif command == "send_text":
        text = payload.get("text", "")
        if not isinstance(text, str) or not text or len(text) > 200:
            _fail("text must contain 1-200 characters")
        if not isinstance(payload.get("done", False), bool):
            _fail("done must be true or false")
    elif command == "play":
        target = payload.get("file", "")
        scheme = urlparse(target).scheme.lower() if isinstance(target, str) else ""
        if not isinstance(target, str) or not target.strip() or len(target) > 500 \
                or scheme not in PLAY_SCHEMES:
            _fail("file must be a link (plugin://, smb://, nfs://, http(s)://, ftp://, sftp://) of at most 500 characters")
    elif command == "screenshot":
        if payload:
            _fail("screenshot takes no payload")
