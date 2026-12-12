# NANZIOW Manager — Architecture

## Goal
NANZIOW Manager is a single-administrator system for managing Kodi installations on Android TV, TV boxes, and Fire TV devices.

## Initial architecture
- **Dashboard:** browser-based administration interface.
- **Backend:** central HTTPS API with persistent storage.
- **Kodi agent:** add-on/service running alongside Kodi and polling the backend over outbound HTTPS.
- **Database:** SQLite for the prototype; PostgreSQL is the planned production option.

## Security principles
- Do not expose Kodi JSON-RPC or its web interface directly to the public internet.
- Do not require inbound router port forwarding to a TV device.
- Give each device its own random, revocable authentication token.
- Use HTTPS, validate every requested action, apply rate limits, and keep an audit log.
- Store secrets outside the source repository.

## Operational limits
- A device can only receive commands while Kodi and its agent are running and connected.
- Android TV and Fire OS may restrict background execution.
- ZIP installation or other operations that invoke Kodi's native interface may require confirmation on the device.
- Free hosting may sleep or impose usage limits; continuous availability is not guaranteed.

## First milestone (MVP)
1. Register a device and authenticate its agent.
2. Show registered devices and their last-seen status.
3. Send a small set of safe, validated commands.
4. Return command results to the dashboard.

Repository and device-management features will be added incrementally after this foundation is tested.
