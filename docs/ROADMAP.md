# Roadmap

## MVP foundation (current)
- [x] Single-admin API authentication.
- [x] Per-device random token registration (token displayed once; hash stored).
- [x] Heartbeat and device inventory.
- [x] Command queue and result reporting.
- [x] Kodi agent commands: ping, list add-ons, notification.
- [x] Browser dashboard scaffold.
- [x] CI checks and Kodi ZIP packaging workflow.
- [x] Remote assistance: remote control, install from repositories, add repositories, screenshots, long polling.
- [ ] On-device consent: notice on the TV and owner switch for remote control (implemented in the agent, not yet enabled).
- [x] Dashboard package upload, one-click ZIP install, tagged GitHub releases, HTTPS Docker deployment.

## Next milestones
1. Test the service add-on on real Kodi versions and Android TV / Fire TV hardware.
2. Add device token revocation and admin audit events.
3. Add repository/add-on inventory with Kodi JSON-RPC compatibility checks.
4. Add enable/disable add-on commands with strict validation and confirmation UX.
5. Add ZIP staging and installation workflows that respect Kodi's native confirmation requirements.
6. Add PostgreSQL support, migration tooling, backups, rate limiting and operational monitoring before production.
