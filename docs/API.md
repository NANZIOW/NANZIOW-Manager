# API reference (MVP 0.2.0)

Admin routes require `Authorization: Bearer <NANZIOW_ADMIN_TOKEN>`. Agent routes require the per-device token in the same header.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/api/v1/admin/devices` | List devices and computed online status |
| POST | `/api/v1/admin/devices` | Register a device; token returned once |
| DELETE | `/api/v1/admin/devices/{id}` | Revoke device token and remove its queued commands |
| GET | `/api/v1/admin/commands` | Recent commands and results |
| POST | `/api/v1/admin/devices/{id}/commands` | Queue an allow-listed command |
| POST | `/api/v1/agent/heartbeat` | Agent heartbeat |
| GET | `/api/v1/agent/commands/next` | Claim next pending command |
| POST | `/api/v1/agent/commands/{id}/result` | Submit command result |

Allowed commands: `ping`, `list_addons`, `notify`, `enable_addon`, `disable_addon`. Add-on enable/disable requires Kodi JSON-RPC over localhost. Enable Kodi's local web server/JSON-RPC only as needed and never expose it publicly.
