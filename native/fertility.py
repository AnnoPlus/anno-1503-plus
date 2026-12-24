"""Extend the native bottom row with two native yield bars and Plus produce."""

import hashlib
import struct
import atlas as art
from pe import checksum
from pe import PE

# Each mask lists the specialities presented to the player. Preserve the
# original omissions (common crops and cocoa) and all actual island bits.
CLIMATES = (0x18000, 0xF009, 0xF949, 0xF06B, 0xF6B9, 0xF04D)
PLOTS = (1 << 17) | (1 << 18)


def frame(image):
    pe = PE(image)
    data = bytearray(image)

    def put(at, old, new):
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if len(old) != len(new) or pe.read(at, len(old)) != old:
            raise ValueError(f"Unknown frame instruction at {at:x}")
        pos = pe.offset(at, len(old))
        data[pos : pos + len(old)] = new

    # The built-in scrolling text fallback sometimes runs before the
    # cursor is initialised on reload. Stock rejects null and past-end
    # cursors, but accepts any other address below the table. Use the
    # existing reset path unless start <= cursor < end. The unsigned
    # comparison is (start - 1 - cursor) < -(end - start). RBP is zero.
    start, end = 0xC5060, 0xC537A
    put(0x60F50,
        "4885d2745e488d051e440600483bd07352 488d3de06c0600 41b839000000",
        "488d05" + struct.pack("<i", start - 1 - 0x60F57).hex()
        + "482bc2 483d" + struct.pack("<i", start - end).hex()
        + "7251 488d3ddf6c0600 448d4539 90")

    for i, mask in enumerate(CLIMATES):
        visible = ((mask & 0xFFF & ~0x89) | PLOTS) if i else 0
        if visible.bit_count() > 6:
            raise ValueError("Too many island crops")
        put(0x24AEB + 8 * i, struct.pack("<I", mask).hex(), struct.pack("<I", visible).hex())

    # Pre-filtering the masks frees space to translate plant indices
    # 17,18 to the two new status sprites at 61,62. Yield still tests
    # the real plant bit in R12D. Both temporary buffers hold eight bytes.
    put(0x24B20, "4883fa047444", "4883fa067444")
    put(0x24B34, "41f7c009f00000752683f90774218d4138",
        "8d4138 83f911 7c03 83c003 909090909090")
    put(0x24B65, "83f90c", "83f913")

    # Grow the owner rather than running past its four inline pointers.
    # The new tail holds six pointers, six crop IDs and six percentages.
    put(0x2CAC, "b9f0020000", "b940030000")
    put(0x843F6, "baf0020000", "ba40030000")
    put(0x2DDC, "41b8d0000000", "41b830010000")
    put(0x85852, "488dbe58020000", "488dbef0020000")
    put(0x858A6, "81fbc3020000", "81fb13030000")
    put(0x85EC5, "498d9de0020000", "498d9d20030000")
    put(0x85EDC, "4d8dbd58020000", "4d8dbdf0020000")
    put(0x85F2B, "66394308", "6639430c")
    put(0x85F3C, "66894308", "6689430c")
    put(0x8600B, "6644894308", "664489430c")
    put(0x86037, "4883f804", "4883f806")
    put(0x86573, "488db758020000", "488db7f0020000")
    put(0x8657A, "488d9fe0020000", "488d9f20030000")
    put(0x86587, "418d6c2404", "418d6c2406")
    put(0x8659F, "6644897308", "664489730c")

    # Moving the crops split the status controls into two banks of six.
    # The mouse handler still scanned ten contiguous pointers from 228h.
    # On a miss it dereferenced the empty old crop slot at 258h. Index
    # in RAX, skip null controls, and jump from index 5 to 25 (2F0h).
    # Keep the original rectangle checks and dispatch for all 12 controls.
    put(0x86982, "498bd4 4c8d8328020000 0f1f4000 498b38",
        "31c0 6690 488bbcc328020000 4885ff 7424")
    put(0x869B7, "48ffc2 4983c008 4883fa0a 7ccc",
        "ffc0 3c06 7502 b019 3c1f 72c3 90")

    # Release both banks on teardown too. EBP is zero. Start with 12
    # entries and switch RDI to 2F0h with six remaining. Shift the stock
    # release body by one byte and adjust its relative call to 978ECh.
    # The following 11 text pointers at 278h have their own destructor.
    release = ("488b1f 4885db 742e 488b4b48 4885c9 7406 488b01 ff5018 "
               "488b4b50 4885c9 7406 488b01 ff5018 ba58000000 488bcb ")
    labels = "498d9e78020000 8d7e0b"
    put(0x86475,
        "be0a000000 660f1f440000 " + release + "e839140100 48892f "
        "4883c708 4883ee01 75c0 " + labels + " 660f1f440000",
        "8d750c eb07 498dbef0020000 " + release + "e838140100 48892f "
        "4883c708 ffce 7407 83fe06 75bd ebb4 " + labels)
    struct.pack_into("<I", data, pe.optional + 64, checksum(bytes(data)))
    return bytes(data)


