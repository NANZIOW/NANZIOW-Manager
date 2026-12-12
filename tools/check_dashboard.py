#!/usr/bin/env python3
"""Extract and syntax-check the dashboard's inline JavaScript with Node.js."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "dashboard" / "index.html"

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.active = False
        self.current = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            attrs = dict(attrs)
            if "src" not in attrs:
                self.active = True
                self.current = []

    def handle_data(self, data):
        if self.active:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self.active:
            self.parts.append("".join(self.current))
            self.active = False

def main():
    parser = Scripts()
    parser.feed(HTML.read_text(encoding="utf-8"))
    if not parser.parts:
        raise SystemExit("No inline dashboard JavaScript found")
    source = "\n".join(parser.parts)
    with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as handle:
        handle.write(source)
        handle.flush()
        subprocess.run(["node", "--check", handle.name], check=True)
    print("Dashboard JavaScript syntax is valid")

if __name__ == "__main__":
    main()
