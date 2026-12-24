"""Legacy six-slot layout for the UI workshop. The game uses food_stands.h."""

import json
import struct
from pathlib import Path

import atlas as art

CONFIG = Path(__file__).with_suffix(".json")
PLATE = "PLUS_FOOD_MARKET"
BACKGROUND = "PROUDUKTION_HINTERGRUND"
# View coordinates include four pixels above the visible sidebar.
TOP = 55
GOODS, LABELS, PRICES, PARTS = range(4)


def layout(path=CONFIG):
    settings = json.loads(path.read_text())
    lift = settings["portrait_lift"]
    rows = settings["row_tops"]
    centers = settings["column_centers"]
    gap = settings["price_gap"]
    if len(centers) != 3 or len(rows) != 2 or not 0 <= lift <= 60:
        raise ValueError("Expected two rows, three columns and 0–60 pixels of lift")
    # Native slot order is fish, salt, game, potatoes, bread, beef.
    # Only move their controls. Preserve IDs and the saved switch mask.
    cells = [(x - 25, y) for y in rows for x in centers]
    goods = [cells[i] for i in (0, 5, 1, 3, 4, 2)]
    prices = [(x - 10, y + 50 + gap) for x, y in goods]
    return {
        GOODS: goods,
        PRICES: prices,
        LABELS: [(x + 25, y + 10) for x, y in prices],
        PARTS: [(0, TOP), (-10000, -10000), (60, 133 - lift), (55, 123 - lift)],
    }


def boxes(plan):
    lift = 133 - plan[PARTS][2][1]
    result = {
        "portrait": (52, TOP + 79 - lift, 144, 154),
        "upkeep": (37, TOP + 391, 125, 27),
        "pause": (190, 449, 41, 69),
    }
    for key, name, w, h in ((GOODS, "good", 50, 50), (PRICES, "price", 71, 34)):
        for i, (x, y) in enumerate(plan[key]):
            result[f"{name} {i + 1}"] = (x, y, w, h)
    return result


def collisions(plan, scale=1):
    occupied = {}
    for name, rect in boxes(plan).items():
        x, y, w, h = (round(v * scale) for v in rect)
        if (
            x < 0
            or y < round(TOP * scale)
            or x + w > round(245 * scale)
            or y + h > round(523 * scale)
        ):
            yield f"{name} outside panel"
        for other, (l, t, r, b) in occupied.items():
            overlap = min(y + h, b) - max(t, y)
            if min(x + w, r) > max(x, l) and overlap > 0:
                yield f"{other} overlaps {name} by {overlap}px vertically"
        occupied[name] = x, y, x + w, y + h


def checked():
    plan = layout()
    problems = [error for scale in (1, 25 / 32) for error in collisions(plan, scale)]
    if problems:
        raise ValueError(", ".join(problems))
    return plan


def backdrop(source, plan):
    # Reuse the stock windmill, stone and square pixel for pixel. Slide
    # the upper section up, joining the unadorned stone below the square.
    size = struct.unpack_from("<HH", art._parts(source)["HEAD"])
    if size not in ((245, 468), (191, 366)):
        raise ValueError("Unexpected production background")
    w, _h, body = art._decode(source, additional_sizes=(size,))
    lift = round((133 - plan[PARTS][2][1]) * w / 245)
    join = round(300 * w / 245)
    pixels = body[lift * w : join * w] + body[(join - lift) * w :]
    return art._replace_body(source, pixels, additional_sizes=(size,))


def add_plate(index, texture):
    access = dict(art._access(index))
    frames = art._frames(texture)
    new = max(frames) + 1
    if PLATE in access or set(frames) != set(range(2, new)):
        raise ValueError("Unexpected market texture index")
    plate = backdrop(frames[access[BACKGROUND]], checked())
    access[PLATE] = new
    entries = b"".join(
        f"{key},{value}\0".encode("ascii") for key, value in access.items()
    )
    return art._chunk("ANNO", art._chunk("ACCESS", entries)), art._chunk(
        "ANNO", texture[16:] + art._identify(plate, new)
    )
