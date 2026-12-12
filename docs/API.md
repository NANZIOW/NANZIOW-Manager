# API reference (MVP 0.3.0)

Admin routes require `Authorization: Bearer <NANZIOW_ADMIN_TOKEN>`. Agent routes require the per-device token in the same header.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/api/v1/admin/devices` | List devices and computed online status |
| POST | `/api/v1/admin/devices` | Register device; token returned once |
| DELETE | `/api/v1/admin/devices/{id}` | Revoke device token |
| GET | `/api/v1/admin/commands` | Recent commands and results |
| POST | `/api/v1/admin/devices/{id}/commands` | Queue an allow-listed command |
| POST | `/api/v1/agent/heartbeat` | Agent heartbeat |
| GET | `/api/v1/agent/commands/next` | Claim next pending command |
| POST | `/api/v1/agent/commands/{id}/result` | Submit command result |

Commands: `ping`, `list_addons`, `enable_addon`, `disable_addon`, `notify`, `list_sources`, `add_source`, `remove_source`, `list_repositories`, `refresh_repositories`.

Source changes edit Kodi's local `special://userdata/sources.xml`. A one-time backup is created before the first edit. Repository refresh uses Kodi built-in update commands and is asynchronous. ZIP installation still requires a guided native Kodi flow and is not claimed to be silent.
