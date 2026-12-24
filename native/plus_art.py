"""Original, deterministic isometric pixel art for the Plus production chains."""

import math
import random
import struct
from functools import lru_cache

from PIL import Image, ImageDraw
from footprints import dimensions, REBUILT

GLASS = (
    ".############.",
    "#sYYYYyyyyygs#",
    ".#rrgggggrr#..",
    ".#hWHHHHHgb#..",
    ".#hWSSSSSgb#..",
    ".#h.DYyyD.b#..",
    ".#h..DYD..b#..",
    ".#h...y...b#..",
    ".#h..DyD..b#..",
    ".#h.DWyHD.b#..",
    ".#h.WyYyh.b#..",
    ".#hWyYYyygb#..",
    ".#hYYYYyygb#..",
    ".#rrrrrrrrr#..",
    "#sYYYYyyyyygs#",
    ".############.",
)
COLORS = dict(
    zip(
        "#sYygrhbWHSDB",
        (
            "22160c",
            "6d4218",
            "ffe39a",
            "d39937",
            "704119",
            "3c2314",
            "f6c563",
            "975324",
            "fffbdf",
            "675746",
            "ffc74f",
            "382e23",
            "23190e",
        ),
        strict=True,
    )
)


STANDS = (1310, 1311)
BUILDINGS = (825, 826, 827, 1040, 1041, 1042, 1044, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, *range(1054, 1060))
PLOTS = range(760, 768)
DARK = "#382519"
CREAM = "#ead7a6"
OAK = "#794221"
# Original transparent atlases. Their row boundaries are measured in
# source pixels, including the uneven gaps above the dairy and smokehouse.
# Identifier, atlas row and full zoom height of the roof plus yard.
YARDS = {
    1040: ("poultry", 0, 120), 1042: ("poultry", 1, 200),
    1048: ("mills", 0, 184), 1052: ("mills", 1, 192),
    1054: ("pits", 0, 168), 1056: ("pits", 1, 176),
    1055: ("kilns", 0, 248), 1058: ("kilns", 1, 224),
}
assert set(YARDS) == {1040 if i == 1043 else i for i in REBUILT}
SHEETS = {
    **{name: (0, 444, 887) for name, _, _ in YARDS.values()},
    "farmsteads": (0, 362, 724, 1086),
    "kitchens": (0, 296, 607, 920, 1247),
    "workyards": (0, 300, 669, 1086),
    "produce": (0, 311, 623, 935, 1247),
    "drinks": (0, 887),
    "construction": (0, 240, 500, 752, 1018, 1280, 1536),
    "materials": (0, 500, 1024),
    "trades": (0, 276, 562, 839, 1135, 1402),
    "industry": (0, 350, 702, 1086),
    "markets": (0, 444, 887),
}


@lru_cache(None)
def sheet(name):
    from pathlib import Path

    with Image.open(Path(__file__).with_name("art") / (name + ".png")) as image:
        if image.mode != "RGBA" or image.height != SHEETS[name][-1]:
            raise ValueError(f"Unexpected {name} atlas")
        return image.copy()


@lru_cache(None)
def cell(name, row, column):
    atlas = sheet(name)
    bounds = SHEETS[name]
    columns = {"drinks": 2, "materials": 3}.get(name, 4)
    image = atlas.crop(
        (
            (0, 309, 619, 929)[column]
            if name == "kitchens"
            else (0, 455, 885, 1328)[column] if name == "mills"
            else (0, 496, 1024)[column] if name == "materials"
            else column * atlas.width // columns,
            bounds[row],
            (309, 619, 929, 1261)[column]
            if name == "kitchens"
            else (455, 885, 1328, 1774)[column] if name == "mills"
            else (496, 1024, 1536)[column] if name == "materials"
            else (column + 1) * atlas.width // columns,
            bounds[row + 1],
        )
    )
    # Anno has no translucent backdrop behind a sprite. Discard the faint
    # edge haze before resampling so it cannot change the measured anchor.
    threshold = 227 if name == "farmsteads" else 130
    image.putalpha(image.getchannel("A").point(lambda x: 0 if x < threshold else x))
    return image.crop(image.getbbox())


