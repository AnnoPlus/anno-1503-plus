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
    industry = root / "native/industry.def"
    catalogue = industry.read_text()
    row = re.search(r"LINE\(1048, ([^,]+),", catalogue)
    output = float(row[1])
    industry.write_text(catalogue.replace(row[0], f"LINE(1048, {output + 1},", 1))

    def check_sawmill(rate):
        buildings = json.loads((copy / ".generated/rules.json").read_text())["buildings"]
        mill = next(b for b in buildings if b["id"] == 1048)
        assert mill["outputs"][0]["rate"] == rate * 1000

    policy = root / "native/maintenance.h"
    original = policy.read_text()
    period = int(re.search(r"REPAIR_PERIOD = (\d+)", original)[1])
    policy.write_text(original.replace(f"REPAIR_PERIOD = {period}", f"REPAIR_PERIOD = {period + 1}"))

    def check_repair_pages(minutes):
        for page in ("goods/nails", "goods/planks", "prosperity"):
            text = (dist / page / "index.html").read_text().lower()
            assert f"every {minutes} minutes" in text and "chapel upgrade" in text, page

    from PIL import Image, ImageEnhance

    sheet = root / "native/art/staples.png"
    source = sheet.read_bytes()
    with Image.open(sheet) as img:
        ImageEnhance.Brightness(img.convert("RGBA")).enhance(0.85).save(sheet)
    rows = build()
    straw = dist / "sprites/good-67.png"
    changed = straw.read_bytes()
    sheet.write_bytes(source)
    assert any("A unique check" in r[3] for r in rows)
    assert (dist / "test-topic/index.html").is_file()
    assert f"{price + 1} gold per tonne" in (dist / "goods/fish/index.html").read_text()
    check_sawmill(output + 1)
    industry.write_text(catalogue)
    check_repair_pages(period + 1)
    policy.write_text(original)
    chapter.unlink()
    market.write_text(old)
    rows = build()
    check_sawmill(output)
    check_repair_pages(period)
    assert straw.read_bytes() != changed, "Stale game artwork"
    assert not any("A unique check" in r[3] for r in rows)
    assert not (dist / "test-topic").exists()
    assert f"{price} gold per tonne" in (dist / "goods/fish/index.html").read_text()
    print("Artwork changes, rule edits, topic additions and deletions reached the static pages and search index.")
