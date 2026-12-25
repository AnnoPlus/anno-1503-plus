"""Build the combined Plus delta from a checked local Steam installation."""

import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import bsdiff4
import market
import pe as images
import production_art

STEAM = "6429fc8656ff03940217994b2512be62f1e3f62f22aec8bf7afff365bff61568"
ENGLISH = "Languages/Eng/Texte.dat"
HERE = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def once(source, old, new):
    require(source.count(old) == 1, "House view source changed")
    return source.replace(old, new)


def compile_native(src, zig):
    require(
        subprocess.check_output([zig, "version"]).strip() == b"0.16.0", "Use Zig 0.16.0"
    )
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)
        (path / "plus.c").write_text(src)
        subprocess.run(
            [
                zig,
                "cc",
                "-target",
                "x86_64-windows-gnu",
                "-std=c11",
                "-shared",
                "-nostdlib",
                "-O2",
                "-g0",
                "-fno-builtin",
                "-funwind-tables",
                "-fno-strict-aliasing",
                "-I",
                HERE,
                "-fno-stack-protector",
                "-Wall",
                "-Wextra",
                "-Werror",
                "plus.c",
                "-o",
                "plus.dll",
            ],
            cwd=path,
            check=True,
        )
        payload = (path / "plus.dll").read_bytes()
    pe = images.PE(payload)
    require(pe.directory(1) == pe.directory(13) == (0, 0), "Unexpected imports")
    return payload


