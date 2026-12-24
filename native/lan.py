"""Wire PlusLan into the English Steam selector and its local UDP transport."""

import struct
from pe import PE, append_section, finished

MENU = {
    "AnnoMenuLanServer": (0x50330, 0x5017C, 0x5025E),
    "AnnoMenuLanClient": (0x50490, 0x5010C, 0x50249),
    "PlusWorldSettings": (0x50560, 0x50095, 0x50234),
    "PlusBack": (0x44BD0, 0x50012, 0x5021F),
}
METHODS = (*MENU, "PlusSelector", "PlusSocket", "PlusHost", "PlusJoin")


def frame(data):
    engine = PE(data)
    original = engine.read(*engine.directory(1))
    if len(original) % 20 or original[-20:] != bytes(20):
        raise ValueError("Invalid Frame imports")
    block = bytearray(original + bytes(20))
    start = engine.image_size

    def add(part, alignment=2):
        block.extend(bytes(-len(block) % alignment))
        address = start + len(block)
        block.extend(part)
        return address

    dll = add(b"PlusLan.dll\0")
    names = [add(b"\0\0" + name.encode("ascii") + b"\0") for name in METHODS]
    thunks = struct.pack("<" + "Q" * len(names) + "Q", *names, 0)
    lookup = add(thunks, 8)
    addresses = add(thunks, 8)
    slots = {name: addresses + 8 * i for i, name in enumerate(METHODS)}
    struct.pack_into("<5I", block, len(original) - 20, lookup, 0, 0, dll, addresses)
    out = append_section(data, ".pluslan", block, 0xC0000040)
    struct.pack_into("<II", out, engine.optional + 120, start, len(original) + 20)

    def replace(site, before, after):
        if (
            len(before) != len(after)
            or not engine.executable(site, len(before))
            or engine.read(site, len(before)) != before
        ):
            raise ValueError(f"Unknown multiplayer instruction at {site:#x}")
        at = engine.offset(site, len(before))
        out[at : at + len(before)] = after

    def relative(at, prefix, target):
        return prefix + struct.pack("<i", target - at - len(prefix) - 4)

    # The History Edition hides the legacy selector behind its matchmaking
    # surface. LAN uses the selector's own widget tree and redraw loop.
    replace(
        0x4FCF0,
        bytes.fromhex("c605317f070001"),
        relative(0x4FCF0, b"\xff\x25", slots["PlusSelector"]) + b"\x90",
    )
    for name, (method, first, second) in MENU.items():
        for prefix, site in ((b"\x48", first), (b"\x4c", second)):
            replace(
                site,
                relative(site, prefix + b"\x8d\x05", method),
                relative(site, prefix + b"\x8b\x05", slots[name]),
            )
    for site in (0x4ADD7, 0x54993):
        replace(
            site,
            bytes.fromhex("ff90b8000000"),
            relative(site, b"\xff\x15", slots["PlusHost"]),
        )
    for site in (0x494CE, 0x4AE97, 0x549BB, 0x54A68):
        before = relative(site, bytes.fromhex("488d15"), 0xC5048) + bytes.fromhex(
            "ff5030"
        )
        replace(
            site, before, relative(site, b"\xff\x15", slots["PlusJoin"]) + b"\x90" * 4
        )
    replace(
        0x705D7,
        bytes.fromhex("ff15e3e00200"),
        relative(0x705D7, b"\xff\x15", slots["PlusSocket"]),
    )
    # recvfrom provides only sockaddr_in. After matching the registered
    # address and port, fill the seat from the local roster for the game.
    replace(0x73D16, bytes.fromhex("394c24447415"), bytes.fromhex("894c2444eb15"))
    for site in (0x7062E, 0x7157F, 0x7273E):
        replace(site, struct.pack("<BI", 0xB9, 61503), struct.pack("<BI", 0xB9, 41503))
    if PE(out).function_table() != engine.function_table():
        raise ValueError("Frame exception metadata changed")
    return finished(out)
