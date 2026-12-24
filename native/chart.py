"""Engraved nautical symbols for the unused English Startup glyphs."""

import hashlib
import struct

CODES = (129, 141, 143, 144, 157)


def symbol(kind, height):
    from PIL import Image, ImageDraw

    size = 27
    ink = Image.new("L", (size, height))
    d = ImageDraw.Draw(ink)
    mid = height // 2
    if not kind:
        for x in (4, 12):
            d.line([(x, mid), (x + 3, mid - 1), (x + 6, mid + 1), (x + 8, mid)], 3)
    else:
        radius = (0, 5, 7, 10, 10)[kind]
        shore = [
            (12 + x * radius // 10, mid + y * radius // 10)
            for x, y in (
                (-9, -3),
                (-5, -4),
                (-3, -8),
                (2, -9),
                (8, -5),
                (10, 1),
                (7, 3),
                (6, 6),
                (0, 8),
                (-3, 5),
                (-8, 6),
                (-10, 1),
            )
        ]
        d.polygon([(x + 1, y + 1) for x, y in shore], 3)
        d.polygon(shore, 1, 2)
        if kind == 4:
            d.ellipse((10, mid - 6, 14, mid - 2), outline=2)
            d.line((12, mid - 2, 12, mid + 4), 2)
            d.line((9, mid - 1, 15, mid - 1), 2)
            d.line([(8, mid + 1), (12, mid + 4), (16, mid + 1)], 2)
        else:
            d.line(
                [
                    (x, mid + 2 - abs(x - 12) // 2)
                    for x in range(12 - radius // 2, 13 + radius // 2)
                ],
                3,
            )
    out = bytearray()
    for y in range(height):
        row = ink.crop((0, y, size, y + 1)).tobytes().rstrip(b"\0")
        if row:
            pixels = row.lstrip(b"\0")
            out.extend((len(row) - len(pixels), len(pixels)))
            out.extend(pixels)
        out.append(254)
    out[-1] = 255
    return size, bytes(out)


def font(data):
    result = bytearray(data[:2112])
    height = struct.unpack_from("<H", data, 34)[0]
    offset = 2112
    for i in range(256):
        pos = 48 + 8 * i
        advance, n = struct.unpack_from("<II", data, pos)
        glyph = data[offset : offset + n]
        offset += n
        if i in CODES:
            advance, glyph = symbol(CODES.index(i), height)
            struct.pack_into("<II", result, pos, advance, len(glyph))
        result.extend(glyph)
    if offset != len(data):
        raise ValueError("Unexpected Startup font body")
    struct.pack_into("<I", result, 12, len(result) - 16)
    struct.pack_into("<I", result, 2108, len(result) - 2112)
    return bytes(result)


def append(game, patch, manifest, delta):
    for folder in ("ToolGfx", "Languages/Eng", "Languages/Eng/ToolGfx"):
        name = f"{folder}/Startup.zei"
        before = (game / name).read_bytes()
        after = font(before)
        start = len(patch)
        patch += delta(before, after)
        manifest[name] = dict(
            stock=hashlib.sha256(before).hexdigest(),
            plus=hashlib.sha256(after).hexdigest(),
            offset=0,
            size=len(before),
            start=start,
            end=len(patch),
        )
