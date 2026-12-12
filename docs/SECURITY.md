# Security notes

- The admin token is a single shared administrator credential. Keep it out of source control and browser screenshots.
- Device tokens are generated randomly; only SHA-256 hashes are stored by the backend. Tokens are shown once at registration.
- Revoke a device by deleting its row and recreate it with a new token (a dedicated revoke endpoint is planned).
- Use HTTPS for all traffic outside a trusted isolated LAN.
- Restrict CORS to exact dashboard origins. CORS is not authentication.
- Add rate limiting, admin audit logging, token rotation, database backups and stronger session handling before production.
- Commands are explicitly allow-listed. Never add arbitrary shell, Python, file-write or raw JSON-RPC execution endpoints.
- The Kodi agent accepts commands only from the configured backend and should run with the normal Kodi user privileges.
- This MVP has not undergone a security audit. Do not use it to manage untrusted devices or expose it directly to the internet.
