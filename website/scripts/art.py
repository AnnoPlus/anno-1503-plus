"""Publish original Plus drawings directly from the mod's sprite generators."""
import json
import shutil
import sys
from pathlib import Path

site = Path(__file__).resolve().parents[1]
native = site.parent / "native"
sys.path.insert(0, str(native))
import plus_art as art
from footprints import REBUILT
from PIL import Image

dest = site / "public/sprites"
out = site / ".generated/art.json"


def export(rules, models, goods):
    products = [
        g["id"]
        for g in rules["goods"]
        if g.get("picker") or g["id"] in goods or g["id"] == 29 or g["id"] in art.STAPLES
    ]
    # Chicken farm 1043 shares the older model 1040 in the installed game.
    aliases = {model: building for building, model in models.items()}
    buildings = [aliases.get(i, i) for i in art.BUILDINGS]
    if not set(buildings) <= {b["id"] for b in rules["buildings"]}:
        raise ValueError("Plus model is missing from the production guide")
    sheets = sorted((native / "art").glob("*.png"))
    if {s.stem for s in sheets} != set(art.SHEETS):
        raise ValueError("Register new source sheets in plus_art.SHEETS")
    files = set()
    def save(img, name, **options):
        if not img.getbbox():
            raise ValueError("Empty sprite " + name)
        files.add(name)
        img.save(dest / name, **options)

    anchors = {aliases.get(i, i): art.model_frame(i, 0)[0].height - art.model_frame(i, 0)[1]
               for i in art.YARDS}
    manifest = dict(rebuilt=REBUILT, anchors=anchors, animated=[aliases.get(i,i) for i in art.CYCLES], buildings=buildings, products=products, stands=art.STANDS,
                    plots=list(art.PLOTS), sheets=[s.stem for s in sheets])
    # Cache only successful exports. A clean build never needs local game files.
    inputs = [*sheets, Path(__file__), native / "plus_art.py", native / "market_ground.py", native / "footprints.h", native / "footprints.py", native / "farms.py",
              native / "cargo.py", site / "scripts/export.py"]
    if out.exists() and out.stat().st_mtime_ns > max(p.stat().st_mtime_ns for p in inputs):
        prev = json.loads(out.read_text())
        if prev["art"] == json.loads(json.dumps(manifest)) and all((dest / n).exists() for n in prev["files"]):
            return
    dest.mkdir(exist_ok=True)
    for src in sheets:
        name = "sheet-" + src.name
        files.add(name)
        shutil.copyfile(src, dest / name)
    hourglass = Image.new("RGBA", (len(art.GLASS[0]), len(art.GLASS)))
    hourglass.putdata([tuple(bytes.fromhex(art.COLORS[c])) + (255,) if c != "." else (0, 0, 0, 0)
                       for row in art.GLASS for c in row])
    save(hourglass, "hourglass.png")
    for good in products:
        save(art.provision(good, 128), f"good-{good}.png")
    for ident in (*art.BUILDINGS, *art.STANDS, *art.PLOTS):
        for turn in range(4):
            stem = f'model-{aliases.get(ident, ident)}-{turn}'
            if ident in art.CYCLES:
                frames = []
                for step in range(art.CYCLES[ident]):
                    base, _ = art.model_frame(ident, turn)
                    image = base.copy()
                    for layer, _ in art.layers(ident, turn, step):
                        image.alpha_composite(layer)
                    frames.append(image)
                save(frames[0], stem + "-motion.png", save_all=True, append_images=frames[1:],
                     duration=art.STEP_MS, loop=0)
                image = frames[0]
            else:
                image, _ = art.scene(ident, turn)
            save(image, stem + ".png")
    for old in dest.glob("*.png"):
        if old.name not in files:
            old.unlink()
    out.write_text(json.dumps(dict(art=manifest, files=sorted(files))))
    print(f"Rendered {len(files)} Plus artwork files.")