def straw_icon():
    """Opaque forms on the native plate, lit from the upper left."""
    icon = Image.new("RGBA", (48, 48))
    d = ImageDraw.Draw(icon)
    d.ellipse((4, 33, 45, 43), "#4b3729")
    # A tied bundle. Stagger the stalks to leave broken ends after indexing.
    rng = random.Random(811)
    for i in range(90):
        y = rng.randrange(19)
        x = rng.randrange(7)
        color = rng.choice(("#855020", "#b27628", "#db9e3f", "#ffdb80"))
        if i < 32:
            color = "#603814"
        d.line([(2 + x, 22 + y), (22, 18 + y // 2), (36 + x, 5 + y)], color, 2)
    for x in (14, 26):
        y = 31 - x // 2
        d.line([(x, y - 7), (x + 5, y + 5), (x + 5, y + 8)], "#492914", 4)
        d.line([(x, y - 7), (x + 5, y + 5)], "#ae784a", 2)
    return icon


@lru_cache(None)
def provision(good, size=32):
    if good in (24,25,26,40,45):
        return staple_icon(good,size)
    if good == 67:
        return straw_icon().resize((size, size), Image.Resampling.LANCZOS)
    if 90 <= good <= 95:
        image = cell("materials", (good - 90) // 3, (good - 90) % 3).copy()
    elif 72 <= good <= 75:
        image = cell("trades", 4, good - 72).copy()
    elif good in (70, 71):
        image = cell("industry", 2, good - 70).copy()
    elif good in (68, 69):
        image = cell("drinks", 0, good - 68).copy()
    else:
        slot = (7, 8, 54, 55, *range(56, 67)).index(good)
        image = cell("produce", slot // 4, slot % 4).copy()
    image.thumbnail((size, size), Image.Resampling.LANCZOS)
    icon = Image.new("RGBA", (size, size))
    icon.paste(image, ((size - image.width) // 2, (size - image.height) // 2))
    return icon


@lru_cache(None)
def scene(ident, frame):
    """Anchor a building at the centre of its projected ground rectangle."""
    if ident in YARDS:
        sheet_name, row, height = YARDS[ident]
        width, depth = dimensions(ident, frame)
        span = width + depth
        size = (232 if sheet_name == "mills" else 36 * span, height)
        # Atlas pairs have the long edge facing left in their first view.
        # The map projects +X down-right, so swap paired rectangular views.
        model = cell(sheet_name, row, (frame % 4) ^ int(width != depth))
        front = {1040: 35, 1042: 50, 1048: 47, 1052: 42, 1054: 63,
                 1056: 59, 1055: 65, 1058: 57}[ident]
        return model.resize(size, Image.Resampling.LANCZOS), height - front
    if ident in STANDS:
        image = cell("markets", ident - 1310, frame % 4)
        return image.resize((76, 84), Image.Resampling.LANCZOS), 66
    if ident in BUILDINGS:
        if 1054 <= ident <= 1059:
            model = cell("construction", ident - 1054, frame % 4)
            return model.resize((216, 190), Image.Resampling.LANCZOS), 136
        if 1050 <= ident <= 1053:
            model = cell("trades", ident - 1050, frame % 4)
            return model.resize((216, 198), Image.Resampling.LANCZOS), 144
        if ident in (1048, 1049):
            model = cell("industry", ident - 1048, frame % 4)
            return model.resize((216, 184), Image.Resampling.LANCZOS), 132
        if ident >= 1044:
            model = cell("kitchens", ident - 1044, frame % 4)
            return model.resize((208, 180), Image.Resampling.LANCZOS), 132
        n = BUILDINGS.index(ident)
        source = cell("farmsteads" if n < 3 else "workyards", n % 3, frame % 4)
        width, height, front = {
            825: (224, 172, 54),
            826: (228, 180, 56),
            827: (228, 172, 55),
            1041: (224, 200, 54),
        }[ident]
        return source.resize((width, height), Image.Resampling.LANCZOS), height - front
    if ident not in PLOTS:
        raise ValueError("Unknown farm or plant")
    w, h, oy = 84, 104, 82
    img = Image.new("RGBA", (w, h))
    pen = ImageDraw.Draw(img)
    rng = random.Random(ident * 32 + frame)
    rand = rng.randrange

    def pt(x, y, z=0):
        return round(w / 2 + x - y), round(oy + (x + y) / 2 - z)

    def poly(points, color, edge=None):
        pen.polygon([pt(*p) for p in points], color, edge)

    def line(a, b, color, size=1):
        pen.line([pt(*a), pt(*b)], color, width=size)

    def blob(x, y, z, rx, ry, c, edge=None):
        a, b = pt(x, y, z)
        pen.ellipse((a - rx, b - ry, a + rx, b + ry), c, edge)

    def square(x, y, a, b, z, c, edge=None):
        poly(
            [
                (x - a, y - b, z),
                (x + a, y - b, z),
                (x + a, y + b, z),
                (x - a, y + b, z),
            ],
            c,
            edge,
        )

    def garden(x, y, s, stage):
        square(x, y, s, s, 1, "#704329", "#a1804e")
        for i in range(-s + 3, s, 6):
            line((x + i, y - s, 2), (x + i, y + s, 2), "#a77444", 3)
            for j in range(-s + 4, s, 7):
                if stage == 0:
                    continue
                a, b = x + i, y + j + rand(-1, 2)
                blob(a, b, 3, 3, 2, "#402717")
                if stage < 0:
                    line((a, b, 3), (a - 2, b, 6), "#bf995a", 2)
                    continue
                if stage >= 4:
                    blob(a, b, 4, 2, 2, ("#e67224", "#b9ca68", "#cb995b")[(i // 6) % 3])
                for k in (-1, 0, 1):
                    line(
                        (a, b, 4),
                        (a + k * stage * 0.7, b, 4 + stage + rand(2)),
                        ("#446023", "#99b443", "#658039")[k],
                        2,
                    )

    r = 20
    square(0, 0, r, r, 0, "#787733")
    for _ in range(310):
        x, y = rand(-r, r), rand(-r, r)
        line(
            (x, y, 0),
            (x + 1, y, 1),
            rng.choice(("#696335", "#988248", "#b29b61", "#96704a", "#aaa365")),
        )
    if ident < 764:
        garden(
            0,
            0,
            19,
            frame + 1
            if ident == 760
            else 6
            if ident == 761
            else -1
            if ident == 762
            else 0,
        )
    elif ident < 766:
        size = 30 + min(frame, 4) * 6 if ident == 764 else 66
        tree = cell("produce", 3, 3).resize((size, size), Image.Resampling.LANCZOS)
        img.alpha_composite(tree, (w // 2 - size // 2, oy + 4 - size))
        if ident == 765:
            for i in range(22):
                x, y = rand(-24, 24), rand(-17, 17)
                if x * x + y * y < 520:
                    pen.ellipse(
                        (41 + x, oy - 43 + y, 44 + x, oy - 40 + y), "#cc3b14", "#853110"
                    )
                    pen.point((42 + x, oy - 42 + y), CREAM)
    else:
        line((0, 0, 0), (0, 0, 35), DARK, 4)
        for i in range(6):
            line((0, 0, 13 + 3 * i), ((-1) ** i * (16 - i), 0, 29 + i * 3), OAK, 2)
    dots = img.load()
    for py in range(h):
        for px in range(w):
            red, green, blue, opacity = dots[px, py]
            if not opacity:
                continue
            light = rand(-19, 20) + (w // 2 - px) // 10
            dots[px, py] = (red + light, green + light, blue + light, opacity)
    return img, oy


def indexed(img, palette):
    """Quantise only against the palette addressed by this model."""
    p = Image.new("P", (1, 1))
    p.putpalette(b"".join(bytes(c) for c in palette))
    indices = img.convert("RGB").quantize(palette=p, dither=Image.Dither.NONE).tobytes()
    return [
        c if a >= 110 else -1 for c, a in zip(indices, img.getchannel("A").tobytes())
    ]


# The renderer addresses one cycle per compass direction. These are
# decorative model frames, so there is no animal AI, save or network state.
STEPS = 48
STEP_MS = 130


CYCLES = {1040: STEPS, 1042: 16}


def animated_model(model, ident):
    count_steps = CYCLES[ident]
    from anno_formats import _chunk, _chunks

    ((tag, start, end),) = _chunks(model, 0, len(model))
    header = bytearray(model[start + 16 : start + 32])
    header[2] = 9
    parts = [header]
    for name, a, b in _chunks(model, start + 32, end):
        body = bytearray(model[a + 16 : b])
        if name == b"BODY2":
            struct.pack_into("<H", body, 6, 0)
            parts.append(_chunk(name, body))
            parts.append(_chunk(b"ANIM", struct.pack("<HHH18x", 0, count_steps, STEP_MS)))
        elif name == b"TEXTURES":
            zoom, count = struct.unpack_from("<II", body)
            if count != 4 or len(body) != 8 + 36 * count:
                raise ValueError("Unexpected animated building model")
            turns = (body[i : i + 36] * count_steps for i in range(8, len(body), 36))
            parts.append(
                _chunk(name, struct.pack("<II", zoom, count * count_steps) + b"".join(turns))
            )
        else:
            parts.append(model[a:b])
    return _chunk(tag, b"".join(parts))


def chicken_layers(step, zoom, turn):
    # Foot positions trace two paths along the front of the yard. Each
    # walk lasts 17 frames, followed by two pecks before turning back.
    width = 144 >> zoom
    for side, offset, plumage in [
        (-1, 0, ("#fff4d1", "#e4cea3", "#ac8361")),
        (1, 13, ("#ffd384", "#ca7537", "#864426")),
    ]:
        tick = (step + offset) % STEPS
        leg = tick % 24
        travel = min(leg, 17)
        if tick >= 24:
            travel = 17 - travel
        # Follow the two inside edges of the fence, in front of the henhouse.
        x = 72 + side * (31 - travel)
        y = 84 + 12 + round(travel * 0.48)
        if turn in (0, 1):
            x += 8 if turn == 0 else -8
        facing = side if tick >= 24 else -side
        peck = leg in (19, 20, 22)
        bob = leg % 2 if leg < 17 else 0
        layer = Image.new("RGBA", (144, 120))
        pen = ImageDraw.Draw(layer)

        def oval(dx, dy, rx, ry, c, *, x=x, y=y, facing=facing, pen=pen):
            cx, cy = x + facing * dx, y + dy
            pen.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=c)

        light, mid, dark = plumage
        oval(0, 0, 6, 1, "#685338")
        for foot in (-1, 1):
            oval(foot * (1 + bob), -1, 0, 1, "#ffab35")
        oval(-5, -7 + bob, 1, 2, dark)
        oval(-4, -6 + bob, 1, 2, mid)
        oval(0, -5 + bob, 5, 3, DARK)
        oval(0, -6 + bob, 4, 3, light)
        oval(-1, -5 + bob, 3, 2, dark)
        oval(-1, -6 + bob, 3, 1, mid)
        neck = -3 if peck else -9 + bob
        oval(4, neck, 2, 2, light)
        oval(4, neck - 2, 1, 1, "#ae2413")
        oval(6, neck + 1, 1, 0, "#ffbc32")
        oval(5, neck, 0, 0, DARK)
        if zoom:
            layer = layer.resize((width, 120 >> zoom), Image.Resampling.BOX)
        yield layer, round(-0.80 * (y - 84)) - 1


def model_frame(ident, turn):
    img, anchor = scene(ident, turn)
    if ident != 1042:
        return img, anchor
    # Extra space above the chimney keeps the ground anchor stationary.
    frame = Image.new("RGBA", (img.width, img.height + 40))
    frame.paste(img, (0, 40))
    return frame, anchor + 40


def layers(ident, turn, step, zoom=0):
    if ident == 1040:
        yield from chicken_layers(step, zoom, turn)
    elif ident == 1042:
        # The topmost opaque pixels belong to the chimney in each view.
        base, _ = scene(ident, turn)
        alpha = base.getchannel("A")
        xs = [x for x in range(base.width) if any(alpha.getpixel((x, y)) > 150 for y in range(6))]
        cx = (min(xs) + max(xs)) // 2
        cloud = Image.new("RGBA", (base.width, base.height + 40))
        brush = ImageDraw.Draw(cloud)
        # Fine stipple survives Anno's binary transparency. Rising curls
        # disperse into individual flecks rather than opaque discs.
        for n in range(120):
            age = (step * 2 + n * 11) % 32
            phase = (age - 2 * step) * math.pi / 16
            dx = age * .28 + math.sin(phase + age * .12) * (1 + age * .09)
            x = cx + round(dx + ((n * 17 % 23) / 22 - .5) * (4 + age * .29))
            y = 41 - age
            if (n * 13 + age) % 39 < age:
                continue
            tone = 117 + age * 2 + n % 17
            brush.line([(x, y), (x, y - int(age < 15))], (tone+6, tone, tone-9))
        if zoom:
            cloud = cloud.resize((cloud.width >> zoom, cloud.height >> zoom), Image.Resampling.BOX)
        yield cloud, -2


@lru_cache(None)
def sprite(ident, frame, zoom, palette):
    turn, step = divmod(frame, CYCLES.get(ident, 1))
    img, ay = model_frame(ident, turn)
    width, length = dimensions(ident, turn) if ident in BUILDINGS else (1, 1)
    radius = 20 * (width + length)
    center = img.width / 2
    scale = 1 << zoom
    w, h = img.width // scale, img.height // scale
    if zoom:
        img = img.resize((w, h), Image.Resampling.BOX)
    pixels = indexed(img, palette)
    # BSH uses signed depth in full-resolution units at every zoom.
    # Ground recedes along the screen Y axis, but wall/roof pixels must
    # remain in front of the terrain directly under them. Project each
    # opaque column onto the nearest edge of the model's footprint.
    front = []
    for x in range(w):
        bottom = next((y for y in range(h - 1, -1, -1) if pixels[y * w + x] >= 0), 0)
        # The front corner of a rectangle moves off the centre line.
        dx = (x + .5) * scale - center
        edge = max(0, min(20 * width - dx / 2, 20 * length + dx / 2))
        front.append(min(edge, (bottom + 1) * scale - ay))
    overlay = {}
    for layer, depth in layers(ident, turn, step, zoom):
        for k, c in enumerate(indexed(layer, palette)):
            if c >= 0:
                pixels[k] = c
                overlay[k] = depth
    buf = bytearray()
    for y in range(h):
        if y:
            buf.append(254)
        x = 0
        while x < w:
            start = x
            while x < w and pixels[y * w + x] < 0:
                x += 1
            if x == w:
                break
            first = x
            while x < w and x - first < 63 and pixels[y * w + x] >= 0:
                x += 1
            buf.extend((first - start, 192 + x - first))
            for column in range(first, x):
                dy = (y + 0.5) * scale - ay
                if ident in BUILDINGS:
                    # Inset the facade from the dirt apron and recede at the ridge.
                    foot = front[column]
                    base = max(0, foot * 0.68)
                    ridge = max(0, -dy - (radius * 0.35)) * 0.28
                    # Keep tall roofs within one half-tile behind the anchor.
                    plane = max(dy, base - ridge, -20)
                elif ident < 764:
                    plane = dy + min(5, max(0, front[column] - dy))
                else:
                    plane = max(dy, 0) if dy < -5 else dy + 1
                depth = round(-0.80 * plane) - 1
                k = y * w + column
                buf.extend((overlay.get(k, depth) & 255, pixels[k]))
    buf.append(255)
    return w, h, ay // scale, bytes(buf)


def illustrate(path, catalogue):
    """Append self-contained frames, preserving every stock texture offset."""
    from anno_formats import _chunks, _entry_id, entry_fields
    from anno_formats import StructureArt

    data = bytearray(catalogue)
    with StructureArt(path) as archive:
        extra = [bytearray() for _ in range(3)]
        counts = [0] * 3
        coop = None
        for _, a, b in _chunks(catalogue, 16, len(data)):
            entry = catalogue[a:b]
            ident = _entry_id(entry)
            if ident == 1043:
                # The two versions share the same four animated orientations.
                model = entry_fields(entry)[b"HAEUSER"]
                pos = a + entry.index(model)
                if not coop or len(coop) != len(model):
                    raise ValueError("Missing animated coop")
                data[pos : pos + len(model)] = coop
                continue
            if ident not in BUILDINGS and ident not in PLOTS and ident not in STANDS:
                continue
            fields = entry_fields(entry)
            models = fields[b"HAEUSER"]
            origin = a + entry.index(models)
            ((_, start, stop),) = _chunks(models, 0, len(models))
            for tag, c, d in _chunks(models, start + 32, stop):
                if tag != b"TEXTURES":
                    continue
                z, count = struct.unpack_from("<II", models, c + 16)
                lo, hi = archive._textures[z]
                if d - c != 24 + 36 * count:
                    raise ValueError("Malformed texture catalogue")
                for i in range(count):
                    pos = origin + c + 24 + 36 * i
                    slot = struct.unpack_from("<H", data, pos + 4)[0]
                    palette = archive._palettes[
                        struct.unpack_from("<I", fields[b"COLORS"], 4 * slot)[0]
                    ]
                    w, h, ay, body = sprite(ident, i, z, palette)
                    struct.pack_into("<HH", data, pos, w, h)
                    struct.pack_into(
                        "<12sHHII",
                        data,
                        pos + 8,
                        b"BSH_RGBAZ",
                        w // 2,
                        ay,
                        hi - lo + len(extra[z]),
                        len(body),
                    )
                    extra[z] += body
                    counts[z] += 1
            if ident == 1040:
                coop = data[origin : origin + len(models)]
        bands = []
        for z, (lo, hi) in archive._textures.items():
            size = hi - lo
            header = bytearray(archive._archive[lo - 24 : lo])
            n = struct.unpack_from("<I", header, 20)[0]
            struct.pack_into(
                "<III", header, 12, 8 + size + len(extra[z]), z, n + counts[z]
            )
            bands.append((size, header, extra[z]))
        return bytes(data), bands


def staple_icon(good, size):
    """Small inventory illustrations. Draw in logical pixels for both GUI scales."""
    icon=Image.new("RGBA",(48,48))
    d=ImageDraw.Draw(icon)
    edge="#402715"
    d.ellipse((4,31,43,41),(46,27,19,130))
    if good==26:
        for x,y in ((1,7),(4,18)):
            d.polygon([(x+27,y+9),(x+40,y+1),(x+39,y+10),(x+42,y+19)],"#8a5539",edge)
            d.polygon([(x+11,y+7),(x+17,y),(x+24,y+6)],"#65787e",edge)
            d.ellipse((x,y+3,x+33,y+18),"#527681","#1c3440")
            d.ellipse((x+1,y+9,x+30,y+17),"#b7bcaa")
            d.arc((x+1,y+4,x+28,y+15),185,325,"#e3f7fc",2)
            d.arc((x,y+4,x+13,y+16),300,70,"#644531",2)
            d.ellipse((x+4,y+7,x+7,y+10),"#20190e","#fff1cd")
            for j in range(12,28,4):
                d.line((x+j,y+9,x+j+1,y+11),"#e0e5d7")
    elif good==25:
        for x,y in ((0,6),(6,19)):
            d.ellipse((x+1,y,x+40,y+21),"#8f4323",edge)
            d.ellipse((x+3,y+1,x+38,y+16),"#dd8633")
            d.arc((x+5,y+2,x+35,y+16),180,316,"#ffdd8f",3)
            for i in (12,20,28):
                d.line((x+i,y+4,x+i-4,y+12),"#833915",3)
                d.line((x+i+1,y+4,x+i-3,y+12),"#ffe191",2)
    elif good==40:
        for x,y in ((13,5),(2,15),(24,13),(9,25),(23,26)):
            d.ellipse((x,y,x+19,y+14),"#8c5729",edge)
            d.ellipse((x+1,y+1,x+16,y+11),"#d8a34f")
            d.arc((x+2,y+2,x+15,y+10),185,310,"#ffe5a7",2)
            for a,b in ((5,8),(10,4),(14,9)):
                d.point((x+a,y+b),"#644124")
    elif good==24:
        d.line((22,26,38,10),"#6c361c",10)
        d.line((30,18,40,8),"#fff0c1",5)
        for x,y in ((34,3),(39,7)):
            d.ellipse((x,y,x+6,y+6),"#f6deb3",edge)
        d.ellipse((3,12,34,41),"#742e1f",edge)
        d.ellipse((6,13,31,36),"#b85c2c")
        d.ellipse((3,20,26,41),"#f2c289",edge)
        d.ellipse((5,22,23,39),"#92372b")
        d.ellipse((12,28,17,34),"#f5e3b2")
        d.arc((7,14,30,30),200,303,"#fbac50",2)
    else:
        for y in (16,6):
            d.ellipse((2,y,44,y+25),"#802618",edge)
            d.ellipse((2,y,43,y+20),"#ffd5ac")
            d.ellipse((4,y+1,41,y+18),"#b44129")
            d.arc((8,y+1,38,y+15),185,311,"#eb7751",3)
            d.line([(23,y+2),(21,y+9),(28,y+16)],"#f8c393",2)
            d.ellipse((11,y+6,17,y+11),"#fce5b5")
    return icon.resize((size,size),Image.Resampling.LANCZOS)
