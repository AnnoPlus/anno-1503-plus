"""Binary containers used by buildings, figure catalogues and indexed interface art."""

import mmap
import struct
from functools import lru_cache

_HEADER = struct.Struct("<12sI")


def _chunk(tag, body):
    if isinstance(tag, str):
        tag = tag.encode("ascii")
    if not tag or len(tag) > 12:
        raise ValueError("Bad block name")
    return _HEADER.pack(tag, len(body)) + body


def _chunks(data, start, end):
    if not 0 <= start <= end <= len(data):
        raise ValueError("Invalid block span")
    while start < end:
        if start + 16 > end:
            raise ValueError("Truncated header")
        name, length = _HEADER.unpack_from(data, start)
        stop = start + 16 + length
        if stop > end:
            raise ValueError(f"Truncated {name!r} at {start}")
        yield name.rstrip(b"\0"), start, stop
        start = stop


def _entry_id(data):
    return struct.unpack_from("<I", data, 20)[0]


def entry_fields(entry):
    return {tag: entry[a + 16 : b] for tag, a, b in _chunks(entry, 24, len(entry))}


def make_entry(source, ident, changes):
    fields = entry_fields(source)
    fields.update(changes)
    parts = b"".join(_chunk(k, v) for k, v in fields.items() if v is not None)
    return _chunk(b"ENTRY", source[16:20] + struct.pack("<I", ident) + parts)


def _records(data, start, end):
    records = {}
    for tag, a, b in _chunks(data, start, end):
        if tag != b"ENTRY":
            raise ValueError(f"Unexpected record {tag!r}")
        block = data[a:b]
        i = _entry_id(block)
        if i in records:
            raise ValueError(f"Duplicate record {i}")
        records[i] = block
    return records


def catalogue(data):
    if _HEADER.unpack_from(data) != (b"ANNO".ljust(12, b"\0"), len(data) - 16):
        raise ValueError("Invalid archive")
    for tag, a, b in _chunks(data, 16, len(data)):
        if tag == b"ANLAGEN":
            return a, b
    raise ValueError("Missing buildings")


def read_entries(path):
    with (
        path.open("rb") as f,
        mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data,
    ):
        a, b = catalogue(data)
        return _records(data, a + 16, b)


def palette_rgb(data):
    if len(data) != 1024:
        raise ValueError("Expected 256 palette entries")
    return tuple((r, g, b) for b, g, r, _ in struct.iter_unpack("<4B", data))


def runs(body, alpha=False, depth=False):
    """Yield the non-transparent horizontal spans, excluding the optional depth byte."""
    pos = x = y = 0
    stride = 1 + int(depth)
    while pos < len(body):
        skip = body[pos]
        pos += 1
        if skip == 255:
            if pos != len(body):
                raise ValueError("Trailing image data")
            return
        if skip == 254:
            x = 0
            y += 1
            continue
        if pos == len(body):
            break
        count = body[pos]
        pos += 1
        opacity = (count >> 6) * 85 if alpha else 255
        if alpha:
            count &= 63
        end = pos + stride * count
        if end > len(body):
            break
        x += skip
        yield x, y, body[pos + stride - 1 : end : stride], opacity
        pos = end
        x += count
    raise ValueError("Missing image terminator")


def _decode_frame(body, palette, alpha):
    spans = list(runs(body, alpha, True))
    w = max((x + len(p) for x, y, p, o in spans), default=0)
    h = max((y + 1 for x, y, p, o in spans), default=0)
    if w * h > 16000000:
        raise ValueError("Excessive frame size")
    raw = bytearray(w * h * 4)
    for x, y, p, o in spans:
        base = (y * w + x) * 4
        raw[base : base + 4 * len(p)] = b"".join(bytes((*palette[i], o)) for i in p)
    return (w, h), bytes(raw)


class StructureArt:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        with self.path.open("rb") as f:
            data = self._archive = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        self._textures = {}
        try:
            a, b = catalogue(data)
            self._entries = _records(data, a + 16, b)
            for tag, a, b in _chunks(data, 16, len(data)):
                if tag == b"COLORS":
                    self._palettes = {
                        k: palette_rgb(v[32:1056])
                        for k, v in _records(data, a + 16, b).items()
                    }
                elif tag == b"TEXTURES":
                    level = struct.unpack_from("<I", data, a + 16)[0]
                    self._textures[level] = (a + 24, b)
            return self
        except Exception:
            data.close()
            raise

    def __exit__(self, *args):
        self._archive.close()

    def sprite(self, model, zoom=0, turn=0):
        from PIL import Image

        f = entry_fields(self._entries[model])
        m = f[b"HAEUSER"]
        _, a, b = next(_chunks(m, 0, len(m)))
        for tag, i, j in _chunks(m, a + 32, b):
            if tag != b"TEXTURES":
                continue
            z, count = struct.unpack_from("<II", m, i + 16)
            if z != zoom or not count:
                continue
            at = i + 24 + 36 * (count * turn // 4)
            w, h, k, kind, ax, ay, offset, n = struct.unpack_from(
                "<HHHxx12sHHII", m, at
            )
            first, last = self._textures[z]
            if (
                not n
                or first + offset + n > last
                or kind.rstrip(b"\0") not in (b"BSH_RGBZ", b"BSH_RGBAZ")
            ):
                raise ValueError(f"Missing model {model} at zoom {z}")
            palette = self._palettes[struct.unpack_from("<I", f[b"COLORS"], 4 * k)[0]]
            size, raw = _decode_frame(
                self._archive[first + offset : first + offset + n],
                palette,
                kind.startswith(b"BSH_RGBA"),
            )
            return Image.frombytes("RGBA", size, raw)
        raise ValueError(f"Missing zoom {zoom}")
