"""Native farm definitions, stock names and native construction grids."""

import re
import struct
from collections import defaultdict
from math import prod

import cargo
import staples
import atlas as art
from anno_formats import (
    _chunk,
    _chunks,
    _entry_id,
    entry_fields,
    make_entry,
)
from pe import relocation_entries
from pe import append_section, finished
from pe import PE

EVER = b"INFRA_EVER"
# Native raw material and consumer inventories. The last two IDs below
# represent plants on the map only. They are never used as warehouse indices.
GOODS = {7: b"CARROT", 8: b"APPLE", 54: b"MILK", 55: b"CHEESE"}
CROPS = {73: b"ROOTBED", 74: b"POME"}
# Use the game's population thresholds. Plant and withered variants share
# their parent's milestone, including when planted with the farm shortcut.
MILESTONES = {
    b"INFRA_STUFE_1A": (825, *range(760, 764)),
    b"INFRA_STUFE_1B": (826, *range(764, 768), 811, *range(712, 716)),
    b"INFRA_STUFE_1C": (1040, 1043, 827),
    b"INFRA_STUFE_2A": (1041, 1042, 1044, 1045, 1046, 1047),
    b"INFRA_STUFE_2B": (1048, 1050, 1054),
    b"INFRA_STUFE_2D": (1049, 1057, 1058),
    b"INFRA_STUFE_2C": (1035, 1051, 1055, 1056),
    b"INFRA_STUFE_2F": (1034, 1052),
    b"INFRA_STUFE_3A": (1053, 1059),
}
GATES = {i: gate for gate, buildings in MILESTONES.items() for i in buildings}
# Farms show a close view of their own model. Field tools and standalone
# workshops show the resulting good. The coop shares its legacy model.
FARM_MODELS = {825: 825, 826: 826, 1043: 1040, 827: 827}
# Existing workshops now make separate drinks instead of generic alcohol.
DRINKS = {1013: 69, 1014: 68}
BUTTONS = {
    825: ("Vegetable farm", None),
    760: ("Vegetable bed", 7),
    826: ("Orchard", None),
    764: ("Fruit trees", 8),
    1043: ("Chicken farm", None),
    827: ("Milk farm", None),
    1041: ("Dairy", 55),
    1042: ("Smokehouse", 62),
    1044: ("Fish salter", 63),
    1045: ("Fruit dryer", 64),
    1046: ("Spice kitchen", 65),
    1047: ("Pastry shop", 66),
    1048: ("Sawmill", 70),
    1049: ("Cooper", 71),
    1050: ("Candle maker", 72),
    1051: ("Nail smithy", 73),
    1052: ("Paper mill", 74),
    1053: ("Printing press", 75),
    1054: ("Clay pit", 90),
    1055: ("Brickworks", 43),
    1056: ("Stone quarry", 91),
    1057: ("Masonry yard", 92),
    1058: ("Glassworks", 94),
    1059: ("Furniture workshop", 95),
}
# Each panel has four columns. A slot of 1 is an empty space. The native
# grid uses 50px rows and counts every slot, even empty ones, for hit tests.
FARM = "LANDWIRTSCHAFT"
WORKSHOP = "HANDWERK"
MINES = "BERGBAU"
# fmt: off
ORIGINAL = {
    FARM: (
         807,  805,  820,  824,
         801,  104,  809,  708,
         808,  704,  813,  736,
         812,  732,  815,  720,
         811,  712,  823,  744,
         819,  728,  814,  724,
         817,  740,  818,  700,
         822,  716, 1341,    1,
    ),
    WORKSHOP: (
        1023,    1,    1,    1,
        1001, 1005, 1009, 1027,
        1014, 1013,    1,    1,
        1008, 1030, 1028,    1,
        1018, 1002, 1004,    1,
        1019, 1039, 1035,    1,
    ),
    MINES: (
        1203, 1201, 1218,    1,
        1022,  804,  803,    1,
        1205, 1216,    1,    1,
        1017, 1034,    1,    1,
        1206, 1214,    1,    1,
    ),
}
MENUS = {
    FARM: (
         807,  805,  820,  824,
         801,  104,  809,  708,
         825,  760,  826,  764,
         811,  712, 1043,  827,
         812,  732,  813,  736,
         815,  720,  814,  724,
         822,  716,  823,  744,
    ),
    WORKSHOP: (
        1023, 1019, 1041, 1042,
        1001, 1005, 1009, 1027,
         808,  704,  819,  728,
         817,  740,  818,  700,
        1018, 1002, 1004, 1047,
        1044, 1045, 1046, 1013,
        1048, 1049, 1050, 1051,
        1052, 1053,    1,    1,
    ),
    MINES: (
        1203, 1201, 1218, 1341,
        1022,  804,  803, 1030,
        1205, 1216, 1035, 1028,
        1017, 1034, 1039, 1008,
        1206, 1214, 1014,    1,
        1054, 1055, 1056, 1057,
        1058, 1059,    1,    1,
    ),
}
# fmt: on
BASES = {FARM: 0xCB3A0, WORKSHOP: 0xCB600, MINES: 0xCB4A0}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def goods_table(data):
    slots = {rva: staples.NAMES[g] for rva, g in staples.SLOTS.items()}
    for i, name in (GOODS | CROPS).items():
        table = 0x228E8 if i <= 8 else 0x222E0 if i <= 55 else 0x23240
        slots[table + i * 8] = name
    return extend_names(data, slots)


