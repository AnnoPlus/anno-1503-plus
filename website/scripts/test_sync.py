"""Rebuild an isolated copy with changed rules and an added, then removed, topic."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

site = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    copy = root / "website"
    for folder in ("docs", "native", "src"):
        shutil.copytree(site.parent / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(site.parent / "README.md", root)
    shutil.copytree(site, copy, ignore=shutil.ignore_patterns(
        ".venv", "node_modules", ".generated", ".astro", "dist", "test-results", "playwright-report"))
    (copy / "node_modules").symlink_to(site / "node_modules", target_is_directory=True)
    dist = copy / "dist"

    def build():
        result = subprocess.run(["npm", "run", "build"], cwd=copy, text=True, stdout=subprocess.PIPE)
        if result.returncode:
            print(result.stdout)
            result.check_returncode()
        return json.loads((dist / "search.json").read_text())

    chapter = root / "docs/guide/test-topic.md"
    chapter.parent.mkdir(exist_ok=True)
    chapter.write_text("# A temporary topic\n\n## Test title\n\nA unique check for stale content.\n")
    market = root / "native/food_stands.h"
    old = market.read_text()
    import re
    price = int(re.search(r"{FISH, (\d+)}", old)[1])
    market.write_text(old.replace(f"{{FISH, {price}}}", f"{{FISH, {price + 1}}}"))
    sprites = root / "native/plus_art.py"
    source = sprites.read_text()
    sprites.write_text(source.replace("random.Random(811)", "random.Random(812)"))
    rows = build()
    straw = dist / "sprites/good-67.png"
    changed = straw.read_bytes()
    sprites.write_text(source)
    assert any("A unique check" in r[3] for r in rows)
    assert (dist / "test-topic/index.html").is_file()
    assert f"{price + 1} gold per tonne" in (dist / "goods/fish/index.html").read_text()
    chapter.unlink()
    market.write_text(old)
    rows = build()
    assert straw.read_bytes() != changed, "Stale game artwork"
    assert not any("A unique check" in r[3] for r in rows)
    assert not (dist / "test-topic").exists()
    assert f"{price} gold per tonne" in (dist / "goods/fish/index.html").read_text()
    print("Artwork changes, rule edits, topic additions and deletions reached the static pages and search index.")
