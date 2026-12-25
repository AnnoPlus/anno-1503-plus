"""Isometric bases and depth masks for the three covered market lots."""

import math
from functools import lru_cache

from PIL import Image, ImageDraw

# Coordinates in the artwork's layout space, before projection. Each polygon
# describes an upright object. Paving between them stays at terrain depth.
# The well, awnings and shop fronts must not share a single depth silhouette.
_WELLS = (
    (95,53, 117,36, 140,55, 134,91, 124,99, 112,99, 99,91),
    (93,66, 116,49, 135,68, 130,96, 116,103, 105,103, 95,94),
)
_GRAND = (
    (0,0, 282,0, 282,122, 240,149, 228,118, 129,116, 49,175, 45,206, 0,180),
    (54,146, 104,116, 131,139, 128,169, 78,196, 56,180),
    (91,205, 115,183, 166,203, 160,254, 94,227),
    (213,128, 226,108, 274,128, 263,181, 220,159),
    (193,206, 251,167, 274,183, 257,226, 207,245),
    (145,167, 171,129, 199,166, 192,192, 154,194),
)
_ROYAL = (
    (0,0, 380,0, 380,242, 337,260, 304,219, 152,205, 108,247, 66,266, 40,278, 0,256),
    (66,249, 122,221, 151,247, 143,283, 92,308, 65,291),
    (82,311, 100,290, 173,310, 170,368, 92,342),
    (224,231, 245,211, 322,239, 322,288, 295,299, 227,271),
    (221,321, 295,285, 332,302, 328,348, 239,368),
    (157,270, 199,235, 243,267, 234,308, 165,308),
)


def layout(tier, turn):
    # Orientations share masks only where the buildings have the same silhouette.
    if tier == 0:
        return (228, 166), (_WELLS[turn & 1],)
    if tier == 1:
        if turn == 2:
            return (304, 278), (
                (0,114, 55,100, 103,133, 149,137, 199,133, 231,106, 304,119, 304,278, 0,278),
                (36,47, 86,5, 135,4, 121,80, 52,100, 30,80),
                (166,0, 219,2, 276,45, 271,92, 178,72),
                (125,93, 150,59, 177,91, 169,134, 129,133),
            )
        return (304, 278), _GRAND
    if turn == 2:
        return (380, 400), (
            (0,39, 61,43, 80,113, 147,170, 191,165, 249,178, 307,96, 330,34, 380,41,
             380,400, 0,400),
            (64,46, 113,0, 164,11, 160,63, 134,101, 78,120),
            (226,17, 271,16, 320,56, 301,110, 231,92),
            (144,118, 193,65, 237,119, 214,165, 157,165),
        )
    return (380, 400), _ROYAL


# Clockwise from the left rear, in full-size screen pixels relative to
# the plaza centre. The number in the depth mask identifies the counter.
_TOWN_COUNTERS = ((-63, -40, 0), (63, -40, 1), (78, 20, 0), (-78, 20, 1))