def extend_names(data, slots):
    from pe import relocation_block
    pe = PE(data)
    original = relocation_entries(pe)
    check(not original.intersection(slots) and all(pe.read(s, 8) == bytes(8) for s in slots),
          "Occupied product ID")
    names = bytearray()
    result = bytearray(data)
    for slot, name in sorted(slots.items()):
        struct.pack_into("<Q", result, pe.offset(slot, 8), pe.image_base + pe.image_size + len(names))
        names.extend(name + b"\0")
    names.extend(bytes(-len(names) % 4))
    reloc = relocation_block(original.union(slots))
    result = append_section(result, ".goods", names + reloc)
    struct.pack_into("<II", result, pe.optional + 112 + 5*8, pe.image_size+len(names), len(reloc))
    check(relocation_entries(PE(result)) == original.union(slots), "Farm relocation mismatch")
    return finished(result)


def prices(data):
    # Native cargo 23 already has a quote. At full output a tonne now
    # costs two wood (16 gold) and half a burner's upkeep (6 gold).
    charcoal = b"  Id:\t\tHOLZKOHLE\r\n  Preis:    9\r\n"
    check(data.count(charcoal) == 1, "Unexpected charcoal price")
    data = data.replace(charcoal, charcoal.replace(b"9\r\n", b"30\r\n"))
    marker = b"  Id:       ALKOHOL\r\n"
    check(data.count(marker) == 1, "Missing price template")
    start = data.index(marker)
    end = data.index(b"  Id:", start + len(marker))
    new = b""
    rows = [(GOODS[g], cargo.PRICES[g]) for g in GOODS]
    for key, price in rows:
        check(b"  Id:       " + key + b"\r\n" not in data, "Duplicate price")
        row = data[start:end].replace(b"ALKOHOL", key, 1)
        row = row.replace(b"INFRA_STUFE_1C", EVER, 1)
        new += row.replace(b"Preis:    50", b"Preis:    %d" % price, 1)
    return data[:end] + new + data[end:]


def pair(name):
    return name + b"\0UNUSED\0"


# Paused and active gold per minute, shared by human and AI towns.
UPKEEP = {
    801: (3, 8),
    804: (4, 10),
    805: (3, 10),
    807: (3, 7),
    809: (3, 10),
    810: (4, 10),
    825: (4, 10),
    1001: (5, 10),
    1017: (10, 20),
    1019: (7, 15),
    1022: (6, 15),
    1023: (3, 7),
    1034: (18, 44),
    1035: (5, 12),
    1048: (2, 6),
    1049: (3, 8),
    1050: (4, 10),
    1051: (3, 10),
    1052: (6, 16),
    1053: (8, 22),
    1054: (2, 6),
    1055: (3, 10),
    1056: (3, 8),
    1057: (3, 10),
    1058: (4, 12),
    1059: (8, 24),
    1203: (5, 12),
    1205: (8, 20),
    1301: (0, 5),
    1302: (0, 10),
}

# Full output, alternate output and (for workshops) ingredient quantities
# per minute. Zero leaves an unused slot alone. Both weapon choices share
# the same material bill. Native idle time and walking still affect output.
BALANCE = {
    801: (2,),
    803: (2,),
    804: (3,),
    805: (0.5, 0.5),
    807: (2,),
    808: (1,),
    809: (0.5, 1),
    810: (1,),
    811: (2,),
    812: (1.5,),
    813: (2,),
    814: (2,),
    815: (2,),
    817: (1.5,),
    818: (1.5,),
    819: (2,),
    820: (2,),
    821: (2,),
    822: (1.5,),
    823: (1,),
    824: (1,),
    825: (1,),
    826: (2,),
    827: (2,),
    1001: (2, 0, 2),
    1002: (3, 0, 4),
    1004: (6, 0, 6),
    1005: (3, 0, 4),
    1006: (2, 2, 2, 1),
    1008: (2, 0, 4),
    1009: (3, 0, 3, 1.5),
    1012: (2, 2, 1, 2),
    1013: (2, 0, 4, 0.5),
    1014: (2, 0, 1, 2),
    1017: (4, 0, 5, 3),
    1018: (3, 0, 4),
    1019: (2, 0, 2, 0.5),
    1022: (6, 0, 6),
    1023: (1.5, 0, 2.5),
    1027: (3, 0, 3, 1),
    1028: (3, 0, 3),
    1029: (1.5, 0, 1.5, 1.5),
    1030: (1, 0, 2),
    # One burner feeds one large smelter or two swordsmiths. At 8 t
    # iron/min the charcoal route saves 2 t each of wood and ore.
    1034: (8, 0, 8, 2),
    1035: (2, 0, 4),
    1036: (1.5, 1.5, 1.5, 1.5),
    1037: (2, 0, 1, 1),
    1039: (2, 0, 2, 2),
    1041: (2, 0, 2, 0.5),
    1042: (0.5, 0, 0.5, 0.125),
    1044: (0.5, 0, 0.5, 0.125),
    1045: (0.5, 0, 0.5, 0.125),
    1046: (0.5, 0, 0.5, 0.125),
    1047: (0.5, 0, 0.5, 0.25),
    1048: (2, 0, 3),
    1049: (2, 0, 2, 0.5),
    1050: (1, 0, 1, 0.25),
    1051: (2, 0, 1, 0.5),
    1052: (2, 0, 2, 0.5),
    1053: (1, 0, 2, 0.25),
    1054: (2, 1),
    1055: (4, 0, 2, 0.5),
    1056: (2,),
    1057: (1, 0, 2),
    1058: (1, 0, 1, 0.5),
    1059: (1, 0, 1, 0.25),
    1203: (6,),
    1205: (5,),
    1206: (2,),
    1210: (5,),
    1212: (2,),
    1214: (2,),
    1216: (8,),
    1217: (8,),
}


