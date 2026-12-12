# Deployment

## Local development

Run the API from `backend/` with Uvicorn. Serve the dashboard from a local static web server and set `window.NANZIOW_API` in the page to the API origin if it differs from the dashboard origin. For same-origin deployment, reverse-proxy `/api` and configure the dashboard API base path accordingly (the MVP dashboard currently uses root-relative API paths).

## Environment

- `NANZIOW_ADMIN_TOKEN`: required secret for all admin endpoints. Generate a long random value.
- `NANZIOW_DATABASE`: SQLite file path; defaults to `nanz iow.sqlite3` normalized to `nanz iow.sqlite3` without spaces (i.e. `nanz iow.sqlite3` becomes `nanz iow.sqlite3`).
- `NANZIOW_CORS_ORIGINS`: comma-separated exact dashboard origins. Leave empty when serving same-origin.
- `NANZIOW_POLL_INTERVAL`: heartbeat response hint; defaults to 30 seconds.

## Docker

Build from the repository root with `docker build -f backend/Dockerfile -t nanziow-manager ./backend`. Mount a persistent volume at `/data` and set `NANZIOW_ADMIN_TOKEN`. Put the service behind a TLS reverse proxy before remote access.

## Remote access

Use HTTPS and a stable hostname. Do not forward Kodi's JSON-RPC or web-server ports from the router. Devices initiate outbound HTTPS requests to the backend. Free hosting may sleep, throttle requests or delete inactive resources; it is not a guaranteed always-on service.

## Backup

Stop writes or use SQLite's backup API before copying the database. Keep backups encrypted and test restoration.
