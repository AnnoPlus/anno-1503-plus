"""Indexed interface sheets and .inc access tables."""

import struct
from functools import lru_cache
import anno_formats as fmt

SUMMARY_ACCESS = "PLUS_FOOD_SUMMARY"
SUMMARY_GREY_ACCESS = "PLUS_FOOD_SUMMARY_GREY"
_chunk = fmt._chunk


def _chunks(data):
    for tag, a, b in fmt._chunks(data, 16, len(data)):
        yield tag.decode("ascii"), a, b


def _access(data):
    ((tag, a, b),) = _chunks(data)
    if tag != "ACCESS":
        raise ValueError("Missing access table")
    result = []
    for field in data[a + 16 : b].split(b"\0"):
        if field:
            name, num = field.rsplit(b",", 1)
            result.append((name.decode("cp1252"), int(num)))
    return result


def _frames(data):
    return {
        fmt._entry_id(data[a : a + 24]): data[a:b]
        for k, a, b in _chunks(data)
        if k == "TEXTURE"
    }


def _identify(frame, n):
    return frame[:20] + struct.pack("<I", n) + frame[24:]


def _parts(frame):
    return {k.decode("ascii"): v for k, v in fmt.entry_fields(frame).items()}


@lru_cache(maxsize=256)
def _palette(data, n):
    for tag, a, b in _chunks(data):
        if tag == "COLOR" and struct.unpack_from("<I", data, a + 20)[0] == n:
            return a, fmt.palette_rgb(_parts(data[a:b])["BODY"])
    raise ValueError(f"Palette {n} missing")


def _decode(frame, additional_sizes=()):
    f = _parts(frame)
    w, h = struct.unpack_from("<HH", f["HEAD"])
    if not 0 < w * h <= 16777216 or b"BSH_RGB" not in f["HEAD"]:
        raise ValueError(f"Invalid texture header {f['HEAD']!r}")
    pixels = [-1] * (w * h)
    for x, y, span, _ in fmt.runs(f["BODY"]):
        if y >= h or x + len(span) > w:
            raise ValueError(f"Run exceeds {w}x{h} at {x},{y}")
        pos = y * w + x
        pixels[pos : pos + len(span)] = span
    return w, h, pixels


def _encode(w, h, pixels):
    if len(pixels) != w * h:
        raise ValueError("Texture dimensions do not match pixels")
    encoded = bytearray()
    for y in range(h):
        if y:
            encoded.append(254)
        row = pixels[w * y : w * (y + 1)]
        x = 0
        while x < w:
            begin = x
            while x < w and row[x] < 0:
                x += 1
            if x == w:
                break
            gap = x - begin
            while gap > 253:
                encoded.extend((253, 0))
                gap -= 253
            begin = x
            while x < w and row[x] >= 0 and x - begin < 255:
                x += 1
            encoded.extend((gap, x - begin))
            encoded.extend(row[begin:x])
    encoded.append(255)
    return bytes(encoded)


def _replace_body(frame, pixels, additional_sizes=()):
    w, h = struct.unpack_from("<HH", _parts(frame)["HEAD"])
    return _chunk(
        "TEXTURE",
        frame[16:24]
        + b"".join(
            _chunk(tag, _encode(w, h, pixels) if tag == "BODY" else body)
            for tag, body in _parts(frame).items()
        ),
    )


def plates(data, access, frames):
    """Sample exposed green stone around the perimeter of inventory tiles."""
    result = []
    for key in (SUMMARY_ACCESS, SUMMARY_GREY_ACCESS):
        panel = frames[access[key]]
        w, h, pix = _decode(panel)
        # Reuse only bare stone within the original rim. The disabled tile
        # uses its own palette, including the colours of the bevel.
        margin = 3
        source = pix.copy()
        for y in range(margin, h - margin):
            for x in range(margin, w - margin):
                v = (13 * x + 19 * y + x * y) % (w - 2 * margin)
                side = (7 * x + 5 * y) % 4
                i = [
                    margin * w + margin + v,
                    (h - margin - 1) * w + margin + v,
                    (v + margin) * w + margin,
                    (v + margin) * w + w - margin - 1,
                ][side]
                # Always read the original frame, without feedback.
                pix[y * w + x] = source[i]
        result.append(pix)
    return result


def base(index, texture):
    """Split the stock food tile and keep the original as the hunger symbol."""
    from farms import stamp

    entries = dict(_access(index))
    frames = _frames(texture)
    extra = {}
    replace = {}
    for suffix, key in (("", SUMMARY_ACCESS), ("_GREY", SUMMARY_GREY_ACCESS)):
        entries[key] = entries["WARENICONS_BEDARF" + suffix]
    for suffix, key, ground in zip(
        ("", "_GREY"),
        (SUMMARY_ACCESS, SUMMARY_GREY_ACCESS),
        plates(texture, entries, frames),
        strict=True,
    ):
        n = entries[key]
        frame = frames[n]
        pal = _palette(texture, struct.unpack_from("<H", _parts(frame)["HEAD"], 4)[0])[
            1
        ]

        def tile(good):
            return stamp(frame, ground, good, pal, bool(suffix))

        replace[n] = tile(26)
        for group, size, ids in (
            ("ROHSTOFF", 21, (24, 25)),
            ("BEDARF", 14, (40,)),
            ("BAUMATERIAL", 4, (45,)),
        ):
            start = entries["WARENICONS_" + group + suffix]
            extra[start + size] = [tile(g) for g in ids]

    def shifted(n):
        return n + sum(len(group) for slot, group in extra.items() if slot <= n)

    blocks = []
    for tag, a, b in _chunks(texture):
        block = texture[a:b]
        if tag == "TEXTURE":
            n = fmt._entry_id(block)
            added = extra.get(n, [])
            for j, part in enumerate(added):
                blocks.append(_identify(part, shifted(n) - len(added) + j))
            block = _identify(replace.get(n, block), shifted(n))
        blocks.append(block)
    adjusted = {k: shifted(n) for k, n in entries.items()}
    for j, key in enumerate((SUMMARY_ACCESS, SUMMARY_GREY_ACCESS)):
        n = shifted(max(frames)) + 1 + j
        blocks.append(_identify(frames[entries[key]], n))
        adjusted[key] = n
    table = b"".join(f"{key},{n}\0".encode("ascii") for key, n in adjusted.items())
    return _chunk("ANNO", _chunk("ACCESS", table)), _chunk("ANNO", b"".join(blocks))