def house_display(old, zig):
    src = (HERE / "view.c").read_text()
    home = 0xB1758
    hooks = {
        0xE0: ("food_set_house", 0x804A0),
        0xF0: ("food_layout", 0x80BE0),
        0x128: ("food_create", 0x80EE0),
        0x140: ("food_tick", 0x80460),
        0x148: ("food_update", 0x80490),
    }
    for slot, method, name in (
        (0x128, 0x36670, "bill_create"),
        (0xF0, 0x36210, "bill_layout"),
        (0x140, 0x35E10, "bill_select"),
    ):
        hooks[0xA9120 + slot - home] = (name, method)
    hooks[0xC8] = ("house_mouse", 0x42D90)
    # The six-item market has its own layout and refresh callbacks. It
    # bypasses the production views even though it shares their job slot.
    for slot, method, name in (
        (0xC8, 0x52E50, "stand_mouse"),
        (0xF0, 0x4A910, "stand_layout"),
        (0x128, 0x4AA20, "stand_create"),
        (0xE0, 0x54300, "stand_select"),
        (0x120, 0x54440, "stand_tick"),
        (0x148, 0x4AB90, "stand_update"),
    ):
        hooks[0xA6B20 + slot - home] = (name, method)
    for slot, method, name in (
        (0xC8, 0x77400, "hall_mouse"),
        (0x128, 0x77560, "hall_create"),
        (0xE0, 0x772C0, "hall_select"),
        (0x148, 0x77170, "hall_update"),
    ):
        hooks[0xAFEF8 + slot - home] = (name, method)
    hooks[0xAB6F0 + 0x128 - home] = ("empty_create", 0x1530)
    hooks[0xAB6F0 + 0xF0 - home] = ("empty_layout", 0x4AF20)
    hooks[0xA9E50 + 0x128 - home] = ("info_create", 0x3DF90)
    hooks[0xA9E50 + 0xF0 - home] = ("info_layout", 0x3DC30)
    hooks[0xA9C90 + 0x128 - home] = ("sidebar_create", 0x3B860)
    hooks[0xA9C90 + 0xF0 - home] = ("sidebar_layout", 0x3B400)
    # Vtable, select, create, update and first free child. Populate
    # immediately on selection, even with no simulation ticks between clicks.
    for table, select, tick, create, update, first, draw in (
        (0xAD5E0, 0x56030, 0x56080, 0x5E870, 0x56100, 13, "show_tavern"),
        (0xAC6B8, 0x528C0, 0x52A00, 0x53370, 0x52A80, 10, "show_rates"),
        (0xAC918, 0x54300, 0x54440, 0x54EF0, 0x544C0, 15, "show_rates"),
        (0xACAE0, 0x56030, 0x56080, 0x56990, 0x56100, 11, "show_rates"),
        (0xACCB0, 0x57790, 0x577E0, 0x58520, 0x57860, 14, "show_rates"),
        (0xACE48, 0x592B0, 0x59300, 0x59E90, 0x59380, 13, "show_rates"),
        (0xAD040, 0x5AD90, 0x5ADE0, 0x5BCE0, 0x5AE60, 16, "show_rates"),
    ):
        if draw == "show_rates":
            panel = f"production_{table:x}_backdrop"
            hooks[table + 0xB0 - home] = (panel, 0x532B0)
            src += f"""
EXPORT iptr {panel}(void *v, uptr a, uptr b, uptr c) {{
    (void)a; (void)b; (void)c;
    if ({first}==10 || {first}==15) {{
        void *job=ptr(v,0x7f8);
        void *def=job ? (void *)call(job,0xf0,0,0,0):0;
        u32 id=def?control(def,0x88,0):0;
        if (id!=820 && id!=827)
            return ((Method)((uptr)ptr(v,0)-{table}+0x532b0))(v,a,b,c);
    }}
    return workshop_panel(v, (uptr)ptr(v, 0) - {table});
}}
"""
        # A queued position check dereferences the old job even before
        # the update callback. Suppress it between worlds.
        check = f"production_{table:x}_120"
        hooks[table + 0x120 - home] = (check, tick)
        src += f"""
EXPORT iptr {check}(void *v, uptr a, uptr b, uptr c) {{
    if (!ptr(v, 0x7f8)) return 0;
    return ((Method)((uptr)ptr(v, 0) - {table} + {tick}))(v, a, b, c);
}}
"""
        for slot, method in ((0xE0, select), (0x128, create), (0x148, update)):
            symbol = f"production_{table:x}_{slot:x}"
            hooks[table + slot - home] = (symbol, method)
            # The engine also broadcasts world changes through the select
            # slot, when the old job may already have been destroyed.
            guard = ""
            restore = ""
            if slot == 0xE0:
                guard = " && building"
                restore = "int building = select_building(v, (void*)a);"
            elif slot == 0x148:
                restore = "if (!ptr(v, 0x7f8)) return 0;"
            src += f"""
EXPORT iptr {symbol}(void *v, uptr a, uptr b, uptr c) {{
    uptr base = (uptr)ptr(v, 0) - {table};
    {restore}
    iptr result = ((Method)(base + {method}))(v, a, b, c);
    if ((int)result >= 0{guard})
        {"add_panel" if slot == 0x128 else draw}(v, {first});
    return result;
}}
"""
    # Keep stock satisfaction, unlocks and tooltips on the remaining needs.
    image, methods, _ = images.compose(
        old,
        compile_native(src, zig),
        ".panels",
        {home + k: v for k, v in hooks.items()},
    )
    pe = images.PE(image)
    result = bytearray(image)
    # The native goods loop visits every record in order. Filter before
    # allocating a cell, so no hidden food button can receive mouse events.
    # R13 = tier definition, R15 = current need, R14 = record index.
    at, end = 0x80732, 0x80767
    require(
        pe.read(at, end - at)
        == bytes.fromhex(
            "8b8db8000000 4d8d7d64 4533f6 90 410fb61f 4863c3 486bf01a "
            "4903b518010000 0fb64602 0fa3c1 0f836d010000 488b4c2440 448bc2"
        ),
        "Unexpected house goods loop",
    )
    code = bytearray.fromhex("4d8d7d64 4533f6")
    loop = at + len(code)
    code += bytes.fromhex("410fb61f 498bcd 8bd3 448b85b8000000")
    code += b"\xe8" + struct.pack("<i", methods["house_need"] - at - len(code) - 5)
    code += bytes.fromhex("488bf0 4885c0 0f84")
    code += struct.pack("<i", 0x808CC - at - len(code) - 4)
    # Restore the native list and the number of cells already in use.
    code += bytes.fromhex("488b4c2440 448b85c0000000")
    require(len(code) <= end - at, "House loop size")
    pos = pe.offset(at, end - at)
    result[pos : pos + end - at] = code.ljust(end - at, b"\x90")
    require(pe.read(0x808D8, 6) == bytes.fromhex("0f8c62feffff"), "House loop changed")
    struct.pack_into("<i", result, pe.offset(0x808DA, 4), loop - 0x808DE)
    require(pe.read(0xB1720, 16) == b"WOHNHAUS_PLATTE\0", "House backdrop changed")
    struct.pack_into("16s", result, pe.offset(0xB1720, 16), b"PLUS_HOME")
    # EBX holds the selected product, RAX the native or extended quote.
    # Return the signed active slot and keep the original editor dispatch.
    for site, name, middle in (
        (0x268DA, "quote_sell", "e44f0a000fb7480c"),
        (0x2873A, "quote_buy", "84310a000fb74804"),
    ):
        old = bytes.fromhex("440fbe86140800008b15" + middle + "66894c2424488bce")
        require(pe.read(site, len(old)) == old, "Port order form changed")
        code = bytes.fromhex("4889f1 89da 4989c0 4c8d4c2420 e8")
        code += struct.pack("<i", methods[name] - site - len(code) - 4)
        code += bytes.fromhex("4189c0 89da 4889f1")
        require(len(code) == len(old), "Port price branch size")
        pos = pe.offset(site, len(code))
        result[pos : pos + len(code)] = code
    # Four department tabs use a byte owned by this stand view only.
    require(pe.read(0x20E4F, 5) == bytes.fromhex("b910080000"), "Stand allocation")
    struct.pack_into("<I", result, pe.offset(0x20E50, 4), 0x818)
    # The market page selection belongs to this view, never to the town.
    require(pe.read(0x20EDA, 5) == bytes.fromhex("b908080000"), "Hall allocation")
    struct.pack_into("<I", result, pe.offset(0x20EDB, 4), 0x810)
    struct.pack_into("<I", result, pe.optional + 64, images.checksum(bytes(result)))
    return bytes(result)


