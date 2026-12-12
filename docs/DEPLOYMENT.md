# Deployment

## Local development

Run the API from `backend/` with Uvicorn. Serve `dashboard/index.html` from the same origin as the API, or configure `window.NANZIOW_API` before the dashboard script to point to the API origin. If origins differ, set `NANZIOW_CORS_ORIGINS` to the exact dashboard origin.

## Environment

- `NANZIOW_ADMIN_TOKEN`: required secret for admin endpoints. Generate a long random value.
- `NANZIOW_DATABASE`: SQLite file path; defaults to `nanziow.sqlite3`.
- `NANZIOW_CORS_ORIGINS`: comma-separated exact dashboard origins. Leave empty for same-origin use.
- `NANZIOW_POLL_INTERVAL`: heartbeat response hint; defaults to 30 seconds.
- `NANZIOW_PACKAGE_DIR`: directory for uploaded ZIP packages; defaults to `packages`.

## Docker

Build from the repository root with `docker build -f backend/Dockerfile -t nanziow-manager ./backend`. Mount persistent volumes for both the SQLite database and uploaded package directory. Set `NANZIOW_DATABASE`, `NANZIOW_PACKAGE_DIR` and `NANZIOW_ADMIN_TOKEN`. Put the service behind a TLS reverse proxy before remote access.

## Remote access

Use HTTPS and a stable hostname. Do not forward Kodi JSON-RPC or web-server ports from the router. Devices initiate outbound HTTPS requests to the backend. Free hosting may sleep, throttle requests or delete inactive resources; it is not guaranteed to be always online. SQLite and package files must be on persistent storage or registrations/uploads may disappear after a restart or redeploy.

## Backup

Back up both the SQLite database and package directory. Stop writes or use SQLite's backup API before copying the database. Keep backups encrypted and test restoration.
