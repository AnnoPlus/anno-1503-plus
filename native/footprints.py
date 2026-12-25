"""One map geometry table shared with the native town planner."""
import re
import struct
from pathlib import Path

ROWS = re.findall(r"^\s*LOT\((\d+), (\d+), (\d+)\)", Path(__file__).with_suffix(".h").read_text(), re.M)
LOTS = {int(i): (int(w), int(h)) for i, w, h in ROWS}
if not LOTS or len(LOTS) != len(ROWS) or LOTS[1040] != LOTS[1043]:
    raise ValueError("Invalid native lot definitions")
REBUILT = (1043, 1042, 1048, 1052, 1054, 1056, 1055, 1058)


def dimensions(ident, turn=0):
    size = LOTS[ident]
    return size[::-1] if turn & 1 else size


def geometry(fields, ident):
    """Build four perimeter doors on the native three-subcell tile grid."""
    w, h = dimensions(ident)
    head = bytearray(fields[b"HEAD"])
    head[:2] = bytes((w, h))
    head[20:24] = struct.pack("<f", float(max(2, max(w, h) - 1)))
    # Even edges offer both centre tiles. Rotation therefore never leaves
    # a road facing only the wrong half of the doorway.
    rows = [(1 << (3 * w)) - 1] * (3 * h)
    points, sockets = bytearray(), bytearray()
    for side, length in enumerate((w, h, w, h)):
        head[32 + side] = 0
        for tile in range((length - 1) // 2, length // 2 + 1):
            t = 3 * tile + 1
            x, y = ((t, 0), (3 * w - 1, t), (t, 3 * h - 1), (0, t))[side]
            head[32 + side] |= 1 << tile
            rows[y] &= ~(1 << x)
            # The stock catalogue has at most four worker positions.
            if tile == (length - 1) // 2:
                points += struct.pack("<ff", (x + .5) / 3, (y + .5) / 3)
            sockets += bytes((x, y, 3 - side))
    obj = fields[b"OBJECTPOS"]
    start = obj.index(b"CONPO2")
    old_len = struct.unpack_from("<H", obj, start + 6)[0]
    if start + 8 + old_len > len(obj):
        raise ValueError(f"Unexpected door data for {ident}")
    mask = b"".join(struct.pack("<I", r) for r in rows)
    return {b"HEAD": bytes(head), b"WALKMASK": mask, b"SHOTMASK": mask,
            b"OWNMASK": bytes(len(mask)), b"ENTRANCE": bytes(points),
            b"OBJECTPOS": obj[:start+6] + struct.pack("<H", len(sockets)) + sockets + obj[start+8+old_len:]}


def freight_edges(fields, ident):
    """Open one walkable subcell per outside lane, keeping the model and worker origins."""
    w, h = dimensions(ident)
    head = bytearray(fields[b"HEAD"])
    rows = [r for (r,) in struct.iter_unpack("<I", fields[b"WALKMASK"])]
    for side, length in enumerate((w, h, w, h)):
        head[32 + side] = (1 << length) - 1
        for lane in range(length):
            t = lane * 3 + 1
            x, y = ((t, 0), (3 * w - 1, t), (t, 3 * h - 1), (0, t))[side]
            rows[y] &= ~(1 << x)
    # CONPO2 supplies the directional markers to View. Drop only that
    # subrecord, retaining fire, height and water data on mines and piers.
    obj = fields[b"OBJECTPOS"]
    start = obj.index(b"CONPO2")
    end = start + 8 + struct.unpack_from("<H", obj, start + 6)[0]
    if end > len(obj):
        raise ValueError(f"Truncated access markers for {ident}")
    return {b"HEAD": bytes(head), b"WALKMASK": struct.pack(f"<{3*h}I", *rows),
            b"OBJECTPOS": obj[:start] + obj[end:]}