def economy(world, zig):
    import pefile

    home = 0xF9EE8
    hooks = {0x150: ("order", 0x88A60), 0x1B0: ("choose", 0x88B10)}
    hooks[0x188] = ("home_receipt", 0x88AA0)
    hooks[0xF8B60 + 0x150 - home] = ("stand_available", 0x76AF0)
    hooks[0xF8B60 + 0x160 - home] = ("stand_sale", 0x81000)
    for slot, method in {
        0x100: ("read_counter", 0x811B0),
        0x108: ("write_counter", 0x81280),
        0x1C0: ("can_set_offer", 0x6BA0),
        0x1C8: ("set_offer", 0x6BA0),
    }.items():
        hooks[0xF8B60 + slot - home] = method
    for table in (0xF7A40, 0xFC2A0):
        hooks[table + 0x1C0 - home] = ("can_set_port", 0x6BA0)
        hooks[table + 0x1C8 - home] = ("set_port", 0x6BA0)
    hooks[0xF97C8 + 0x1C0 - home] = ("can_launch", 0x87380)
    hooks[0xF97C8 + 0x1C8 - home] = ("commission", 0x874F0)
    hooks[0x1C0] = ("can_promote", 0x6BA0)
    hooks[0x1C8] = ("promote", 0x6BA0)
    for slot, method in {
        0x100: ("cargo_amount", 0xB4F20),
        0x108: ("cargo_receive", 0xB4F30),
        0x110: ("cargo_send", 0xB4F80),
        0x120: ("trade_set", 0xB50C0),
        0x128: ("trade_get", 0xB5000),
        0x148: ("preview_site", 0xA99D0),
        0x170: ("clear_site", 0xAC490),
    }.items():
        hooks[0xFC678 + slot - home] = method
    hooks[0xF8428 + 0x150 - home] = ("workshop_available", 0x77460)
    hooks[0xF8428 + 0x170 - home] = ("workshop_reserve", 0x77930)
    hooks[0xF8428 + 0x120 - home] = ("farm_tick", 0x7F580)
    hooks[0xF6DF8 + 0x150 - home] = ("workshop_available", 0x77460)
    hooks[0xF6DF8 + 0x170 - home] = ("workshop_reserve", 0x77930)
    hooks[0xF6DF8 + 0x120 - home] = ("workshop_tick", 0x774B0)
    for slot, method in {
        0x120: ("tavern_tick", 0x878B0),
        0x150: ("tavern_stock", 0x878A0),
        0x160: ("tavern_serve", 0x879E0),
        0x180: ("tavern_input", 0x878A0),
        0x188: ("tavern_deliver", 0x879D0),
        0x1B0: ("tavern_source", 0x84110),
    }.items():
        hooks[0xF9A28 + slot - home] = method
    hooks[0xF6DF8 + 0x188 - home] = ("workshop_deliver", 0x778B0)
    hooks[0xF6DF8 + 0x1B0 - home] = ("workshop_source", 0x84110)
    hooks[0xEE000 + 0xF0 - home] = ("voyage_tick", 0x1C5D0)
    payload = compile_native((HERE / "economy.c").read_text(), zig)
    symbols = {
        e.name.decode(): e.address
        for e in pefile.PE(data=payload).DIRECTORY_ENTRY_EXPORT.symbols
    }
    require(
        set(symbols)
        == {
            "plus_growth",
            "plus_permit",
            "tavern_tick",
            "tavern_stock",
            "tavern_serve",
            "tavern_input",
            "tavern_source",
            "tavern_deliver",
            "tavern_save",
            "tavern_load",
            "snapshot",
            "gather",
            "collect_load",
            "workshop_source",
            "workshop_deliver",
            "progression",
            "can_promote",
            "promote",
            "auto_promote",
            "choose",
            "order",
            "household_tick",
            "growth_tick",
            "home_receipt",
            "retail_selection",
            "stand_available",
            "stand_sale",
            "can_set_port",
            "set_port",
            "can_set_offer",
            "set_offer",
            "read_counter",
            "write_counter",
            "city_tick",
            "farm_pickup",
            "workshop_tick",
            "workshop_available",
            "workshop_reserve",
            "cart_good",
            "cart_priority",
            "cart_stops",
            "load_coop",
            "save_phase",
            "save_workshop",
            "workshop_batch",
            "farm_tick",
            "load_farm",
            "save_farm",
            "city_init",
            "save_local",
            "load_local",
            "load_fraction",
            "load_cargo",
            "load_route",
            "import_target",
            "export_limit",
            "load_export",
            "can_launch",
            "commission",
            "trade_set",
            "trade_get",
            "load_order",
            "clear_order",
            "cache_sell",
            "cache_buy",
            "cargo_amount",
            "cargo_receive",
            "cargo_send",
            "preview_site",
            "clear_site",
            "masonry_payment",
            "road_interval",
            "voyage_tick",
            "fleet_init",
            "fleet_read",
            "fleet_write",
            "broadside",
            "careen",
            "route_transfer",
        },
        "Unexpected simulation exports",
    )
    composed, functions, score = images.compose(
        world, payload, ".diet", {home + k: v for k, v in hooks.items()}, 160
    )
    pe = images.PE(composed)
    data = bytearray(composed)
    # Replace only the withdrawal slot of verified single-output producers.
    # Preserve the loader's DIR64 entries and both original routines.
    relocations = images.relocation_entries(pe)
    for table in (0xF6DF8, 0xF8428):
        take = 0x77900 if table == 0xF6DF8 else 0x7F940
        for slot, target in [(0xF0, 0xAE30), (0x148, 0x76AE0), (0x158, take)]:
            require(
                table + slot in relocations
                and pe.read(table + slot, 8)
                == struct.pack("<Q", pe.image_base + target),
                "Unknown producer slot",
            )
        struct.pack_into(
            "<Q",
            data,
            pe.offset(table + 0x158, 8),
            pe.image_base + functions["farm_pickup"],
        )

    def branch(addr, target, opcode=0xE9):
        return bytes([opcode]) + struct.pack("<i", target - addr - 5)

    def replace(start, end, code):
        size = end - start
        offset = pe.offset(start, size)
        require(len(code) <= size and pe.executable(start, size), "Invalid World site")
        data[offset : offset + size] = code.ljust(size, b"\x90")

    import cargo

    # Double-click compares the first product on the selected definition
    # and on each town candidate. Several Plus counters share a
    # planner product. Supply display-only group keys at both reads.
    for site in (0x96F55, 0x96FDC):
        require(pe.read(site, 7) == bytes.fromhex("41ff9060010000"), "Retail selection")
        replace(site, site + 7, branch(site, functions["retail_selection"], 0xE8))
    require(pe.read(0x96FE6, 3) == bytes.fromhex("83f80e"), "Retail group bound")
    replace(0x96FE6, 0x96FE9, bytes.fromhex("83f813"))
    require(pe.read(0x973DA, 5) == bytes.fromhex("b818000000"), "Retail radius")

    # Land movement has a native float time budget in XMM6. The frame
    # already reserves the Win64 call area and saves XMM6/XMM7. Restore
    # the zero-speed branch after converting the original unsigned delta.
    require(
        pe.read(0xAC46, 25).hex() == "0f2e795c660f6ef00f5bf6f30f593553510f000f8429010000"
        and pe.read(0xFFDAC, 4) == struct.pack("<f", .2),
        "Unknown land movement",
    )
    replace(0xAC46, 0xAC5F, bytes.fromhex("89c2")
            + branch(0xAC48, functions["road_interval"], 0xE8)
            + bytes.fromhex("0f28f0 0f2e7b5c 0f84") + struct.pack("<i", 0xAD88 - 0xAC5A))

    # SCHIFF padding, the once-per-volley target check and each native 5% repair.
    for site, old, name, stop in (
        (0x1E1ED, "4088b7b8020000", "fleet_init", None),
        (0x1C7B5, "888196020000", "fleet_read", None),
        (0x1C97A, "8b8790020000", "fleet_write", None),
        (0x1B31F, "4c8bad581c000066660f1f840000000000", "broadside", 0x1B681),
        (0x1BFFF, "488bcb660193c0000000488b13ff9248010000", "careen", 0x1C0CD),
    ):
        size = len(bytes.fromhex(old))
        require(pe.read(site, size).hex() == old, "Unknown fleet site " + name)
        code = b""
        if name == "careen":
            code = bytes.fromhex("488bcb")
        code += branch(site + len(code), functions[name], 0xE8)
        if stop:
            code += b"\x85\xc0\x0f\x84" + struct.pack("<i", stop - site - len(code) - 8)
        replace(site, site + size, code)

    # ANBAU only serializes the 13 original named crops. Register the
    # Plus plots alongside the common crops when any non-polar island
    # loads. The existing climate and per-tile soil checks still apply.
    from farms import CROPS

    common = 0xF009
    crop_bits = sum(1 << (good - 56) for good in CROPS)
    require(
        pe.read(0x4BDCE, 10) == bytes.fromhex("c7863401000009f00000"),
        "Unknown island fertility initialization",
    )
    replace(0x4BDD4, 0x4BDD8, struct.pack("<I", common | crop_bits))
    # Use the tavern's existing ten-byte stream. Save R9 across the call
    # (both stream implementations need the original bytes-written pointer).
    for at, old_code, before, symbol, after in (
        (0xA6FDE, "33c04889463048894638894e28", "48894e2848894e3048894e38", None, ""),
        (
            0x87AB4,
            "0fb7442432668947280fb74424386689472a",
            "4889f9488d542430",
            "tavern_load",
            "",
        ),
        (
            0x87B34,
            "33c04c8bd2488944243041b80a0000000fb7412866894424320fb7412a",
            "4889542440488d542430",
            "snapshot",
            "488b5424404c8bd241b80a000000",
        ),
        (0x87B58, "6689442438", "4c8b4c2428", None, ""),
        (0x8A5D5, "ff9358010000", "", "gather", ""),
    ):
        expected = bytes.fromhex(old_code)
        require(pe.read(at, len(expected)) == expected, f"Unknown porter code {at:#x}")
        code = bytes.fromhex(before)
        if symbol:
            code += branch(at + len(code), functions[symbol], 0xE8)
        replace(at, at + len(expected), code + bytes.fromhex(after))
    # Native six sale flags occupy +28..2d. The last two bytes before
    # the linked pointer are a separate off-mask for the ten new buttons.
    require(
        pe.read(0xA6F29, 10) == bytes.fromhex("48b8" + "01" * 8),
        "Unexpected stand constructor",
    )
    require(pe.read(0xA6F33, 4) == bytes.fromhex("66894628"), "Stand switch initialization")
    # The stock AX write initializes only two flags. Store all eight
    # bytes so newly allocated stands never inherit a previous off-mask.
    replace(0xA6F31, 0xA6F34, bytes.fromhex("000048"))
    cargo.transfers(pe, replace, branch, functions)
    # Register road-facing endpoints for this one search only. The stock
    # virtual method still supplies worker entrances for all other journeys.
    require(pe.read(0x90580, 21).hex() == "488b0b4d8bce4533c0498bd5488b01ff90f8010000",
            "Unknown freight endpoint registration")
    replace(0x9058F, 0x90595, branch(0x9058F, functions["cart_stops"], 0xE8))
    # The first scan builds a list of producers with a tonne ready.
    # It must resolve the same good as the later path scoring callback.
    require(
        pe.read(0x90355, 14) == bytes.fromhex("498b0633d2498bceff9060010000"),
        "Unknown cart candidate filter",
    )
    code = bytes.fromhex("498bce488bd7")  # definition, producer
    code += branch(0x90355 + len(code), functions["cart_good"], 0xE8)
    replace(0x90355, 0x90363, code)
    # Use the city's amount method for the cart scan. An inline 56-item
    # array lookup here would interpret extended IDs as unrelated data.
    require(
        pe.read(0x8FF3E, 46)
        == bytes.fromhex(
            "498b0733d2498bcfff90600100008be8488b06483bc30f8584030000"
            "488d146d000000004803d58b849678040000"
        ),
        "Unknown cart scorer",
    )
    code = bytes.fromhex("498bcf498bd6")  # definition, producer
    code += branch(0x8FF3E + len(code), functions["cart_good"], 0xE8)
    code += bytes.fromhex("8be88bd0488bce488b06ff9000010000")
    replace(0x8FF3E, 0x8FF6C, code)
    # Both output slots use the extended stock reader. Preserve the native
    # quantity guards and hand the winning source to the usual cart order.
    require(pe.read(0x90035, 35) == bytes.fromhex(
        "488b06483bc30f85bd020000488d146d000000004803d58b849678040000e9d2000000"
    ), "Unknown secondary cart reader")
    replace(0x90035, 0x90053, bytes.fromhex("8bd5488bce488b06ff9000010000"))
    for site, end, original, save in (
        (0x8FF75, 0x8FFB7,
         "8d45f783f8100f86d70000008d45ff83f8070f86cb000000498b068bd5498bceff9050010000"
         "498b17498bcf8bd889442470ff92880100008bc88bc3c1e00799f7f9", "89442470"),
        (0x90133, 0x90171,
         "8d45f783f8100f86a00000008d45ff83f8070f8694000000498b068bd5498bceff9050010000"
         "498b17498bcf8bf0ff92880100008bc88bc6c1e00799f7f9", "8bf0"),
    ):
        require(pe.read(site, end - site) == bytes.fromhex(original), "Unknown cart priority")
        # Save town stock, query the producer's unreserved quantity, then
        # call cart_priority(definition, good, stock, quantity).
        code = bytes.fromhex("89442470498b068bd5498bceff9050010000448b442470" + save
                             + "4189c1498bcf8bd5")
        code += branch(site + len(code), functions["cart_priority"], 0xE8)
        replace(site, end, code)
    require(
        pe.read(0x77BF8, 5) == bytes.fromhex("0fb7442432"), "Unknown workshop reader"
    )
    replace(0x77BF8, 0x77BFD, branch(0x77BF8, functions["load_coop"], 0xE8))
    # The first byte of the ten-byte workshop record stores the production
    # phase, or the coop's efficiency history. Clear it on creation.
    for site, original_hex, code in (
        (0xA6A5E, "894e30c6463401", bytes.fromhex("48894e30fe4634")),
        (
            0x77CB4,
            "0fb741284c8bd2668944243241b80a0000000fb7412c66894424340fb7412e66894424360fb7413066894424380fb64134",
            bytes.fromhex("4889542440488d542430")
            + branch(0x77CBE, functions["save_phase"], 0xE8)
            + bytes.fromhex("488b5424404c8bd241b80a0000004c8b4c2428"),
        ),
        (0x77CEC, "88442431", b""),
        (0x77CF8, "c644243000", b""),
    ):
        expected = bytes.fromhex(original_hex)
        require(pe.read(site, len(expected)) == expected, "Unknown workshop record")
        replace(site, site + len(expected), code)
    old = bytes.fromhex(
        "488b4b2033d2400fb6ff488b01ff90c80100000fafc79983e27f03c2488bd5c1f807"
        "6601432866c1e0036601433085ed7e294c8d4424684c2bc3488d4b2c0f1f00410fb7"
        "4408d4488d49020fafc7c1e807662941fe4883ea0175e6"
    )
    require(pe.read(0x7765F, len(old)) == old, "Unknown workshop step")
    code = bytes.fromhex("488bcb8bd54c8d442468")  # job, ingredient count, costs
    code += branch(0x7765F + len(code), functions["workshop_batch"], 0xE8)
    code += branch(0x7765F + len(code), 0x776BA)
    replace(0x7765F, 0x776BA, code)
    # Plantations have a single raw input. Preserve the second input
    # word in the production record and clear the padding on construction.
    for site, old_bytes, symbol in (
        (0x7FA58, "0fb7442432", "load_farm"),
        (0x7FB14, "0fb741286689442432", "save_farm"),
    ):
        old_code = bytes.fromhex(old_bytes)
        require(pe.read(site, len(old_code)) == old_code, "Unknown farm record")
        replace(site, site + len(old_code), branch(site, functions[symbol], 0xE8))
    require(
        pe.read(0x7FE9D, 19) == bytes.fromhex("48895128c6413201c641128c66895130488bc1"),
        "Unknown farm constructor",
    )
    replace(0x7FE9D, 0x7FEB0, bytes.fromhex("4889512848895130c6413201c641128c488bc1"))
    # Only the paid construction path passes this loop initializer.
    # Scenario setup, free placements and save restoration bypass it.
    require(
        pe.read(0xAA01D, 5) == bytes.fromhex("bb29000000"),
        "Unexpected construction payment",
    )
    replace(0xAA01D, 0xAA022, branch(0xAA01D, functions["masonry_payment"], 0xE8))
    # Extend the city, never the native 56-element warehouse table.
    for site, opcode in [(0x5CCEF, 0xB9), (0xB85E9, 0xBA), (0xE7379, 0xBA)]:
        require(
            pe.read(site, 5) == struct.pack("<BI", opcode, 0x3260), "City size changed"
        )
        replace(site, site + 5, struct.pack("<BI", opcode, 0xF3B0))
    for site, code, name in [
        (0xB894E, "33f648897760", "city_init"),
        (0xB70BF, "48894c2450", "save_local"),
        (0xB619C, "0fb7442478", "load_local"),
        (0xB61B7, "488d0c4089948e78040000", "load_fraction"),
    ]:
        original = bytes.fromhex(code)
        require(pe.read(site, len(original)) == original, "City storage site changed")
        replace(site, site + len(original), branch(site, functions[name], 0xE8))

    require(
        pe.read(0x888A3, 5) == branch(0x888A3, 0x881B0, 0xE8),
        "Unexpected automatic promotion check",
    )
    replace(0x888A3, 0x888A8, branch(0x888A3, functions["auto_promote"], 0xE8))
    # The tick owns the simulation clock and unlock mask. The other
    # callers use the ordinary two-argument growth method.
    require(
        pe.read(0x887CB, 5) == branch(0x887CB, 0x88380, 0xE8), "Growth site changed"
    )
    growth = bytes.fromhex("4589f8 8b542440")
    replace(0x887CB, 0x887D0, branch(0x887CB, score, 0xE8))
    replace(score, score + 16, growth + branch(score + 7, functions["growth_tick"]))
    for address, method in [(0x881B0, "plus_permit"), (0x88380, "plus_growth")]:
        replace(address, address + 5, branch(address, functions[method]))
    # Household tick passes the simulation's actual unlock mask. The
    # surrounding worker dispatch, growth and service checks remain native.
    tick = bytes.fromhex("4889d9 8b542438")
    tick += branch(
        0x88641 + len(tick), functions["household_tick"], 0xE8
    ) + bytes.fromhex("89c7")
    tick += branch(0x88641 + len(tick), 0x886C7)
    replace(0x88641, 0x886C7, tick)
    require(
        pe.read(0xAD3DF, 14) == bytes.fromhex("4533db4c8d0c6d040000004c8bc0")
        and pe.read(0xAD653, 7) == bytes.fromhex("488b7b284103c2"),
        "Unexpected city tick loop",
    )
    city_code = (
        bytes.fromhex("4889d9 4889c2 4189e8 4189f9")
        + branch(0xAD3EB, functions["city_tick"], 0xE8)
        + bytes.fromhex("488b7b28")
        + branch(0xAD3F4, 0xAD65A)
    )
    replace(0xAD3DF, 0xAD65A, city_code)
    # The constructor clears the 16 need words, leaving four padding bytes.
    # Initialize those too, without growing the 0x78-byte object.
    replace(0xA69E2, 0xA69F4, bytes.fromhex("33c0 0f57c0 0f114654 0f114664 894674"))
    # Bytes 4..7 of the eight-byte house header are zero in stock saves.
    # Preserve the preparation timers there, without changing record lengths.
    # The leaf continuations occupy the reserved space after the simulation code.
    for site, size, offset, extra in [
        (0x896BD, 7, 16, "448b5674 44895534"),  # RSI = home, RBP+30 = header
        (0x892CD, 6, 48, "8b4534 894774"),  # RDI = home
        # Starting rations occupy the first food field. They feed the
        # home but cannot satisfy protein until real fish is delivered.
        (0x891E2, 8, 80, "814d74 00000040"),
        # Receipt has R10D = good and RCX = house before indexing.
        (0x88AC7, 7, 112, "4183fa1a 7507 816174 ffffffbf"),
    ]:
        address = score + offset
        code = bytes.fromhex(extra) + pe.read(site, size)
        code += branch(address + len(code), site + size)
        replace(address, address + len(code), code)
        replace(site, site + size, branch(site, address))
    struct.pack_into("<I", data, pe.optional + 64, images.checksum(bytes(data)))
    require(
        images.PE(bytes(data)).function_table() == pe.function_table(),
        "World unwind table changed",
    )
    return bytes(data)