def balance_job(record, rates):
    from fractions import Fraction
    from math import ceil, lcm

    job = bytearray(record)
    output = rates[0]
    for i, rate in enumerate(rates[:2]):
        if not rate:
            continue
        old = struct.unpack_from("<f", job, 32 + 4 * i)[0]
        struct.pack_into("<f", job, 32 + 4 * i, rate)
        if len(rates) <= 2 and old:
            # Adjust the production time per tonne along with the native
            # productivity reference. Preserve field and pasture costs.
            seconds = struct.unpack_from("<f", job, 8 + 4 * i)[0]
            struct.pack_into("<f", job, 8 + 4 * i, seconds * old / rate)
    if len(rates) > 2:
        # The loader rounds 256 / seconds for the output and truncates
        # input weights. Use exactly representable steps for every ratio.
        costs = [Fraction(v) / Fraction(output) for v in rates[2:]]
        unit = lcm(*(c.denominator for c in costs))
        n = unit * ceil(output * 256 / (60 * unit))
        for i in range(2):
            struct.pack_into("<f", job, 8 + i * 4, 256 / n)
        for i, cost in enumerate(costs):
            struct.pack_into("<f", job, 16 + i * 4, float(cost) + 0.00001)
    return bytes(job)


def verify_producer_graph(entries):
    # AnnoGame enumerates alternative input chains at scenario load. Each
    # good has five producer slots and room for 64 combinations. Even a
    # parser-only output contributes to every downstream combination.
    producers = defaultdict(list)
    for ident, entry in entries.items():
        if not 800 <= ident < 1300:
            continue
        fields = entry_fields(entry)
        def goods(tag):
            return tuple(g for g in fields.get(tag, b"").split(b"\0") if g and g != b"UNUSED")
        for good in goods(b"WARE"):
            producers[good].append(goods(b"ROHSTOFF"))
            check(len(producers[good]) <= 5, f"Too many producers for {good!r}")

    counts = {}
    def combinations(good, path):
        if good not in producers:
            return 1
        check(good not in path, f"Production cycle for {good!r}")
        if good not in counts:
            counts[good] = sum(
                prod(combinations(g, path + (good,)) for g in inputs)
                for inputs in producers[good]
            )
            check(counts[good] <= 64, f"Too many production chains for {good!r}")
        return counts[good]

    for good in producers:
        combinations(good, ())


