"""Audit generated pages, search destinations and project-relative paths."""
import json
import os
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path("dist")
base = "/" + os.environ.get("GUIDE_BASE", "").strip("/")
if base != "/":
    base += "/"

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.path = path
        self.ids = set()
        self.headings = 0
        self.feed(path.read_text())
        if self.headings != 1:
            raise ValueError(f"{path}: expected one h1")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h1":
            self.headings += 1
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError("Duplicate ID " + attrs["id"])
            self.ids.add(attrs["id"])
        if "data-panels" in attrs:
            raise ValueError(f"{self.path}: installed game panels in static output")
        if "data-drawing" in attrs:
            drawing = json.loads(attrs["data-drawing"])
            self.links.extend([drawing["href"], *drawing["frames"], *drawing.get("motion", [])])
        for attr in ("href", "src", "data-source"):
            if attr in attrs:
                self.links.append(attrs[attr])

pages = {p: Page(p) for p in root.rglob("*.html")}
pages[root/"index.html"].links.extend(r[2] for r in json.loads((root/"search.json").read_text()))
for current, page in pages.items():
    for href in page.links:
        link = urlsplit(href)
        if link.scheme == "https":
            continue
        if link.netloc or (link.path and not link.path.startswith(base)):
            raise ValueError(f"{current}: out-of-base link {href}")
        target = root / unquote(link.path[len(base):]) if link.path else current
        if target.is_dir():
            target /= "index.html"
        if not target.is_file() or (link.fragment and unquote(link.fragment) not in pages[target].ids):
            raise ValueError(f"{current}: missing link target {href}")
print(f"Verified links and search destinations across {len(pages)} static pages at {base}")
