# Security

NANZIOW Manager is currently a single-administrator MVP for managing Kodi devices.

## Before Internet exposure

- Set a unique, high-entropy `NANZIOW_ADMIN_TOKEN`. Never use the placeholder from `.env.example`.
- Serve the dashboard and API only through HTTPS.
- Never expose Kodi JSON-RPC, Kodi's web server, or port 8080 to the public Internet.
- Keep the SQLite database and uploaded package directory on persistent storage.
- Do not share the administrator token. The current application is designed for one administrator.
- Treat each device token as a password. Revoke a device if its token may have been exposed.
- Back up both the database and package directory, and test restoration.
- Keep the host OS, Python dependencies, Kodi, and the manager updated.

## Current boundaries and limitations

- Admin API routes require the configured bearer token (minimum 16 characters). Do not deploy if no admin token is configured.
- The server sends a strict Content-Security-Policy, `X-Frame-Options: DENY` and `nosniff`; the dashboard therefore uses only external `app.js`/`style.css`.
- There is no built-in login rate limiting. Use a long random token (`openssl rand -hex 32`) and, for extra protection, restrict `/api/v1/admin` and the dashboard by IP or add rate limiting in the reverse proxy.
- Device credentials are separate from the administrator credential and can be revoked by deleting the device.
- The Kodi agent initiates outbound connections to the manager. Do not open inbound router ports on Kodi devices.
- The Kodi agent rejects manager URLs that do not use HTTPS; do not configure an `http://` API address.
- ZIP uploads are inspected and size-limited, but add-on ZIPs contain executable code inside Kodi. Install only packages from sources you trust.
- Kodi may display its own confirmation dialog when an add-on ZIP installation is requested.
- The agent can respond only while Kodi and the service add-on are running. Android TV and Fire OS may suspend background services.
- This MVP has not been validated on every Android TV or Fire TV model. Test on a non-critical device before relying on remote operations.

## Secrets and repository hygiene

- Never commit `.env`, real admin tokens, device tokens, database files, uploaded ZIPs, or backups.
- `.env.example` is a template and contains no usable credential.
- If a credential is committed accidentally, rotate or revoke it immediately. Removing it in a later commit does not make the old value safe.
