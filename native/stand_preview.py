"""Offline shop panels using the installed bitmap fonts and original frames."""

import struct
from functools import lru_cache

from PIL import Image


@lru_cache(maxsize=8)
def glyphs(game, face):
    data = (game / "ToolGfx" / (face + ".zei")).read_bytes()
    height = struct.unpack_from("<H", data, 34)[0]
    offset = 2112
    table = {}
    for i in range(256):
        advance, length = struct.unpack_from("<II", data, 48 + i * 8)
        end = offset + length
        if length and 32 <= i and (i < 127 or face == "Startup"):
            img = Image.new("RGBA", (advance + 2, height))
            x = y = 0
            stream = iter(data[offset:end])
            for skip in stream:
                if skip == 255:
                    break
                if skip == 254:
                    y += 1
                    x = 0
                    continue
                x += skip
                for _ in range(next(stream)):
                    color = next(stream)
                    if x < img.width and y < img.height:
                        img.putpixel(
                            (x, y),
                            (
                                (0, 0, 0, 0),
                                (255, 255, 255, 255),
                                (12, 8, 5, 255),
                                (0, 0, 0, 128),
                            )[color],
                        )
                    x += 1
            table[chr(i)] = (img, advance)
        offset = end
    if offset != len(data):
        raise ValueError(f"Unexpected font table in {face}")
    return table


def stamp(v, value, x, top, max_width, face="MainMedium", *, left_align=False):
    face += "8" if v.scale != 1 else ""
    letters = glyphs(v.cat.game, face)
    glyph = [letters[ch] for ch in str(value)]
    width = sum(dx for _, dx in glyph)
    ink = Image.new("RGBA", (width + 2, glyph[0][0].height))
    cursor = 0
    for letter, advance in glyph:
        ink.alpha_composite(letter, (cursor, 0))
        cursor += advance
    ink = ink.crop(ink.getbbox())
    if ink.width > round(max_width * v.scale):
        v.cat.fail(f"{face} {value} exceeds {max_width}px")
    v.image(
        f"stand/{face}/{value}",
        ink,
        x if left_align else x - ink.width / (2 * v.scale),
        top - ink.height / (2 * v.scale),
    )


def draw(cat, kind, rows):
    name = ["Butcher & fishmonger", "Greengrocer", "Dairy stall", "Baker's stall"][kind]
    for v in cat.scene(
        "Buildings",
        "Food stands",
        name,
        "food_stands.h · production_art.py",
        capture=("stand-meat", "stand-produce", "stand-dairy", "stand-baker")[kind],
    ):
        # Keep the header plank and replace the workshop's substitute title font.
        v.data["layers"].pop()
        stamp(v, name, 122, 22, 222)
        v.sprite("PLUS_COUNTER", 0, 51, kind)
        v.sprite("PROUDUKTION_STILLLEGEN", 190, 611, label="Pause")
        stamp(v, 5, 96, 618, 66)
        v.data["offers"] = []
        for j, (tag, good, price, x, y) in enumerate(rows):
            assert tag == "offer"
            g, p, x, y = map(int, (good, price, x, y))
            product = cat.goods[g]
            v.good(g, x, y)
            v.sprite(
                "MARKTSTAND_RAHMEN_1", x - 10, y + 51, label=f"{product} · {p} gold/t"
            )
            stamp(v, p, x + 35, y + 68, 39)
            amount = (
                (24, 12, 8, 6, 9, 3, 14, 7, 5, 2),
                (16, 7, 11, 8, 6, 5, 12, 4, 3, 2),
            )[kind % 2][j]
            stamp(v, amount, x + 10, y + 41, 21, "MainSmall")
            v.data["offers"].append([g, p])
    cat.state["note"] = "Retail prices in gold per tonne. Quantities are sample stock."


def comparison(cat):
    """Show all four counters at a single scale for direct browser review."""
    page = cat.pages["Food stands"]
    states = list(page["states"])
    for scale, label in enumerate(("Standard", "Compact")):
        cat.scene(
            "Buildings", "Food stands", "All counters · " + label, page["source"], artwork=True
        )
        for state in states:
            cat.state["views"].append(dict(state["views"][scale], name=state["name"]))
        cat.state["note"] = states[0]["note"]
    page["states"] = page["states"][len(states):] + states