def catalogue(data):
    entries = {}
    for tag, a, b in _chunks(data, 16, len(data)):
        ident = _entry_id(data[a:b])
        check(tag == b"ENTRY" and ident not in entries, "Invalid farm archive")
        entries[ident] = data[a:b]

    staples.producers(entries)

    def clone(source, ident, fields):
        check(ident not in entries, f"Building {ident} already exists")
        entries[ident] = make_entry(
            entries[source], ident, {b"INFRAMIN": GATES[ident] + b"\0", **fields}
        )

    check(1311 not in entries, "Produce stand ID is occupied")
    entries[1311] = make_entry(entries[1310], 1311, {b"INFRAMIN": EVER + b"\0"})
    # Each field has a growing, ripe and two withered states. HEAD+38
    # links a healthy state to its withered variant, HEAD+40 links the
    # plantation to the first field for the native planting shortcut.
    for farm, plot, seed, crop, good, model in [
        (825, 760, 704, 73, 7, 808),
        (826, 764, 732, 74, 8, 812),
    ]:
        for i in range(4):
            head = bytearray(entry_fields(entries[seed + i])[b"HEAD"])
            head[19] = 0x3E
            if i < 2:
                check(
                    struct.unpack_from("<H", head, 38)[0] == seed + i + 2,
                    "Bad crop link",
                )
                struct.pack_into("<H", head, 38, plot + i + 2)
            fields = {b"HEAD": bytes(head)}
            if i == 1:
                fields[b"WARE"] = pair(CROPS[crop])
            clone(seed + i, plot + i, fields)
        head = bytearray(entry_fields(entries[model])[b"HEAD"])
        head[19] = 0x3E
        head[2:12] = entry_fields(entries[809])[b"HEAD"][2:12]
        struct.pack_into("<H", head, 40, plot)
        clone(
            model,
            farm,
            {
                b"HEAD": bytes(head),
                b"WARE": pair(GOODS[good]),
                b"ROHSTOFF": pair(CROPS[crop]),
            },
        )
    milk = bytearray(entry_fields(entries[820])[b"HEAD"])
    milk[3] = 0  # Timber and tools suffice for a pasture farm.
    clone(820, 827, {b"HEAD": bytes(milk), b"WARE": pair(GOODS[54])})
    # Keep the coop switch and job. The dairy uses the two-input
    # job of a smith with the full yard of a smallholding.
    from plus_art import animated_model

    clone(
        1317,
        1040,
        {
            b"WARE": pair(b"KORN"),
            b"HAEUSER": animated_model(entry_fields(entries[1317])[b"HAEUSER"], 1040),
        },
    )
    # Both map IDs now use a workshop. The native reader upgrades the old
    # one-byte enabled flag. Both IDs receive the same yard below.
    yard = entry_fields(entries[1040])
    mill = entry_fields(entries[1002])
    job = bytearray(mill[b"PROD3"])
    job[:6] = yard[b"PROD3"][:6]
    clone(
        1040,
        1043,
        {
            b"PRODTYPE": mill[b"PRODTYPE"],
            b"WARE": mill[b"WARE"],
            b"PROD3": bytes(job),
            b"ROHSTOFF": pair(b"KORN"),
        },
    )
    entries[1040] = make_entry(entries[1043], 1040, {b"INFRAMIN": GATES[1040] + b"\0"})
    dairy = bytearray(entry_fields(entries[809])[b"HEAD"])
    # Keep the farm footprint, but use the bakery's porter range on
    # every workshop cloned from the dairy. A crop radius is only 3.
    dairy[17] = entry_fields(entries[1004])[b"HEAD"][17]
    struct.pack_into("<H", dairy, 40, 0)
    clone(
        809,
        1041,
        {
            b"HEAD": bytes(dairy),
            b"WARE": pair(GOODS[55]),
            b"PRODTYPE": b"HANDWERK\0",
            b"PROD3": entry_fields(entries[1019])[b"PROD3"],
            b"ROHSTOFF": b"MILK\0SALZ\0",
        },
    )
    # Grain can now feed birds before a city has a mill and bakery.
    for ident in (811, 712, 713, 714, 715):
        fields = {b"INFRAMIN": GATES[ident] + b"\0"}
        if ident == 811:
            head = bytearray(entry_fields(entries[ident])[b"HEAD"])
            head[3] = 0
            fields[b"HEAD"] = bytes(head)
        entries[ident] = make_entry(entries[ident], ident, fields)
    # Keep the original palette and production records. Assign the new
    # lot geometry after constructing every recipe below.
    # Anno's definition parser only knows IDs 1..55. The workshop output
    # method and the cart search translate the internal slot to the real
    # product. The native producer directory only fits five definitions
    # per slot. Never use an ingredient of the recipe as its own slot.
    for ident, raw, other, carrier in (
        (1042, b"WILD2", b"HOLZ", b"MEHL"),
        (1044, b"NAHRUNG", b"SALZ", b"LEDER"),
        (1045, b"APPLE", b"HOLZ", b"SEILE"),
        (1046, b"MEAT2", b"GEWUERZE", b"TABAKWAREN"),
        (1047, b"MEHL", b"ZUCKER", b"WERKZEUG"),
    ):
        job = bytearray(entry_fields(entries[1019])[b"PROD3"])
        struct.pack_into("<HH", job, 0, 0, 5 if ident == 1042 else 10)
        clone(
            1315 if ident == 1042 else 1041,
            ident,
            {
                b"WARE": pair(carrier),
                b"PRODTYPE": b"HANDWERK\0",
                b"PROD3": bytes(job),
                b"ROHSTOFF": raw + b"\0" + other + b"\0",
            },
        )
    # Workshop recipes start from the dairy template. Parser-only output
    # slots stay within the native 55-good directory. The two HOLZ input
    # slots for extended ingredients are mapped in agriculture.h at runtime.
    for ident, carrier, raw, template in (
        (1048, b"SEILE", pair(b"HOLZ"), 1035),
        (1049, b"LAMPENOEL", b"HOLZ\0EISEN\0", 1019),
        (1050, b"LAMPENOEL", b"HOLZ\0FLACHS\0", 1019),
        (1051, b"WERKZEUG", b"EISEN\0HOLZKOHLE\0", 1019),
        (1052, b"SEIDESTOFFE", b"HOLZ\0STOFFE\0", 1019),
        (1054, b"MAMOR", pair(b"HOLZ"), 1035),
        (1055, b"ZIEGEL", b"HOLZ\0HOLZKOHLE\0", 1019),
        (1056, b"MAMOR", pair(b"HOLZ"), 1035),
        (1057, b"MAMOR", pair(b"HOLZ"), 1035),
        (1058, b"SCHMUCK", b"HOLZ\0HOLZKOHLE\0", 1019),
        (1059, b"SEIDESTOFFE", b"HOLZ\0EISEN\0", 1019),
        (1053, b"SCHMUCK", b"HOLZ\0HOLZKOHLE\0", 1019),
    ):
        head = bytearray(entry_fields(entries[1041])[b"HEAD"])
        head[17] = entry_fields(entries[template])[b"HEAD"][17]
        price, bricks, wood, tools = {
            1048: (250, 0, 6, 3), 1049: (350, 4, 5, 3),
            1050: (280, 2, 4, 2), 1051: (360, 4, 4, 3),
            1054: (200, 0, 4, 2), 1055: (300, 0, 6, 3),
            1056: (280, 0, 5, 3), 1057: (360, 4, 6, 3),
            1058: (500, 8, 6, 5), 1059: (550, 6, 8, 5),
            1052: (420, 6, 8, 4), 1053: (600, 8, 6, 5),
        }[ident]
        head[3:6] = bytes((bricks, wood, tools))
        struct.pack_into("<H", head, 8, price)
        clone(1041, ident, {
            b"HEAD": bytes(head), b"WARE": pair(carrier), b"ROHSTOFF": raw,
            b"PROD3": entry_fields(entries[template])[b"PROD3"],
        })
    entries[1013] = make_entry(entries[1013], 1013, {b"ROHSTOFF": b"ZUCKER\0HOLZ\0"})
    entries[1014] = make_entry(entries[1014], 1014, {b"ROHSTOFF": b"HOPFEN\0KORN\0"})
    # Keep the stock research requirement on swords. HANDWERK already
    # handles two local bins, worker dispatch and hauling for these goods.
    entries[1012] = make_entry(
        entries[1012], 1012, {b"ROHSTOFF": b"HOLZKOHLE\0EISEN\0"}
    )
    entries[1037] = make_entry(
        entries[1037], 1037, {b"ROHSTOFF": b"EISEN\0HOLZKOHLE\0"}
    )
    for ident in (1034, 1035):
        entries[ident] = make_entry(
            entries[ident], ident, {b"INFRAMIN": GATES[ident] + b"\0"}
        )
    for ident, rates in BALANCE.items():
        fields = entry_fields(entries[ident])
        job = balance_job(fields[b"PROD3"], rates)
        if ident == 807:
            # Faster shearing alone just empties the pasture bin sooner.
            # A flock still has to graze before producing wool.
            check(fields[b"ROHSTOFF"].split(b"\0")[0] == b"GRAS", "Unexpected sheep feed")
            job = job[:16] + struct.pack("<f", 10.0) + job[20:]
        entries[ident] = make_entry(entries[ident], ident, {b"PROD3": job})
    for ident, costs in UPKEEP.items():
        job = struct.pack("<HH", *costs) + entry_fields(entries[ident])[b"PROD3"][4:]
        entries[ident] = make_entry(entries[ident], ident, {b"PROD3": job})
    verify_producer_graph(entries)
    from footprints import LOTS, REBUILT, geometry

    # Both coop IDs carry the same model. Geometry is independent of the
    # recipe template, including its palette, costs and production timers.
    for ident in (*REBUILT, 1040):
        fields = entry_fields(entries[ident])
        changes = geometry(fields, ident)
        if ident in (1040, 1042, 1043):
            # Their original stall templates only search four tiles for
            # supplies. Use the same porter radius as the other kitchens.
            head = bytearray(changes[b"HEAD"])
            head[17] = dairy[17]
            changes[b"HEAD"] = bytes(head)
        if ident == 1042:
            changes[b"HAEUSER"] = animated_model(fields[b"HAEUSER"], ident)
        entries[ident] = make_entry(entries[ident], ident, changes)
    for ident, (width, height) in LOTS.items():
        fields = entry_fields(entries[ident])
        check(fields[b"HEAD"][:2] == bytes((width, height)), f"Wrong size for {ident}")
        for key in (b"WALKMASK", b"SHOTMASK", b"OWNMASK"):
            check(len(fields[key]) == 12 * height, f"Wrong mask for {ident}")
    return _chunk(b"ANLAGEN", b"".join(entries[i] for i in sorted(entries)))


