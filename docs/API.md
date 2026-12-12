# API reference (MVP 0.1.0)

All endpoints are relative to the backend origin. Admin endpoints require `Authorization: Bearer <NANZIOW_ADMIN_TOKEN>`. Agent endpoints require the per-device token in the same header.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/api/v1/admin/devices` | List devices |
| POST | `/api/v1/admin/devices` | Create device; returns token once |
| GET | `/api/v1/admin/commands` | Recent commands |
| POST | `/api/v1/admin/devices/{id}/commands` | Queue an allow-listed command |
| POST | `/api/v1/agent/heartbeat` | Agent heartbeat |
| GET | `/api/v1/agent/commands/next` | Claim next pending command |
| POST | `/api/v1/agent/commands/{id}/result` | Submit command result |

Supported commands: `ping`, `list_addons`, `notify`. The Kodi agent's `list_addons` command requires Kodi JSON-RPC to be enabled locally and listening on loopback. Do not expose that listener publicly.

Example device creation:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/admin/devices \
  -H "Authorization: Bearer $NANZIOW_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Living Room"}'
```
