# NANZIOW Manager

Remote management for Kodi on Android TV, TV boxes and Fire TV.

**MVP 0.4.0:** FastAPI backend, browser dashboard, authenticated Kodi service agent, device inventory, command queue, add-on controls, media-source management, repository inventory/refresh and ZIP upload with guided Kodi installation.

## Quick start with Docker

Create a `.env` file with a long random admin token:
```bash
echo "NANZIOW_ADMIN_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')" > .env
docker compose up --build -d
```
Open `http://localhost:8000`. The dashboard and API are served together. For access outside your local network, put the service behind HTTPS.

## Start backend without Docker

Python 3.10+:
```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export NANZIOW_ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
The dashboard is served at the same origin when the repository's `dashboard/` folder is present.

## Build Kodi ZIP

From repository root:
```bash
python tools/package_kodi.py
```
Output: `dist/service.nanziow.manager-0.3.0.zip`.

## Connect a device
1. Create a device in the dashboard and copy its token (shown once).
2. Install the agent ZIP in Kodi and open add-on settings.
3. Set the API URL and device token.
4. Keep Kodi running; the agent reports status and polls for commands.

## Features
- Device status and revocation.
- Add-on inventory, enable/disable and on-screen notifications.
- List, add and remove Kodi media sources (a one-time sources.xml backup is kept).
- List repository add-ons and request a repository refresh.
- Upload an add-on ZIP from the dashboard and queue installation on a selected device. Kodi's native installation dialog may require confirmation on the TV.

## Security and deployment
Do not expose Kodi JSON-RPC or port 8080 to the Internet. The agent uses Kodi's local `xbmc.executeJSONRPC` interface and initiates outbound requests to the manager. Use HTTPS for remote access, a persistent database volume and a persistent package-storage volume (`NANZIOW_PACKAGE_DIR`). Free hosting may sleep or impose limits and is not guaranteed to be always online. See `docs/DEPLOYMENT.md`, `docs/SECURITY.md` and `docs/API.md`.
