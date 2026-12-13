# API reference (MVP 0.4.0)

Admin routes require `Authorization: Bearer <NANZIOW_ADMIN_TOKEN>`. Agent routes require the per-device token in the same header.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/api/v1/admin/devices` | List devices and computed online status |
| POST | `/api/v1/admin/devices` | Register device; token returned once |
| DELETE | `/api/v1/admin/devices/{id}` | Revoke device token |
| POST | `/api/v1/admin/packages` | Upload and validate an add-on ZIP (50 MB max) |
| GET | `/api/v1/agent/packages/{package_id}` | Download a package assigned to the authenticated device |
| GET | `/api/v1/admin/commands` | Recent commands and results |
| POST | `/api/v1/admin/devices/{id}/commands` | Queue an allow-listed command |
| POST | `/api/v1/agent/heartbeat` | Agent heartbeat |
| GET | `/api/v1/agent/commands/next` | Claim next pending command |
| POST | `/api/v1/agent/commands/{id}/result` | Submit command result |

Commands: `ping`, `list_addons`, `enable_addon`, `disable_addon`, `notify`, `list_sources`, `add_source`, `remove_source`, `list_repositories`, `refresh_repositories`, `install_zip`.

Package downloads are restricted to the device that currently has the matching `install_zip` command in `running` state. A valid device token alone is not sufficient to download another device's package.\n\nA command claimed by an agent that remains `running` for more than 10 minutes is marked `failed` the next time that device polls. It is not automatically re-queued, because the operation may already have partially completed on Kodi; check the device before manually retrying it.

ZIP uploads are limited to 50 MB and checked for safe paths, archive size, a single top-level add-on manifest and matching add-on ID. The agent downloads the package over its authenticated connection and invokes Kodi's native `InstallFromZip` dialog. **A person may still need to confirm installation on the TV**; silent installation is not promised.

Source changes edit Kodi's local `special://userdata/sources.xml`. A one-time backup is created before the first edit. Repository refresh uses Kodi built-in update commands and is asynchronous.

## Package management (admin)

- `GET /api/v1/admin/packages`: list uploaded add-on ZIPs (`id`, `addon_id`, `filename`, `sha256`, `created_at`).
- `DELETE /api/v1/admin/packages/{id}`: delete a package and its file (204).

All responses under `/api/` are sent with `Cache-Control: no-store`.

## Remote assistance commands

Queue them with `POST /api/v1/admin/devices/{id}/commands` (`{"command": ..., "payload": {...}}`):

| command | payload | effect |
| --- | --- | --- |
| `input` | `action`: up, down, left, right, select, back, home, contextmenu, info, osd, playpause, stop, volumeup, volumedown, mute, pageup, pagedown, fastforward, rewind, skipnext, skipprevious | press a remote-control key |
| `send_text` | `text` (1-200 chars), `done` (bool, optional) | type into Kodi's on-screen keyboard |
| `open_addon` | `addonid` | open an installed, enabled add-on |
| `play` | `file`: `plugin://`, `smb://`, `nfs://`, `http(s)://`, `ftp://` or `sftp://` link | start playback |
| `install_addon` | `addonid` | install from Kodi's repositories (dependencies included) |
| `add_repository` | `url`: https link to a repository `.zip` | download, validate and install a repository add-on |
| `screenshot` | none | capture the screen; fetch it with the endpoint below |

Other endpoints:

- `GET /api/v1/admin/commands/{id}`: status and result of one command.
- `GET /api/v1/admin/commands/{id}/screenshot`: the captured image (PNG/JPEG); deleted after `NANZIOW_SCREENSHOT_RETENTION_HOURS` (default 24).
- `POST /api/v1/agent/commands/{id}/screenshot` (device token): raw PNG/JPEG body, max 8 MB.
- `GET /api/v1/agent/commands/next?wait=20` (device token): long poll, returns as soon as a command is queued (`wait` 0-30 s).

At most 50 commands may be pending per device (HTTP 429 beyond that).
