"""Check an installed Plus game against the intended farming chains.

The test makes no writes to the
Steam folder, and no commercial data in the fixtures.
"""

import struct
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path

game = Path(sys.argv[1])
from footprints import LOTS, REBUILT
import cargo
import market
import atlas as art
from anno_formats import entry_fields, make_entry, read_entries
from pe import PE
from farms import (
    BALANCE,
    UPKEEP,
    BASES,
    BUTTONS,
    CROPS,
    DRINKS,
    FARM,
    FARM_MODELS,
    GATES,
    GOODS,
    MENUS,
    MINES,
    ORIGINAL,
    WORKSHOP,
    farm_ground,
    verify_producer_graph,
)


def products(entry, tag):
    return [s for s in entry[tag].split(b"\0") if s and s != b"UNUSED"]


milestones = (game / "Data/BGruppen.dat").read_bytes().splitlines()
assert milestones[milestones.index(b"  Id:\t\tHOLZKOHLE") + 1].split() == [
    b"Preis:",
    b"30",
]
# Only the Citizen tier gets a wider goods window. Two missing
# imports (3/5 at full supply) must still fall short of promotion.
start = milestones.index(b"  BGruppeNr:  BUERGER")
table = next(line for line in milestones[start:] if b"BedarfTab:" in line)
goods = list(map(int, table.split(b":")[1].split(b",")))
assert len(goods) == 21 and goods[11:14] == [0, 1, 1]
assert goods[(3 * 128 // 5 + 4) // 8] == 0
assert goods[(4 * 116 // 5 + 4) // 8] > 0
assert BALANCE[807] == (2,) and BALANCE[1001] == (2, 0, 2)
for stage, rank, population, group in (
    ("1A", 0, 30, (825, *range(760, 764))),
    ("1B", 0, 80, (826, *range(764, 768), 811, *range(712, 716))),
    ("1C", 0, 125, (1040, 1043, 827)),
    ("2A", 1, 25, (1041, 1042, 1044, 1045, 1046, 1047)),
    ("2B", 1, 50, (1048, 1050, 1054)),
    ("2C", 1, 80, (1035, 1051, 1055, 1056)),
    ("2D", 1, 120, (1049, 1057, 1058)),
    ("2F", 1, 240, (1034, 1052)),
    ("3A", 2, 120, (1053, 1059)),
):
    gate = f"INFRA_STUFE_{stage}"
    assert f"  Stufe:   {gate}, {rank}, {population}".encode() in milestones
    assert all(GATES[i] == gate.encode() for i in group)

for file in ("Anlagen.classic", "Anlagen.dat", "Anlagen.addon"):
    entries = read_entries(game / file)
    verify_producer_graph(entries)
    # A leather carrier makes the armour tree expand to 80 alternatives
    # at scenario start, even with only three producers for leather.
    invalid = make_entry(entries[1049], 1049, {b"WARE": b"LEDER\0UNUSED\0"})
    try:
        verify_producer_graph({**entries, 1049: invalid})
    except ValueError as exc:
        assert "RUESTUNG" in str(exc), exc
    else:
        raise AssertionError("Oversized armour production tree accepted")
    for ident, gate in GATES.items():
        assert entry_fields(entries[ident])[b"INFRAMIN"] == gate + b"\0", (file, ident)
    for farm, plot, crop, output in (
        (825, 760, b"ROOTBED", b"CARROT"),
        (826, 764, b"POME", b"APPLE"),
    ):
        f = entry_fields(entries[farm])
        assert f[b"PRODTYPE"] == b"PLANTAGE\0"
        assert products(f, b"WARE") == [output]
        assert products(f, b"ROHSTOFF") == [crop]
        assert struct.unpack_from("<H", f[b"HEAD"], 40)[0] == plot
        for i in range(4):
            part = entry_fields(entries[plot + i])
            assert products(part, b"WARE") == ([crop] if i == 1 else [])
            if i < 2:
                assert struct.unpack_from("<H", part[b"HEAD"], 38)[0] == plot + i + 2
    assert entry_fields(entries[1037])[b"INFRAMIN"] == b"INFRA_STUFE_FORSCH\0"
    # Match the integer batches used in the DLL shortage and throughput tests.
    for ident, output, batch, costs in (
        (1048, 2, 10, (15, 0)),
        (1049, 2, 12, (12, 3)),
        (1013, 2, 12, (24, 3)),
        (1035, 2, 9, (18, 0)),
        (1034, 8, 36, (36, 9)),
        (1037, 2, 10, (5, 5)),
    ):
        job = entry_fields(entries[ident])[b"PROD3"]
        seconds, _, a, b = struct.unpack_from("<ffff", job, 8)
        assert struct.unpack_from("<f", job, 32) == (output,)
        assert round(256 / seconds) == batch
        assert tuple(int(256 / seconds * weight) for weight in (a, b)) == costs
    for ident, raw, output in (
        (1017, [b"EISENERZ", b"HOLZ"], [b"EISEN"]),
        (1019, [b"EISEN", b"HOLZ"], [b"WERKZEUG"]),
        (1034, [b"EISENERZ", b"HOLZKOHLE"], [b"EISEN"]),
        (1035, [b"HOLZ"], [b"HOLZKOHLE"]),
        (1037, [b"EISEN", b"HOLZKOHLE"], [b"SCHWERT"]),
        (809, [b"KARTOFFEL", b"GRAS"], [b"ALKOHOL", b"KART2"]),
        (1014, [b"HOPFEN", b"KORN"], [b"ALKOHOL"]),
        (1013, [b"ZUCKER", b"HOLZ"], [b"ALKOHOL"]),
        (1048, [b"HOLZ"], [b"SEILE"]),
        (1050, [b"HOLZ", b"FLACHS"], [b"LAMPENOEL"]),
        (1051, [b"EISEN", b"HOLZKOHLE"], [b"WERKZEUG"]),
        (1052, [b"HOLZ", b"STOFFE"], [b"SEIDESTOFFE"]),
        (1053, [b"HOLZ", b"HOLZKOHLE"], [b"SCHMUCK"]),
        (1049, [b"HOLZ", b"EISEN"], [b"LAMPENOEL"]),
        (820, [b"GRAS"], [b"FLEISCH"]),
        (827, [b"GRAS"], [b"MILK"]),
        (1040, [b"KORN"], [b"MEHL"]),
        (1043, [b"KORN"], [b"MEHL"]),
        (1018, [b"FLEISCH"], [b"MEAT2"]),
        (1041, [b"MILK", b"SALZ"], [b"CHEESE"]),
        (1042, [b"WILD2", b"HOLZ"], [b"MEHL"]),
        (1044, [b"NAHRUNG", b"SALZ"], [b"LEDER"]),
        (1045, [b"APPLE", b"HOLZ"], [b"SEILE"]),
        (1046, [b"MEAT2", b"GEWUERZE"], [b"TABAKWAREN"]),
        (1047, [b"MEHL", b"ZUCKER"], [b"WERKZEUG"]),
    ):
        f = entry_fields(entries[ident])
        assert products(f, b"WARE") == output and products(f, b"ROHSTOFF") == raw
    coop, legacy, mill = (entry_fields(entries[i]) for i in (1043, 1040, 1002))
    assert coop[b"PRODTYPE"] == b"HANDWERK\0"
    assert legacy[b"PRODTYPE"] == coop[b"PRODTYPE"]
    assert coop[b"HAEUSER"] == legacy[b"HAEUSER"]
    assert coop[b"ENTRANCE"] == legacy[b"ENTRANCE"]
    assert coop[b"PROD3"][:6] == legacy[b"PROD3"][:6]
    assert struct.unpack_from("<HH", coop[b"PROD3"]) == (0, 5)
    assert coop[b"PROD3"][40:] == mill[b"PROD3"][40:]
    for ident, (w, h) in LOTS.items():
        fields = entry_fields(entries[ident])
        assert tuple(fields[b"HEAD"][:2]) == (w, h), (ident, file)
        if ident not in (*REBUILT, 1040):
            continue
        masks = []
        for field in (b"WALKMASK", b"SHOTMASK", b"OWNMASK"):
            rows = [r for (r,) in struct.iter_unpack("<I", fields[field])]
            assert len(rows) == h * 3 and not any(r >> (3 * w) for r in rows)
            masks.append(rows)
        walk, shot, own = masks
        assert walk == shot and not any(own)
        # Each worker endpoint needs a clear subcell, a matching socket
        # and a road-facing entrance bit. Test the actual packed fields.
        points = list(struct.iter_unpack("<ff", fields[b"ENTRANCE"]))
        assert len(points) == 4
        obj = fields[b"OBJECTPOS"].split(b"CONPO2")[1]
        assert int.from_bytes(obj[:2], "little") == len(obj) - 2
        sockets = list(struct.iter_unpack("<BBB", obj[2:]))
        assert len(sockets) == sum(3 * w - r.bit_count() for r in walk)
        for x, y, direction in sockets:
            assert x < 3 * w and y < 3 * h and not (walk[y] >> x & 1)
            assert (x == 0, y == h * 3 - 1, x == w * 3 - 1, y == 0)[direction]
            tile = (x if direction & 1 else y) // 3
            assert fields[b"HEAD"][35 - direction] & (1 << tile)
        for x, y in points:
            assert any((int(x * 3), int(y * 3)) == (a, b) for a, b, _ in sockets)
    for ident, model in [
        (825, 808),
        (826, 812),
        (827, 820),
        *((i, 809) for i in range(1041, 1060) if i not in REBUILT),
    ]:
        actual, original = (entry_fields(entries[i]) for i in (ident, model))
        assert actual[b"HEAD"][:2] == original[b"HEAD"][:2]
        for field in [b"OWNMASK", b"WALKMASK", b"SHOTMASK", b"ENTRANCE"]:
            assert actual[field] == original[field], (ident, field)
    for ident in range(1040, 1060):
        assert entry_fields(entries[ident])[b"HEAD"][17] == (
            24 if ident >= 1048 else 16
        )
    for ident, costs in UPKEEP.items():
        assert (
            struct.unpack_from("<HH", entry_fields(entries[ident])[b"PROD3"]) == costs
        ), ident
    for ident, rates in BALANCE.items():
        job = entry_fields(entries[ident])[b"PROD3"]
        if ident == 807:
            assert products(entry_fields(entries[ident]), b"ROHSTOFF") == [b"GRAS"]
            assert struct.unpack_from("<f", job, 16) == (10.0,)
        for slot, rate in enumerate(rates[:2]):
            if rate:
                assert struct.unpack_from("<f", job, 32 + 4 * slot) == (rate,), ident
        if len(rates) > 2:
            seconds, _, first, second = struct.unpack_from("<ffff", job, 8)
            batch = round(256 / seconds)
            for raw, weight in zip(rates[2:], (first, second)):
                assert raw * batch == int(256 / seconds * weight) * rates[0], ident
    print(len(BALANCE), "production definitions and native footprints verified")
    print(file, "verified")

view = PE((game / "View.dll").read_bytes())
text = (game / "Languages/Eng/Texte.dat").read_bytes().decode("cp1252")
assert text.count("Gold per minute") == 2
ships = text.split("[TOOLTIP:WERFTSCHIFFSBAU]")[1].splitlines()[3:15]
assert len(ships) == 12
for i, line in enumerate(ships):
    assert line.endswith(f"\\n{1 + i // 2 % 3}t Nails")
assert "Upkeep per minute" in text
assert "Rotate left (,)\r\nRotate right (.)" in text
assert FARM_MODELS == {825: 825, 826: 826, 1043: 1040, 827: 827}
assert {i for i, (_, good) in BUTTONS.items() if good is None} == set(FARM_MODELS)
assert BUTTONS[760][1] == 7 and BUTTONS[764][1] == 8
assert MENUS[FARM][8:16] == (825, 760, 826, 764, 811, 712, 1043, 827)
assert MENUS[WORKSHOP][2:4] == (1041, 1042)
for site in (0x35291, 0x352B8):
    assert view.read(site, 4) == struct.pack("<I", 28)
moved = {
    808: "Hemp plantation",
    704: "Hemp field",
    819: "Cotton plantation",
    728: "Cotton field",
    817: "Silk plantation",
    740: "Silk field",
    818: "Indigo plantation",
    700: "Indigo field",
    1035: "Charcoal burner",
    1039: "Goldsmith",
    1341: "Well",
    1022: "Salt works",
    823: "Medicinal herb plantation",
    744: "Medicinal herb field",
}
assert view.read(0x52967, 12) == bytes.fromhex("8b542428 8d42b7 83f801 7615")
assert view.read(0x5297B, 13) == bytes.fromhex("83fa46 7408 8d42c8 83f80c 7755")
# Ordinary layouts and the shared smokehouse and market panel need creation, selection and refresh.
image_base = view.unpack("<Q", view.optional + 24)[0]
# The legacy grain stand no longer needs a view override.
for slot, rva in ((0xE0, 0x528C0), (0x128, 0x4A660), (0x148, 0x4A7D0)):
    assert view.read(0xA6E50 + slot, 8) == struct.pack("<Q", image_base + rva)
for address in (
    0xAC6B8,
    0xAC918,
    0xACAE0,
    0xACCB0,
    0xACE48,
    0xAD040,
    0xA9C90,
    0xA9E50,
    0xAB6F0,
):
    slots = {
        0xA9C90: (0x128, 0xF0),
        0xA9E50: (0x128, 0xF0),
        0xAB6F0: (0x128, 0xF0),
    }.get(address, (0xE0, 0x128, 0x148))
    for slot in slots:
        target = struct.unpack("<Q", view.read(address + slot, 8))[0] - image_base
        assert target >= next(
            sec["rva"] for sec in view.sections if sec["name"] == ".panels"
        ) and view.executable(target, 1)
for grid in (0xCB140, 0xCB240):
    public = struct.unpack("<32Q", view.read(grid, 256))
    assert (public[3], public[5], public[7]) == (1310, 1314, 1311)
    assert public[29:] == (1336, 1, 1) and len(set(public[:30])) == 30
for suffix, repeat in (("", 2), ("_ADDON", 1)):
    tips = (
        text.split(f"[TOOLTIP:BAUMENU_DIVERSES{suffix}]\r\n")[1]
        .split("[")[0]
        .splitlines()
    )
    assert len(tips) == 30 * repeat
    for cell, name in ((3, "Meat, fish & dairy"), (7, "Produce & bakery")):
        assert tips[cell * repeat : (cell + 1) * repeat] == [name] * repeat
buttons = Counter()
for menu, rva in BASES.items():
    ids = MENUS[menu]
    assert len(ids) <= (32 if menu == WORKSHOP else 28) and len(ids) % 4 == 0
    if menu == MINES:
        rva = 0x33C2D + struct.unpack("<i", view.read(0x33C29, 4))[0]
        assert rva == view.sections[-1]["rva"] + 256
        for addr in (0x33C31, 0x33C58):
            assert view.read(addr, 4) == struct.pack("<I", len(ids))
    if menu == WORKSHOP:
        rva = 0x34BFD + struct.unpack("<i", view.read(0x34BF9, 4))[0]
        page = view.sections[-1]
        assert (
            page["rva"] == rva and page["virtual"] == (len(ids) + len(MENUS[MINES])) * 8
        )
        assert page["flags"] == 0xC0000040  # layout writes widget IDs at +4
        assert view.read(0x32AFA, 5) == bytes.fromhex("45896c2404")
        for addr in (0x34C01, 0x34C28):
            assert view.read(addr, 4) == struct.pack("<I", len(ids))
    for cell in range(max(len(ORIGINAL[menu]), len(ids))):
        ident = ids[cell] if cell < len(ids) else 1
        assert view.read(rva + cell * 8, 8) == struct.pack("<II", ident, 0)
    lines = text.split(f"[TOOLTIP:BAUMENU_{menu}]\r\n")[1].split("[")[0].splitlines()
    present = [i for i in ids if i != 1]
    buttons.update(present)
    assert len(lines) >= 2 * len(present)
    for n, ident in enumerate(present):
        if ident in moved:
            for tip in lines[n * 2 : n * 2 + 2]:
                assert tip.split("\\n")[0] == moved[ident], (ident, tip)
        if ident in BUTTONS:
            name = BUTTONS[ident][0]
            assert f"\r\n{ident}:{name}\r\n" in text
        elif ident in (1034, 1035):
            name = "Large ore smelter" if ident == 1034 else "Charcoal burner"
        elif ident in (811, 712):
            name = "Grain farm" if ident == 811 else "Grain field"
        else:
            continue
        rank = (
            "Citizens"
            if ident in (1053, 1059)
            else "Pioneers"
            if menu == FARM
            else "Settlers"
        )
        assert lines[2 * n : 2 * n + 2] == [f"{name}\\n%d0 {rank}"] * 2
assert buttons == Counter(
    i for ids in ORIGINAL.values() for i in ids if i != 1
) + Counter(BUTTONS.keys())
assert all(i in MENUS[MINES] for i in (1035, 1039, 1341))

game_pe = PE((game / "AnnoGame.dll").read_bytes())
base = game_pe.unpack("<Q", game_pe.optional + 24)[0]
for number, name in (GOODS | CROPS).items():
    table = 0x228E8 if number < 9 else 0x222E0 if number < 56 else 0x23240
    (addr,) = struct.unpack("<Q", game_pe.read(table + 8 * number, 8))
    assert game_pe.read(addr - base, len(name) + 1) == name + b"\0"
for atlas in ("ToolGfx/fenster", "ToolGfx/fenster8", "Languages/Eng/ToolGfx/fenster"):
    items = art._access((game / (atlas + ".inc")).read_bytes())
    groups = {
        name: items[i + 1][1] - start for i, (name, start) in enumerate(items[:-1])
    }
    assert "PLUS_PANTRY" not in dict(items)
    frames = art._frames((game / (atlas + ".tex")).read_bytes())
    assert "PLUS_BASKET" not in dict(items)
    size = (191, 490) if atlas.endswith("8") else (244, 629)
    panel = art._decode(frames[dict(items)["PLUS_HOME"]], additional_sizes=(size,))
    source = art._decode(
        frames[dict(items)["WOHNHAUS_PLATTE"]],
        additional_sizes=((191, 366), (244, 469)),
    )
    top = size[0] * (140 if atlas.endswith("8") else 179)
    assert panel[:2] == size and panel[2][:top] == source[2][:top]
    assert min(panel[2][top:]) >= 0
    # The brewery is the last populated mine cell. Its three frames must
    # never overwrite the first military button in any language or size.
    assert groups["THUMBNAIL" + MINES] == 3 * (MENUS[MINES].index(1059) + 1)
    assert groups["THUMBNAILDIVERSES"] == 30 * 3
    public_start = dict(items)["THUMBNAILDIVERSES"]
    for state in range(3):
        slots = [frames[public_start + j * 3 + state] for j in (3, 7)]
        assert art._decode(slots[0]) != art._decode(slots[1])
    plate = dict(items)["PLUS_COUNTER"]
    size = (191, 491) if atlas.endswith("8") else (245, 629)
    assert art._decode(frames[plate], additional_sizes=(size,)) != art._decode(
        frames[plate + 1], additional_sizes=(size,)
    )
    assert DRINKS == {1013: 69, 1014: 68}
    active = {}
    for state in range(3):
        icons = set()
        for menu, ids in MENUS.items():
            first = dict(items)["THUMBNAIL" + menu]
            for cell, ident in enumerate(ids):
                if ident in BUTTONS or ident in DRINKS:
                    w, h, body = art._decode(frames[first + cell * 3 + state])
                    assert (
                        w == h == (39 if atlas.endswith("8") else 50) and max(body) > 0
                    )
                    if menu == FARM:
                        if ident in FARM_MODELS:
                            donor = frames[first + state]
                            base_pixels = farm_ground(*art._decode(donor))
                        else:
                            # Compare the field tool to a product button
                            # using the same untouched brick perimeter.
                            dairy = dict(items)["THUMBNAIL" + WORKSHOP] + 2 * 3
                            donor = frames[dairy + state]
                            base_pixels = art._decode(donor)[2]
                        # Check each state against the original frame.
                        name = frames[first + cell * 3 + state]
                        assert (
                            art._parts(name)["HEAD"][4:6]
                            == art._parts(donor)["HEAD"][4:6]
                        )
                        perimeter = [
                            k
                            for k in range(w * h)
                            if min(k % w, k // w, w - 1 - k % w, h - 1 - k // w) < 2
                        ]
                        assert all(body[k] == base_pixels[k] for k in perimeter)
                        interior = [
                            k
                            for k in range(w * h)
                            if min(k % w, k // w, w - 1 - k % w, h - 1 - k // w) >= 4
                        ]
                        matches = sum(body[k] == base_pixels[k] for k in interior)
                        # Close-ups should fill most of the tile while
                        # leaving the original backing visible.
                        assert len(interior) // 16 < matches < len(interior) // 3, (
                            ident,
                            state,
                            matches,
                        )
                    if state == 0:
                        active[ident] = body
                    if state == 2:
                        assert body != active[ident], ("Locked button unchanged", ident)
                    icons.add(tuple(body))
        assert len(icons) == len(BUTTONS) + len(DRINKS)
    for suffix in ("", "_GREY"):
        assert groups["WARENICONS_ROHSTOFF" + suffix] == 25
        assert groups["WARENICONS_BEDARF" + suffix] == 43
        start = dict(items)["WARENICONS_BEDARF" + suffix]
        cells = {tuple(art._decode(frames[start + i])[2]) for i in range(15, 43)}
        assert len(cells) == 28
assert text.split("[WARE_WAFFEN]\r\n")[1].split("[")[0].splitlines()[10:] == list(
    cargo.NAMES
)
for site in (0x659BC, 0x65A82, 0x65C98):
    table = site + 7 + struct.unpack("<i", view.read(site + 3, 4))[0]
    cells = struct.unpack("<46I", view.read(table, 184))
    assert cells == cargo.CELLS and len(set(cells)) == 46
    assert set(cells[20:]) == set(cargo.GOODS) and cells[-6:] == cargo.CONSTRUCTION
assert view.read(0x66819, 3) == bytes.fromhex("83f828")
world = PE((game / "AnnoWelt.dll").read_bytes())
base = world.unpack("<Q", world.optional + 24)[0]
section = world.sections[-1]
# The single-output workshop dispatch and the three city stock methods.
for slot in (0xF6DF8 + 0x120, 0xFC678 + 0x100, 0xFC678 + 0x108, 0xFC678 + 0x110):
    addr = world.unpack("<Q", world.offset(slot, 8))[0] - base
    assert section["rva"] <= addr < section["rva"] + section["virtual"]
    assert world.executable(addr, 1)
print(
    "Verified all three ship list readers, cargo labels, stock methods and 28 distinct icons."
)
print("Verified English menus, stock and field IDs and all three inventory atlases.")

# Validate the actual installed bytes for every model, orientation, growth
# stage, zoom and edition, including the atlas boundaries used by the game.
from anno_formats import _chunks
from anno_formats import (
    StructureArt,
    _decode_frame,
)


def depths(raw):
    pos = 0
    while pos < len(raw):
        skip = raw[pos]
        pos += 1
        if skip == 255:
            return
        if skip == 254:
            continue
        count = raw[pos] & 63
        pos += 1
        for z in raw[pos : pos + count * 2 : 2]:
            yield z if z < 128 else z - 256
        pos += count * 2
    raise AssertionError("Missing depth terminator")


for file in ("Anlagen.classic", "Anlagen.dat", "Anlagen.addon"):
    with StructureArt(game / file) as archive:
        models = [
            *range(760, 768),
            825,
            826,
            827,
            1040,
            1041,
            1042,
            1044,
            1045,
            1046,
            1047,
            1048,
            1049,
            1050,
            1051,
            1052,
            1053,
            *range(1054, 1060),
            1310,
            1311,
        ]
        bounds = {z: stop for z, (_, stop) in archive._textures.items()}
        spans = {z: [] for z in bounds}
        for ident in models:
            fields = entry_fields(archive._entries[ident])
            model = fields[b"HAEUSER"]
            ((_, start, stop),) = _chunks(model, 0, len(model))
            seen = set()
            chunks = list(_chunks(model, start + 32, stop))
            cycle = {1040: 48, 1042: 16}.get(ident)
            if cycle:
                assert model[start + 18] == 9
                [anim] = [model[a + 16 : b] for tag, a, b in chunks if tag == b"ANIM"]
                assert struct.unpack("<HHH18x", anim) == (0, cycle, 130)
            for tag, a, b in chunks:
                if tag != b"TEXTURES":
                    continue
                zoom, n = struct.unpack_from("<II", model, a + 16)
                assert zoom not in seen and n and b == a + 24 + 36 * n
                seen.add(zoom)
                turns = []
                for j in range(n):
                    rec = a + 24 + 36 * j
                    w, h, k, codec, x, y, offset, length = struct.unpack_from(
                        "<HHHxx12sHHII", model, rec
                    )
                    assert (
                        0 < x < w and 0 < y < h and codec.rstrip(b"\0") == b"BSH_RGBAZ"
                    )
                    palette = archive._palettes[
                        struct.unpack_from("<I", fields[b"COLORS"], k * 4)[0]
                    ]
                    pos = archive._textures[zoom][0] + offset
                    assert pos + length <= bounds[zoom]
                    spans[zoom].append((pos, pos + length))
                    body = archive._archive[pos : pos + length]
                    (width, height), pixels = _decode_frame(body, palette, True)
                    assert width <= w and height <= h and any(pixels[3::4])
                    if ident >= 825:
                        z = list(depths(body))
                        # Behind the anchor, roofs must still project onto the lot.
                        assert (
                            -(8 * sum(LOTS[ident]) + 2) <= min(z) < 0 and max(z) <= 16
                        ), (
                            ident,
                            zoom,
                            min(z),
                            max(z),
                        )
                    turns.append(body)
                if cycle:
                    assert n == 4 * cycle and len(set(turns[::cycle])) == 4
                    for i in range(0, n, cycle):
                        assert len(set(turns[i : i + cycle])) >= cycle // 2, (
                            ident,
                            i,
                            zoom,
                        )
                elif ident >= 825:
                    assert len(set(turns)) == 4
            assert seen == {0, 1, 2}
        for zoom, regions in spans.items():
            ordered = sorted(regions)
            assert all(x[1] == y[0] for x, y in pairwise(ordered))
            assert ordered[-1][1] == bounds[zoom]
        print(file, sum(map(len, spans.values())), "frames decoded")
# Each sample uses the native (depth, palette) order and a transparent
# skipped pixel. Neither the run lengths nor palette bytes may change.
from ships import frames as ship_frames
from ships import rebase

rows = set(ship_frames((game / "FigurenHeader.dat").read_bytes()))
assert {r[0] for r in rows} == {0, 1, 2}
for zoom in range(3):
    for alpha in (False, True):
        run = 0x83 if alpha else 3
        bank = bytes([1, run, 0, 100, 136, 255, 128, 1, 255])
        delta = bytearray(len(bank))
        rebase(bank, delta, (zoom, 0, len(bank), 4, 1, 0, alpha))
        assert delta == bytes((0, 0, 220, 0, 249, 0, 0, 0, 0))
        delta = bytearray(len(bank))
        rebase(bank, delta, (zoom, 0, len(bank), 4, 1, 110, alpha))
        assert not any(delta)
print("Ship hull depth and palette checks passed for all three zoom levels.")

# The stock stand creates child 15 last. Check the original creation
# method and every installed control handler used by the two new counters.
assert view.read(0x4AA5F, 6) == bytes.fromhex("41b80f000000")
panels = next(sec for sec in view.sections if sec["name"] == ".panels")
for slot in (0xC8, 0xF0, 0x128, 0xE0, 0x120, 0x148):
    target = struct.unpack("<Q", view.read(0xA6B20 + slot, 8))[0] - image_base
    assert panels["rva"] <= target < panels["rva"] + panels[
        "virtual"
    ] and view.executable(target, 1)
# Keep the preview's negative control for the old six-item layout.
plan = market.checked()
legacy = dict(plan)
legacy[market.GOODS] = [(x, y) for y in (294, 370) for x in (22, 97, 172)]
legacy[market.PRICES] = [(x, y) for y in (341, 419) for x in (12, 87, 162)]
assert any("upkeep" in error for error in market.collisions(legacy))
for atlas in ("ToolGfx/fenster", "ToolGfx/fenster8", "Languages/Eng/ToolGfx/fenster"):
    items = dict(art._access((game / (atlas + ".inc")).read_bytes()))
    frames = art._frames((game / (atlas + ".tex")).read_bytes())
    original = frames[items[market.BACKGROUND]]
    expected = market.backdrop(original, plan)
    assert frames[items[market.PLATE]] == art._identify(expected, items[market.PLATE])
    size = struct.unpack_from("<HH", art._parts(original)["HEAD"])
    w, h, bg = art._decode(original, additional_sizes=(size,))
    clean = art._decode(expected, additional_sizes=(size,))[2]
    # The original cost line and lower stone must be exactly unchanged.
    assert bg[(h * 3 // 4) * w :] == clean[(h * 3 // 4) * w :]
for suffix, side in (("", 30), ("8", 23)):
    texture = (game / f"ToolGfx/statusbaraddon{suffix}.tex").read_bytes()
    frames = art._frames(texture)
    tiles = []
    for i in [41 if suffix else 44, 61, 62]:
        assert struct.unpack_from("<HHH", art._parts(frames[i])["HEAD"]) == (
            side,
            side,
            4,
        )
        tiles.append(art._decode(frames[i], additional_sizes=((side, side),))[2])
    assert tiles[1] != tiles[2]
    for tile in tiles[1:]:
        assert -1 not in tile
        for n, color in enumerate(tile):
            if n % side in (0, side - 1) or n // side in (0, side - 1):
                assert color == tiles[0][n]
print(
    "Food market positions, protected upkeep line and both native crop rims verified."
)
