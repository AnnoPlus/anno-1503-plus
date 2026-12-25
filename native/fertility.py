"""Extend the native bottom row with two native yield bars and Plus produce."""

import hashlib
import struct
import atlas as art
from pe import checksum
from pe import PE

# Each mask lists the specialities presented to the player. Preserve the
# original omissions (common crops and cocoa) and all actual island bits.
CLIMATES = (0x18000, 0xF009, 0xF949, 0xF06B, 0xF6B9, 0xF04D)
# Redraw is limited to the backing sprite minus its two edge pixels.
# Native small screens retain their original plate and tighter geometry.
WIDE_SCREEN, WIDE_FRAME, BAR_WIDTH = 1600, 71, 1300
CROP_X, CROP_STEP, CROP_COUNT = 1032, 38, 7
NARROW_X, NARROW_STEP = 768, 33
PLOTS = (1 << 17) | (1 << 18)


def frame(image, payload):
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
    # The new tail holds seven controls at 2F0h and two arrays of seven words
    # at 410h. Leave the extended material controls at 340h untouched.
    put(0x2CAC, "b9f0020000", "b930040000")
    put(0x843F6, "baf0020000", "ba30040000")
    put(0x2DDC, "41b8d0000000", "41b810020000")
    put(0x85852, "488dbe58020000", "488dbef0020000")
    # R15D holds the pitch after the stock constructors finish. Count
    # cells in EBP independently of which backing sprite was selected.
    put(0x85899, "83c328", "4401fb")
    put(0x858A6, "81fbc3020000", "83fd" + bytes([CROP_COUNT]).hex() + "909090")
    put(0x85EC5, "498d9de0020000", "498d9d10040000")
    put(0x85EDC, "4d8dbd58020000", "4d8dbdf0020000")
    put(0x85F2B, "66394308", "6639430e")
    put(0x85F3C, "66894308", "6689430e")
    put(0x8600B, "6644894308", "664489430e")
    put(0x86037, "4883f804", "4883f807")
    put(0x86573, "488db758020000", "488db7f0020000")
    put(0x8657A, "488d9fe0020000", "488d9f10040000")
    put(0x86587, "418d6c2404", "418d6c2407")
    put(0x8659F, "6644897308", "664489730e")

    # Moving the crops split the status controls into banks of six and seven.
    # The mouse handler still scanned ten contiguous pointers from 228h.
    # On a miss it dereferenced the empty old crop slot at 258h. Index
    # in RAX, skip null controls, and jump from index 5 to 25 (2F0h).
    # Keep the original rectangle checks and dispatch for all 13 controls.
    put(0x86982, "498bd4 4c8d8328020000 0f1f4000 498b38",
        "31c0 6690 488bbcc328020000 4885ff 7424")
    put(0x869B7, "48ffc2 4983c008 4883fa0a 7ccc",
        "ffc0 3c06 7502 b019 3c20 72c3 90")

    # Release both banks on teardown too. EBP is zero. Start with 13
    # entries and switch RDI to 2F0h with seven remaining. Shift the stock
    # release body by one byte and adjust its relative call to 978ECh.
    # The following 11 text pointers at 278h have their own destructor.
    release = ("488b1f 4885db 742e 488b4b48 4885c9 7406 488b01 ff5018 "
               "488b4b50 4885c9 7406 488b01 ff5018 ba58000000 488bcb ")
    labels = "498d9e78020000 8d7e0b"
    put(0x86475,
        "be0a000000 660f1f440000 " + release + "e839140100 48892f "
        "4883c708 4883ee01 75c0 " + labels + " 660f1f440000",
        "8d750d eb07 498dbef0020000 " + release + "e838140100 48892f "
        "4883c708 ffce 7407 83fe07 75bd ebb4 " + labels)
    return material_bar(bytes(data), payload)


