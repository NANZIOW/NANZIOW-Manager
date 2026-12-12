"""Guard against the version drift between API, dashboard, README and the Kodi add-on."""
from pathlib import Path
from xml.etree import ElementTree

import app

ROOT = Path(__file__).resolve().parents[2]


def test_addon_version_matches_backend():
    addon = ElementTree.parse(ROOT / "kodi_addon" / "addon.xml").getroot()
    assert addon.attrib["version"] == app.__version__


def test_readme_and_dashboard_mention_current_version():
    assert f"MVP {app.__version__}" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"MVP {app.__version__}" in (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")


def test_license_present_and_matches_addon():
    assert (ROOT / "LICENSE").is_file()
    addon = (ROOT / "kodi_addon" / "addon.xml").read_text(encoding="utf-8")
    assert "<license>MIT</license>" in addon
