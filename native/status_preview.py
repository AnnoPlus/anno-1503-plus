"""Generate the private 1920 × 1080 status-bar workbench from local game assets."""
import base64
import json
from pathlib import Path
import re

from PIL import Image

import fertility
from stand_preview import glyphs

HERE = Path(__file__).parent


def layout():
    # Keep the workshop on the same spacing and unlock order as the DLL.
    source = (HERE / "material_bar.c").read_text()

    def values(pattern):
        found = re.search(pattern, source)
        if not found:
            raise ValueError(f"Check the status preview against material_bar.c ({pattern})")
        return [int(n) for n in re.findall(r"\d+", found[1])]

    goods, gates = (values(name + r"\[\] = \{([^}]+)\}") for name in ("goods", "gates"))
    if len(goods) != 10 or len(gates) != len(goods):
        raise ValueError("Check the installed material frames and unlocks")
    return dict(
        goods=goods, gates=gates,
        first=values(r"int next = m->wide \? ([^;]+)")[0],
        step=values(r"int pitch = m->wide \? ([^;]+)")[0],
        gap=values(r"int gap = m->wide \? ([^;]+)")[0],
        label=values(r"int label_dx = m->wide \? ([^;]+)")[0],
        population=values(r"int population_dx = m->wide \? ([^;]+)")[0],
        centre=values(r"int centre = baseline \+ (.*?);")[0],
        limit=fertility.BAR_WIDTH, plate=fertility.WIDE_FRAME,
        island=fertility.CROP_X, stride=fertility.CROP_STEP,
    )


def regions():
    # The display tests the unfiltered island bits for yield. Region order
    # follows the Steam climate table and mineral_mask in geology.h.
    rows = {}
    for i, (name, bonus) in enumerate((
        ("Polar", 70), ("Tundra", 70), ("Northern", None),
        ("Prairie", 69), ("Jungle", 69), ("Steppe", 70),
    )):
        mask = fertility.CLIMATES[i] & 0xFFF & ~0x89
        frames = [41 + k for k in range(12) if mask & (1 << k)]
        if i:
            frames.extend((61, 62))
        if bonus:
            frames.append(bonus)
        if len(frames) > fertility.CROP_COUNT:
            raise ValueError(f"Too many status cells for {name}")
        rows[name] = frames
    rows["Open water"] = []
    return rows


def pixels(image):
    return [image.width, image.height, base64.b64encode(image.convert("RGBA").tobytes()).decode()]


def editor(game, icons, goods, scene=None):
    config = layout()
    table = regions()
    numbers = glyphs(game, "HelpNormal")
    frames = {1, 53, 54, 55, config["plate"], *range(37, 41), *range(63, 69)}
    for row in table.values():
        frames.update(row)
    assets = {str(n): pixels(icons[n]) for n in frames}
    advance = {}
    for digit in "0123456789":
        ink, advance[digit] = numbers[digit]
        assets["d" + digit] = pixels(ink)
    if scene:
        with Image.open(scene) as capture:
            if capture.format != "PNG" or capture.size != (1675, 219):
                raise ValueError("Use a 1675 × 219 PNG of the map and status bar")
            assets["scene"] = pixels(capture)
    data = dict(layout=config, names=[goods[n] for n in config["goods"]],
                regions=table, assets=assets, advance=advance)
    return (HERE / "status_editor.html").read_text().replace(
        "{{data}}", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    )