def material_bar(image, payload):
    from pe import compose, finished

    combined, symbols, start = compose(image, payload, ".stock", {}, reserve=224)
    pe = PE(combined)
    data = bytearray(combined)

    def branch(site, dest, op=0xE9):
        return bytes([op]) + struct.pack("<i", dest - site - 5)

    def write(site, expected, code):
        before = bytes.fromhex(expected)
        if len(code) > len(before) or pe.read(site, len(before)) != before:
            raise ValueError(f"Unknown status bar at {site:x}")
        pos = pe.offset(site, len(before))
        data[pos:pos+len(before)] = code.ljust(len(before), bytes([144]))

    # Reuse the game's own scaled stock icon and label constructors for
    # a second run. Four original materials leave R15D at 6. The extra
    # run uses frames 63..68, before the seven island cells.
    stub = bytearray.fromhex("4183ff06 75 28")
    extra = bytearray.fromhex("4c8db688030000 41bf1c000000 41bd92010000 48c78424a800000006000000")
    extra += branch(start + len(stub) + len(extra), 0x855C0)
    stub[-1] = len(extra)
    stub += extra
    # Material owner +40C is the wide-screen flag. Select the same
    # geometry for the crop controls as for their native backing plate.
    stub += bytes.fromhex("80be0c04000000")
    stub += struct.pack("<BI2sI", 0xbb, NARROW_X, b"\x41\xbf", NARROW_STEP)
    stub += bytes.fromhex("740b")
    stub += struct.pack("<BI2sI", 0xbb, CROP_X, b"\x41\xbf", CROP_STEP)
    stub += branch(start + len(stub), 0x85852)
    write(0x8584D, "bb23020000", branch(0x8584D, start))
    # Select an extended stone frame on wide displays. Keep the
    # original 0/56/57 selection for the three smaller resolutions.
    write(0x84695, "488b4e30 41bf00050000", branch(0x84695, start + len(stub)))
    stub += bytes.fromhex("488b4e30 41bf00050000 664181fe") + struct.pack("<H", WIDE_SCREEN)
    stub += bytes.fromhex("0f93860c040000 7305")
    stub += branch(start + len(stub), 0x8469F)
    stub += bytes.fromhex("488b01 4c8b80a8000000 ba") + struct.pack("<I", WIDE_FRAME)
    stub += branch(start + len(stub), 0x846C9)
    # Preserve the stock guard for town access and its population read.
    at = 0x24F45
    code = bytearray.fromhex("488bcf 488d55f7 4c8b4628")
    code += branch(at + len(code), symbols["material_counts"], 0xE8)
    code += bytes.fromhex("488bcf")
    code += branch(at + len(code), 0x24FBC)
    write(at, "488b07ba29000000488bcfff900001000099488bcf0fb6d203c2ba2a000000c1f8088945fb"
              "488b07ff900001000099488bcf0fb6d203c2ba2b000000c1f8088945ff488b07ff90000100"
              "0099488bcf0fb6d203c2ba2c000000c1f808894503488b07ff900001000099488bcf0fb6d2"
              "03c2c1f808894507", code)
    write(0x25010, "488b4e28488d55f7458bc5488b01ff5028",
          bytes.fromhex("488b4e28488d55f7458bc5") + branch(0x2501B, symbols["refresh_materials"], 0xE8))
    # Free the additional controls after the native release loops.
    write(0x864EB, "498b068d5701", branch(0x864EB, start + len(stub)))
    stub += bytes.fromhex("498bce")
    stub += branch(start + len(stub), symbols["release_materials"], 0xE8)
    stub += bytes.fromhex("498b068d5701")
    stub += branch(start + len(stub), 0x864F1)
    # Both stack arrays have space for eight bytes. The seventh icon
    # follows the actual crop count, including on an unclaimed island.
    # The hidden-island path bypasses this site entirely.
    tail = "448bcb 4c8d442450 488d542468"
    write(0x24B6A, tail, branch(0x24B6A, start + len(stub)))
    stub += bytes.fromhex("4489e1 89ea")  # R12D = ANBAU, EBP = climate
    stub += branch(start + len(stub), symbols["mineral_icon"], 0xE8)
    append_icon = bytes.fromhex("88441c68 c6441c5064 ffc3")
    stub += bytes.fromhex("85c0 74") + bytes([len(append_icon)]) + append_icon
    stub += bytes.fromhex(tail)
    stub += branch(start + len(stub), 0x24B77)
    write(start, "00"*224, stub)
    return finished(data)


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


