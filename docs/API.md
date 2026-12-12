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
