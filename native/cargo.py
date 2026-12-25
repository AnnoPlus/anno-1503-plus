"""Native product catalogue, trade and ship choosers, and simulation commands."""

import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import pairwise

CONSUMER_GOODS = (*range(24, 41), 45, 54, 55)
from pe import checksum
from pe import PE

# IDs 56..75 also name field sprites. Keep trade prices independent
# of the engine's plant names and the 56-row city quote table.
PRODUCTS = (
    ("Onions", 30, "raw"),
    ("Cabbage", 34, "raw"),
    ("Pears", 42, "raw"),
    ("Eggs", 48, "raw"),
    ("Poultry", 65, "raw"),
    ("Tallow", 55, "consumer"),
    ("Smoked meat", 90, "consumer"),
    ("Salted fish", 78, "consumer"),
    ("Dried fruit", 72, "consumer"),
    ("Spiced meat", 120, "consumer"),
    ("Pastries", 105, "consumer"),
    ("Straw", 20, "raw"),
    ("Beer", 68, "consumer"),
    ("Rum", 95, "consumer"),
    ("Planks", 24, "raw"),
    ("Barrels", 48, "raw"),
    ("Candles", 88, "consumer"),
    ("Nails", 52, "raw"),
    ("Paper", 66, "raw"),
    ("Books", 168, "consumer"),
    ("Clay", 12, "construction"),
    ("Quarried stone", 16, "construction"),
    ("Cut stone", 52, "construction"),
    ("Sand", 14, "construction"),
    ("Glass", 66, "construction"),
    ("Furniture", 112, "construction"),
)
NAMES = tuple(row[0] for row in PRODUCTS)
# 76..89 belong to services. ID 90 is empty in the stock service list.
CONSTRUCTION = tuple(range(90, 96))
GOODS = (*range(56, 76), *CONSTRUCTION)
LIMIT = GOODS[-1] + 1
CATEGORIES = dict(zip(GOODS, PRODUCTS, strict=True))
BUILD = (*range(41, 45), *CONSTRUCTION)
PRICES = {7: 32, 8: 40, 54: 45, 55: 95} | {g: CATEGORIES[g][1] for g in GOODS}
RAW = (*range(1, 24), *(g for g in GOODS if CATEGORIES[g][2] == "raw"))
CONSUMER = (*CONSUMER_GOODS, *(g for g in GOODS if CATEGORIES[g][2] == "consumer"))
# The fixed warehouse splits off four materials. The scrollable ship
# list keeps the extra goods together in consecutive rows of four.
MATERIALS = (70, 71, 73, 74, *CONSTRUCTION)
RAW_STOCK = (*range(1, 24), *MATERIALS)
INVENTORY = (*CONSUMER_GOODS, *(g for g in GOODS if g not in MATERIALS))
CELLS = (*CONSUMER_GOODS, *GOODS)