def view(data):
    result = bytearray(data)
    pe = PE(data)
    from collections import Counter

    def members(menus):
        return Counter(i for ids in menus.values() for i in ids if i != 1)

    check(
        members(MENUS) == members(ORIGINAL) + Counter(BUTTONS.keys()),
        "Lost or duplicated build button",
    )
    for menu, base in BASES.items():
        ids = MENUS[menu]
        check(
            len(ids) % 4 == 0 and len(ids) <= 32 and all(i == 1 for i in ids[30:]),
            "Build grid overlaps the demolition control",
        )
        for cell, old in enumerate(ORIGINAL[menu]):
            pos = pe.offset(base + 8 * cell, 8)
            check(
                struct.unpack_from("<II", result, pos) == (old, 0), "Unknown build grid"
            )
            struct.pack_into("<I", result, pos, ids[cell] if cell < len(ids) else 1)
    # Public buildings have 32 physical cells. Keep both market types
    # in column four and the upgrade thumbnails at their original offsets.
    for grid in (0xCB140, 0xCB240):
        for cell, before, after in ((5, 1336, 1314), (7, 1314, 1311), (29, 1, 1336)):
            pos = pe.offset(grid + cell * 8, 8)
            check(
                struct.unpack_from("<II", result, pos) == (before, 0),
                "Public grid changed",
            )
            struct.pack_into("<I", result, pos, after)
    # Pass the same count to native layout and availability refresh.
    for site in [0x35291, 0x352B8]:
        pos = pe.offset(site, 4)
        check(struct.unpack_from("<I", result, pos) == (32,), "Unexpected farm count")
        struct.pack_into("<I", result, pos, len(MENUS[FARM]))
    # These windows already have the actual sidebar size. Skip their second
    # height clamp to 768px so the lower inventory can use the spare space.
    for site in (
        0x3B554,
        0x3DCDE,
        0x5F64E,
        0x53037,
        0x54BB1,
        0x566DC,
        0x581A1,
        0x59B51,
        0x5B8E7,
        0x80C6C,
        0x4AFA7,
    ):
        pos = pe.offset(site, 5)
        check(
            result[pos : pos + 5] == b"\xe8" + struct.pack("<i", 0x1F3C0 - site - 5),
            "Unexpected sidebar clipping",
        )
        result[pos : pos + 5] = b"\x90" * 5
    # The single-output farm panel hides the native planting shortcut
    # unless the raw material is 56..68 or 70. Its old remapping of 5
    # and 6 to zero never changed that test. Use the same space to accept
    # the two Plus crops (73 and 74), leaving the retail tests in place.
    before = bytes.fromhex("33d2837c2428058bca0f454c242883f9060f45d1")
    pos = pe.offset(0x52967, len(before))
    check(result[pos : pos + len(before)] == before, "Unexpected field shortcut")
    allow = bytes.fromhex("8b542428 8d42b7 83f801 7615")
    result[pos : pos + len(before)] = allow.ljust(len(before), b"\x90")
    return cargo.ship_view(bytes(result), MENUS[WORKSHOP], MENUS[MINES])


