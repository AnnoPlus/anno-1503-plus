"""Rebase ship sprite depth in the three split History Edition zoom banks."""

import hashlib
import struct
import zlib
from itertools import accumulate

from anno_formats import _chunks


def frames(header):
    tag, _, end = next(_chunks(header, 16, len(header)))
    if tag != b"FIGUREN":
        raise ValueError("Missing figure definitions")
    for tag, start, stop in _chunks(header, 32, end):
        if tag != b"ENTRY":
            continue
        fields = {k: (a + 16, b) for k, a, b in _chunks(header, start + 24, stop)}
        if b"BEWOHNTYPE" not in fields:
            continue
        a, b = fields[b"BEWOHNTYPE"]
        if header[a:b] not in (b"SHIP\0", b"WALFAENGER\0"):
            continue
        for _, lo, hi in _chunks(header, *fields[b"HAEUSER"]):
            if header[lo + 18] != 7:
                continue
            for key, at, last in _chunks(header, lo + 32, hi):
                if key != b"TEXTURES":
                    continue
                zoom, n = struct.unpack_from("<II", header, at + 16)
                if zoom > 2 or last - at != 24 + 36 * n:
                    raise ValueError("Unknown ship atlas")
                for i in range(n):
                    w, h, enc, ax, ay, off, length = struct.unpack_from(
                        "<HH4x12sHHII", header, at + 24 + 36 * i
                    )
                    if enc.rstrip(b"\0") not in (b"BSH_RGBZ", b"BSH_RGBAZ"):
                        raise ValueError("Unknown ship texture")
                    if not length:
                        continue
                    yield zoom, off, length, w, h, ay, enc.startswith(b"BSH_RGBA")


def rebase(bank, delta, entry):
    zoom, off, size, w, h, anchor, alpha = entry
    end = off + size
    x = y = 0
    while off < end:
        skip = bank[off]
        off += 1
        if skip == 255:
            if off != end or y != h - 1:
                raise ValueError("Invalid ship terminator")
            return
        if skip == 254:
            x = 0
            y += 1
            continue
        count = bank[off] & (63 if alpha else 255)
        x += skip + count
        off += 1
        if x > w or off + 2 * count > end:
            raise ValueError("Invalid ship run")
        # Signed depth is measured in full-resolution units at every zoom.
        # Bias only the hull and lower rigging. Keep the screen position,
        # wake, flags, palette, transparency and collision data unchanged.
        height = (anchor - y) << zoom
        bias = min(36, max(0, 100 - height))
        if bias:
            for i in range(off, off + 2 * count, 2):
                z = (bank[i] + 128) % 256 - 128
                delta[i] = (-min(bias, max(0, z + 127))) & 255
        off += 2 * count
    raise ValueError(("Unterminated ship frame", entry))


def append_ships(game, patch, manifest):
    header = (game / "FigurenHeader.dat").read_bytes()
    rows = set(frames(header))
    for zoom in range(3):
        files = sorted(game.glob(f"Figuren{zoom}??.dat"))
        limits = list(accumulate(p.stat().st_size for p in files))
        bank = b"".join(p.read_bytes() for p in files)
        delta = bytearray(len(bank))
        for row in rows:
            if row[0] == zoom:
                if row[1] + row[2] > len(bank):
                    raise ValueError("Ship offset beyond bank")
                rebase(bank, delta, row)
        for file, a, b in zip(files, [0] + limits, limits):
            block = delta[a:b]
            if not any(block):
                continue
            # A single BSDIFF add record compresses the depth deltas.
            # No palette or sprite data is shipped in this record.
            start = len(patch)
            patch += zlib.compress(struct.pack("<QQQ", len(block), 0, 0) + block, 9)
            original = bank[a:b]
            changed = bytes((v + d) & 255 for v, d in zip(original, block))
            manifest[file.name] = dict(
                stock=hashlib.sha256(original).hexdigest(),
                plus=hashlib.sha256(changed).hexdigest(),
                offset=0,
                size=len(block),
                start=start,
                end=len(patch),
            )
