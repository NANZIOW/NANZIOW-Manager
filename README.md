# NANZIOW Manager

Remote management for Kodi on Android TV, TV boxes and Fire TV.

**MVP 0.3.0:** FastAPI backend, browser dashboard, authenticated Kodi service agent, device inventory, command queue, add-on controls, media-source management, repository inventory and refresh request.

## Start backend
Python 3.10+:
```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export NANZIOW_ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Serve `dashboard/index.html` from the same origin or configure `window.NANZIOW_API` before its script.

## Build Kodi ZIP
From repository root:
```bash
python tools/package_kodi.py
```
Output: `dist/service.nanziow.manager-0.3.0.zip`.

## Connect a device
1. Create a device in the dashboard and copy its token (shown once).
2. Install the ZIP in Kodi and open the add-on settings.
3. Set the API URL and device token.
4. Keep Kodi running; the agent reports status and polls for commands.

## Current commands
Ping, list add-ons, enable/disable add-on, notification, list Kodi sources, add/remove Kodi media source, list repository add-ons and request repository refresh.

Source edits are backed up to `sources.xml.nanziow.bak` before the first change. Repository refresh is asynchronous. ZIP installation is not yet automated: Kodi may require native on-device confirmation.

## Security and deployment
Do not expose Kodi JSON-RPC or port 8080 to the Internet. The agent uses Kodi's local `xbmc.executeJSONRPC` interface and initiates outbound requests to the manager. Use HTTPS for remote access, a persistent database volume and backups. Free hosting may sleep or impose limits and is not guaranteed to be always online. See `docs/DEPLOYMENT.md`, `docs/SECURITY.md` and `docs/API.md`.