def material_tile(frames, w, colors):
    """Recover the blue stone and bevel from the four native material slots."""
    plates = []
    for j in range(37, 41):
        width, height, palette = struct.unpack_from("<HHH", art._parts(frames[j])["HEAD"])
        if height != w or width not in (w, w + 1) or palette != 3:
            raise ValueError("Unexpected material plate")
        # Wood and marble have an extra column in the compact atlas.
        src = art._decode(frames[j], additional_sizes=((width, height),))[2]
        plates.append([src[y*width + x] for y in range(w) for x in range(w)])

    # All four goods cast shadows down and right. Even two identical
    # palette indices there can be shadow, especially on the compact bar.
    # Keep the inset lighting along the top and left of the tools plate.
    tile = plates[0].copy()

    def stone(samples):
        blue = [v for v in samples if v >= 0 and colors[v][0] < colors[v][1] <= colors[v][2]
                and colors[v][2] - colors[v][0] <= 56]
        return max(blue, key=lambda v: colors[v][1], default=None)

    exposed = [stone(samples) for samples in zip(*plates)]
    # Look across the tile for intact stone instead of extending a single
    # dark pixel over a whole patch. The centre is hidden by every good,
    # so use a small repeat of the clear strip below the hammer there.
    inset = 3 if w == 30 else 2
    for y in range(inset, w-1):
        for x in range(inset, w-1):
            for sx, sy in ((x, y), (w-1-x, y), (x, w-1-y), (w-1-x, w-1-y)):
                value = exposed[sy*w+sx]
                if value is not None and colors[value][1] >= 115:
                    break
            else:
                value = plates[0][(w-2-y%3)*w + w//4 + x%(w//4)]
            tile[y*w+x] = value
    return tile


def wide_plate(frame):
    """Continue the bare stone under the last controls, preserving both ends."""
    w, h, pixels = art._decode(frame, additional_sizes=((1001, 35), (782, 27)))
    if (w, h) not in ((1001, 35), (782, 27)):
        raise ValueError("Unexpected status plate")
    width = (BAR_WIDTH if h == 35 else BAR_WIDTH * 25 // 32) + 2
    extended = []
    for y in range(h):
        row = pixels[y*w:(y+1)*w]
        extended.extend(row[:-2] + row[-2-(width-w):-2] + row[-2:])
    head = struct.pack("<H", width) + art._parts(frame)["HEAD"][2:]
    return art._identify(art._chunk("TEXTURE", frame[16:24] + art._chunk("HEAD", head)
                         + art._chunk("BODY", art._encode(width, h, extended))), WIDE_FRAME)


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
    deposits = bytearray()
    for slot, good in ((61, 7), (62, 8), (69, 90), (70, 91)):
        pixels = tile.copy()
        margin = 3 if w == 30 else 2
        side = w - 2 * margin
        for n, value in enumerate(indexed(provision(good, side), colors)):
            if value >= 0:
                x, y = n % side + margin, n // side + margin
                pixels[y*w+x] = value
        sprite = art._replace_body(source, pixels, additional_sizes=((w, h),))
        (deposits if slot >= 69 else result).extend(art._identify(sprite, slot))
    # Use the native materials palette and preserve its thin outer rim.
    source = frames[37]
    colors = art._palette(data, struct.unpack_from("<H", art._parts(source)["HEAD"], 4)[0])[1]
    base = material_tile(frames, w, colors)
    for i, good in enumerate((70, 73, 92, 94, 75, 95)):
        pixels = base.copy()
        margin = 2 if w == 30 else 1
        side = w - 2*margin
        for n, value in enumerate(indexed(provision(good, side), colors)):
            x, y = n % side + margin, n // side + margin
            if value >= 0:
                pixels[y*w+x] = value
        sprite = art._replace_body(source, pixels, additional_sizes=((w, h),))
        result.extend(art._identify(sprite, 63 + i))
    result.extend(deposits)
    result.extend(wide_plate(frames[57]))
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
