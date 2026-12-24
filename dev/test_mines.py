"""Check the Ore Monopoly menu at its initial unlock level."""

import os
import sys
from pathlib import Path

from PIL import Image, ImageChops
from ui_preview import sprite, ui_catalog


def tile(image, slot):
    x = 29 + 52 * (slot % 4)
    y = 57 + 52 * (slot // 4)
    return image.crop((x + 4, y + 4, x + 46, y + 46))


def check_menu(path):
    atlas = ui_catalog.Atlas(
        Path(os.environ["ANNO1503_DIR"]) / "ToolGfx/fenster", sprite, False
    )
    with Image.open(path) as raw:
        if raw.size != (245, 750):
            raise ValueError("Expected the native sidebar")
        shot = raw.convert("RGB")
    # A glint moves across newly unlocked buttons. Require a clear
    # majority of matching pixels without baking its animation into the test.
    for slot in range(20, 26):
        if slot == 25:
            # Furniture is locked. Compare the native question mark on the same panel.
            expected = tile(shot, 2)
        else:
            expected = (
                atlas.get("THUMBNAIL" + ui_catalog.farms.MINES, 3 * slot)
                .convert("RGB")
                .crop((4, 4, 46, 46))
            )
        actual = tile(shot, slot)
        delta = ImageChops.difference(actual, expected).convert("L")
        match = sum(delta.histogram()[:6]) / (42 * 42)
        if match < 0.75:
            raise ValueError(
                f"Construction slot {slot} differs from the starting menu ({match:.0%} match)"
            )
    print(
        "Five unlocked construction icons and locked furniture matched the live panel"
    )


if __name__ == "__main__":
    check_menu(Path(sys.argv[1]))
