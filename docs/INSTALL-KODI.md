# Install the NANZIOW Manager agent in Kodi

## Before you start

- A running NANZIOW Manager backend reachable from the Kodi device.
- The backend URL must use HTTPS (for example, `https://manager.example.com`). A local `http://localhost:8000` address is not usable by a remote TV.
- A device token created in the Manager dashboard. Copy it when it is shown; it may only be displayed once.
- Kodi 19 or newer with Python 3 support (the add-on declares `xbmc.python 3.0.0`).

The repository does not provide a public hosted Manager server. Deploy the backend first and configure HTTPS before connecting a TV.

## 1. Get the add-on ZIP

Choose one method:

- **GitHub release (easiest):** download the ZIP from the repository's Releases page.
- **GitHub Actions artifact:** open the repository's Actions tab, open a successful `NANZIOW Manager CI` run, and download the `kodi-addon-zip` artifact. Extract the downloaded artifact to obtain `service.nanziow.manager-0.5.0.zip`.
- **Build it yourself:** from the repository root, run `python tools/package_kodi.py`. The ZIP is created at `dist/service.nanziow.manager-0.5.0.zip`.

The ZIP must contain a top-level `service.nanziow.manager/` folder. Do not unzip it into Kodi's add-ons directory manually; install the ZIP through Kodi.

## 2. Install the ZIP in Kodi

1. Copy the ZIP to storage that Kodi can browse (USB drive, shared folder, or device download folder).
2. In Kodi, open **Settings → System → Add-ons** and allow installation from unknown sources if Kodi requires it. This setting is controlled by Kodi.
3. Open **Add-ons → Install from zip file** (wording can vary by Kodi version).
4. Browse to `service.nanziow.manager-0.5.0.zip` and select it.
5. Wait for Kodi to confirm that NANZIOW Manager was installed.

## 3. Create and configure the device

1. Open the NANZIOW Manager dashboard in a browser and create a device with a recognizable name.
2. Copy the device token shown by the dashboard. Treat it as a password; do not share screenshots containing it.
3. In Kodi, open **Add-ons → My add-ons → Services → NANZIOW Manager → Configure** (menu labels can vary).
4. Set **NANZIOW API URL** to the backend's HTTPS base URL, without a trailing slash.
5. Set **Device token** to the token created for this device.
6. Leave **Polling interval** at 30 seconds initially, then save the settings.
7. Keep Kodi running while the service starts and makes its first outbound connection.

The device should appear in the dashboard after its first successful heartbeat. The agent sends outbound HTTPS requests; no router port forwarding or exposed Kodi JSON-RPC endpoint is needed.

## Troubleshooting

- **Device stays offline:** confirm the backend is running, the URL is correct and HTTPS, the device token belongs to this device, and the TV has Internet access. Check Kodi's log for messages beginning with `NANZIOW`.
- **Agent reports that HTTPS is required:** replace the API URL with the backend's HTTPS address. Do not bypass this check.
- **ZIP is not accepted:** make sure you selected the ZIP itself (not the downloaded artifact wrapper), and that Kodi supports Python 3 add-ons.
- **Install command is queued but nothing installs:** Kodi may show a native confirmation dialog on the TV. Accept it there if prompted. The agent cannot silently bypass Kodi's confirmation.
- **Device goes offline when Kodi closes or Android suspends it:** expected; this is a Kodi service add-on, not an always-running Android daemon. Android TV and Fire OS may suspend background work.

## Security

Use a separate device token for each device and revoke it from the dashboard if a device is lost. Never expose Kodi's JSON-RPC or web server ports to the Internet. For remote operation, keep the Manager backend behind HTTPS and use persistent storage.