def crop_tile(frames, w, colors):
    """Keep the original rim and sample bare purple stone from stock crops."""
    plates = []
    for i in (44, 41, 46, 42, 43, 45, 47, 49, 50, 52):
        frame = frames[i]
        width, height, palette = struct.unpack_from("<HHH", art._parts(frame)["HEAD"])
        if (width, height, palette) == (w, w, 4):
            plates.append(art._decode(frame, additional_sizes=((w, w),))[2])
    if len(plates) < 3:
        raise ValueError("Missing original crop plates")
    tile = plates[0].copy()

    def stone(value):
        r, g, b = colors[value]
        return value >= 0 and b >= r and b > g and b - g <= 48 and 40 <= r < 190

    for y in range(1, w - 1):
        for x in range(1, w - 1):
            n = y * w + x
            # Keep each pixel at its stock position where possible. If a
            # plant obscures it everywhere, use nearby stone on the same row.
            if stone(tile[n]):
                continue
            candidates = (
                plate[y * w + j]
                for j in sorted(range(1, w - 1), key=lambda k: abs(k - x))
                for plate in plates
                if stone(plate[y * w + j])
            )
            tile[n] = next(candidates, tile[n])
    return tile


def texture(data):
    from plus_art import indexed, provision

    frames = art._frames(data)
    if set(frames) != set(range(61)):
        raise ValueError("Unexpected status textures")
    source = frames[41]
    w, h, palette = struct.unpack_from("<HHH", art._parts(source)["HEAD"])
    if w != h or w not in (23, 30):
        raise ValueError("Unexpected status sprite size")
    colors = art._palette(data, palette)[1]
    tile = crop_tile(frames, w, colors)
    result = bytearray(data)
    for i, good in enumerate((7, 8)):
        pixels = tile.copy()
        margin = 3 if w == 30 else 2
        side = w - 2 * margin
        for n, value in enumerate(indexed(provision(good, side), colors)):
            if value >= 0:
                x, y = n % side + margin, n // side + margin
                pixels[y*w+x] = value
        sprite = art._replace_body(source, pixels, additional_sizes=((w, h),))
        result.extend(art._identify(sprite, 61 + i))
    struct.pack_into("<I", result, 12, len(result) - 16)
    return bytes(result)


def append(game, patch, manifest, delta):
    for suffix in ("", "8"):
        name = f"ToolGfx/statusbaraddon{suffix}.tex"
        before = (game / name).read_bytes()
        after = texture(before)
        start = len(patch)
        patch += delta(before, after)
        manifest[name] = dict(
            stock=hashlib.sha256(before).hexdigest(),
            plus=hashlib.sha256(after).hexdigest(),
            offset=0, size=len(before), start=start, end=len(patch),
        )
