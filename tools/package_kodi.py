#!/usr/bin/env python3
"""Create an installable Kodi add-on ZIP from kodi_addon/."""
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "kodi_addon"
ADDON_ID = "service.nanziow.manager"


def addon_version():
    """The add-on version lives only in addon.xml."""
    return ElementTree.parse(SOURCE / "addon.xml").getroot().attrib["version"]

def main():
    if not (SOURCE / "addon.xml").is_file():
        raise SystemExit("kodi_addon/addon.xml not found")
    output_dir = ROOT / "dist"
    output_dir.mkdir(exist_ok=True)
    output = output_dir / f"{ADDON_ID}-{addon_version()}.zip"
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for path in sorted(SOURCE.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                archive.write(path, Path(ADDON_ID) / path.relative_to(SOURCE))
    print(output)

if __name__ == "__main__":
    main()
