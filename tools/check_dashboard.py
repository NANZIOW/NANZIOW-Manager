#!/usr/bin/env python3
"""Syntax-check the dashboard JavaScript with Node.js and verify index.html's local assets exist."""
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DASHBOARD = ROOT / "dashboard"
HTML = DASHBOARD / "index.html"


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.local = []
        self.inline_scripts = 0
        self._in_script = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            if attrs.get("src"):
                self.local.append(attrs["src"])
            else:
                self.inline_scripts += 1
        elif tag == "link" and attrs.get("href"):
            self.local.append(attrs["href"])


def main():
    parser = Assets()
    parser.feed(HTML.read_text(encoding="utf-8"))
    if parser.inline_scripts:
        # The server sends a strict Content-Security-Policy (script-src 'self'),
        # so inline scripts would silently never run in a browser.
        raise SystemExit("index.html contains an inline <script>; move it to a file under dashboard/")
    scripts = [a for a in parser.local if a.endswith(".js")]
    if not scripts:
        raise SystemExit("index.html does not reference any JavaScript file")
    for asset in parser.local:
        if re.match(r"^[a-z]+://", asset):
            raise SystemExit(f"External asset not allowed by the CSP: {asset}")
        if not (DASHBOARD / asset).is_file():
            raise SystemExit(f"index.html references a missing file: {asset}")
    for script in scripts:
        subprocess.run(["node", "--check", str(DASHBOARD / script)], check=True)
    print("Dashboard JavaScript syntax is valid")


if __name__ == "__main__":
    main()
