<p align="center"><img src="dashboard/logo.png" alt="NANZIOW Manager" width="160"></p>

# NANZIOW Manager

Remote management for Kodi on Android TV, TV boxes and Fire TV.

**MVP 0.5.1:** FastAPI backend, browser dashboard, authenticated Kodi service agent, device inventory, command queue, add-on controls, media-source management, repository management, ZIP upload/installation and **remote assistance** (remote control, install from repositories, on-demand screenshots).

## Start without Docker (recommended for a first local test)

Requires Python 3.10+.

1. Download or clone this repository.
2. Copy `.env.example` to `.env` and replace `NANZIOW_ADMIN_TOKEN` with a long random secret.
3. On Windows, double-click `run-local.bat`. On macOS/Linux, run `chmod +x run-local.sh && ./run-local.sh` from a terminal.
4. Open `http://localhost:8000` in your browser.

The scripts create a local Python virtual environment and install dependencies. They do not require Docker. The database and uploaded ZIP packages are stored locally in the backend working directory unless their environment paths are changed. Keep the `.env` file private.

## Manual Python start

From the repository root, create a virtual environment and install dependencies:
```bash
python -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
```
On Windows, use `.venv\\Scripts\\python.exe` instead of `.venv/bin/python`. Configure `.env`, then:
```bash
cd backend
../.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
The project loads `.env` from the repository root. Existing process environment variables take precedence.

## Cloud server with HTTPS (Docker, recommended)

On a VM with ports 80/443 open and a DNS A record pointing to it:
```bash
git clone https://github.com/NANZIOW/NANZIOW-Manager.git && cd NANZIOW-Manager
cp .env.example .env   # set NANZIOW_ADMIN_TOKEN (openssl rand -hex 32) and NANZIOW_DOMAIN
docker compose -f docker-compose.yml -f docker-compose.https.yml up --build -d
```
Caddy obtains the HTTPS certificate automatically; data lives in the `nanziow-data` volume. Without a domain, `docker compose up --build -d` serves `http://localhost:8000` only.

## Build Kodi ZIP

From repository root:
```bash
python tools/package_kodi.py
```
Output: `dist/service.nanziow.manager-<version>.zip` (the version comes from `kodi_addon/addon.xml`). Pushing a tag such as `v0.4.0` publishes the ZIP as a GitHub release automatically.

## Connect a device

See **[Kodi agent installation and pairing](docs/INSTALL-KODI.md)** for the complete step-by-step guide, including how to obtain the ZIP from GitHub Actions, install it in Kodi, and configure the HTTPS API URL and device token.


## Features

- Dashboard with automatic refresh, ZIP package upload/removal and one-click install on a device.
- Device status and revocation.
- Add-on inventory, enable/disable and on-screen notifications.
- List, add and remove Kodi media sources (a one-time sources.xml backup is kept).
- List repository add-ons and request a repository refresh.
- Upload an add-on ZIP from the dashboard and install it on a selected device (unpacked into Kodi's add-ons folder and enabled).
- **Remote assistance** ([guide](docs/REMOTE-ASSISTANCE.md)): remote control (arrows, OK, back, media keys, text entry), open add-ons, play links, install add-ons from repositories, add repositories from a ZIP URL, and on-demand screenshots shown in the dashboard. Commands arrive within seconds thanks to long polling.

## Security and deployment

Do not expose Kodi JSON-RPC or port 8080 to the Internet. The agent uses Kodi's local `xbmc.executeJSONRPC` interface and initiates outbound requests to the manager. Use HTTPS for remote access, persistent storage for the database and uploaded packages, and a strong admin token. Free hosting may sleep or impose limits and is not guaranteed to be always online. See `docs/DEPLOYMENT.md`, the optional [Oracle Always Free deployment guide](docs/DEPLOYMENT-ORACLE.md), `docs/SECURITY.md` and `docs/API.md`.

## License

MIT, see [LICENSE](LICENSE).