def labels(data):
    def insert(old, new):
        nonlocal data
        check(data.count(old) == 1, f"Unexpected farm text {old!r}")
        data = data.replace(old, new)

    insert(
        b"Ship cannons\r\n[WARE_ROHSTOFF]",
        b"Ship cannons\r\nMilk\r\nCheese\r\n"
        + b"\r\n".join(n.encode() for n in cargo.NAMES)
        + b"\r\n[WARE_ROHSTOFF]",
    )
    insert(
        b"Herbs\r\n[WARE_INFRA]",
        b"Herbs\r\n" + b"-\r\n" * 8 + b"Vegetables\r\nApples\r\n[WARE_INFRA]",
    )
    insert(
        b"Salt\r\nAlcohol\r\nTobacco products",
        b"Salt\r\nPotato spirits\r\nTobacco products",
    )
    insert(b"Marble\r\nWool", b"Marble\r\nCarrots\r\nApples\r\nWool")
    insert(
        b"Rotate left\r\nRotate right\r\n",
        b"Rotate left (,)\r\nRotate right (.)\r\n",
    )
    insert(b"Building costs\r\nOperating costs:", b"Building costs\r\nGold per minute:")
    insert(b"Operating costs\r\nBuild fields", b"Gold per minute\r\nBuild fields")
    insert(
        b"Sales revenue\r\nOperating costs\r\nPurchase costs",
        b"Sales revenue\r\nUpkeep per minute\r\nPurchase costs",
    )
    insert(
        b"1310:Food market\r\n", b"1310:Meat, fish & dairy\r\n1311:Produce & bakery\r\n"
    )
    for suffix, count in [(b"_ADDON", 1), (b"", 2)]:
        key = b"[TOOLTIP:BAUMENU_DIVERSES" + suffix + b"]"
        start = data.index(b"\r\n", data.index(key)) + 2
        end = data.index(b"[", start)
        lines = data[start:end].splitlines()
        check(len(lines) == 29 * count, "Unexpected public building labels")
        rows = [lines[j : j + count] for j in range(0, len(lines), count)]
        rows.append(rows[5])
        rows[5] = rows[7]
        rows[3] = [b"Meat, fish & dairy"] * count
        rows[7] = [b"Produce & bakery"] * count
        data = (
            data[:start]
            + b"".join(line + b"\r\n" for row in rows for line in row)
            + data[end:]
        )
    names = {ident: label for ident, (label, _) in BUTTONS.items()}
    names[1040] = names[1043]
    insert(
        b"801:Forester",
        "".join(f"{i}:{names[i]}\r\n" for i in sorted(names)).encode()
        + b"801:Forester",
    )
    # Buttons use their physical slot for the sprite and their ordinal
    # among nonempty slots for the two tooltip states.
    sections = {}
    tips = {}
    for menu, ids in ORIGINAL.items():
        key = b"[TOOLTIP:BAUMENU_" + menu.encode() + b"]"
        start = data.index(b"\r\n", data.index(key)) + 2
        end = data.index(b"[", start)
        lines = data[start:end].splitlines()
        if menu == MINES:
            # English retail data has a single line for the salt mine.
            lines.insert(0, lines[0])
        occupied = [i for i in ids if i != 1]
        check(len(lines) >= 2 * len(occupied), "Incomplete English build help")
        for n, i in enumerate(occupied):
            tips[i] = lines[2 * n : 2 * n + 2]
        sections[start] = (end, menu, lines[2 * len(occupied) :])
    labels = {
        **names,
        811: "Grain farm",
        712: "Grain field",
        1034: "Large ore smelter",
        1035: "Charcoal burner",
    }
    for ident, label in labels.items():
        rank = "Settlers" if GATES[ident].startswith(b"INFRA_STUFE_2") else "Pioneers"
        if GATES[ident].startswith(b"INFRA_STUFE_3"):
            rank = "Citizens"
        tips[ident] = [f"{label}\\n%d0 {rank}".encode()] * 2
    for start, (end, menu, extras) in sorted(sections.items(), reverse=True):
        lines = [text for ident in MENUS[menu] if ident != 1 for text in tips[ident]]
        data = data[:start] + b"\r\n".join(lines + extras) + b"\r\n" + data[end:]
    # Native build tooltips have two milestone states. Advertise the
    # additional one-time bill on both without changing format slots.
    for title, bill in (
        (b"Main market building", b"Produce storage +2 t"),
        (b"Main market building II", b"Produce storage +6 t"),
        (b"Main market building III", b"Produce storage +12 t"),
        (b"Warehouse", b"Food cellar +2 t"),
        (b"Warehouse II", b"Food cellar +6 t"),
        (b"Warehouse III", b"Food cellar +12 t"),
        (b"Church", b"4 cut stone, 2 glass"),
        (b"University", b"8 cut stone, 4 glass, 4 furniture"),
        (b"Cathedral", b"16 cut stone, 8 glass, 4 furniture"),
        (b"Medium fortress", b"6 cut stone"),
        (b"Large fortress", b"12 cut stone"),
        (b"Cannon tower", b"2 cut stone"),
    ):
        for match in list(re.finditer(rb"(?m)^\[TOOLTIP:BAUMENU_[^\]]+\]", data))[::-1]:
            end = data.index(b"[", match.end())
            block = data[match.end():end]
            block = re.sub(rb"(?m)^" + title + rb"(?=\\n|\r)", lambda _: title + b"\\n" + bill, block)
            data = data[:match.end()] + block + data[end:]
    # Keep the shipyard's native price and materials tooltip. A literal
    # final entry needs no extra formatter argument or additional widget.
    header = b"[TOOLTIP:WERFTSCHIFFSBAU]\r\n"
    if header in data:
        start = data.index(header) + len(header)
        end = data.index(b"[", start)
        lines = data[start:end].split(b"\r\n")
        for j in range(12):
            check(lines[2 + j].endswith(b"%d3t %s3"), "Unknown ship costs")
            lines[2 + j] += f"\\n{1 + j // 2 % 3}t Nails".encode()
        data = data[:start] + b"\r\n".join(lines) + data[end:]
    data = data.replace(b"%d Cannons on board", b"%d Cannons on board\\nIron, charcoal and provisions")
    data = data.replace(b"Start repair\r\n", b"Start repair\\n1t Planks, 1t Nails per quarter\r\n")
    return data.replace(b"Small farm", b"Potato farm")


