"""Small indexed sprites for the native production panel, at both UI sizes."""

import struct

import atlas as art

from plus_art import COLORS, GLASS


def resized(source, w, h, pixels):
    header = bytearray(art._parts(source)["HEAD"])
    struct.pack_into("<HH", header, 0, w, h)
    frame = art._chunk(
        "TEXTURE",
        source[16:24]
        + art._chunk("HEAD", bytes(header))
        + art._chunk("BODY", art._encode(w, h, pixels)),
    )
    if art._decode(frame, additional_sizes=((w, h),))[2] != pixels:
        raise ValueError("Invalid production sprite")
    return frame


def sidebar_stone(index, texture):
    """The full-size base atlas owns the sidebar for both UI scales."""
    from PIL import Image

    frame = art._frames(texture)[dict(art._access(index))["SIDE_BAR_TILEABLE"]]
    w, h, body = art._decode(frame, additional_sizes=((245, 681),))
    palette = art._palette(
        texture, struct.unpack_from("<H", art._parts(frame)["HEAD"], 4)[0]
    )[1]
    image = Image.new("RGB", (w, h))
    image.putdata([palette[i] for i in body])
    return image.convert("RGBA")


def connectors(access, frames, scale, nearest):
    """Two or three goods join at the portrait centre. In the lower
    half the arrow feeds the rail, and the studs lead to the products."""
    arrow = frames[access["PROD_INLEFT"]]
    aw, ah = struct.unpack_from("<HH", art._parts(arrow)["HEAD"])
    body = art._decode(arrow, additional_sizes=((aw, ah),))[2]
    shade, light, mid, groove = (nearest(arrow, c) for c in
                                 ("37221d", "dbc498", "987365", "543c34"))
    for mode in range(3):  # input, workshop output, farm output
        for span in (110, 160):
            width, height = scale(span + 8), scale((51, 25, 40)[mode])
            pixels = [-1] * (width * height)
            middle, rail = width // 2, height - 1 - scale(9) if mode else scale(26)
            stud = height - 1 - scale(3) if mode else scale(3)
            left, right = scale(4), width - 1 - scale(4)
            columns = (left, right) if span == 110 else (left, middle, right)
            for y in range(height):
                for x in range(width):
                    dx = min(abs(x - n) for n in columns)
                    leg = min(stud, rail) <= y <= max(stud, rail)
                    d = min(abs(y - rail) if left <= x <= right else 99,
                            dx if leg else 99)
                    if d <= 2:
                        pixels[y*width+x] = groove if d == 0 else mid if d == 1 else shade
                    if dx*dx + (y-stud)**2 <= scale(3)**2:
                        r = dx*dx + (y-stud)**2
                        pixels[y*width+x] = shade if r > scale(2)**2 else light if y < stud else mid
            # Retain the native arrowhead. Shorten only the shaft where
            # space is limited, especially below the workshop portrait.
            top, bottom = (0, rail+1) if mode else (rail+1, height)
            rows = bottom-top
            for y in range(rows):
                sy = y + ah - rows if rows >= scale(19) else y*ah//rows
                for x in range(aw):
                    colour = body[sy*aw+x]
                    if colour >= 0:
                        pixels[(top+y)*width + middle-aw//2+x] = colour
            yield resized(arrow, width, height, pixels)


def construction_frame(frame):
    """Reuse the original price, maintenance and stone strips at both scales.
    The top, rotation buttons and close button stay precisely where Anno puts them.
    """
    w, h, src = art._decode(frame, additional_sizes=((220, 466), (172, 364)))

    def px(x):
        return round(x * w / 220)

    out = src.copy()
    # Reflect blank bands of the very same panel. Keep its continuous bevel.
    for y in range(px(211), px(412)):
        step = px(31)
        row = px(215) + min((y - px(215)) % (2 * step), (px(215) - y) % (2 * step))
        out[y*w+px(5):y*w+px(215)] = src[row*w+px(5):row*w+px(215)]
    for old, new in ((316, 309), (376, 343)):
        out[px(new)*w:(px(new)+px(32))*w] = src[px(old)*w:(px(old)+px(32))*w]
    return art._replace_body(frame, out, additional_sizes=((w, h),))


def price_cell(frame):
    """Native recessed field shortened to a two-digit quantity."""
    w, h, src = art._decode(frame, additional_sizes=((220, 466), (172, 364)))
    side = round(35 * w / 220)
    height = round(25 * w / 220)
    edge, top = round(205 * w / 220), round(319 * w / 220)
    return resized(frame, side, height, [
        src[(top + y)*w + edge - min(x, side - 1 - x)]
        for y in range(height) for x in range(side)
    ])


def sprites(texture, access, frames, stone):
    # Leave the stock frame for farms, markets and taverns. The workshop
    # requires 15 more pixels above the portrait and 15 fewer below it.
    source = frames[access["PROUDUKTION_HINTERGRUND"]]
    w, h, pixels = art._decode(source, additional_sizes=((245, 468), (191, 366)))

    def scale(n):
        return round(n * w / 245)

    top, end, dy = scale(37), scale(300), scale(15)
    pixels[top * w : end * w] = pixels[(top - dy) * w : (end - dy) * w]
    yield (
        "PLUS_WORKSHOP",
        [art._replace_body(source, pixels, additional_sizes=((w, h),))],
    )

    def nearest(frame, hex_color):
        palette_id = struct.unpack_from("<H", art._parts(frame)["HEAD"], 4)[0]
        palette = art._palette(texture, palette_id)[1]
        rgb = bytes.fromhex(hex_color)
        return min(
            range(256), key=lambda k: sum((a - b) ** 2 for a, b in zip(palette[k], rgb))
        )

    colors = {k: nearest(source, v) for k, v in COLORS.items()}
    colors["."] = -1
    gw, gh = scale(14), scale(16)
    glyph = [
        colors[GLASS[y * 16 // gh][x * 14 // gw]] for y in range(gh) for x in range(gw)
    ]
    yield "PLUS_HOURGLASS", [resized(source, gw, gh, glyph)]

    yield "PLUS_JOIN", list(connectors(access, frames, scale, nearest))

    # A gold plus to the left of the native arrow denotes optional feed.
    # It belongs to the connector so an empty bin never greys it out.
    arrow = frames[access["PROD_INLEFT"]]
    aw, ah = struct.unpack_from("<HH", art._parts(arrow)["HEAD"])
    src = art._decode(arrow, additional_sizes=((aw, ah),))[2]
    fw = scale(36)
    gold = [nearest(arrow, c) for c in ("40210d", "ed9d24", "ffe293")]
    feed = [-1] * (fw*ah)
    for y in range(ah):
        feed[(y+1)*fw-aw:(y+1)*fw] = src[y*aw:(y+1)*aw]
        for x in range(scale(15)):
            dx, dy = abs(x - scale(7)), abs(y - ah//2)
            if max(dx, dy) <= scale(6) and min(dx, dy) <= scale(2):
                edge = max(dx, dy) == scale(6) or min(dx, dy) == scale(2)
                feed[y*fw+x] = gold[0 if edge else 2 if y < ah//2 else 1]
    yield "PLUS_FEED", [resized(arrow, fw, ah, feed)]

    # Crop the plain end of the cost recess and reflect it about the clock.
    cw, ch = scale(74), scale(23)
    clock = [pixels[(scale(394) + y)*w + scale(161)-1 - min(x, cw-1-x)]
             for y in range(ch) for x in range(cw)]
    yield "PLUS_CYCLE", [resized(source, cw, ch, clock)]

    bar = frames[access["BALKENORANGE"]]
    bw, bh, raw = art._decode(bar, additional_sizes=((6, 48), (4, 38)))
    width, height = scale(4), scale(44)
    dark = nearest(bar, COLORS["B"])
    steps = []
    for level in range(45):
        fill = round(level * height / 44)
        strip = [
            raw[(bh - height + y) * bw + (bw - width) // 2 + x]
            if y >= height - fill
            else dark
            for y in range(height)
            for x in range(width)
        ]
        steps.append(resized(bar, width, height, strip))
    yield "PLUS_PROGRESS", steps
    yield from house_sprites(texture, access, frames, scale, nearest)
    yield from retail_sprites(texture, access, frames, scale, stone)
    # Keep one full native backdrop per stand. Moving only the lower
    # stone strip leaves the cost frame and the windmill at their own scale.
    from PIL import Image
    from plus_art import counter_image, indexed

    plate = frames[access["PLUS_FOOD_MARKET"]]
    image = art._decode(plate, additional_sizes=((w, h),))[2]
    pal = art._palette(
        texture, struct.unpack_from("<H", art._parts(plate)["HEAD"], 4)[0]
    )[1]
    plates = []
    for kind in range(4):
        body = (
            image[: scale(300) * w]
            + image[scale(210) * w : scale(371) * w]
            + image[scale(300) * w :]
        )
        model = counter_image(kind, 0).copy()
        model.thumbnail((scale(124), scale(127)), Image.Resampling.LANCZOS)
        left = scale(124) - model.width // 2
        top = scale(118) - model.height // 2
        for n, color in enumerate(indexed(model, pal)):
            if color >= 0:
                body[(top + n // model.width) * w + left + n % model.width] = color
        plates.append(resized(plate, w, len(body) // w, body))
    yield "PLUS_COUNTER", plates


def house_sprites(texture, access, frames, scale, nearest):
    # The unmodified plate is retained separately from the fish commodity.
    # Pre-render both meters so refreshes only switch native texture IDs.
    plate = frames[access[art.SUMMARY_ACCESS]]
    pw, ph, base = art._decode(plate)
    strip = frames[access["BALKENWOHNHAUS"]]
    sw, sh, pixels = art._decode(strip, additional_sizes=((6, 48), (4, 38)))
    palette_id = struct.unpack_from("<H", art._parts(strip)["HEAD"], 4)[0]
    palette = art._palette(texture, palette_id)[1]
    mapping = {i: nearest(plate, bytes(palette[i]).hex()) for i in set(pixels) if i >= 0}
    hunger = []
    for level in range(49):
        body = base.copy()
        for y in range(sh - round(sh * level / 48), sh):
            for x in range(sw):
                c = pixels[y * sw + x]
                if c >= 0:
                    body[(y + 1) * pw + pw - sw + x] = mapping[c]
        hunger.append(resized(plate, pw, ph, body))
    yield "PLUS_HUNGER", hunger
    colors = [nearest(plate, c) for c in ("694016", "ffda79", "bd761f")]
    edge = [
        colors[d] if d < 3 else -1
        for y in range(ph)
        for x in range(pw)
        for d in [min(x, y, pw - 1 - x, ph - 1 - y)]
    ]
    yield "PLUS_GROUP", [resized(plate, pw, ph, edge)]

    track = frames[access["SLIDER_FUEHRUNG"]]
    tw, th, base = art._decode(track, additional_sizes=((153, 23), (120, 19)))
    ramp = [nearest(track, c) for c in ("ffda79", "ffad2e", "ef8714", "d2600c", "913706")]
    empty, border = (nearest(track, c) for c in ("382315", "26180d"))
    bars = []
    for goal in (3, 5, 8, 12):
        for filled in range(goal + 1):
            body = base.copy()
            left, top = scale(4), scale(7)
            w, h = tw - 2 * left, th - 2 * top
            for y in range(-1, h + 1):
                for x in range(-1, w + 1):
                    color = border
                    if 0 <= y < h and 0 <= x < w and x * goal % w >= goal:
                        color = ramp[y * len(ramp) // h] if x * goal // w < filled else empty
                    body[(y + top) * tw + x + left] = color
            bars.append(resized(track, tw, th, body))
    yield "PLUS_VARIETY", bars


def retail_sprites(texture, access, frames, scale, stone):
    # Repaint the entire grid on each draw. Transparent space under the
    # portrait retains stale cells when switching between the two layouts.
    from PIL import Image
    from plus_art import indexed

    frame = frames[access["WOHNHAUS_PLATTE"]]
    width, _, pixels = art._decode(frame, additional_sizes=((244, 469), (191, 366)))
    top, height = scale(179), scale(629)
    palette = art._palette(
        texture, struct.unpack_from("<H", art._parts(frame)["HEAD"], 4)[0]
    )[1]
    backing = stone.crop((0, 230, 244, 680)).resize(
        (width, height - top), Image.Resampling.NEAREST
    )
    body = pixels[: width * top] + indexed(backing, palette)
    yield "PLUS_HOME", [resized(frame, width, height, body)]

    # Mirror the plain carved end. The other end includes a gold coin.
    plate = frames[access["MARKTSTAND_RAHMEN_1"]]
    width, height = struct.unpack_from("<HH", art._parts(plate)["HEAD"])
    src = art._decode(plate, additional_sizes=((width, height),))[2]
    w = scale(59)
    if w >= width:
        raise ValueError("Unexpected price plaque")
    pixels = [
        src[y * width + width - 1 - min(x, w - 1 - x)]
        for y in range(height) for x in range(w)
    ]
    yield "PLUS_ORDER", [resized(plate, w, height, pixels)]

    def reduce(frame, size):
        width, height = struct.unpack_from("<HH", art._parts(frame)["HEAD"])
        src = art._decode(frame, additional_sizes=((width, height),))[2]
        side = scale(size)
        pixels = [
            src[
                ((2 * y + 1) * height // (2 * side)) * width
                + (2 * x + 1) * width // (2 * side)
            ]
            for y in range(side)
            for x in range(side)
        ]
        return resized(frame, side, side, pixels)

    def tile(g, size):
        if g <= 25:
            group, n = "ROHSTOFF", g - 1
        elif g == 45:
            group, n = "BAUMATERIAL", 4
        else:
            group, n = "BEDARF", g - 53 if g >= 90 else g - 54 + 15 if g >= 54 else g - 26
        key = "WARENICONS_" + group
        return reduce(frames[access[key] + n], size)

    for key, size in (("PLUS_MATERIAL", 39), ("PLUS_COST", 27), ("PLUS_MASONRY", 22)):
        yield key, [reduce(frames[access["WARENICONS_BAUMATERIAL"] + i], size)
                    for i in range(4)] + [tile(g, size) for g in (73, 75, 92, 94, 95)]

    yield "PLUS_PRICE", [price_cell(frames[access["INFOUNTERGRUND"]])]
    yield "PLUS_BOARD_SMALL", [tile(70, 22)]
    yield "PLUS_JOINERY", [tile(70, 27)]
    yield "PLUS_CIVIC", [tile(g, 27) for g in (75, 95, 72, 37, 73, 31, 90, 91)]
    yield "PLUS_SURVEY", [tile(g, 16) for g in (90, 91)] + [reduce(frames[access["PROUDUKTION_GOLDSTUECK"]], 16)]
    perishable = (
        26,
        40,
        24,
        25,
        45,
        54,
        55,
        7,
        8,
        56,
        57,
        58,
        59,
        60,
        62,
        63,
        64,
        65,
        66,
    )
    yield "PLUS_PERISHABLE", [tile(g, 27) for g in perishable]
    yield (
        "PLUS_MOVEMENT",
        [
            reduce(frames[access[k]], 21)
            for k in ("PROUDUKTION_GOLDSTUECK", "WARENICONS_ROTESKREUZ")
        ],
    )


def add(index, texture, stone):
    access = dict(art._access(index))
    frames = art._frames(texture)
    panel = frames[access["INFOUNTERGRUND"]]
    if texture.count(panel) != 1:
        raise ValueError("Unexpected construction backdrop")
    texture = texture.replace(panel, construction_frame(panel))
    extra = bytearray()
    n = max(frames) + 1
    for name, group in sprites(texture, access, frames, stone):
        if name in access:
            raise ValueError("Duplicate production art")
        access[name] = n
        for frame in group:
            extra.extend(art._identify(frame, n))
            n += 1
    entries = b"".join(
        f"{key},{value}\0".encode("ascii") for key, value in access.items()
    )
    return art._chunk("ANNO", art._chunk("ACCESS", entries)), art._chunk(
        "ANNO", texture[16:] + extra
    )