def planner(name, data):
    import merchants
    import struct

    classic = name == "CompLogicClassic.dll"
    site = 0x558D7 if classic else 0x58377
    pe = images.PE(data)
    expected = bytes.fromhex("410fb6043f0fb74c87660fafd1660f6ec20f5bc0f30f58f048")
    require(pe.read(site, len(expected)) == expected, "AI tier loop changed")
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(
            ["as", "--64", "-o", "plan.o", HERE / "ai.S"], cwd=work, check=True
        )
        subprocess.run(
            ["objcopy", "-O", "binary", "-j", ".text", "plan.o", "plan"],
            cwd=work,
            check=True,
        )
        code = (Path(work) / "plan").read_bytes()

    block = bytearray(code)
    for marker, dest in [(0x11223344, site + 10), (0x55667711, site + 24)]:
        key = struct.pack("<I", marker)
        require(block.count(key) == 1, "Unknown AI continuation")
        at = block.index(key)
        struct.pack_into("<i", block, at, dest - pe.image_size - at - 4)
    # Guard both consumer-table writes against non-26..40 goods (game, bread, beef, Plus cargo).
    block.extend(bytes(-len(block) % 16))
    guard_rva = pe.image_size + len(block)
    block.extend(bytes.fromhex("83e81a 83f80e 7707 89bc83f0000000 c3"))
    # Mark only the controller's single-site demolition requests. Keep
    # the native fourth argument in R9D. Combat and player orders still
    # call the same city method without this private upper-word tag.
    clear = pe.image_size + len(block)
    block.extend(bytes.fromhex("41baa1500000 49c1e220 458bc9 4d09d1 ffA070010000"))
    result = images.append_section(data, ".demand", block, 0x60000020)
    requests = (
        (0x1604C, 0x317BB, 0x46616, 0x4D31F, 0x4D9FF, 0x4F3EC, 0x4FAAD)
        if classic else
        (0x176EC, 0x32E5B, 0x49096, 0x4FDBF, 0x5049F, 0x51E8C, 0x5254D)
    )
    for request in requests:
        require(pe.read(request, 6) == bytes.fromhex("ff9070010000"), "AI clearance changed")
        off = pe.offset(request, 6)
        result[off:off+6] = b"\xe8" + struct.pack("<i", clear - request - 5) + b"\x90"
    off = pe.offset(site, 10)
    result[off : off + 10] = (
        b"\xe9" + struct.pack("<i", pe.image_size - site - 5)
    ).ljust(10, b"\x90")
    write_sites = (0x39F62, 0x39F9E) if classic else (0x3C952, 0x3C98E)
    expected_write = bytes.fromhex("83c0e6 89bc83f0000000")
    for wsite in write_sites:
        require(pe.read(wsite, 10) == expected_write, f"AI goods write changed at {wsite:#x}")
        woff = pe.offset(wsite, 10)
        result[woff : woff + 10] = (
            b"\xe8" + struct.pack("<i", guard_rva - wsite - 5)
        ).ljust(10, b"\x90")
    return merchants.trade(bytes(result), classic)


