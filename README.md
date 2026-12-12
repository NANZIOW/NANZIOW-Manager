# NANZIOW Manager

Remote administration for Kodi devices on Android TV, TV boxes and Fire TV.

> **Status: MVP scaffold.** The backend and dashboard provide device registration and command queuing. The Kodi service agent is an initial implementation and must be tested on a real Kodi device before production use. ZIP installation, add-on enable/disable and repository editing are not implemented yet.

## Components

- `backend/`: FastAPI + SQLite API.
- `dashboard/`: lightweight browser dashboard.
- `kodi_addon/`: Kodi service add-on that reports in and polls for commands.
- `docs/`: architecture, API and deployment notes.

## Quick start (backend)

Python 3.10+:

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export NANZIOW_ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the API. Keep the admin token safe; it is required by the dashboard and admin endpoints.

## First device

1. Open the dashboard in a trusted browser.
2. Enter the admin token.
3. Register a device and copy its one-time device token.
4. Configure the Kodi add-on with the HTTPS API URL and that device token.
5. Keep Kodi running; the agent polls the server while its service is active.

For a first local test, use the backend's LAN address and HTTP only on a trusted private network. For remote use, put the API behind HTTPS. Do not expose Kodi JSON-RPC or port 8080 to the public internet.

## Current command support

- `ping`: agent connectivity check.
- `list_addons`: returns installed add-on IDs and enabled state.
- `notify`: displays a Kodi notification.

Commands are allow-listed and results are stored by the backend. The agent cannot manage a powered-off device or a device where Kodi/the service has stopped.

## Development

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

See [deployment](docs/DEPLOYMENT.md), [API](docs/API.md), and [security](docs/SECURITY.md).

## Important limitations

This is an early MVP, not a production-hardened remote management platform. Use unique secrets, HTTPS, backups and restricted network access. Android TV and Fire OS may suspend background services. Operations that require Kodi's native file browser or user confirmation are not silently automated.
