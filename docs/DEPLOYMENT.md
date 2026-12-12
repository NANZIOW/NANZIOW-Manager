# Deployment

## Local development

From the repository root, start the API with `cd backend`, install `requirements.txt` and run Uvicorn. The dashboard is served at the same origin when `../dashboard` exists. Set `NANZIOW_DASHBOARD_DIR` to another dashboard directory if needed.

## Docker Compose

Create a `.env` file in the repository root containing a long random `NANZIOW_ADMIN_TOKEN`, then run:
```bash
docker compose up --build -d
```
Open `http://localhost:8000`. The dashboard and API share the same origin. Docker Compose stores the SQLite database and uploaded ZIPs in the persistent `nanziow-data` volume. For remote use, put the service behind HTTPS; do not expose plain HTTP directly to the Internet.

## Environment

- `NANZIOW_ADMIN_TOKEN`: required secret for admin endpoints.
- `NANZIOW_DATABASE`: SQLite file path; defaults to `nanziow.sqlite3`.
- `NANZIOW_CORS_ORIGINS`: comma-separated exact dashboard origins. Leave empty for same-origin use.
- `NANZIOW_POLL_INTERVAL`: heartbeat response hint; defaults to 30 seconds.
- `NANZIOW_PACKAGE_DIR`: directory for uploaded ZIP packages; defaults to `packages`.
- `NANZIOW_DASHBOARD_DIR`: dashboard static files directory; defaults to `../dashboard`.

## Remote access and persistence

Use HTTPS and a stable hostname. Do not forward Kodi JSON-RPC or web-server ports from the router. Devices initiate outbound HTTPS requests to the backend. Free hosting may sleep, throttle requests or delete inactive resources; it is not guaranteed to be always online. SQLite and package files must be on persistent storage or registrations/uploads may disappear after a restart or redeploy.

## Backup

Back up both the SQLite database and package directory. Stop writes or use SQLite's backup API before copying the database. Keep backups encrypted and test restoration.