def delta(before, after):
    # Interleave the three BSDIFF streams for the Rust bsdiff reader.
    controls, diff, extra = bsdiff4.core.diff(before, after)
    result = bytearray()
    a = b = 0
    for i in range(0, len(controls), 24):
        x, y = struct.unpack_from("<QQ", controls, i)
        result += controls[i : i + 24] + diff[a : a + x] + extra[b : b + y]
        a += x
        b += y
    require(a == len(diff) and b == len(extra), "Incomplete patch")
    return zlib.compress(result, 9)


def prepare(game, zig, stage, frame_builder):
    from anno_formats import catalogue
    import atlas
    import farms
    import fertility
    import staples
    from ships import append_ships
    import chart

    expected = json.loads((HERE / "profile.json").read_text())["files"]
    require(
        sha((game / "Anno1503.exe").read_bytes()) == STEAM, "Unsupported Steam build"
    )
    for name, pin in expected.items():
        require(sha((game / name).read_bytes()) == pin["stock"], "Need stock " + name)
    edits = {}

    def change(name, transform):
        data = (game / name).read_bytes()
        edits[name] = (data, transform(data), None)

    change("AnnoGame.dll", farms.goods_table)
    change("AnnoWelt.dll", lambda data: economy(data, zig))
    change("View.dll", lambda data: farms.view(house_display(data, zig)))
    status = compile_native((HERE / "material_bar.c").read_text(), zig)
    change("AnnoFrame.dll", lambda data: fertility.frame(frame_builder(data), status))
    for name in ("CompLogic.dll", "CompLogicClassic.dll"):
        change(name, lambda data: planner(name, data))
    change("Data/BGruppen.dat", lambda data: farms.prices(staples.groups(data)))
    for name in ("Data/Fenster.dat", "Data/FensterAddOn.dat"):
        change(name, farms.definitions)
    for name in (ENGLISH, "Languages/Texte.dat"):
        change(
            name,
            lambda data: once(
                farms.labels(staples.labels(data)),
                b"LAN server\r\nLAN client\r\nInternet\r\nBack",
                b"Host LAN\r\nJoin LAN\r\nWorld settings\r\nBack",
            ),
        )
    change("Texte.dat", staples.fallback)
    for name in ("Anlagen.dat", "Anlagen.addon", "Anlagen.classic"):
        archive = (game / name).read_bytes()
        a, b = catalogue(archive)
        edits[name] = (archive[a:b], farms.catalogue(archive[a:b]), a)
        del archive
    stone = production_art.sidebar_stone(
        (game / "ToolGfx/fenster.inc").read_bytes(),
        (game / "ToolGfx/fenster.tex").read_bytes(),
    )
    for root in (
        "ToolGfx/fenster",
        "ToolGfx/fenster8",
        "Languages/Eng/ToolGfx/fenster",
    ):
        inc, tex = root + ".inc", root + ".tex"
        a, b = (game / inc).read_bytes(), (game / tex).read_bytes()
        index, texture = atlas.base(a, b)
        new, assets = production_art.add(
            *market.add_plate(*farms.sprites(index, texture)), stone
        )
        edits[inc] = (a, new, None)
        edits[tex] = (b, assets, None)
    stage.mkdir(parents=True, exist_ok=True)
    manifest = {}
    patch = bytearray()
    for name, (before, data, offset) in edits.items():
        print("Building", name, flush=True)
        start = len(patch)
        inserts = []
        if offset is not None:
            archive = bytearray((game / name).read_bytes())
            require(
                name.startswith("Anlagen.") and archive[:4] == b"ANNO",
                "Unexpected archive",
            )
            end = offset + len(before)
            before = bytes(archive[:end])
            from plus_art import illustrate

            data, bands = illustrate(game / name, data)
            prefix = bytearray(archive[:offset] + data)
            suffix = bytearray()
            for size, header, extra in bands:
                require(archive[end : end + 8] == b"TEXTURES", "Unexpected atlas order")
                suffix += header + archive[end + 24 : end + 24 + size] + extra
                end += 24 + size
            require(end == len(archive), "Unexpected atlas tail")
            struct.pack_into("<I", prefix, 12, len(prefix) + len(suffix) - 16)
            patch += delta(before, bytes(prefix))
            delta_end = len(patch)
            for size, header, extra in bands:
                for copy, skip, block in ((0, 24, header), (size, 0, extra)):
                    at = len(patch)
                    patch += zlib.compress(block, 9)
                    inserts.append((copy, skip, at, len(patch)))
            data = prefix + suffix
        else:
            patch += delta(before, data)
            delta_end = len(patch)
        digest = sha(data)
        manifest[name] = {
            "stock": expected[name]["stock"],
            "plus": digest,
            "offset": 0,
            "size": len(before),
            "start": start,
            "end": delta_end,
            **({"inserts": inserts} if inserts else {}),
        }
    append_ships(game, patch, manifest)
    fertility.append(game, patch, manifest, delta)
    chart.append(game, patch, manifest, delta)
    require(expected.keys() == manifest.keys(), "Stock file list mismatch")
    for name, entry in manifest.items():
        require(
            os.getenv("PLUS_UPDATE_PROFILE") == "1"
            or entry["plus"] == expected[name]["plus"],
            "Unexpected Plus " + name,
        )
    (stage / "Plus.patch").write_bytes(patch)
    (HERE / "profile.json").write_text(
        json.dumps({"digest": sha(patch), "files": manifest}, indent=2) + "\n"
    )
    print("Built household, kitchen and warehouse rules for all five tiers.")