def ship_view(data, workshops, mines):
    pe = PE(data)
    result = bytearray(data)

    def replace(rva, before, after):
        size = len(before)
        if (
            len(after) != size
            or not pe.executable(rva, size)
            or pe.read(rva, size) != before
        ):
            raise ValueError(f"Unknown inventory panel at {rva:#x}")
        at = pe.offset(rva, size)
        result[at : at + size] = after

    # Extend the Plus section, leaving the unwind and relocation
    # tables at their original offsets. The three readers use RIP-relative LEA.
    section = pe.sections[-1]
    if section["name"] != ".panels" or section["raw"] + section["raw_size"] != len(
        data
    ):
        raise ValueError("Unexpected Plus display or original ship list")
    start = (section["virtual"] + 3) & ~3
    table = section["rva"] + start
    # The last two cells are the original empty ship slots.
    cells = struct.pack("<48I", *CELLS, 0, 0)
    # Both automatic routes and the port order dialogs instantiate the same
    # native choosers. Allow one more raw-material row. Advance by
    # ID, returning flags to the existing signed JLE without changing layout.
    if (
        len(set(RAW) - {5, 6}) > 32
        or len(CONSUMER) > 32
        or set(RAW + CONSUMER + BUILD)
        != set(range(1, 45))
        | {
            45,
            54,
            55,
        }
        | set(GOODS)
    ):
        raise ValueError("Check trade page capacity and coverage")
    # The city inventory uses ESI instead of EDI and creates ordinary
    # 50px stock buttons. Its own refresh reads capacity, balance and
    # buy/sell markers through the city's extended virtual methods.
    for group, site, expected, step in [
        (BUILD, 0x38A09, "ffc383fb2d", "0fb61c1883fb5fc3"),
        (RAW, 0x39E9E, "ffc783ff19", "0fb63c3883ff5fc3"),
        (CONSUMER, 0x39677, "ffc783ff28", "0fb63c3883ff5fc3"),
        (INVENTORY, 0x78EDC, "ffc683fe28", "0fb6343083fe5fc3"),
    ]:
        lookup = table + len(cells)
        following = dict(pairwise(group))
        cells += bytes(following.get(g, LIMIT) for g in range(LIMIT))
        advance = table + len(cells)
        cells += b"\x48\x8d\x05" + struct.pack("<i", lookup - advance - 7)
        cells += bytes.fromhex(step)
        replace(
            site,
            bytes.fromhex(expected),
            b"\xe8" + struct.pack("<i", advance - site - 5),
        )
    # Construction tab, shared between route editing and port orders.
    # Select the registered icon by actual product ID instead of ordinal.
    replace(0x387F5, bytes.fromhex("0f840e020000"), b"\x90" * 6)
    # Resolve the selected product using the same triples as the game.
    # Return the address of the caller's property in R8.
    lookup_icon = table + len(cells)
    cells += bytes.fromhex("4c8d15") + struct.pack("<i", 0xCE490 - lookup_icon - 7)
    cells += bytes.fromhex(
        "41b98f000000 45391a 7410 4983c20c 41ffc9 75f2 b8ffffffff eb04"
        "418b4208 4c8d442438 89442440 c3"
    )
    for site, reg, original in (
        (0x389B3, "4189db", "4c8d44243089742438"),
        (0x39621, "4189fb", "4c8d44243089742438"),
        (0x39E66, "4189fb", "4c8d44243089742438"),
        (0x78E0A, "4189f3", "44897c24384c8d442430"),
        (0x7A0ED, "4189f3", "44897424384c8d442430"),
    ):
        before = bytes.fromhex(original)
        into = table + len(cells)
        cells += bytes.fromhex(reg + "e9") + struct.pack("<i", lookup_icon - into - 8)
        replace(
            site,
            before,
            (b"\xe8" + struct.pack("<i", into - site - 5)).ljust(len(before), b"\x90"),
        )
    for site in (0x393D2, 0x78CC2):
        replace(site, struct.pack("<I", 26), struct.pack("<I", CONSUMER_GOODS[0]))
    # Stock raw materials skip two dormant items via the original loop.
    # Our four new materials already have known labels, not plant names.
    lookup = table + len(cells)
    following = dict(pairwise(RAW_STOCK))
    cells += bytes(following.get(g, LIMIT) for g in range(LIMIT))
    advance = table + len(cells)
    cells += b"\x48\x8d\x05" + struct.pack("<i", lookup - advance - 7)
    cells += bytes.fromhex("0fb63430 83fe5f")
    for op, dest in [
        (b"\x0f\x8f", 0x7A1CF),
        (b"\x0f\x82", 0x79F70),
        (b"\xe9", 0x7A00A),
    ]:
        if dest == 0x79F70:
            cells += bytes.fromhex("83fe38")
        cells += op
        cells += struct.pack("<i", dest - (table + len(cells) + 4))
    replace(
        0x7A1C4,
        bytes.fromhex("ffc683fe19"),
        b"\xe9" + struct.pack("<i", advance - 0x7A1C9),
    )
    # The raw inventory now has eight rows at the original 54-pixel pitch.
    # Both the creation and refresh sizes must include the last row.
    for site in (0x79E17, 0x7A208):
        replace(site, struct.pack("<I", 378), struct.pack("<I", 432))
    # Four columns, flush vertical seams, starting at y=59. Keep
    # the last row inside the original 514px panel at 1024x768.
    replace(0x78BC5, struct.pack("<I", 4), bytes(4))
    # The eighth raw-material row shares the panel with the upgrade
    # button at y=532. Use the same 50px row pitch as city inventory.
    replace(0x39B1E, struct.pack("<I", 4), bytes(4))
    replace(0x392EE, struct.pack("<I", 4), bytes(4))
    for site in (0x39ABC, 0x39EDF, 0x3928C, 0x396B8):
        replace(site, struct.pack("<I", 378), struct.pack("<I", 400))
    height = 50 * ((len(INVENTORY) + 3) // 4)
    if 59 + height > 514 or len(set(INVENTORY)) != len(INVENTORY):
        raise ValueError("Check city inventory size and product IDs")
    for site in (0x78B77, 0x78F20):
        replace(site, struct.pack("<I", 378), struct.pack("<I", height))
    # The curated list has no empty product slots. The retail name
    # check uses the field catalogue for 56..75 instead of the UI names.
    replace(0x78D25, bytes.fromhex("0f84b1010000"), b"\x90" * 6)
    # Both default prices and slider limits fetch a pointer through +0x50.
    # Return a local quote for 56..75, otherwise tail-call the game getter.
    # The four sites only read the buy (+4) or sell (+12) WORD.
    quotes = table + len(cells)
    for g in range(56, LIMIT):
        price = PRICES.get(g, 0)
        cells += struct.pack("<4xH6xH2x", price * 88 // 100, price * 80 // 100)
    getter = table + len(cells)
    cells += bytes.fromhex("8d42c883f828730e c1e004 4c8d05")
    cells += struct.pack("<i", quotes - getter - 18) + bytes.fromhex(
        "4c01c0c3 4c8b0141ff6050"
    )
    for site in [0x268D3, 0x28733, 0x29344, 0x2A124]:
        replace(
            site,
            bytes.fromhex("4c8b0041ff5050"),
            b"\xe8" + struct.pack("<i", getter - site - 5) + b"\x90\x90",
        )
    # The original 24 workshop slots end at the next category. Keep
    # both the layout and availability pass on one complete eight-row grid.
    if len(workshops) != 32:
        raise ValueError("Unexpected workshop grid")
    # View+32afa stores the widget index in each record's second word.
    # Give this grid its own writable data page, separate from code.
    grid = (max(pe.image_size, table + len(cells) + 256) + 4095) & ~4095
    records = b"".join(struct.pack("<II", i, 0) for i in workshops)
    replace(
        0x34BF9, struct.pack("<i", 0xCB600 - 0x34BFD), struct.pack("<i", grid - 0x34BFD)
    )
    for site in (0x34C01, 0x34C28):
        replace(site, struct.pack("<I", 24), struct.pack("<I", len(workshops)))
    # Relocate the pits and mines grid alongside the workshops.
    mine_grid = grid + len(records)
    records += b"".join(struct.pack("<II", i, 0) for i in mines)
    replace(
        0x33C29,
        struct.pack("<i", 0xCB4A0 - 0x33C2D),
        struct.pack("<i", mine_grid - 0x33C2D),
    )
    for site in (0x33C31, 0x33C58):
        replace(site, struct.pack("<I", 20), struct.pack("<I", len(mines)))

    def leaf(site, before, code):
        nonlocal cells
        old = bytes.fromhex(before)
        dest = table + len(cells)
        cells += bytes.fromhex(code) + b"\xc3"
        replace(
            site,
            old,
            (b"\xe8" + struct.pack("<i", dest - site - 5)).ljust(len(old), b"\x90"),
        )

    # Keep English names contiguous in the text archive, but advance the
    # native label pointer past services. Leave their 14 original icons alone.
    leaf(0x98E2D, "ffc64983c608", "ffc6 4983c608 83fe4c 7507 83c60e 4983c670")
    # Weapons use tab three. Beef and the expanded cargo go to the
    # consumer tab and share its scroll helper.
    tabs = table + len(cells)
    cells += bytes.fromhex("418d46d283f8070f87") + struct.pack(
        "<i", 0x62CE6 - tabs - 13
    )
    cells += b"\xe9" + struct.pack("<i", 0x62D4B - tabs - 18)
    replace(
        0x62D42,
        bytes.fromhex("418d46d283f809772d"),
        b"\xe9" + struct.pack("<i", tabs - 0x62D47) + b"\x90" * 4,
    )
    # Pack the 28 additional icons after the stock map, in records 115..142.
    with TemporaryDirectory() as work:
        source = Path(__file__).with_name("icons.S").resolve()
        subprocess.run(["as", "--64", source, "-o", "icons.o"], cwd=work, check=True)
        subprocess.run(
            ["objcopy", "-O", "binary", "-j", ".text", "icons.o", "icons"],
            cwd=work,
            check=True,
        )
        leaf(
            0x98E18,
            "4489648804ffc341ffc444897c880841ffc7893488",
            (Path(work) / "icons").read_bytes().hex(),
        )
    length = start + len(cells)
    raw = section["raw"] + start
    if any(result[raw:]) or table + len(cells) > grid:
        raise ValueError("Ship list does not fit Plus display section")
    result[raw:] = cells
    result += bytes(-len(result) % 512)
    header = pe.optional + pe.unpack("<H", pe.pe + 20)[0] + (len(pe.sections) - 1) * 40
    struct.pack_into("<II", result, header + 8, length, section["rva"])
    struct.pack_into("<I", result, header + 16, len(result) - section["raw"])
    for site, reg in [(0x659BC, "488d05"), (0x65A82, "4c8d3d"), (0x65C98, "4c8d3d")]:

        def lea(target, reg=reg, site=site):
            return bytes.fromhex(reg) + struct.pack("<i", target - site - 7)

        before = bytes.fromhex(
            {
                0x659BC: "488d8100080000",
                0x65A82: "4d63fe4981c7000200004e8d3cbe",
                0x65C98: "4c8db900080000",
            }[site]
        )
        after = lea(table)
        if site == 0x65A82:
            after += bytes.fromhex("4f8d3cb7")
        replace(site, before, after.ljust(len(before), b"\x90"))
    for site, old, new in [
        # No holes remain in the two trade pages. Resolve raw icons by
        # product ID like the consumer page, not by their grid position.
        (0x39435, "0f843c020000", "90" * 6),
        (0x39C65, "0f8433020000", "90" * 6),
        # Rebuild the buy and sell lists when reopening a port.
        (0x28BF5, "7448", "9090"),
        (0x29CE5, "7448", "9090"),
        (0x28C41, "83fe38", "83fe60"),
        (0x29D31, "83fe38", "83fe60"),
        (0x659DE, "4983f810", "4983f82e"),  # search all 46 cells
        (0x65A2A, "4183fe08", "4183fe28"),  # auto-scroll clamp
        (0x65A30, "41be08000000", "41be28000000"),
        (0x66819, "83f808", "83f828"),  # manual scroll limit
        (0x62C91, "18", "16"),
        (0x62CDD, "418d46e683f80e", "418d46e883f810"),
        (0x62D35, "04", "03"),
        (0x98F73, "83fe5a", "83fe59"),
        (0x98E33, "83fe37", "83fe5f"),
        # This contiguous English label group has no unused entries. Map
        # labels by ordinal, independently of field names in the game data.
        (0x98DF5, "7436", "9090"),
    ]:
        replace(site, bytes.fromhex(old), bytes.fromhex(new))
    struct.pack_into(
        "<I",
        result,
        pe.optional + 4,
        pe.unpack("<I", pe.optional + 4)[0] + len(result) - len(data),
    )
    header += 40
    if (
        header + 40 > pe.header_size
        or any(result[header : header + 40])
        or pe.unpack("<II", pe.optional + 32) != (4096, 512)
        or grid % 4096
        or len(result) % 512
        or len(records) > 512
    ):
        raise ValueError("No workshop data page available")
    struct.pack_into(
        "<8sIIII12xI",
        result,
        header,
        b".shops",
        len(records),
        grid,
        512,
        len(result),
        0xC0000040,
    )
    struct.pack_into("<H", result, pe.pe + 6, len(pe.sections) + 1)
    struct.pack_into(
        "<I", result, pe.optional + 8, pe.unpack("<I", pe.optional + 8)[0] + 512
    )
    struct.pack_into("<I", result, pe.optional + 56, grid + 4096)
    result += records.ljust(512, b"\0")
    struct.pack_into("<I", result, pe.optional + 64, checksum(bytes(result)))
    if PE(bytes(result)).read(table, len(cells)) != cells:
        raise ValueError("Ship list placement failed")
    return bytes(result)


def transfers(pe, replace, branch, functions):
    """Use the game's actual command path, including hold choice and ownership."""

    def change(site, original, code):
        old = bytes.fromhex(original)
        if pe.read(site, len(old)) != old:
            raise ValueError(f"Unknown cargo routine at {site:#x}")
        replace(site, site + len(old), code)

    # Automatic stop dispatch, once per hold after subtracting cargo
    # already aboard. Manual transfers use the original command directly.
    for site in (0x8B2A9, 0x8B427):
        change(site, "ff9008020000", branch(site, functions["route_transfer"], 0xE8))

    # The compiler inlined three city operations for the concrete city class.
    # Take the existing virtual path for stock query and withdrawal instead.
    change(0xDE0B7, "0f85ea090000", branch(0xDE0B7, 0xDEAA7))

    # Foreign purchases and sales also inline a stock read. Leave
    # diplomacy, price, cash, reserves and accounting to the native command.
    # R15 is the port, R13 the matched sell order. Bound the available
    # quantity before computing the sale price or touching the hold.
    code = bytes.fromhex("4c89f9 8b542430 458b450c")
    code += branch(0xDE153 + len(code), functions["export_limit"], 0xE8)
    code += bytes.fromhex("89c7")
    change(0xDE153, "498b07483bc70f85750900008b4c2430488d1449418bbc9778040000", code)
    # Native foreign unload, after agreement and bid lookup. R12 is
    # the city and RDI points to the order object. The first eight bytes
    # are its vtable. Keep the existing virtual stock query at DEC13.
    code = bytes.fromhex("4c89e1 488d5708")
    code += branch(0xDE7C0 + len(code), functions["import_target"], 0xE8)
    code += bytes.fromhex("89c3 498b0424")
    code += branch(0xDE7C0 + len(code), 0xDEC13)
    change(0xDE7C0, "8b5f0c498b0424488d0daade0100483bc10f853c040000", code)
    # Charge packaging once on the final, paid load. Compare ship
    # owner R14 to city owner R12 so domestic transfers stay free.
    code = bytes.fromhex("4531c9 4d39e6 410f95c1 4189d8 4489ea 4c89f9")
    code += branch(0xDE44B + len(code), functions["load_export"], 0xE8)
    code += bytes((0xEB, 0xDE493 - (0xDE44B + len(code) + 2)))
    change(0xDE44B, "498b07488d0d23e201004c8b8810010000483bc10f85f6060000", code)

    # Unload only complete tonnes that fit. Preserve the retail game's
    # ceil-to-tonne behavior for 0..55. R13D holds the city's capacity.
    # Reuse the game's virtual query. Stop at zero room, even when
    # a warehouse upgrade has been lost and stock exceeds the new limit.
    change(0xDEBA8, "e978f9ffff", branch(0xDEBA8, 0xDE515))
    code = branch(0xDE510, 0xDEB9C) + bytes.fromhex("4129c5")
    code += b"\x0f\x86" + struct.pack("<i", 0xDDE09 - 0xDE51E)
    code += bytes.fromhex("4183ff38 7307 4181c5ff000000 4181e500ffffff")
    change(
        0xDE510,
        "483bc60f85830600004b8d0c7f418b848c78040000442be84181c5ff0000004181e500ffffff",
        code,
    )

    # WAREN holds a byte ID and whole tonnes. WARETYPE only maps 0..55.
    # Never look up extension IDs past the end of the save's native remap.
    change(
        0x7D44,
        "0fb64c24480fbf144e85d27468",
        branch(0x7D44, functions["load_cargo"], 0xE8) + bytes.fromhex("85d2746c"),
    )

    # A TRADE route action stores the product as a WORD and restores a byte.
    change(0x8B758, "410fb60c46", branch(0x8B758, functions["load_route"], 0xE8))

    # Sell and buy order records use WORD IDs. Keep the old remapping
    # for native goods and never address the 56-entry cache with a Plus ID.
    for site in (0xB633E, 0xB64AA):
        change(site, "4d0fbf3c47", branch(site, functions["load_order"], 0xE8))
    for site in (0xAB083, 0xAB0F9):
        change(
            site,
            "4898488d0c40c6848b83040000ff",
            branch(site, functions["clear_order"], 0xE8),
        )
    for site, op in [(0xB63A9, "8c8e8204000001"), (0xB6513, "a48e82040000fe")]:
        # R12 is the restored ID.
        old = "4b8d0c644488b48e8304000080" + op
        fn = "cache_sell" if site == 0xB63A9 else "cache_buy"
        change(site, old, branch(site, functions[fn], 0xE8))
