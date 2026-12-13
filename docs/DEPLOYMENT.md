# Deployment

## Local start without Docker

Python 3.10+ is required.

1. Copy `.env.example` to `.env` in the repository root.
2. Set `NANZIOW_ADMIN_TOKEN` to a long, random secret. Never use the example placeholder.
3. Run `run-local.bat` on Windows, or `chmod +x run-local.sh && ./run-local.sh` on macOS/Linux.
4. Open `http://localhost:8000`.

The scripts create a local `.venv`, install `backend/requirements.txt`, and launch Uvicorn. The backend loads the repository-root `.env` using python-dotenv. Environment variables already set by the operating system take precedence. The dashboard is served at the same origin when the repository's `dashboard/` folder is present.

For a manual start, install `backend/requirements.txt` in a Python virtual environment, change into `backend/`, and run `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000`.

## Optional Docker Compose

Create a root `.env` file containing a long random `NANZIOW_ADMIN_TOKEN`, then run:
```bash
docker compose up --build -d
```
Open `http://localhost:8000`. The dashboard and API share the same origin. For a public server with automatic HTTPS use `docker compose -f docker-compose.yml -f docker-compose.https.yml up --build -d` after setting `NANZIOW_DOMAIN` in `.env`. Docker Compose stores the SQLite database and uploaded ZIPs in the persistent `nanziow-data` volume. For remote use, put the service behind HTTPS; do not expose plain HTTP directly to the Internet.

## Environment

- `NANZIOW_ADMIN_TOKEN`: required secret for admin endpoints (at least 16 characters; the server answers 503 otherwise).
- `NANZIOW_COMMAND_RETENTION_DAYS`: finished commands older than this are deleted at startup; defaults to 30, `0` keeps everything.
- `NANZIOW_ENABLE_DOCS`: set to `1` to expose the interactive API docs at `/docs` (off by default).
- `NANZIOW_DOMAIN`: public hostname, used only by `docker-compose.https.yml`.
- `NANZIOW_DATABASE`: SQLite file path; defaults to `nanziow.sqlite3`.
- `NANZIOW_CORS_ORIGINS`: comma-separated exact dashboard origins. Leave empty for same-origin use.
- `NANZIOW_POLL_INTERVAL`: polling interval (seconds, minimum 10) that the server tells agents to use; defaults to 30.
- `NANZIOW_SCREENSHOT_DIR` / `NANZIOW_SCREENSHOT_RETENTION_HOURS`: where device screenshots are stored (default `screenshots`) and how many hours they are kept (default 24).
- `NANZIOW_PACKAGE_DIR`: directory for uploaded ZIP packages; defaults to `packages`.
- `NANZIOW_DASHBOARD_DIR`: dashboard static files directory; defaults to `../dashboard`.

## Remote access and persistence

Use HTTPS and a stable hostname. Do not forward Kodi JSON-RPC or web-server ports from the router. Devices initiate outbound HTTPS requests to the backend. Free hosting may sleep, throttle requests or delete inactive resources; it is not guaranteed to be always online. SQLite and package files must be on persistent storage or registrations/uploads may disappear after a restart or redeploy.

## Backup

Back up both the SQLite database and package directory. Stop writes or use SQLite's backup API before copying the database. Keep backups encrypted and test restoration.