def definitions(data):
    data, n = re.subn(
        rb'(?s)(Access:\s*"THUMBNAILDIVERSES"(?:(?!Access:).)*?Segments:\s*3,\s*)29\b',
        rb"\g<1>30",
        data,
    )
    check(n == 1, "Missing public building thumbnail group")
    data, n = re.subn(
        rb'(?s)(Access:\s*"THUMBNAILHANDWERK"(?:(?!Access:).)*?Segments:\s*3,\s*)26\b',
        rb"\g<1>30", data,
    )
    check(n == 1, "Missing workshop thumbnails")
    # Six construction trades follow the brewery and a spacer.
    data, n = re.subn(
        rb'(?s)(Access:\s*"THUMBNAILBERGBAU"(?:(?!Access:).)*?Segments:\s*3,\s*)18\b',
        rb"\g<1>26",
        data,
    )
    check(n == 1, "Missing mine thumbnail group")
    # Expand the stock groups once, including all five staples and the Plus inventory.
    for key in [b"BEDARF", b"BEDARF_GREY"]:
        pattern = (
            rb'(?s)(Access:\s*"WARENICONS_'
            + key
            + rb'"(?:(?!Access:).)*?Segments:\s*)14(?=\s*,\s*1\b)'
        )
        data, n = re.subn(pattern, rb"\g<1>43", data)
        check(n == 1, "Missing ship cargo group")
    for key in [b"ROHSTOFF", b"ROHSTOFF_GREY"]:
        pattern = (
            rb'(?s)(Access:\s*"WARENICONS_'
            + key
            + rb'"(?:(?!Access:).)*?Segments:\s*)21(?=\s*,\s*1\b)'
        )
        data, n = re.subn(pattern, rb"\g<1>25", data)
        check(n == 1, "Missing raw goods group")
    data, n = re.subn(
        rb'(?s)(Access:\s*"WARENICONS_BAUMATERIAL(?:_GREY)?"(?:(?!Access:).)*?Segments:\s*)4(?=\s*,\s*1\b)',
        rb"\g<1>5", data)
    check(n == 2, "Missing construction groups")
    return data


def stamp(frame, background, icon, palette, grey=False):
    from PIL import ImageOps
    from plus_art import indexed, provision

    width, height, _ = art._decode(frame)
    pixels = background[:]
    size = min(width, height) * 7 // 8
    image = provision(icon, size)
    if grey:
        mask = image.getchannel("A")
        image = ImageOps.grayscale(image).convert("RGBA")
        image.putalpha(mask)
    for n, value in enumerate(indexed(image, palette)):
        if value >= 0:
            x, y = (width - size) // 2 + n % size, (height - size) // 2 + n // size
            pixels[y * width + x] = value
    return art._replace_body(frame, pixels)


def farm_ground(width, height, sheep):
    """Reuse the local sheep farm's grass, border and state-specific palette."""
    # The retail atlases have no empty grass button. The unused last slot
    # is a fountain. Sample only unobstructed strips above the sheep and
    # below its shadow. Keep palette indices intact, including in fenster8.
    check(width == height and width in (39, 50), "Unknown farm button dimensions")
    top, bottom, margin = {50: (8, 40, 4), 39: (6, 32, 3)}[width]
    ground = sheep.copy()
    span = width - 2 * margin
    strips = [*range(margin, top), *range(bottom, height - margin)]
    for y in range(top, bottom):
        band, row = divmod(y - top, len(strips))
        start = strips[row] * width + margin
        pixels = sheep[start : start + span]
        # Offset each pass to avoid a visible vertical repeat at the sides.
        offset = (band * 13 + 7) % span
        if band % 2:
            pixels.reverse()
        k = y * width + margin
        ground[k : k + span] = pixels[offset:] + pixels[:offset]
    return ground


def farm_portrait(ident, width, height):
    """Match the original zoomed-in farm buttons without changing map art."""
    from PIL import Image, ImageEnhance
    from plus_art import scene

    model, _ = scene(FARM_MODELS[ident], 0)
    # The outer yard can run underneath the frame. Keep the centre of
    # the facade, roof and door in view even with the smaller 39px atlas.
    size = round(min(width, height) * 1.17)
    portrait = model.resize(
        (size, round(model.height * size / model.width)), Image.Resampling.LANCZOS
    )
    return ImageEnhance.Sharpness(portrait).enhance(1.6)