def paving(x, y, radius, counters):
    """Staggered limestone, brick bands and a circular well apron in tile space."""
    u, v = x + 2*y, 2*y - x
    edge = radius - max(abs(u), abs(v))
    distance = math.hypot(x, 2*y)
    # The outer slate course follows the diamond. Two lighter approaches
    # run between opposite doors, ending at the ring around the well.
    if distance < 38:
        row = int(distance // 8)
        along = (math.atan2(2*y, x) + math.pi) * (6 + 2*row) / math.pi + row*0.36
        col = int(along)
        a, b = (along - col) * 12, distance % 8
        tone = (127, 99, 73) if row == 4 else (177, 154, 119)
    else:
        if edge < 17:
            along = u if abs(v) > abs(u) else v
            row, col = edge // 8, along // 16
            a, b = along % 16, edge % 8
            tone = (112, 99, 88) if row == 1 else (164, 146, 121)
        else:
            row = v // 10
            step = (15, 21, 17, 20, 14)[row % 5]
            along = u + (row * 7) % step
            col = along // step
            a, b = along % step, v % 10
            path = min(abs(u), abs(v))
            tone = ((146, 97, 68) if 22 <= path < 28 else
                    (187, 165, 133) if path < 22 else (158, 142, 122))
    # Keep mortar and sunlit edges legible after palette reduction.
    grain = (x*29 + y*17 + x*y*7) % 17 - 8
    value = (row*47 + col*31 + col*row*13 + col*col*17) % 49 - 24 + grain
    if a < 1 or b < 1:
        value -= 48
    elif a < 2 or b < 2:
        value += 26
    shade = 40 - abs(x - 6) - 2*abs(y - 3)
    for sx, sy, _ in counters:
        shade = max(shade, 58 - abs(x - sx - 8) - 2*abs(y - sy - 4))
    value -= max(0, 2 * shade)
    return tuple(max(0, c + value) for c in tone) + (255,)


def town_stalls(model, front, anchor, turn):
    """Reuse the four one-tile counters at their native scale. Draw the
    back row first, leaving a lane past the well between the front stalls."""
    from plus_art import COUNTERS, scene

    well, well_mask = model.copy(), front.copy()
    order = (0, 1, 3, 2)
    for i, (dx, dy, facing) in enumerate(_TOWN_COUNTERS):
        if i == 2:
            model.paste(well, mask=well_mask)
            front.paste(255, (0, 0, *front.size), well_mask)
        ident = COUNTERS[order[(i - turn) % 4]]
        stall, base = scene(ident, facing)
        x = (model.width - stall.width) // 2 + dx
        y = anchor + dy - base
        model.alpha_composite(stall, (x, y))
        # Keep each counter separate in the depth buffer even where the
        # canopies overlap. Exposed paving keeps its original depth.
        front.paste(i + 1, (x, y, x + stall.width, y + stall.height),
                    stall.getchannel("A").point(lambda a: 255 if a >= 110 else 0))


@lru_cache(None)
def project(tier, turn, side):
    from plus_art import cell

    (w, h), shapes = layout(tier, turn)
    # A full-size tile projects to 84 by 42. The anchor is at the
    # centre of the base diamond, not the centre of the artwork.
    half = 21 * side
    width = 4 * half
    # Allow roofs to project above the rear edge. The inset at the
    # front keeps the stalls and arcades inside the edge of the road.
    span = 238 if tier == 0 else width - (0, 30, 42)[tier]
    rise = ((135, 135, 135, 135), (225, 228, 181, 228),
            (313, 315, 243, 315))[tier][turn]
    inset = ((8, 8, 8, 8), (18, 19, 29, 19), (24, 28, 27, 28))[tier][turn]
    anchor = rise - half + inset
    # Extra headroom for the rear canopies. The base still ends half a
    # diamond below its anchor at every zoom.
    if tier == 0:
        anchor = 112
    headroom = anchor - 80 if tier == 0 else 0
    height = anchor + half
    size = width, height
    left = (width - span) // 2
    front = Image.new("L", size)
    draw = ImageDraw.Draw(front)
    for outline in shapes:
        points = []
        for x, y in zip(outline[::2], outline[1::2]):
            if tier and turn == 1:
                x = w - x
            points.append((left + round(x * span / w), headroom + round(y * rise / h)))
        draw.polygon(points, fill=255)
    source = cell("squares", tier, turn)
    model = Image.new("RGBA", size)
    model.paste(source.resize((span, rise), Image.Resampling.LANCZOS), (left, headroom))
    if tier == 0:
        # Project only the well from the town sheet. The stalls are now
        # individual models, with the same stone course beneath all four.
        model.putalpha(front)
    texel, mask = model.load(), front.load()
    # Lay a narrow band of coursed stone around the square. Use tile
    # coordinates so the paving turns at the same angle as the streets.
    for y in range(height):
        for x in range(width):
            across = abs(2*x + 1 - width)
            inside = across + 2 * abs(2*y + 1 - 2*anchor) < width
            if inside:
                if texel[x, y][3] < 110:
                    if tier == 0:
                        texel[x, y] = paving(x - width//2, y - anchor, width//2,
                                             _TOWN_COUNTERS)
                        mask[x, y] = 0
                        continue
                    u, v = x + 2*y, x - 2*y
                    u += 4 * (v // 6 % 2)
                    value = 160 + ((u // 10 * 13 + v // 6 * 7) % 31)
                    if u % 10 == 0 or v % 6 == 0:
                        value -= 38
                    texel[x, y] = (value, value - 21, value - 42, 255)
                    mask[x, y] = 0
            elif y >= anchor or (not mask[x, y] and not (tier and turn == 2)):
                texel[x, y] = (0, 0, 0, 0)
            else:
                mask[x, y] = 255
    if tier == 0:
        town_stalls(model, front, anchor, turn)
    return model, anchor, front


@lru_cache(None)
def depths(tier, turn, side, zoom):
    model, anchor, mask = project(tier, turn, side)
    scale = 1 << zoom
    w, h = model.width // scale, model.height // scale
    if zoom:
        mask = mask.resize((w, h), Image.Resampling.NEAREST)
    solid = mask.load()
    values = [0] * (w * h)
    for x in range(w):
        # Use each connected upright span's own contact point. Even the
        # nearest stand cannot project in front of the road outside its lot.
        limit = (21 * side - abs((x + .5) * scale - model.width / 2) / 2)
        foot = None
        for y in reversed(range(h)):
            dy = (y - anchor // scale) * scale + (scale - 1) / 2
            part = solid[x, y]
            if 0 < part < 255:
                # Match standalone stands. A gap between the counter and
                # canopy must not send the roof behind passing citizens.
                base = _TOWN_COUNTERS[part - 1][1]
                foot = min(max(dy, base), limit)
            elif part:
                if foot is None or solid[x, y + 1] != part:
                    foot = min(dy, limit)
            else:
                foot = None
            plane = max(-21 * side, dy if foot is None else foot)
            values[y*w+x] = -1 - round(plane * 16 / 21)
    return values
