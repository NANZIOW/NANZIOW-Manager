# Remote assistance

The dashboard's **Assistenza remota** panel lets you help a person who is on another network: press remote-control keys, open and play things, install add-ons and see the screen.

## What you can do

- **Remote control:** arrows, OK, Back, Home, context menu, Info, OSD, media keys, volume, page up/down, and typing into Kodi's on-screen keyboard. Click the pad and use the keyboard arrows, Enter and Esc.
- **Open an add-on** (it must be installed and enabled) and **play a link** (`plugin://…`, `smb://…`, `https://…`).
- **Install from repositories:** enter an add-on ID; Kodi installs it together with its dependencies from its configured repositories. If the add-on stays "not installed yet", Kodi may be waiting for a confirmation on the TV: answer it with the remote control. The add-on must exist in a repository that is already installed.
- **Add a repository:** give the https URL of the repository's `.zip`. The agent downloads it directly (the device token is never sent to that site), checks that it really is a repository add-on, unpacks it and enables it. Then use *Install from repositories*.
- **Screenshot:** one image on request, or refreshed every few seconds while "aggiorna" is ticked.

Commands reach the TV within a couple of seconds: the agent keeps a request open on the server and gets the command as soon as it is queued.

## Consent and privacy

- Use it only on devices whose owner agreed.
- **Not active yet:** the agent can show a "Remote assistance in progress" notice on the TV and let the owner switch remote control off, but this is deliberately left disabled for now (the settings are not shown in the add-on). It can be turned on later by exposing the `allow_remote_control` and `notify_assist` settings again.
- Screenshots may show private content. They are stored on the server only for `NANZIOW_SCREENSHOT_RETENTION_HOURS` hours (default 24) and are only served to the administrator.

## Limits to know

- Only Kodi is visible and controllable, not Android TV's own home screen or other apps.
- Some devices capture a black image while a video is playing (hardware video layer).
- ZIP installs and repository ZIPs are unpacked into Kodi's add-ons folder; unlike Kodi's own "Install from zip" they do not download dependencies. Install add-ons with dependencies from a repository.
- A new add-on may need a few seconds before it appears; the result message says whether it was enabled.
- Needs testing on your hardware: Android TV and Fire TV vary, and Kodi must be running with the NANZIOW service active.