def sprites(index, texture):
    entries = art._access(index)
    access = dict(entries)
    frames = art._frames(texture)

    def palette(frame):
        return art._palette(
            texture, struct.unpack_from("<H", art._parts(frame)["HEAD"], 4)[0]
        )[1]

    summary = access[art.SUMMARY_ACCESS]
    plate, grey_plate = art.plates(texture, access, frames)
    additions = {}
    for group, pos, goods in [
        ("ROHSTOFF", 6, (7, 8)),
        ("BEDARF", 15, (54, 55, *cargo.GOODS)),
    ]:
        for grey in (False, True):
            start = access["WARENICONS_" + group + ("_GREY" if grey else "")]
            # A plate is indexed into its own palette, independent of the
            # destination inventory. Use its native palette for both runs.
            frame = frames[access[art.SUMMARY_GREY_ACCESS] if grey else summary]
            colors = palette(frame)
            additions[start + pos] = [
                stamp(frame, grey_plate if grey else plate, good, colors, grey)
                for good in goods
            ]
    from PIL import Image, ImageEnhance
    from plus_art import indexed, provision

    def shade(image, state):
        # The third frame previews an upcoming milestone. Match
        # the lower saturation of the original locked thumbnails.
        if state == 2:
            return ImageEnhance.Color(image).enhance(0.30)
        return image

    grids = {menu: access["THUMBNAIL" + menu] for menu in MENUS}
    sources = {
        i: grids[m] + cell * 3
        for m, ids in ORIGINAL.items()
        for cell, i in enumerate(ids)
        if i != 1
    }
    check(access["THUMBNAILSEEFAHRT"] == grids[WORKSHOP] + 26 * 3,
          "Unexpected workshop atlas size")
    replacements = {}
    for menu, ids in MENUS.items():
        for cell, ident in enumerate(ids):
            if ident == 1 or (cell < len(ORIGINAL[menu]) and ident == ORIGINAL[menu][cell]):
                continue
            for state in range(3):
                n = grids[menu] + cell * 3 + state
                if ident == 1055:
                    # Same bricks as the retail stonemason.
                    replacements[n] = frames[sources[804] + state]
                    continue
                if ident in sources and ident not in DRINKS:
                    # Move the local game's complete frame including palette ID.
                    replacements[n] = frames[sources[ident] + state]
                    continue
                # The original farm/field pairs alternate between a
                # building on grass and produce on the brick backing.
                farm = ident in FARM_MODELS
                source = sources[807] if farm else grids[WORKSHOP] + 3
                frame = frames[source + state]
                width, height, backing = art._decode(frame)
                if farm:
                    backing = farm_ground(width, height, backing)
                size = min(width, height) - 6
                product = DRINKS[ident] if ident in DRINKS else BUTTONS[ident][1]
                artwork = (
                    farm_portrait(ident, width, height)
                    if farm
                    else provision(product, size)
                )
                button = Image.new("RGBA", (width, height))
                button.paste(
                    artwork,
                    (
                        (width - artwork.width) // 2 + state % 2,
                        (height - artwork.height) // 2 + state % 2,
                    ),
                )

                pixels = indexed(shade(button, state), palette(frame))
                for k, color in enumerate(pixels):
                    x, y = k % width, k // width
                    if color < 0 or min(x, y, width - x - 1, height - y - 1) < 3:
                        pixels[k] = backing[k]
                replacements[n] = art._replace_body(frame, pixels)

    from plus_art import cell as market_art

    public = access["THUMBNAILDIVERSES"]
    check(public + 29 * 3 == access["THUMBNAILWEG"], "Unexpected public menu length")
    additions[public + 29 * 3] = [frames[public + 5 * 3 + state] for state in range(3)]
    for state in range(3):
        replacements[public + 5 * 3 + state] = frames[public + 7 * 3 + state]
        base = frames[sources[807] + state]
        width, height, original = art._decode(base)
        for kind, num in enumerate([3, 7]):
            body = farm_ground(width, height, original)
            model = shade(market_art("markets", kind, 0), state)
            model = model.resize((width - 10, height - 6), Image.Resampling.LANCZOS)
            for k, color in enumerate(indexed(model, palette(base))):
                if color >= 0:
                    body[(3 + k // model.width) * width + 5 + k % model.width] = color
            replacements[public + 3 * num + state] = art._replace_body(base, body)
    # The original list ends with two empty cells and has art for just
    # 18 buttons. Insert the brewery triplet before the military bank.
    # The last two cells are deliberately empty above Demolish.
    fleet = access["THUMBNAILSEEFAHRT"]
    additions[fleet] = [replacements.pop(fleet + j) for j in range(4 * 3)]
    military = access["THUMBNAILMILITAR"]
    check(
        military == grids[MINES] + 18 * 3 and MENUS[MINES][18:20] == (1014, 1),
        "Unexpected brewery slot",
    )
    additions[military] = [
        replacements.pop(military + j, frames[sources[804] + j % 3])
        for j in range(8 * 3)
    ]

    def shifted(ident):
        return ident + sum(len(v) for key, v in additions.items() if key <= ident)

    parts = []
    for tag, a, b in art._chunks(texture):
        block = texture[a:b]
        if tag == "TEXTURE":
            (ident,) = struct.unpack_from("<I", block, 20)
            for i, frame in enumerate(additions.get(ident, ())):
                parts.append(
                    art._identify(frame, shifted(ident) - len(additions[ident]) + i)
                )
            block = art._identify(replacements.get(ident, block), shifted(ident))
        parts.append(block)
    index = art._chunk(
        "ANNO",
        art._chunk(
            "ACCESS",
            b"".join(
                f"{name},{shifted(ident)}\0".encode("ascii") for name, ident in entries
            ),
        ),
    )
    texture = art._chunk("ANNO", b"".join(parts))
    result = art._frames(texture)
    check(
        len(result) == len(frames) + sum(map(len, additions.values()))
        and all(
            art._identify(result[shifted(i)], i) == original
            for i, original in frames.items()
            if i not in replacements
        ),
        "Displaced stock icon",
    )
    return index, texture
