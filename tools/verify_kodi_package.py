#!/usr/bin/env python3
"""Verify the Kodi add-on ZIP has Kodi's required root layout and metadata."""
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ADDON_ID = "service.nanziow.manager"
VERSION = ElementTree.parse(ROOT / "kodi_addon" / "addon.xml").getroot().attrib["version"]
ARCHIVE = ROOT / "dist" / f"{ADDON_ID}-{VERSION}.zip"

def main():
    if not ARCHIVE.is_file():
        raise SystemExit(f"Package not found: {ARCHIVE}")
    with ZipFile(ARCHIVE) as archive:
        names = set(archive.namelist())
        prefix = ADDON_ID + "/"
        required = {
            prefix + "addon.xml",
            prefix + "service.py",
            prefix + "resources/settings.xml",
            prefix + "resources/language/resource.language.en_gb/strings.po",
        }
        missing = sorted(required - names)
        if missing:
            raise SystemExit("Package is missing required files: " + ", ".join(missing))
        if any(name.startswith("/") or ".." in Path(name).parts for name in names):
            raise SystemExit("Package contains an unsafe archive path")
        if any(not name.startswith(prefix) for name in names):
            raise SystemExit("Package files must be inside the add-on ID directory")
        addon = ElementTree.fromstring(archive.read(prefix + "addon.xml"))
        if addon.attrib.get("id") != ADDON_ID or addon.attrib.get("version") != VERSION:
            raise SystemExit("addon.xml ID/version does not match package filename")
    print(f"Verified Kodi package: {ARCHIVE.name}")

if __name__ == "__main__":
    main()
