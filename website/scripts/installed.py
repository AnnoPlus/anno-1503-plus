"""Optional, local-only export of the interface workshop and installed artwork."""
import base64
import io
import json
import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from PIL import Image

site = Path(__file__).resolve().parents[1]
root = site.parent
sys.path.insert(0, str(root / "native"))
import ui_preview as workshop
from ui_catalog import Atlas, StructureArt, icon
import plus_art
import farms

common = Path.home() / ".steam/steam/steamapps/common"
plus = common / "Anno 1503 Plus"
default = plus if (plus / ".plus-library").is_file() else common / "Anno 1503 - History Edition"
game = Path(os.environ.get("ANNO1503_DIR", default))
dest = root / "target/handbook-game"
dest.mkdir(parents=True, exist_ok=True)
rules = json.loads((site / ".generated/rules.json").read_text())
art = json.loads((site / ".generated/art.json").read_text())["art"]
with tempfile.TemporaryDirectory() as tmp:
    sys.argv = ["ui-preview", "--out", tmp, "--game", str(game)]
    if workshop.main():
        raise RuntimeError("Interface workshop validation failed")
    html = (Path(tmp) / "index.html").read_text()
    data = json.JSONDecoder().raw_decode(html.split("const {pages,assets,warnings,mode}=", 1)[1])[0]


@lru_cache(None)
def layer(key):
    return Image.open(io.BytesIO(base64.b64decode(data["assets"][key]))).convert("RGBA")


def save(image, name, **options):
    if not image.getbbox():
        raise ValueError(f"Blank workshop image: {name}")
    image.save(dest / name, **options)
    return name


atlas = Atlas(game / "ToolGfx/fenster", workshop.sprite)
for item in rules["goods"]:
    g = item["id"]
    save(atlas.get(*icon(g)), f"good-{g}.png")

thumbnails = []
with StructureArt(game / "Anlagen.addon") as archive:
    for building in rules["buildings"]:
        i = building["id"]
        if i not in art["buildings"]:
            try:
                frames = [archive.sprite(i, rotation=t) for t in range(4)]
            except ValueError:
                # The salt and ore mine base layers are empty on this build.
                if i not in (1203, 1205):
                    raise
                slot = farms.MENUS[farms.MINES].index(i)
                frames = [atlas.get("THUMBNAIL" + farms.MINES, slot * 3)]
                thumbnails.append(i)
            for turn, frame in enumerate(frames):
                save(frame, f"model-{i}-{turn}.png")

for i in (*art["buildings"], *art["stands"], *art["plots"]):
    for turn in range(4):
        key = f"art/{1040 if i == 1043 else i}/{turn}/0"
        save(layer(key), f"model-{i}-{turn}.png")
        if i in art["animated"]:
            save(layer(key), f"model-{i}-{turn}-motion.png", save_all=True,
                 append_images=[layer(f"{key}/{n}") for n in range(1, plus_art.CYCLES[1040 if i == 1043 else i])],
                 duration=plus_art.STEP_MS, loop=0)

pages = []
for pi, page in enumerate(data["pages"]):
    if page["group"] == "Artwork":
        continue
    states = []
    for si, state in enumerate(page["states"]):
        views = []
        for vi, view in enumerate(state["views"]):
            # Same layer order and nearest-neighbour scaling as the workshop canvas.
            frame = Image.new("RGBA", (view["w"], view["h"]))
            for key, x, y, w, h in view["layers"]:
                src = layer(key)
                if src.size != (w, h):
                    src = src.resize((w, h), Image.Resampling.NEAREST)
                frame.alpha_composite(src, (x, y))
            name = save(frame, f"panel-{pi}-{si}-{vi}.png")
            views.append(dict(name=view.get("name") or ("Compact" if vi else "Standard"), file=name))
        states.append(dict(name=state["name"], views=views))
    pages.append(dict(title=page["title"], group=page["group"], states=states))
(dest / "views.tmp").write_text(json.dumps(dict(pages=pages, thumbnails=thumbnails)))
(dest / "views.tmp").replace(dest / "views.json")
print(f"Exported {len(pages)} local workshop panels.")
