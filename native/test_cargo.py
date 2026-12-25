"""Exercise the installed ship command and save reader without changing a save.

uv run --no-project --with unicorn --with capstone python native/test_cargo.py GAME
"""

import hashlib
import json
import struct
import sys
from pathlib import Path

from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_64, Uc
from unicorn.x86_const import (
    UC_X86_REG_EFLAGS,
    UC_X86_REG_R8,
    UC_X86_REG_R9,
    UC_X86_REG_R12,
    UC_X86_REG_R13,
    UC_X86_REG_R14,
    UC_X86_REG_R15,
    UC_X86_REG_RAX,
    UC_X86_REG_RBP,
    UC_X86_REG_RBX,
    UC_X86_REG_RCX,
    UC_X86_REG_RDI,
    UC_X86_REG_RDX,
    UC_X86_REG_RIP,
    UC_X86_REG_RSI,
    UC_X86_REG_RSP,
    UC_X86_REG_XMM2,
    UC_X86_REG_XMM6,
)

game = Path(sys.argv[1])
import cargo
from construction import BILLS, HULLS, MATERIALS
from footprints import dimensions
from anno_formats import entry_fields, read_entries
from pe import PE

dll = (game / "AnnoWelt.dll").read_bytes()
profile = json.loads(Path(__file__).with_name("profile.json").read_text())
assert hashlib.sha256(dll).hexdigest() == profile["files"]["AnnoWelt.dll"]["plus"]
pe = PE(dll)
base = pe.unpack("<Q", pe.optional + 24)[0]
cpu = Uc(UC_ARCH_X86, UC_MODE_64)
cpu.mem_map(base, pe.image_size)
for section in pe.sections:
    off = section["raw"]
    cpu.mem_write(base + section["rva"], dll[off : off + section["raw_size"]])

# Two cities and a four-hold ship. Use Anno's vtables for cities, ship and
# holds. Only the ship specification's hold count and capacity are fixtures.
src, dest, ship = 0x100000, 0x104000, 0x108000
spec, order, remap, stack, stop = 0x109000, 0x10A000, 0x10BF90, 0x11EF08, 0x11F000
cpu.mem_map(src, 0x20000)
ton = 256
player = 0x11D600


def put(address, fmt, *values):
    cpu.mem_write(address, struct.pack("<" + fmt, *values))


def read(address, fmt):
    return struct.unpack("<" + fmt, cpu.mem_read(address, struct.calcsize("<" + fmt)))


def test_road_movement():
    # Invoke AnnoWelt's actual Win64 movement entry, including the return to
    # native movement and the branch that skips stationary workers.
    worker, figure, island, tiles = 0x120000, 0x121000, 0x122000, 0x123000
    cpu.mem_map(worker, 0x4000)
    put(worker, "Q", base + 0xFD470)
    put(worker + 0x20, "Q", figure)
    put(worker + 0x30, "Q", island)
    put(island + 8, "4HQ", 7, 9, 2, 2, tiles)
    for job, tile, count, factor in [
        (220, 2520, 1, 0.90),
        (220, 2500, 3, 1.15),
        (220, 2500, 4, 1.35),
        (203, 2501, 4, 1.35),
        (220, 2509, 4, 1),
        (220, 2529, 4, 1),
        (107, 2500, 4, 1),
        (220, 0, 0, 1),
        (220, 2500, 4, 0),
    ]:
        put(figure + 8, "H", job)
        for i in range(4):
            put(tiles + 8 * i, "Q", tile if i < count else 0)
        put(worker + 14, "H", 65530)
        speed = 0.016 if factor else 0
        put(worker + 0x40, "8f", 7.5, 0, 9.5, speed, 0, 0, 1, speed)
        put(stack, "Q", stop)
        cpu.reg_write(UC_X86_REG_RCX, worker)
        cpu.reg_write(UC_X86_REG_RDX, 4)  # Ten ticks across wrap.
        cpu.reg_write(UC_X86_REG_RSP, stack)
        cpu.emu_start(base + 0xAC20, stop, count=1200)
        assert cpu.reg_read(UC_X86_REG_RIP) == stop
        distance = 10 * 0.2 * speed * factor
        assert abs(read(worker + 0x40, "f")[0] - 7.5 - distance) < 1e-6
        assert abs(read(worker + 0x58, "f")[0] - 1 + distance) < 1e-6
        assert read(worker + 14, "H")[0] == (4 if speed else 65530)
    cpu.mem_unmap(worker, 0x4000)


test_road_movement()


for city in (src, dest):
    put(city, "Q", base + 0xFC678)
    put(city + 0x28, "Q", player)
    put(city + 0x768, "I", 50 * ton)
put(ship, "Q", base + 0xEE000)
put(ship + 0x10, "Q", spec)
put(ship + 0x270, "Q", player)
put(spec, "Q", spec)
for slot, value in [(0x110, 25 * ton), (0x118, 4)]:
    put(spec + slot, "Q", spec + 0x200 + slot)
    put(spec + 0x200 + slot, "BIB", 0xB8, value, 0xC3)
for i in range(4):
    put(ship + 0x148 + 24 * i, "Q", base + 0xEE320)


def transfer(city, good, n, unload=False, slot=0, price=0):
    put(order, "BBHHH", good, slot, n, price, 0)
    put(stack, "Q", stop)
    put(stack + 40, "Q", city)
    for reg, value in [
        (UC_X86_REG_RCX, 0),
        (UC_X86_REG_RDX, order),
        (UC_X86_REG_R8, ship),
        (UC_X86_REG_R9, int(unload)),
        (UC_X86_REG_RSP, stack),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + 0xDDD80, stop, count=2000)
    assert cpu.reg_read(UC_X86_REG_RIP) == stop
    return cpu.reg_read(UC_X86_REG_RAX)


def hold(i=0):
    return read(ship + 0x150 + 24 * i, "BxH")


def bin_at(city, g):
    if g >= 90:
        return city + 0x32B8 + 4 * (g - 90)
    if g >= 70:
        return city + 0x32A0 + 4 * (g - 70)
    return city + (0x478 + 12 * g if g < 56 else 0x3260 + 4 * (g - 56))


# Exercise both stages of the native warehouse search. The definition
# exposes the mill's flour slot to the engine, but neither a bakery nor a
# cart may take the coop's eggs as flour.
coop, definition, methods_coop, candidates = 0x114000, 0x114100, 0x114400, 0x115000
put(coop, "Q", base + 0xF6DF8)
put(coop + 0x18, "QQ", src, definition)
put(definition, "Q", methods_coop)
for slot, result in [(0x88, 1040), (0x160, 14), (0x188, 4 * ton)]:
    put(methods_coop + slot, "Q", methods_coop + 0x200 + slot)
    put(methods_coop + 0x200 + slot, "BIB", 0xB8, result, 0xC3)


def invoke(address, obj, good, amount=0, steps=1000):
    put(stack, "Q", stop)
    cpu.reg_write(UC_X86_REG_RSP, stack)
    cpu.reg_write(UC_X86_REG_RCX, obj)
    cpu.reg_write(UC_X86_REG_RDX, good)
    cpu.reg_write(UC_X86_REG_R8, amount)
    cpu.emu_start(address, stop, count=steps)
    assert cpu.reg_read(UC_X86_REG_RIP) == stop
    return cpu.reg_read(UC_X86_REG_RAX) & 0xFFFFFFFF


# The real stand and home vtables, including the stock lamp-oil sale.
# Substitute only the definition's six product IDs and the rank record.
shop, shop_def, resident, rank = 0x116000, 0x116100, 0x116500, 0x116600
put(shop, "Q", base + 0xF8B60)
put(shop + 0x18, "QQ", src, shop_def)
put(shop_def, "Q", shop_def)
put(shop_def + 0x160, "Q", shop_def + 0x200)
cpu.mem_write(shop_def + 0x200, bytes.fromhex("0fb6841110030000c3"))
put(shop_def + 0x310, "6B", 26, 28, 24, 40, 25, 45)
put(resident, "Q", base + 0xF9EE8)
put(resident + 0x48, "Q", rank)
put(resident + 0x50, "HH", 512, 1024)
put(rank, "B", 2)


def retail(obj, slot, good, qty=0):
    cpu.reg_write(UC_X86_REG_R9, 2)
    return invoke(read(read(obj, "Q")[0] + slot, "Q")[0], obj, good, qty, steps=3000)


put(shop_def + 0x88, "Q", shop_def + 0x250)
put(shop + 0x28, "8B", 1, 1, 1, 1, 1, 1, 0, 0)
dishes = (54, 55, 63, 62, 59, 7, 8, 64, 65, 66, 56, 57, 58, 60)


def stand(ident):
    put(shop_def + 0x250, "BIB", 0xB8, ident, 0xC3)
    cpu.ctl_remove_cache(shop_def + 0x250, shop_def + 0x256)


def test_market_coverage():
    # A town containing two Town markets, both higher tiers, two butchers,
    # other specialties, and a stock stall. Only the definitions are stubs.
    # Run the installed double-click loop up to its list of map positions.
    town, shops, view, frame = 0x120000, 0x120200, 0x120300, 0x120400
    cpu.mem_map(town, 0x5000)
    ids = (1310, 1322, 1311, 1323, 1312, 1322, 1319, 1324, 1310, 1314)
    put(town, "Q", base + 0xFC228)
    put(town + 0x70, "QQ", shops, shops + 8 * len(ids))
    for i, ident in enumerate(ids):
        obj = town + 0x1000 + i * 0x500
        definition = obj + 0x80
        put(shops + i * 8, "Q", obj)
        put(obj, "QxxHH", base + 0xF8B60, 300 + 9 * i, 600 + i)
        put(obj + 0x20, "Q", definition)
        put(definition, "Q", definition)
        put(definition + 0x88, "Q", definition + 0x250)
        put(definition + 0x250, "BIB", 0xB8, ident, 0xC3)
        put(definition + 0x160, "Q", shop_def + 0x200)
        put(definition + 0x310, "B", 26)

    for ident in set(ids):
        stand(ident)
        put(view + 0x28, "I", 0)
        cpu.reg_write(UC_X86_REG_RSP, frame)
        cpu.reg_write(UC_X86_REG_RBP, frame + 0x80)
        cpu.reg_write(UC_X86_REG_RBX, 0x60)
        cpu.reg_write(UC_X86_REG_RDI, town)
        cpu.reg_write(UC_X86_REG_RSI, view)
        cpu.reg_write(UC_X86_REG_R12, 0)
        cpu.reg_write(UC_X86_REG_R14, shop_def)
        cpu.emu_start(base + 0x96F4D, base + 0x9707C, count=4000)
        assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x9707C
        count = read(view + 0x28, "I")[0]
        actual = [read(frame + 0x50 + 4 * j, "HH") for j in range(count)]
        markets = {1322, 1323, 1324}
        wanted = markets if ident in markets else {ident}
        assert actual == [(300 + 9 * i, 600 + i) for i, k in enumerate(ids) if k in wanted], (ident, actual)
    cpu.mem_unmap(town, 0x5000)


test_market_coverage()

counters = {
    1310: [(26, 60), (24, 64), (45, 80), (63, 92), (62, 110), (65, 140), (60, 78)],
    1311: [(40, 38), (28, 42), (7, 44), (56, 40), (57, 45), (8, 50), (58, 52), (64, 88)],
    1312: [(59, 58), (54, 54), (55, 112)],
    1319: [(25, 66), (66, 125)],
}
all_foods = sum(counters.values(), [])
assert len({g for g, _ in all_foods}) == 20
for ident, offers in list(counters.items()) + [(i, all_foods) for i in (1322, 1323, 1324)]:
    for slot, (g, quote) in enumerate(offers):
        put(bin_at(src, g), "I", 2 * ton)
        put(resident + 0x74, "I", 0)
        stand(1311 if g in dict(counters[1310]) else 1310)
        assert not retail(shop, 0x150, g) and not retail(shop, 0x160, g, 1)
        stand(ident)
        for _ in range(2):
            assert retail(shop, 0x1C8, 0x71, slot | (16 if ident < 1322 else 32))
            assert read(shop + 0x2D, "B")[0] >> 4 << 16 | read(shop + 0x2E, "H")[0] == 1 << slot
        assert not retail(shop, 0x150, g) and not retail(shop, 0x160, g, 1)
        assert retail(shop, 0x1C8, 0x71, slot)
        assert retail(shop, 0x150, g) > 0
        income = read(src + 0x3298, "I")[0]
        assert retail(shop, 0x160, g, 1) == 1
        assert read(src + 0x3298, "I") == (income + quote,)
        assert read(bin_at(src, g), "I") == (2 * ton - 1,)
        if g in dishes:
            assert read(resident + 0x74, "I") == (0,)
            assert retail(resident, 0x188, g, 1) == 1
            assert read(resident + 0x74, "I")[0] & (3 << (2 * dishes.index(g)))
            assert not retail(resident, 0x188, g, 1)
        put(bin_at(src, g), "I", 0)
stand(1317)
put(shop_def + 0x310, "6B", 35, 0, 0, 0, 0, 0)
put(shop + 0x28, "B", 1)
put(bin_at(src, 35), "I", 2)
put(bin_at(src, 61), "I", 9)
assert retail(shop, 0x150, 35) == 2
put(bin_at(src, 72), "I", 7)
assert retail(shop, 0x150, 35) == 9 and retail(shop, 0x160, 35, 6) == 6
assert read(bin_at(src, 35), "IH") == (0, 6)
assert read(bin_at(src, 72), "I") == (3,)
cpu.mem_write(src + 0x478, bytes(56 * 12))
cpu.mem_write(src + 0x3260, bytes(0xA0))
print(
    "All 20 prices and switches passed, including 14 new home deliveries. Oil stand sold mixed fuel."
)


def workshop(slot, good, qty=0):
    return invoke(read(read(coop, "Q")[0] + slot, "Q")[0], coop, good, qty)


def candidate():
    put(candidates + 0x808, "I", 0)
    invoke(base + 0x90320, candidates, coop)
    return read(candidates + 0x808, "I")[0]


def score():
    for reg, value in [
        (UC_X86_REG_RSP, stack - 8),
        (UC_X86_REG_R14, coop),
        (UC_X86_REG_R15, definition),
        (UC_X86_REG_RSI, src),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + 0x8FF3E, base + 0x8FF6C, count=500)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x8FF6C
    return cpu.reg_read(UC_X86_REG_RBP), cpu.reg_read(UC_X86_REG_RAX)


def check_priority():
    # Both scoring paths read the same extended ledger and keep the
    # exact amount for the native one-tonne check.
    cpu.reg_write(UC_X86_REG_R13, 50 * ton)
    cpu.emu_start(base + 0x8FF6C, base + 0x8FFB7, count=1000)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x8FFB7
    assert cpu.reg_read(UC_X86_REG_RAX) == 1 + 95 // 4 + 32
    assert read(stack - 8 + 0x70, "I") == (ton,)
    cpu.emu_start(base + 0x90035, base + 0x90171, count=1000)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x90171
    assert cpu.reg_read(UC_X86_REG_RAX) == 1 + 95 // 4 + 32
    assert cpu.reg_read(UC_X86_REG_RSI) == ton


# Run a paid minute through the real workshop clock. The clay yard
# separates sand and clay. Neither can appear in the ledger at pickup.
for ident, expected in ((1054, {93: ton, 90: 2 * ton}), (1056, {91: 2 * ton})):
    put(methods_coop + 0x289, "I", ident)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
    put(coop + 0x28, "12xBBH", 1, 0, 0)
    put(coop + 0xE, "H", 62000)
    for tick in range(1, 61):
        workshop(0x120, (62000 + tick * 500) & 65535)
    assert read(coop + 0x30, "H") == (100,)
    put(coop + 0x34, "B", 0)
    for tick in range(61, 121):
        workshop(0x120, (62000 + tick * 500) & 65535)
    assert read(coop + 0x30, "H") == (0,)
    if ident == 1054:
        # A saturated sand store must not strand the other product.
        put(bin_at(src, 93), "I", read(src + 0x768, "I")[0])
        assert workshop(0x150, 93) == 0
        assert candidate() and score() == (90, 0)
        put(bin_at(src, 93), "I", 0)
    for g, quantity in expected.items():
        assert candidate() and score() == (g, 0)
        assert workshop(0x150, g) == quantity
        assert workshop(0x170, g, quantity) == quantity and not candidate()
        assert workshop(0x178, g, quantity) == quantity
        assert workshop(0x158, g, quantity) == quantity
        assert read(bin_at(src, g), "I") == (0,)
        assert invoke(read(base + 0xFC678 + 0x108, "Q")[0], src, g, quantity) == quantity
        assert read(bin_at(src, g), "I") == (quantity,)
        put(bin_at(src, g), "I", 0)
    assert not candidate()
put(coop + 0xE, "H", 0)
print("Clay, sand and stone extraction survived clock wrap and cart reservations.")

# Fill the actual local output bins in both directions. No cart takes
# either product during the first minute. The unblocked side must still
# produce at full speed, without changing either city ledger.
put(methods_coop + 0x289, "I", 1054)
cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
for clay, sand in [(5, 0), (0, 5), (5, 5)]:
    put(coop + 0x28, "4H4xBBH", clay * ton, 0, 0, sand * ton, 1, 0, 0)
    put(coop + 0xE, "H", 0)
    for tick in range(1, 61):
        workshop(0x120, tick * 500)
    assert read(coop + 0x28, "4H") == (min(clay + 2, 5) * ton, 0, 0, min(sand + 1, 5) * ton)
    for g in (90, 93):
        assert read(bin_at(src, g), "I") == (0,)
    assert read(coop + 0x30, "H") == ((2 * (clay == 0) + (sand == 0)) * 100 // 3,)
print("Both clay pit bins stop independently at five tonnes.")
for ident in (1040, 1043, 1002):
    put(methods_coop + 0x288 + 1, "I", ident)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
    for length, enabled in ((1, 0), (1, 1), (10, 0), (10, 1)):
        cpu.reg_write(UC_X86_REG_RSP, stack - 8)
        cpu.reg_write(UC_X86_REG_RDI, coop)
        cpu.reg_write(UC_X86_REG_RBX, length)
        bins = (123, 1234, 321) if length == 10 else (0, 0, 0)
        flags = (1 - enabled, enabled) if length == 10 else (enabled, 0)
        put(stack - 8 + 0x30, "BBHHHH", *flags, *bins, 0)
        cpu.emu_start(base + 0x77BF8, base + 0x77C2D, count=200)
        assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x77C2D
        assert cpu.reg_read(UC_X86_REG_RBX) == (
            enabled if ident == 1040 or length == 10 else 0
        )
        assert read(coop + 0x28, "H2xHH") == bins
    put(coop + 0x28, "HHHH", ton - 1, 0, 123, ton - 1)
    assert not candidate()
    put(coop + 0x28, "HHHH", ton, 0, 123, ton)
    if ident == 1002:
        assert candidate() and score() == (14, 0) and workshop(0x150, 14) == ton
        break
    assert workshop(0x150, 14) == 0
    put(bin_at(src, 60), "I", 50 * ton)
    assert score() == (59, 0)
    put(bin_at(src, 60), "I", 0)
    for good in (60, 59):
        put(bin_at(src, good), "I", 77)
        assert candidate() == 1 and score() == (good, 77)
        check_priority()
        assert workshop(0x170, good, 2 * ton) == ton and not candidate()
        assert workshop(0x178, good, ton) == ton and candidate()
        assert workshop(0x170, good, ton) == ton
        assert workshop(0x178, good, ton) == ton
        assert workshop(0x158, good, ton) == ton and workshop(0x158, good, ton) == 0
        assert read(bin_at(src, good), "I") == (77,)
        assert invoke(read(base + 0xFC678 + 0x108, "Q")[0], src, good, ton) == ton
        assert read(bin_at(src, good), "I") == (77 + ton,)
        put(bin_at(src, good), "I", 0)
    assert not candidate()
    assert read(coop + 0x2C, "H") == (123,)
print(
    "Legacy and current coops passed cart search, reservation, pickup and delivery checks."
)


def recipe(output, batch):
    for slot, result in [(0x198, output), (0x1C8, batch)]:
        stub = methods_coop + 0x200 + slot
        put(methods_coop + slot, "Q", stub)
        put(stub, "BIB", 0xB8, result, 0xC3)
        cpu.ctl_remove_cache(stub, stub + 6)


def work_step(*costs):
    put(stack - 8 + 0x68, "H" * len(costs), *costs)
    cpu.reg_write(UC_X86_REG_RSP, stack - 8)
    cpu.reg_write(UC_X86_REG_RBX, coop)
    cpu.reg_write(UC_X86_REG_RBP, len(costs))
    cpu.emu_start(base + 0x7765F, base + 0x776BA, count=500)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x776BA


# Two half-minute lots keep the large smelter within local storage capacity.
for ident, output, batch, costs, supply in [
    (1048, 2, 10, (15,), (3, 0)),
    (1049, 2, 12, (12, 3), (2, 0.5)),
    (1050, 1, 4, (4, 1), (1, 0.25)),
    (1051, 2, 8, (4, 2), (1, 0.5)),
    (1052, 2, 8, (8, 2), (2, 0.5)),
    (1055, 4, 24, (12, 3), (2, 0.5)),
    (1057, 1, 5, (10,), (2, 0)),
    (1058, 1, 6, (6, 3), (1, 0.5)),
    (1053, 1, 4, (8, 1), (2, 0.25)),
    (1013, 2, 12, (24, 3), (4, 0.5)),
    (1035, 2, 9, (18,), (4, 0)),
    (1034, 8, 36, (36, 9), (8, 2)),
    (1037, 2, 10, (5, 5), (1, 1)),
]:
    put(methods_coop + 0x289, "I", ident)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
    recipe(output * ton, batch)
    put(coop + 0x36, "H", ton if ident == 1053 else 0)
    for missing in range(len(costs)):
        bins = [int(n * ton / 2) for n in supply]
        bins[missing] = 0
        put(coop + 0x28, "6HBB", 0, 0, *bins, 0, 0, 1, 29)
        work_step(*costs)
        assert read(coop + 0x28, "6HBB") == (0, 0, *bins, 0, 0, 1, 29), ident
    for phase in (29, 59):
        put(coop + 0x28, "6HBB", 0, 0, *(int(n * ton / 2) for n in supply), 0, 0, 1, phase)
        for tick in range(30):
            work_step(*costs)
        assert read(coop + 0x28, "4H") == (output * ton // 2, 0, 0, 0), ident
        assert read(coop + 0x35, "B") == ((phase + 30) % 60,)
print("Planks, barrels, rum, charcoal, iron and swords passed local input shortage and throughput checks.")

# Exercise the real material arithmetic and ten-byte save record.
recipe(128, 4)
put(coop + 0x28, "HHHHHHBB", 0, 0, 128, 32, 0, 0, 1, 29)
for tick in range(60):
    work_step(4, 1)
assert read(coop + 0x28, "HHHHHHBB") == (128, 0, 0, 0, 1024, 0, 1, 29)
cpu.reg_write(UC_X86_REG_RCX, coop)
cpu.reg_write(UC_X86_REG_RDX, definition)
cpu.emu_start(base + 0x77CB4, base + 0x77CFD, count=100)
assert read(stack - 8 + 0x30, "BBHHHH") == (29, 1, 128, 0, 0, 1024)
put(coop + 0x35, "B", 0)
cpu.reg_write(UC_X86_REG_RDI, coop)
cpu.reg_write(UC_X86_REG_RBX, 10)
cpu.emu_start(base + 0x77BF8, base + 0x77C2D, count=100)
assert read(coop + 0x35, "B") == (29,)
for ident, products, packed in [
    (1042, [62], 0),
    (1044, [63], 0),
    (1045, [64], 0),
    (1046, [65], 0),
    (1047, [66], 0),
    (1013, [69], 0),
    (1048, [70], 0),
    (1049, [71], 0),
    *((i, [70 + i - 1048], 0) for i in range(1050, 1054)),
    (1055, [43], 0),
    (1057, [92], 0),
    (1058, [94], 0),
    (1059, [95], 0),
    (1014, [68], 0),
    (811, [67], 4 << 7),
    (820, [54], 8 << 7),
    (825, [56, 57], (4 << 7) | (8 << 11)),
    (826, [58], 4 << 7),
    (1018, [61, 18], (8 << 7) | (16 << 11)),
]:
    put(methods_coop + 0x289, "I", ident)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
    # Brickworks uses the original brick product in its native definition.
    put(methods_coop + 0x361, "I", 43 if ident == 1055 else 14)
    cpu.ctl_remove_cache(methods_coop + 0x360, methods_coop + 0x366)
    put(coop, "Q", base + (0xF8428 if ident < 1000 else 0xF6DF8))
    put(coop + 0x28, "HHHHHHH", 2 * ton if packed else ton, 0, 32, 0, 0, 0, 0)
    if packed:
        put(coop + (0x2E if ident == 1018 else 0x34), "H", packed)
    if ident < 1000:
        cpu.reg_write(UC_X86_REG_RSP, stack - 8)
        cpu.reg_write(UC_X86_REG_RCX, coop)
        cpu.emu_start(base + 0x7FB14, base + 0x7FB33, count=100)
        assert read(stack - 8 + 0x36, "H") == (packed,)
        put(coop + 0x34, "H", 0)
        cpu.reg_write(UC_X86_REG_RDI, coop)
        cpu.emu_start(base + 0x7FA58, base + 0x7FA84, count=100)
        assert read(coop + 0x34, "H") == (packed,)
    for good in products:
        put(bin_at(src, good), "I", 77)
        assert candidate() == 1 and score() == (good, 77)
        check_priority()
        assert workshop(0x170, good, ton) == ton and not candidate(), ident
        assert workshop(0x178, good, ton) == ton
        assert workshop(0x158, good, ton) == ton, ident
        assert read(bin_at(src, good), "I") == (77,)
        assert invoke(read(base + 0xFC678 + 0x108, "Q")[0], src, good, ton) == ton
        assert read(bin_at(src, good), "I") == (77 + ton,)
        put(bin_at(src, good), "I", 0)
    assert read(coop + 0x28, "H") == (2 * ton if packed else 0,)
print(
    "Workshop minute, record round trips, secondary loads and prepared food carts passed."
)


# The actual TakeWare callback, local drop-off and save stream run from
# AnnoWelt. The worker, its load and the warehouse entrance are stubs.
inn, porter, depot, load = 0x11A000, 0x11A100, 0x11A500, 0x11A900
put(inn, "Q", base + 0xF9A28)
put(inn + 0x18, "Q", src)
for obj, entries in [
    (porter, [(0x40, inn), (0x110, load)]),
    (depot, [(0x38, src), (0x148, 0x8E)]),
]:
    put(obj, "Q", obj)
    for slot, n in entries:
        put(obj + slot, "Q", obj + 0x200 + slot)
        put(obj + 0x200 + slot, "BIB", 0xB8, n, 0xC3)
# The warehouse stub forwards ordinary cargo such as charcoal to the
# town's real withdrawal method. Extended cargo takes the Plus path.
put(depot + 0x158, "Q", depot + 0x370)
cpu.mem_write(depot + 0x370, b"\xb9" + struct.pack("<I", src) + bytes.fromhex("488b01ffa010010000"))
put(load, "Q", load + 0x100)
for slot, code in [(8, "0fb64108c3"), (16, "0fb7410ac3"), (40, "31c06689410ac3")]:
    put(load + 0x100 + slot, "Q", load + 0x200 + slot)
    cpu.mem_write(load + 0x200 + slot, bytes.fromhex(code))


def take(g, n, *, seed=True):
    if seed:
        put(bin_at(src, g), "I", 2 * ton)
    before = read(bin_at(src, g), "I")[0]
    assert before >= n
    for reg, value in [
        (UC_X86_REG_RSP, stack - 8),
        (UC_X86_REG_RSI, porter),
        (UC_X86_REG_RCX, depot),
        (UC_X86_REG_RDX, g),
        (UC_X86_REG_R8, n),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + 0x8A5D5, base + 0x8A5DB, count=500)
    assert cpu.reg_read(UC_X86_REG_RAX) == n
    assert read(bin_at(src, g), "I") == (before - n,)
    put(load + 8, "Hx", g)
    put(load + 10, "H", n)


def snapshot(job, address, end):
    for reg, value in [
        (UC_X86_REG_RSP, stack - 8),
        (UC_X86_REG_RCX, job),
        (UC_X86_REG_RDX, definition),
        (UC_X86_REG_R9, 0xABC123),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + address, base + end, count=500)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + end
    assert cpu.reg_read(UC_X86_REG_R9) == 0xABC123
    return read(stack - 8 + 0x30, "5H")


put(inn + 0x30, "Q", porter)
for g, n in [(29, 128), (68, 254), (69, 150)]:
    take(g, n)
    assert invoke(read(base + 0xF9A28 + 0x180, "Q")[0], inn, g) == 0
    before = snapshot(inn, 0x87B34, 0x87B5D)
    assert invoke(read(base + 0xF9A28 + 0x188, "Q")[0], inn, g, n) == n
    assert read(load + 10, "H") == (0,)
    assert snapshot(inn, 0x87B34, 0x87B5D) == before
    assert read(bin_at(src, g), "I") == (2 * ton - n,)
assert before == (0x504C, 128, 254, 150, 0)
put(inn + 0x28, "Q", 0)
cpu.reg_write(UC_X86_REG_RDI, inn)
cpu.emu_start(base + 0x87AB4, base + 0x87AC6, count=100)
assert read(inn + 0x28, "4H") == (128, 0, 254, 150)
put(porter + 0x241, "I", coop)
cpu.ctl_remove_cache(porter + 0x240, porter + 0x246)
put(methods_coop + 0x289, "I", 1043)
cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
put(coop, "Q", base + 0xF6DF8)
put(coop + 0x30, "H", 59)
put(coop + 0x35, "B", 76)  # 75% efficiency, independent of the straw and cycle word
put(coop + 0x38, "Q", porter)
take(67, ton)
before = snapshot(coop, 0x77CB4, 0x77CFD)
assert before[0] & 255 == 76
assert before[4] == 59 + (ton << 6) and read(coop + 0x30, "H") == (59,)
assert workshop(0x188, 67, ton) == ton
assert snapshot(coop, 0x77CB4, 0x77CFD) == before
assert read(bin_at(src, 67), "I") == (ton,)
put(coop + 0x38, "Q", 0)
# Replay the ten-byte record in the emulator. No disk save is involved.
put(coop + 0x35, "B", 0)
cpu.reg_write(UC_X86_REG_RSP, stack - 8)
cpu.reg_write(UC_X86_REG_RDI, coop)
cpu.reg_write(UC_X86_REG_RBX, 10)
cpu.emu_start(base + 0x77BF8, base + 0x77C2D, count=200)
assert read(coop + 0x35, "B") == (76,)
assert read(coop + 0x30, "H") == (59 + (ton << 6),)
print(
    "Tavern and coop porters preserved separate stocks through pickup, hand-in and snapshots."
)

# Exercise the full second input path. Neither recipe may accept wood
# in place of its actual freight, even with an overflowing wood stock.
put(coop + 0x38, "Q", porter)
put(bin_at(src, 42), "I", 40 * ton)
for ident, goods in [
    (1049, (70, 73)),
    (1013, (10, 71)),
    (1050, (61, 16)),
    (1053, (74, 23)),
    (1055, (90, 23)),
    (1057, (91,)),
    (1058, (93, 23)),
    (1059, (70, 73)),
]:
    put(methods_coop + 0x289, "I", ident)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
    put(coop + 0x2C, "HH", 0, 0)
    for g in goods:
        put(bin_at(src, g), "I", 0)
    assert workshop(0x1B0, depot, order) == 0xFFFFFFFF
    assert workshop(0x188, 42, ton) == 0
    for i, g in enumerate(goods):
        put(bin_at(src, g), "I", 2 * ton)
        assert workshop(0x1B0, depot, order) == 128 and read(order, "I") == (g,)
        if g >= 70 or g == 61:
            take(g, ton)
        else:
            put(load + 8, "HH", g, ton)
        before = snapshot(coop, 0x77CB4, 0x77CFD)
        assert before[i + 2] == ton and read(coop + 0x2C + 2 * i, "H") == (0,)
        assert workshop(0x188, g, ton) == ton
        assert read(load + 10, "H") == (0,)
        assert snapshot(coop, 0x77CB4, 0x77CFD) == before
        if g >= 70 or g == 61:
            assert read(bin_at(src, g), "I") == (ton,)
        put(bin_at(src, g), "I", 0)
    assert read(coop + 0x2C, "HH") == (ton, ton if len(goods) == 2 else 0)
    assert read(bin_at(src, 42), "I") == (40 * ton,)
put(coop + 0x38, "Q", 0)
put(methods_coop + 0x289, "I", 1043)
cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
print("Eight workshops selected, carried and handed in their own ingredients.")

# Follow the same tonnes from extraction through cart delivery, hand-in,
# processing and the return trip. Only the charcoal starts in the warehouse.
def select_site(ident):
    put(methods_coop + 0x289, "I", ident)
    put(methods_coop + 0x361, "I", 43 if ident == 1055 else 14)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x366)
    put(coop + 0x28, "12xBBH", 1, 0, 0)
    put(coop + 0xE, "H", 0)


def restore_workshop():
    put(coop + 0x28, "16x")
    cpu.reg_write(UC_X86_REG_RDI, coop)
    cpu.reg_write(UC_X86_REG_RBX, 10)
    cpu.emu_start(base + 0x77BF8, base + 0x77C2D, count=200)
    # EBX holds the restored enable bit. Skip the native town notification
    # (there is no town building registry here), then execute the flag store.
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x77C2D
    cpu.emu_start(base + 0x77C42, base + 0x77C4A, count=2)


def move_to_store(g, n):
    initial = read(bin_at(src, g), "I")[0]
    assert candidate() and score() == (g, initial)
    assert workshop(0x170, g, n) == n
    assert workshop(0x178, g, n) == n and workshop(0x158, g, n) == n
    assert read(bin_at(src, g), "I") == (initial,)
    assert invoke(read(base + 0xFC678 + 0x108, "Q")[0], src, g, n) == n


saved = {g: read(bin_at(src, g), "I")[0] for g in (23, 43, 90, 91, 92, 93, 94)}
for g in saved:
    put(bin_at(src, g), "I", 2 * ton if g == 23 else 0)
for ident in (1054, 1056):
    select_site(ident)
    for tick in range(1, 121):
        workshop(0x120, tick * 500)
        if tick == 31:
            local = read(coop + 0x28, "6HBBH")
            snapshot(coop, 0x77CB4, 0x77CFD)
            restore_workshop()
            assert read(coop + 0x28, "6HBBH") == local, (ident, local, read(coop + 0x28, "6HBBH"))
    if ident == 1054:
        move_to_store(93, 2 * ton)
    move_to_store(90 if ident == 1054 else 91, 4 * ton)
for ident, product, amount, batch, inputs, costs in (
    (1055, 43, 4, 24, ((90, 2 * ton), (23, ton // 2)), (12, 3)),
    (1058, 94, 1, 6, ((93, ton), (23, ton // 2)), (6, 3)),
    (1057, 92, 1, 5, ((91, 2 * ton),), (10,)),
):
    select_site(ident)
    recipe(amount * ton, batch)
    put(coop + 0x38, "Q", porter)
    for minute in range(2):
        for g, n in inputs:
            # One full charcoal delivery supplies two production minutes.
            if g == 23 and minute:
                continue
            if g == 23:
                n *= 2
            assert workshop(0x1B0, depot, order) == 128 and read(order, "I") == (g,)
            take(g, n, seed=False)
            assert workshop(0x188, g, n) == n
        for _ in range(60):
            work_step(*costs)
        reserve = ton // 2 if minute == 0 and len(inputs) == 2 else 0
        assert read(coop + 0x28, "4H") == (amount * ton, 0, 0, reserve)
        move_to_store(product, amount * ton)
    put(coop + 0x38, "Q", 0)
for g, count in saved.items():
    assert read(bin_at(src, g), "I") == ({43: 8, 92: 2, 94: 2}.get(g, 0) * ton,)
    put(bin_at(src, g), "I", count)
print("One pit and one quarry supplied 8 t bricks, 2 t glass and 2 t cut stone through local deliveries.")

# Join the timber, iron, paper and upholstery chains. Share a finite
# starting supply. Any double charge or synthetic hand-in changes the
# final balance. Half-tonne remainders must stay in the local bins.
saved = {g: read(bin_at(src, g), "I")[0] for g in (15, 23, 33, 42, 70, 71, 73, 74, 75, 95)}
for g in saved:
    put(bin_at(src, g), "I", {15: 1, 23: 2, 33: 3, 42: 13}.get(g, 0) * ton)
for ident, product, amount, batch, costs, loads, remainder in (
    (1048, 70, 2, 10, (15,), [((42, 3),)] * 3, 0),
    (1051, 73, 2, 8, (4, 2), [((15, 1), (23, 1))], ton // 2),
    (1049, 71, 2, 12, (12, 3), [((70, 2), (73, 1))], ton // 2),
    (1052, 74, 2, 8, (8, 2), [((42, 2), (33, 1)), ((42, 2),)], 0),
    (1053, 75, 1, 4, (8, 1), [((33, 1), (74, 2), (23, 1)), ((74, 2),)], ton // 2),
    (1059, 95, 1, 4, (4, 1), [((33, 1), (70, 2), (73, 1)), (), ((70, 2),), ()], 0),
):
    select_site(ident)
    recipe(amount * ton, batch)
    put(coop + 0x38, "Q", porter)
    native_inputs = ident in (1048, 1051, 1052)
    if native_inputs:
        # Supply the definition's second raw product for the ordinary
        # hand-in. Anno selects these sources with its own pathfinder.
        put(methods_coop + 0x168, "Q", methods_coop + 0x368)
        put(methods_coop + 0x368, "BIB", 0xB8, {1048: 0, 1051: 23, 1052: 33}[ident], 0xC3)
        cpu.ctl_remove_cache(methods_coop + 0x368, methods_coop + 0x36E)
    for deliveries in loads:
        for g, count in deliveries:
            if not native_inputs:
                assert workshop(0x1B0, depot, order) == 128 and read(order, "I") == (g,), (ident, g)
            take(g, count * ton, seed=False)
            assert workshop(0x188, g, count * ton) == count * ton
            if native_inputs:
                put(load + 10, "H", 0)  # normal porter clears its load on return
            assert read(load + 10, "H") == (0,)
        for _ in range(60):
            work_step(*costs)
        move_to_store(product, amount * ton)
    assert read(coop + 0x2C, "HH") == (0, remainder), ident
    assert read(coop + 0x36, "H") == (ton // 2 if ident == 1053 else 0,)
    put(coop + 0x38, "Q", 0)
for g, count in saved.items():
    assert read(bin_at(src, g), "I") == ({71: 2, 75: 2, 95: 4}.get(g, 0) * ton,), g
    put(bin_at(src, g), "I", count)
print("Timber and metal workshops supplied barrels, books and furniture from finite stocks.")

# Third input transactions. Save both during transit and after each
# fractional withdrawal. Native output, inputs, enable and phase must
# survive even when the spare barrel bits straddle the three words.
for ident in (1014, 1042, 1044, 1053, 1059):
    third = 33 if ident in (1053, 1059) else 71
    put(methods_coop + 0x289, "I", ident)
    cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
    total = 512 if ident == 1014 else 256 if ident in (1053, 1059) else 128
    costs = (2, 4) if ident == 1014 else (8, 1) if ident == 1053 else (4, 1)
    recipe(total, 4)
    put(coop + 0x28, "6HBBH", 0, 0, *(n * total // 4 for n in costs), 0, 0, 1, 0, 0)
    work_step(*costs)
    assert read(coop + 0x28, "H") == (0,)
    put(coop + 0x38, "Q", porter)
    put(bin_at(src, third), "I", 2 * ton)
    if ident in (1042, 1044):
        # A low-food AI must pause new orders. Restocking reopens them.
        # A porter that already departed may deliver during a shortage.
        saved_stocks = {
            g: read(bin_at(src, g), "I")[0] for g in (24, 25, 26, 28, 40, 42, 45, 62, 63)
        }
        previous = src + 0x3298 + 8 + 12 * 4 + 4 + 2 * 19
        history = bytes(cpu.mem_read(previous, 10))
        put(previous, "10x")
        for g in saved_stocks:
            put(bin_at(src, g), "I", 0)
        ingredient, minimum = (42, 8) if ident == 1042 else (28, 2)
        put(bin_at(src, ingredient), "I", minimum * ton)
        put(src + 0x28, "Q", 0x11D000)
        for seat in (0, 7, 8, 9, 1, 2, 3):
            put(0x11D008, "I", seat)
            assert workshop(0x1B0, depot, order) == (
                0xFFFFFFFF if 1 <= seat <= 3 else 128
            )
        put(bin_at(src, 24), "I", 8 * ton)
        put(bin_at(src, ingredient), "I", minimum * ton - 1)
        assert workshop(0x1B0, depot, order) == 0xFFFFFFFF
        put(bin_at(src, ingredient), "I", minimum * ton)
    assert workshop(0x1B0, depot, order) == 128 and read(order, "I") == (third,)
    take(third, ton)
    if ident in (1042, 1044):
        put(bin_at(src, 24), "I", 0)
    carried = snapshot(coop, 0x77CB4, 0x77CFD)
    assert workshop(0x188, third, ton) == ton
    assert workshop(0x188, third, ton) == 0
    if ident in (1042, 1044):
        put(src + 0x28, "Q", player)
        for g, amount in saved_stocks.items():
            put(bin_at(src, g), "I", amount)
        cpu.mem_write(previous, history)
    assert read(load + 10, "H") == (0,)
    put(coop + 0x38, "Q", 0)
    assert snapshot(coop, 0x77CB4, 0x77CFD) == carried
    for tick in range(60):
        if ident == 1059 and tick == 30:
            # Withdraw the remaining cloth from this fixture mid-batch.
            # Waiting for the replacement load must freeze *all* inputs,
            # output and the fractional production clock, even on reload.
            (remaining,) = read(coop + 0x36, "H")
            put(coop + 0x36, "H", 0)
            waiting = read(coop + 0x28, "6HBBH")
            for _ in range(75):
                work_step(*costs)
            snapshot(coop, 0x77CB4, 0x77CFD)
            restore_workshop()
            assert read(coop + 0x28, "6HBBH") == waiting
            put(coop + 0x38, "Q", porter)
            assert workshop(0x1B0, depot, order) == 128 and read(order, "I") == (33,)
            take(33, ton, seed=False)
            assert workshop(0x188, 33, ton) == ton
            put(coop + 0x38, "Q", 0)
            assert read(bin_at(src, 33), "I") == (0,)
        before = read(coop + 0x28, "6HBBH")
        snapshot(coop, 0x77CB4, 0x77CFD)
        restore_workshop()
        assert read(coop + 0x28, "6HBBH") == before
        work_step(*costs)
    assert read(coop + 0x28, "4H") == (total, 0, 0, 0)
    replenished = ton - remaining if ident == 1059 else 0
    assert read(coop + 0x36, "H") == (ton - total // 4 + replenished,)
    put(bin_at(src, third), "I", 0)
put(methods_coop + 0x289, "I", 1043)
cpu.ctl_remove_cache(methods_coop + 0x288, methods_coop + 0x28E)
put(coop + 0x2C, "HHHHBBH", ton, ton, 0, 0, 1, 0, 0)
print("Three barrel recipes and upholstered furniture survived 240 mid-production reloads and porter handoffs.")

# The same TakeWare site handles a direct grain-farm pickup and a
# warehouse cart. Neither may debit the city's straw bin at the farm.
farm, model, model_table = 0x11B000, 0x11B200, 0x11B400
put(farm, "Q", base + 0xF8428)
put(farm + 0x18, "QQ", src, model)
put(model, "Q", model_table)
for slot, result in [(0x88, 811), (0x160, 13)]:
    put(model_table + slot, "Q", model_table + 0x200 + slot)
    put(model_table + 0x200 + slot, "BIB", 0xB8, result, 0xC3)
put(farm + 0x34, "H", 8 << 7)
put(coop + 0x30, "H", 0)
put(coop + 0x2C, "H", 256)
assert workshop(0x1B0, farm, order) == 128 and read(order, "I") == (67,)
for destination in (coop, depot):
    put(porter + 0x241, "I", destination)
    cpu.ctl_remove_cache(porter + 0x240, porter + 0x246)
    put(depot + 0x188, "Q", base + 0x6BA0)
    for reg, value in [
        (UC_X86_REG_RSP, stack - 8),
        (UC_X86_REG_RSI, porter),
        (UC_X86_REG_RCX, farm),
        (UC_X86_REG_RDX, 67),
        (UC_X86_REG_R8, ton),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + 0x8A5D5, base + 0x8A5DB, count=500)
    assert cpu.reg_read(UC_X86_REG_RAX) == ton
    assert read(bin_at(src, 67), "I") == (ton,)
assert read(farm + 0x34, "H") == (0,)
# The same visit now carries feed for the cattle farm on a successful
# handover. A second pickup with an empty milk bin cannot buy more feed.
put(model_table + 0x289, "I", 820)
cpu.ctl_remove_cache(model_table + 0x288, model_table + 0x28E)
put(farm + 0x32, "B", 1)
put(farm + 0x34, "H", 8 << 7)
put(bin_at(src, 13), "I", 5 * ton)
put(bin_at(src, 67), "I", 2 * ton)
for expected in (ton, 0):
    for reg, value in [
        (UC_X86_REG_RSP, stack - 8),
        (UC_X86_REG_RSI, porter),
        (UC_X86_REG_RCX, farm),
        (UC_X86_REG_RDX, 54),
        (UC_X86_REG_R8, ton),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + 0x8A5D5, base + 0x8A5DB, count=800)
    assert cpu.reg_read(UC_X86_REG_RAX) == expected
    assert read(bin_at(src, 13), "I") == (4 * ton,)
    assert read(bin_at(src, 67), "I") == (2 * ton,)
    assert read(farm + 0x34, "H") == (4 << 11,)
print("A cart visiting a cattle farm supplied grain exactly once, on collection.")


# Round-trip the native eight-byte city stock records entirely in memory.
# The twelve industrial slots and AI cursors precede the food histories.
campaign = bytes(range(0x71, 0x7D))
cpu.mem_write(src + 0x3390, campaign)
cpu.mem_write(dest + 0x3390, bytes(12))
for index in range(56):
    offset = (0x3260 if index < 29 else 0x32AC) + 4 * index
    # Exercise the last sale entry, a discounted price, slot seven
    # and both relief cursors in the same record as the workshop cursor.
    value = 0x12FFB6 if index == 28 else 0x125600 + index
    expected = value
    if index < 14 or 16 <= index < 26:
        shift = index if index < 14 else index - 2
        value &= 0xfffff
        expected = value | ((campaign[shift//2] >> (4*(shift%2))) & 15) << 20
    put(bin_at(src, index), "I", 0x3A5)
    put(src + offset, "I", value)
    cpu.reg_write(UC_X86_REG_RSP, stack + 8)
    cpu.reg_write(UC_X86_REG_RDI, index)
    cpu.reg_write(UC_X86_REG_R15, src)
    cpu.reg_write(UC_X86_REG_RSI, bin_at(src, index))
    cpu.reg_write(UC_X86_REG_RCX, index)
    cpu.emu_start(base + 0xB70BF, base + 0xB70C4, count=32)
    assert read(stack + 0x58, "II") == (index, expected | 0xA5000000)
    put(stack + 0x80, "Q", read(stack + 0x58, "Q")[0])
    put(dest + offset, "I", 0)
    cpu.reg_write(UC_X86_REG_RSI, dest)
    cpu.emu_start(base + 0xB619C, base + 0xB61A1, count=32)
    assert read(dest + offset, "I") == (value,)
    put(src + offset, "I", 0)
    put(dest + offset, "I", 0)
assert bytes(cpu.mem_read(dest + 0x3390, 12)) == campaign
for town in (src,dest):
    cpu.mem_write(town + 0x3390, bytes(12))
print("City record boundaries preserved receipts, flags, twelve materials and AI cursors.")


for g in (*range(1, 56), *cargo.GOODS):
    send, receive = bin_at(src, g), bin_at(dest, g)
    put(send, "I", 31 * ton + 17)
    assert transfer(src, g, 30) == 25 * ton
    assert hold() == (g, 25 * ton) and read(send, "I") == (6 * ton + 17,)
    assert transfer(dest, g, 1, True) == ton
    assert hold() == (g, 24 * ton) and read(receive, "I") == (ton,)
    assert transfer(dest, g, 30, True) == 24 * ton
    assert hold() == (0, 0) and read(receive, "I") == (25 * ton,)
    assert transfer(src, g, 10) == 6 * ton
    assert read(send, "I") == (17,)
    if g >= 56:
        put(receive, "I", 48 * ton + 1)
        assert transfer(dest, g, 5, True) == ton
        assert transfer(dest, g, 1, True) == 0
        assert hold() == (g, 5 * ton)
        put(dest + 0x768, "I", 30 * ton)
        assert transfer(dest, g, 5, True) == 0
        assert read(receive, "I") == (49 * ton + 1,)
        put(dest + 0x768, "I", 50 * ton)
        put(receive, "I", 3 * ton)
    transfer(src, g, 10, True)
    assert hold() == (0, 0)

# WARETYPE can remap stock items. Extension goods have stable hold IDs.
put(remap, "56H", *range(56))
put(remap + 14, "H", 8)
for g in range(256):
    put(stack + 0x48, "B", g)
    cpu.reg_write(UC_X86_REG_RSP, stack)
    cpu.reg_write(UC_X86_REG_RSI, remap)
    cpu.emu_start(base + 0x7D44, base + (0x7D51 if 1 <= g <= 75 or g in cargo.CONSTRUCTION else 0x7DB9), count=24)
    assert cpu.reg_read(UC_X86_REG_RDX) == (8 if g == 7 else g if g <= 75 or g in cargo.CONSTRUCTION else 0)


def roundtrip(slot):
    # Run Anno's WAREN writer up to its file call, then pass the exact
    # eight-byte record into the matching reader with a cleared hold.
    bp = stack + 0x200
    cpu.reg_write(UC_X86_REG_RSP, stack + 8)
    cpu.reg_write(UC_X86_REG_RBP, bp)
    cpu.reg_write(UC_X86_REG_R12, ship)
    cpu.reg_write(UC_X86_REG_R13, base + 0xC8E0)
    cpu.reg_write(UC_X86_REG_RSI, slot)
    put(bp + 0x67, "Q", 0)
    cpu.emu_start(base + 0x83C0, base + 0x8416, count=64)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x8416
    (saved,) = read(bp + 0x67, "Q")
    put(ship + 0x150 + 24 * slot, "Q", 0)
    put(stack + 8 + 0x48, "Q", saved)
    cpu.reg_write(UC_X86_REG_R14, slot)
    cpu.reg_write(UC_X86_REG_RDI, ship)
    cpu.reg_write(UC_X86_REG_RSI, remap)
    cpu.emu_start(base + 0x7D24, base + 0x7DB9, count=128)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x7DB9


for start in (55, 59, 63, 67, 71, 72, 90, 92):
    for i in range(4):
        put(bin_at(src, start + i), "I", 5 * ton)
        put(bin_at(dest, start + i), "I", 17)
        assert transfer(src, start + i, 1 + i, slot=i) == (1 + i) * ton
    for i in range(4):
        roundtrip(i)
        assert hold(i) == (start + i, (1 + i) * ton)
    for i in reversed(range(4)):
        assert transfer(dest, start + i, 5, True, i) == (1 + i) * ton
        assert hold(i) == (0, 0)
        assert read(bin_at(dest, start + i), "I") == (17 + (1 + i) * ton,)
print(
    "Ship command passed for 81 goods, 256 ID values and eight mixed save/reload trips."
)


def voyage(step, speed=1.0, count=4, heading=(1.0, 0.0)):
    put(spec + 0x319, "I", count)
    cpu.ctl_remove_cache(spec + 0x318, spec + 0x320)
    put(ship + 0x34, "f4xf", *heading)
    put(ship + 0x40, "ff", 1e6, speed)
    put(ship + 0x56, "H", 0)
    for slot, product in enumerate((26, 63, 90, 54)):
        put(ship + 0x150 + 24 * slot, "BxH", product, 24 * ton)
    move = read(base + 0xEE000 + 0xF0, "Q")[0]
    for now in range(step, 40 * 8192 + 1, step):
        invoke(move, ship, now, steps=5000)
        if speed:
            assert read(ship + 0x56, "H")[0] == now % 65536
    before = [hold(slot) for slot in range(4)]
    for slot in range(4):
        roundtrip(slot)
        assert before[slot] == hold(slot)
        put(ship + 0x150 + 24 * slot, "I", 0)
    put(spec + 0x319, "I", 4)
    cpu.ctl_remove_cache(spec + 0x318, spec + 0x320)
    return [n // ton for _, n in before]


assert voyage(8192, speed=0) == [24] * 4
assert voyage(8192, speed=0.01, heading=(-0.0, 0.0)) == [24] * 4
assert voyage(8192, count=1) == [24] * 4
crossing = voyage(8192)
assert crossing == voyage(4096) == voyage(16384, heading=(0.0, -1.0))
fish, salted, dry, milk = crossing
assert 0 < milk <= fish < salted <= dry == 24, crossing
# When the last tonne expires Anno must release the hold for another product.
last = next(i for i in range(1, 2049) if (1265 * i + 26 * 347) % 2048 >= 2016)
put(ship + 0x150, "BxH", 26, ton)
put(ship + 0x56, "H", ((last - 1) * 8192) & 65535)
invoke(read(base + 0xEE000 + 0xF0, "Q")[0], ship, last * 8192)
assert hold() == (0, 0)
print(f"Voyage from 24 t, fish / salted / clay / milk remaining {crossing}")


# Run the installed SCHIFF header, volley branch and paid repair path.
# Use an isolated island list so subsequent cargo cases have clean state.
def exercise_fleet():
    world, island, city, hub, dock = 0x120000, 0x128000, 0x129000, 0x12D000, 0x12E000
    cpu.mem_map(world, 0x10000)
    saved = [(p, bytes(cpu.mem_read(p, size))) for p, size in (
        (ship, 0x300), (spec, 0x400), (player, 0x200), (base + 0xEE148, 8)
    )]
    put(player + 8, "I", 0)
    put(world + 0x6648, "Q", island)
    put(world + 0x6E40, "I", 1)
    put(island + 104, "Q", city)
    put(city + 0x28, "Q", player)
    put(city + 0x310, "QQ", hub - 8, hub)
    put(hub - 8, "Q", hub)
    put(hub + 0x18, "QQ", city, dock)
    put(hub + 10, "HH", 100, 100)
    put(dock, "Q", dock)
    put(dock + 0x88, "Q", dock + 0x200)
    put(dock + 0x200, "BIB", 0xB8, 1302, 0xC3)
    put(spec + 0x128, "Q", dock + 0x210)
    put(dock + 0x210, "BIB", 0xB8, 100, 0xC3)
    put(base + 0xEE148, "Q", dock + 0x215)  # hull refresh notification
    put(ship + 0x20, "Q", world)
    put(ship + 0xC0, "H", 50)
    put(ship + 0xCE, "B", 2)
    mag = ship + 0x2B9
    header = dock + 0x300

    def branch(start, success, empty):
        cpu.reg_write(UC_X86_REG_RSP, stack + 8)
        cpu.reg_write(UC_X86_REG_RBP, world)
        cpu.reg_write(UC_X86_REG_RDI, ship)
        cpu.reg_write(UC_X86_REG_RBX, ship)
        cpu.reg_write(UC_X86_REG_RDX, 5)
        hook = cpu.hook_add(UC_HOOK_CODE, lambda uc, *_: uc.emu_stop(), begin=base + empty, end=base + empty)
        cpu.emu_start(base + start, base + success, count=5000)
        cpu.hook_del(hook)
        pc = cpu.reg_read(UC_X86_REG_RIP) - base
        assert pc in (success, empty), hex(pc)
        return pc == success

    def fire():
        return branch(0x1B31F, 0x1B330, 0x1B681)

    def repair():
        return branch(0x1BFFF, 0x1C012, 0x1C0CD)

    def reload_ship():
        assert invoke(base + 0x1C8E0, ship, header) == 16
        expected = read(mag, "3B")
        put(mag, "3B", 32, 32, 4)
        invoke(base + 0x1C7A0, ship, header)
        assert read(mag, "3B") == expected

    def travel(place):
        put(ship + 0x28, "fff", place, 0, place)
        put(ship + 0x34, "f4xf", 1.0, 0.0)
        put(ship + 0x40, "ff", 1e6, 1)
        put(ship + 0x56, "H", 0)
        invoke(read(base + 0xEE0F0, "Q")[0], ship, 8192, steps=5000)
        assert read(ship + 0x56, "H") == (8192,)

    assert branch(0x1E1ED, 0x1E1F4, 0)
    assert read(mag, "3B") == (24, 16, 0)
    for _ in range(24):
        assert fire()
    assert not fire()
    for mission in range(4):
        put(ship + 0x2BC, "B", mission)
        reload_ship()
        assert read(ship + 0x2BC, "B") == (mission,)
    put(ship + 0x2BC, "B", 0)
    assert not fire()
    for g in (15, 23, 63, 70):
        put(bin_at(city, g), "I", ton)
    travel(300)
    assert not fire()
    put(city + 0x3320, "I", 15 | 1 << 7)
    travel(105)
    assert not fire() and read(bin_at(city, 23), "I") == (ton,)
    put(city + 0x3320, "I", 0)
    put(mag + 1, "B", 0)
    put(city + 0x28, "Q", player + 32)
    travel(105)
    assert read(mag, "3B") == (0, 0, 0)
    # Allied service draws the ally's real stock. A proposed alliance
    # alone cannot do so. Preserve the player's diplomatic table.
    ally = world + 0x2300
    relations = bytes(cpu.mem_read(player + 0x1de,6))
    put(ally+8,"I",1)
    put(city + 0x28, "Q", ally)
    put(player+0x1de,"3B",0,3,0)
    travel(105)
    assert read(mag,"3B") == (0,0,0)
    put(ally+0x1d9,"B",3)
    travel(105)
    assert read(mag,"3B")== (24,24,0)
    for g in (15,23,63):
        assert read(bin_at(city,g),"I")== (0,)
        put(bin_at(city,g),"I",ton)
    put(mag,"3B",0,0,0)
    cpu.mem_write(player+0x1de,relations)
    put(city + 0x28, "Q", player)
    travel(105)
    assert read(mag, "3B") == (24, 24, 0)
    for g in (15, 23, 63):
        assert read(bin_at(city, g), "I") == (0,)
    assert fire()
    put(mag + 1, "B", 0)
    assert not fire()
    put(player + 8, "I", 6)
    assert fire() and read(mag, "B") == (23,)
    put(player + 8, "I", 0)
    put(ship + 0x28, "fff", 105, 0, 105)
    assert not repair() and read(bin_at(city, 70), "I") == (ton,)
    put(bin_at(city, 73), "I", ton)
    assert repair()
    assert read(mag, "3B") == (23, 0, 4)
    reload_ship()
    for _ in range(4):
        assert repair()
    assert not repair() and read(ship + 0xC0, "H") == (74,)  # stock header quantizes 55 to 54
    for g in (70, 73):
        assert read(bin_at(city, g), "I") == (0,)
    # Departure policy on an actual owned route. Entry and retreat must
    # still work, and guard pointers must be re-read after a sinking.
    guard, node = dock + 0x500, dock + 0x900
    put(ship + 0xCE, "B", 0)
    put(ship + 0xCD, "B", 255)
    put(ship + 0x54, "H", 0x8011)
    put(ship + 0x278, "BB", 3, 3)
    put(ship + 0x150, "BxH", 41, ton)
    put(city + 0x3320, "I", 41 | 1 << 22)

    def sails():
        travel(105)
        return read(ship + 0x28, "f")[0] > 105

    assert not sails()
    put(guard, "Q", base + 0xEE000)
    put(guard + 0x28, "fff", 109, 0, 105)
    put(guard + 0x34, "f", 1.0)
    put(guard + 0xC0, "H", 100)
    put(guard + 0xCE, "B", 2)
    put(guard + 0x270, "Q", player)
    put(node + 16, "Q", guard)
    owner_head = read(player + 0x2E8, "Q")[0]
    put(player + 0x2E8, "Q", node)
    assert not sails()
    put(guard + 0x2B9, "BB", 1, 1)
    assert sails()
    put(guard + 0x34, "f", -1.0)
    assert not sails()
    # Depart from a standing start. The actual ship order handler receives
    # a sea waypoint via +1d0. The stub accepts this patch of open sea.
    put(world, "Q", world + 0x1000)
    put(world + 0x1330, "Q", dock + 0x219)
    put(dock + 0x219, "BIB", 0xB8, 2, 0xC3)
    put(guard + 0x20, "Q", world)
    put(guard + 0x34, "f", 0.0)
    assert sails()
    assert read(guard + 0x278,"H") == (1,)
    assert read(guard + 0x2BC,"B") == (2,)
    assert read(ship + 0x2BC,"B") == (1,)
    # Unloading at the free port must keep the convoy together for
    # the return trip, even if the merchant has emptied its holds.
    put(city + 0x3320, "I", 41)
    put(ship + 0x150, "BxH", 0, 0)
    assert sails()
    assert read(ship + 0x2BC, "B") == (1,)
    put(ship + 0x150, "BxH", 41, ton)
    put(guard + 0x278, "H", 0)
    put(guard + 0x2BC,"B",0)
    put(guard + 0x34, "f", 1.0)
    put(city + 0x3320, "I", 41 | 2 << 22)
    assert not sails()
    put(city + 0x3320, "I", 41 | 1 << 22)
    put(player + 0x2E8, "Q", owner_head)
    assert not sails()
    put(ship + 0x278, "BB", 1, 1)
    assert sails()
    assert read(ship + 0x2BC, "B") == (0,)
    put(ship + 0x278, "BB", 3, 3)
    travel(95)
    assert read(ship + 0x28, "f")[0] > 95
    for address, data in saved:
        cpu.mem_write(address, data)
    cpu.mem_unmap(world, 0x10000)
    print("Fleet withdrawal, port supplies, reserves, empty magazine reload and five paid repairs passed.")


exercise_fleet()


def route_record(g, quantity, unload):
    bp = stack + 0x200
    put(order + 8, "HH2xHBBBB", 709, 777, quantity, g & 255, 2, unload, 0)
    for reg, value in [
        (UC_X86_REG_RBP, bp),
        (UC_X86_REG_RCX, order),
        (UC_X86_REG_RSI, order),
        (UC_X86_REG_R14, remap),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(base + 0x8B825, base + 0x8B860, count=40)
    assert read(bp - 12, "H") == (g & 255,)
    put(order + 8, "12x")
    put(bp - 12, "H", g)
    cpu.reg_write(UC_X86_REG_RSI, order)
    cpu.emu_start(base + 0x8B74C, base + 0x8B785, count=48)
    product = 8 if g == 7 else g if g < 76 or g in cargo.CONSTRUCTION else 0
    assert read(order + 8, "HH2xHBBBB") == (709, 777, quantity, product, 2, unload, 0)


# Simulate arrival at each waypoint. Let the engine choose the holds
# and dispatch its normal port commands from the restored TRADE record.
def route_stop(city, g, quantity, unload, vessel=ship):
    route_record(g, quantity, unload)
    world = 0x110000
    put(world, "Q", world + 0x1000)
    put(world + 0x1208, "Q", base + 0xDDD80)
    put(stack + 0x200 + 0x77, "QQ", city, world)
    for reg, value in [
        (UC_X86_REG_RSP, stack - 8),
        (UC_X86_REG_RBP, stack + 0x200),
        (UC_X86_REG_R12, vessel),
        (UC_X86_REG_R13, order),
        (UC_X86_REG_R14, 0),
        (UC_X86_REG_R15, spec),
        (UC_X86_REG_RBX, read(order + 14, "H")[0] * ton),
    ]:
        cpu.reg_write(reg, value)
    entry = 0x8B32F if read(order + 18, "B")[0] else 0x8B1AA
    cpu.emu_start(base + entry, base + 0x8B452, count=5000)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0x8B452


# The hold selector calls the external C runtime to copy the list.
def copy_holds(cpu, address, size, data):
    dst, source, length = (
        cpu.reg_read(r) for r in (UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_R8)
    )
    assert 0 < length <= 32
    cpu.mem_write(dst, bytes(cpu.mem_read(source, length)))
    cpu.reg_write(UC_X86_REG_RAX, dst)
    sp = cpu.reg_read(UC_X86_REG_RSP)
    cpu.reg_write(UC_X86_REG_RSP, sp + 8)
    cpu.reg_write(UC_X86_REG_RIP, read(sp, "Q")[0])


copy_hook = cpu.hook_add(
    UC_HOOK_CODE, copy_holds, begin=base + 0xE62F0, end=base + 0xE62F0
)
for first in (90, 92, 94):
    for g in (first, first + 1):
        put(bin_at(src, g), "I", (g - 89) * ton + 17)
        put(bin_at(dest, g), "I", 31)
        route_stop(src, g, g - 89, 0)
        assert read(bin_at(src, g), "I") == (17,)
    for slot in range(4):
        roundtrip(slot)
    for g in (first + 1, first):
        assert (g, (g - 89) * ton) in [hold(i) for i in range(4)]
        route_stop(dest, g, g - 89, 1)
        assert read(bin_at(dest, g), "I") == ((g - 89) * ton + 31,)
    assert all(hold(i) == (0, 0) for i in range(4))
# Private stock limits use the market building command. Public prices
# and quantities can stay entirely different or be absent.
def limit(city, good, mode, code):
    hub = 0x103700
    put(hub, "Q", base + 0xF7A40)
    put(hub + 0x18, "Q", city)
    for slot in (0x1C0, 0x1C8):
        assert retail(hub, slot, 0x72, good | mode << 7 | code << 9)


# A fractional surplus must stay ashore. A second hold must see the
# remaining allowance, not a second copy of the original request.
for g in (13, 63, 95):
    put(src + 0x1A8, "B", 1)
    limit(src, g, 0, 9)
    limit(dest, g, 1, 11)
    put(src + 0x130, "HHI", 18, g, 35 * ton)
    put(dest + 0x118, "B", 1)
    put(dest + 0x60, "HHI", 24, g, 17 * ton)
    put(bin_at(src, g), "I", 40 * ton + 17)
    put(bin_at(dest, g), "I", 2 * ton + 41)
    route_stop(src, g, 42, 0)
    assert read(bin_at(src, g), "I") == (9 * ton + 17,)
    assert sum(hold(i)[1] for i in range(4)) == 31 * ton
    route_stop(src, g, 42, 0)
    route_stop(dest, g, 42, 1)
    route_stop(dest, g, 42, 1)
    assert read(bin_at(dest, g), "I") == (10 * ton + 41,)
    assert sum(hold(i)[1] for i in range(4)) == 23 * ton
    put(bin_at(dest, g), "I", 3 * ton)
    route_stop(dest, g, 42, 1)
    assert read(bin_at(dest, g), "I") == (11 * ton,)
    for slot in range(4):
        if hold(slot)[1]:
            transfer(dest, g, 25, True, slot)
        assert not hold(slot)[1]
    assert read(bin_at(dest, g), "I") == (26 * ton,)
    limit(src, g, 0, 0)
    limit(dest, g, 1, 0)
    put(src + 0x1A8, "B", 0)
    put(dest + 0x118, "B", 0)
    put(src + 0x130, "Q", 0)
    put(dest + 0x60, "Q", 0)

# A town buying its own supplies should not immediately ship them back.
# Only rival ports use the public bid as their own route floor.
put(src + 0x118, "B", 1)
put(src + 0x60, "HHI", 18, 63, 5 * ton)
for seat in (0, 7, 8, 9, 1, 2, 3):
    put(player + 8, "I", seat)
    put(bin_at(src, 63), "I", 7 * ton)
    put(bin_at(dest, 63), "I", 0)
    route_stop(src, 63, 7, 0)
    assert sum(hold(i)[1] for i in range(4)) == (2 if seat in (1, 2, 3) else 7) * ton
    route_stop(dest, 63, 7, 1)
    assert not sum(hold(i)[1] for i in range(4))
put(player + 8, "I", 0)
put(src + 0x118, "B", 0)
put(src + 0x60, "Q", 0)
print("Automatic route floors, ceilings, repeated calls, drawdown and manual override passed.")

# Replay the live Weakville / Cembridge run with two 50 t actions.
# A second unchanged circuit must leave ten tonnes at sea. Raising
# only the destination target by five must release exactly five.
limit(src, 41, 0, 15)
put(bin_at(src, 41), "I", 45 * ton)
put(bin_at(dest, 41), "I", 25 * ton)
for target in (35, 35, 40):
    limit(dest, 41, 1, 17 if target == 35 else 18)
    route_stop(src, 41, 50, 0)
    route_stop(dest, 41, 50, 1)
    assert read(bin_at(src, 41), "I") == (25 * ton,)
    assert read(bin_at(dest, 41), "I") == (target * ton,)
    assert sum(hold(i)[1] for i in range(4)) == (45 - target) * ton
put(src + 0x1A8, "B", 0)
put(dest + 0x118, "B", 0)
put(src + 0x130, "Q", 0)
put(dest + 0x60, "Q", 0)
limit(src, 41, 0, 0)
limit(dest, 41, 1, 0)
route_stop(dest, 41, 50, 1)
assert read(bin_at(dest, 41), "I") == (45 * ton,)
assert not sum(hold(i)[1] for i in range(4))
print("Three two-island trips reproduced the live 70 t balance.")

# Back-to-back calls with two distinct hulls, then a lost return leg.
other_ship = 0x120000
cpu.mem_map(other_ship, 0x1000)
cpu.mem_write(other_ship, bytes(cpu.mem_read(ship, 0x300)))
limit(src, 41, 0, 15)
limit(dest, 41, 1, 17)
put(bin_at(src, 41), "I", 45 * ton)
put(bin_at(dest, 41), "I", 25 * ton)
for vessel in (ship, other_ship):
    route_stop(src, 41, 12, 0, vessel)
assert read(bin_at(src, 41), "I") == (25 * ton,)
for vessel in (other_ship, ship):
    route_stop(dest, 41, 12, 1, vessel)
assert read(bin_at(dest, 41), "I") == (35 * ton,)
assert sum(hold(i)[1] for i in range(4)) == 10 * ton
assert not any(read(other_ship + 0x152 + i * 24, "H")[0] for i in range(4))
cpu.mem_unmap(other_ship, 0x1000)
for i in range(4):
    roundtrip(i)
route_stop(src, 41, 12, 0)
assert read(bin_at(src, 41), "I") == (25 * ton,)
limit(src, 41, 0, 0)
limit(dest, 41, 1, 0)
route_stop(dest, 41, 12, 1)
assert read(bin_at(dest, 41), "I") == (45 * ton,)
print("Two hulls shared one reserve and landing target across a skipped trip and reload.")

# The automatic route may take a surplus, never the material needed for
# the rival's next church. Own manual transfers are still unrestricted.
put(player + 8, "I", 2)
put(bin_at(src, 43), "I", 29 * ton + 43)
put(bin_at(dest, 43), "I", 0)
route_stop(src, 43, 22, 0)
assert read(bin_at(src, 43), "I") == (24 * ton + 43,)
assert sum(hold(i)[1] for i in range(4)) == 5 * ton
route_stop(dest, 43, 22, 1)
assert read(bin_at(dest, 43), "I") == (5 * ton,)
put(player + 8, "I", 0)
cpu.hook_del(copy_hook)
print(
    "All six materials passed automatic loading, hold reload and automatic unloading."
)


# Recreate the occupied settler and next-rank demand records observed in
# Spice Coast. AnnoWelt evaluates the food, shopping and service thresholds,
# ownership and Plus bill. Supply the milestone mask and stub the city permit and enqueue methods.
def promotion_test():
    town, owner, home, needs, records = 0x120000, 0x124000, 0x124100, 0x124200, 0x125000
    cpu.mem_map(town, 0x6000)
    methods = owner + 0x600
    put(town, "Q", methods)
    put(town + 0x28, "Q", owner)
    put(home, "Q", base + 0xF9EE8)
    put(home + 0x18, "Q", town)
    put(home + 0x48, "Q", needs)
    put(home + 0x50, "HH", 15 * 64, 15 * 64)
    put(needs + 0x118, "Q", records)
    put(needs + 0xC8, "H", 15)
    goods = [26, 24, 40, 45, 27, 33, 28, 30, 31, 76, 82, 80, 83]
    rates = [37, 37, 37, 37, 12, 20, 8, 16, 16, 20, 41, 20, 41]
    put(needs, "3B", 1, 0, len(goods))
    put(needs + 3, "96B", *([255] * 96))
    for i, good in enumerate(goods):
        put(needs + 3 + good, "B", i)
        put(needs + 0x64 + 4 * i, "BxH", good, rates[i])
    citizen = needs + 0x120
    for i, good in enumerate(
        [26, 24, 40, 25, 45, 33, 28, 30, 31, 35, 34, 76, 83, 80, 77, 81]
    ):
        put(citizen + 0x64 + 4 * i, "BB", good, int(good not in (35, 34, 77, 81)))
    put(citizen + 0xCC, "BB", 11, 16)
    for i, threshold in enumerate((15, 13, 10)):
        put(citizen + 0xCF + 21 * i, "21B", *(int(j >= threshold) for j in range(21)))
    for slot, code in {
        0x40: "4889c8c3",  # city profile
        0x98: "49c74008ffff0000c3",  # all settler needs active
        0x130: "0fb64130c3",  # construction permit
        0x138: "ff41348b4138c3",  # count enqueue attempts and return result
    }.items():
        target = methods + 0x200 + 2 * slot
        put(methods + slot, "Q", target)
        cpu.mem_write(target, bytes.fromhex(code))
    entry = base + 0x888A8 + read(base + 0x888A4, "i")[0]
    nail = bin_at(town, 73)

    def check(
        seat=1,
        skip=(),
        nails=ton + 17,
        permit=1,
        success=1,
        dish=True,
        expected=0,
        luxury=30,
    ):
        put(owner + 8, "I", seat)
        put(town + 0x30, "III", permit, 0, success)
        put(nail, "I", nails)
        for i, good in enumerate(goods):
            missing = (
                good in skip or good == 45 or (good in (30, 31) and good != luxury)
            )
            amount = 0 if missing else rates[i] * (27 if i < 3 else 80)
            put(home + 0x54 + 2 * i, "H", amount)
        # Three staples, smoked meat and carrots.
        put(home + 0x74, "I", (1 << 6) | (int(dish) << 10))
        assert not invoke(entry, home, 0, steps=5000)
        assert read(town + 0x34, "I") == (expected,)
        assert read(nail, "I") == (nails - expected * success * ton,)

    for seat in (0, 7, 8, 9):
        check(seat)
    for missing in ((83,), (80,), (76,), (30,), (26, 40, 24)):
        check(skip=missing)
    check(luxury=31, expected=1)
    check(dish=False)
    check(nails=ton - 1)
    check(permit=0)
    check(success=0, expected=1)
    for seat in (1, 2, 3):
        check(seat, expected=1)
    cpu.mem_unmap(town, 0x6000)


promotion_test()
print(
    "Settler advancement checked for food, trade, services, player seats and paid orders."
)

# Give the native transfer command two simulated players with separate
# balances and controllable diplomacy. The port, price/reserve logic,
# order lists, ship and all inventory operations run from AnnoWelt.
captain, mayor, methods = 0x10C000, 0x10D000, 0x10E000
for player in (captain, mayor):
    put(player, "Q", methods)
for slot, code in {
    0x98: "31c049894008c3",  # non-faction player, no event sink
    0x100: "8b4108c3",  # relationship
    0x150: "31c0c3",  # no special contract
    0xC8: "8b410cc3",  # treasury
    0xD0: "01510cc3",
    0xD8: "29510cc3",
    0x140: "31c0c3",  # statistics
    0x138: "c3",
}.items():
    address = methods + 0x200 + 2 * slot
    put(methods + slot, "Q", address)
    cpu.mem_write(address, bytes.fromhex(code))
put(ship + 0x270, "Q", captain)
put(dest + 0x28, "Q", mayor)
put(dest + 0x50, "Q", base + 0xFC888)
put(dest + 0x120, "Q", base + 0xFC8A8)
put(dest + 0x118, "B", 6)
put(dest + 0x1A8, "B", 4)
for offset, count in [(0x128, 4), (0x58, 6)]:
    for i in range(count):
        put(dest + offset + 16 * i, "Q", base + 0xFC850)
ask = dest + 0x128 + 16 * 3
bid = dest + 0x58 + 16 * 5


def balances():
    return tuple(read(p + 12, "I")[0] for p in (captain, mayor))


for g in (*range(1, 56), *cargo.GOODS):
    price = 40 + g
    if g in (35, 39):
        put(bin_at(dest, 71), "I", ton)
    put(dest + 0x740, "II", 0, 0)
    put(captain + 8, "II", 0, 1000)
    put(mayor + 12, "I", 1000)
    put(bin_at(dest, g), "I", 10 * ton)
    put(ask, "QHHI", base + 0xFC850, price, g, 6 * ton)
    put(bid, "QHHI", base + 0xFC850, price, 0, 10 * ton)
    assert transfer(dest, g, 1, price=price) == 0  # no agreement
    put(captain + 8, "I", 3)
    put(captain + 12, "I", price - 1)
    assert transfer(dest, g, 1, price=price) == 0
    put(captain + 12, "I", 1000)
    assert transfer(dest, g, 1, price=price + 1) == 0
    assert balances() == (1000, 1000) and hold()[1] == 0, (g, balances(), hold())
    if g in (35, 39):
        assert read(bin_at(dest, 71), "I") == (ton,)
        put(bin_at(dest, 71), "I", 63)
        assert transfer(dest, g, 8, price=price) == 0
        assert balances() == (1000, 1000)
        put(bin_at(dest, 71), "I", ton)
    assert transfer(dest, g, 8, price=price) == 4 * ton, (g, balances(), hold())
    if g in (35, 39):
        assert read(bin_at(dest, 71), "I") == (0,)
    assert read(bin_at(dest, g), "I") == (6 * ton,)
    assert balances() == (1000 - 4 * price, 1000 + 4 * price)
    assert read(dest + 0x740, "II") == (0, 4 * price)
    assert hold() == (g, 4 * ton)
    assert transfer(dest, g, 1, True, price=price) == 0  # no buy order
    put(ask + 10, "H", 0)
    put(bid + 10, "H", g)
    put(mayor + 12, "I", price - 1)
    assert transfer(dest, g, 1, True, price=price) == 0
    put(mayor + 12, "I", 1000 + 4 * price)
    assert transfer(dest, g, 1, True, price=price - 1) == 0
    assert transfer(dest, g, 4, True, price=price) == 4 * ton
    assert read(bin_at(dest, g), "I") == (10 * ton,) and hold() == (0, 0)
    assert balances() == (1000, 1000)
    assert read(dest + 0x740, "II") == (4 * price, 4 * price)
print("Foreign purchase and sale passed for 81 goods.")

# A foreign merchant arrives with no other demands on the test treasury.
# Recheck the order at payment, including the native pre-sale subtraction.
put(mayor + 8, "II", 1, 2000)
put(captain + 12, "I", 2000)
put(ask, "QHHI", base + 0xFC850, 10, 43, 11 * ton)
put(bid, "QHHI", base + 0xFC850, 10, 0, 0)
put(bin_at(dest, 43), "I", 30 * ton)
assert transfer(dest, 43, 20, price=10) == 6 * ton
assert read(bin_at(dest, 43), "I") == (24 * ton,)
assert balances() == (1940, 2060)
assert hold() == (43, 6 * ton)
put(ask + 10, "H", 0)
put(bid + 10, "HI", 43, 40 * ton)
put(mayor + 12, "I", 1080)
assert transfer(dest, 43, 6, True, price=10) == 2 * ton
assert hold() == (43, 4 * ton)
assert balances() == (1960, 1060)
put(mayor + 8, "II", 0, 2000)
assert transfer(dest, 43, 4, True, price=10) == 4 * ton
assert hold() == (0, 0)
put(mayor + 12, "I", 1000)
put(captain + 12, "I", 1000)
print("Rival freight respected local reserves and working capital at payment.")

# Packaging constrains foreign purchases only. Half a tonne of barrels
# permits two tonnes of loose wine. A ship returning home pays no extra.
put(ask, "QHHI", base + 0xFC850, 30, 39, 3 * ton)
put(bid + 10, "H", 0)
put(bin_at(dest, 39), "I", 10 * ton)
put(bin_at(dest, 71), "I", ton // 2)
assert transfer(dest, 39, 7, price=30) == 2 * ton
assert balances() == (940, 1060)
assert read(bin_at(dest, 71), "I") == (0,)
assert read(bin_at(dest, 39), "I") == (8 * ton,)
put(ship + 0x270, "Q", mayor)
assert transfer(dest, 39, 2, True) == 2 * ton
assert transfer(dest, 39, 6) == 6 * ton
assert transfer(dest, 39, 6, True) == 6 * ton
assert read(bin_at(dest, 71), "I") == (0,) and balances() == (940, 1060)
put(ship + 0x270, "Q", captain)
put(ask + 10, "H", 0)
print("Foreign packing, sale limits and domestic wine transfers passed.")

# The native shipyard vtable checks the launch and inserts the order.
# Supply only an island, a specification and a one-entry queue limit.
yard, yard_defs = 0x11C000, 0x11C400
put(yard, "Q", base + 0xF97C8)
put(yard + 0x18, "QQ", dest, yard_defs)
put(yard_defs, "Q", yard_defs)
put(dest + 0x20, "Q", yard_defs)
for slot, code in {
    0x38: "4889c8c3",  # island world
    0xE0: "4889c8c3",  # hull spec
    0x118: "31c0c3",   # unarmed
    0x130: "31c085d20f94c0c1e008c3",  # materials 1 t each, no gold
    0x138: "8d4229c3",  # tools, timber, bricks
    0x190: "b801000000c3",
}.items():
    put(yard_defs + slot, "Q", yard_defs + 0x200 + slot * 2)
    cpu.mem_write(yard_defs + 0x200 + slot * 2, bytes.fromhex(code))
check_ship = read(base + 0xF97C8 + 0x1C0, "Q")[0]
order_ship = read(base + 0xF97C8 + 0x1C8, "Q")[0]
for action in range(122, 128):
    boards, cost = (n * ton for n in HULLS[action - 122])
    put(bin_at(dest, 70), "I", 2 * boards)
    put(yard + 0x38, "B", 0)
    for g in (41, 42, 43):
        put(bin_at(dest, g), "I", 3 * ton)
    put(bin_at(dest, 73), "I", cost - 1)
    assert not invoke(check_ship, yard, action)
    assert not invoke(order_ship, yard, action)
    assert read(bin_at(dest, 73), "I") == (cost - 1,)
    put(bin_at(dest, 73), "I", 2 * cost)
    put(bin_at(dest, 70), "I", boards - 1)
    assert not invoke(check_ship, yard, action)
    assert not invoke(order_ship, yard, action)
    assert read(bin_at(dest, 73), "I") == (2 * cost,)
    put(bin_at(dest, 70), "I", 2 * boards)
    assert invoke(check_ship, yard, action)
    assert invoke(order_ship, yard, action) == yard + 0x28
    assert not invoke(order_ship, yard, action)  # full queue
    assert read(bin_at(dest, 73), "I") == (cost,)
    assert read(bin_at(dest, 70), "I") == (boards,)
    assert read(yard + 0x30, "B") == (action,)
    for g in (41, 42, 43):
        assert read(bin_at(dest, g), "I") == (2 * ton,)
put(dest + 0x20, "Q", 0)
print("Six ship orders checked plank and nail costs, shortages, occupied queues and normal materials.")

# Execute the installed planner with an empty port, its normal city
# methods and no tools to build. Confirm a real ship can fill the bid.
saved_dest = bytes(cpu.mem_read(dest, 0x3320))
saved_mayor = bytes(cpu.mem_read(mayor, 16))
mock = 0x118000
put(dest + 0x20, "Q", mock)
put(mock + 16, "Q", mock + 128)
put(mock + 32, "Q", mock + 64)
put(dest + 0x310, "QQ", mock + 32, mock + 40)
put(mock + 64 + 0x18, "QQ", dest, mock + 128)
put(mock + 128, "Q", mock + 128)
put(mock + 128 + 0x88, "Q", mock + 0x200)
put(mock + 0x200, "BIB", 0xB8, 1301, 0xC3)
put(mayor + 8, "II", 1, 2000)
cpu.mem_write(dest + 0x478, bytes(56 * 12))
cpu.mem_write(dest + 0x3260, bytes(192))
for i in range(6):
    put(dest + 0x60 + 16 * i, "HHI", 0, 0, 0)
put(dest + 0x60, "HHI", 72, 42, 5 * ton)
put(dest + 0xE, "H", 0)
tick = base + 0xAD3F0 + read(base + 0xAD3EC, "i")[0]


def plan_port():
    put(stack, "Q", stop)
    for reg, value in [
        (UC_X86_REG_RCX, dest),
        (UC_X86_REG_RDX, mock + 0x400),
        (UC_X86_REG_R8, 0),
        (UC_X86_REG_R9, 0),
        (UC_X86_REG_RSP, stack),
    ]:
        cpu.reg_write(reg, value)
    cpu.emu_start(tick, stop, count=20000)
    assert cpu.reg_read(UC_X86_REG_RIP) == stop


plan_port()
assert read(dest + 0x70, "HHI") == (56, 26, 6 * ton), read(dest + 0x70, "HHI")
put(ship + 0x150, "BxH", 26, 6 * ton)
assert transfer(dest, 26, 6, True, price=56) == 6 * ton
assert read(bin_at(dest, 26), "I") == (6 * ton,)
plan_port()
assert read(dest + 0x70, "HHI") == (0, 0, 0)
assert read(dest + 0x60, "HHI") == (72, 42, 5 * ton)
assert read(mayor + 12, "I") == (2000 - 6 * 56,)
# Supply a settler milestone through the simulated owner's profile.
# Exercise the city's real order slots, trade permissions and transfers.
gate = read(methods + 0x98, "Q")[0]
saved_gate = bytes(cpu.mem_read(gate, 9))
cpu.mem_write(gate, bytes.fromhex("49c7400814000000c3"))
cpu.ctl_remove_cache(gate, gate + 9)
put(mayor + 12, "I", 6000)
put(bin_at(dest, 24), "I", 24 * ton)
plan_port()
assert read(dest + 0x70, "HHI") == (43, 28, 4 * ton)
assert read(dest + 0x80, "HHI") == (48, 41, 20 * ton)
assert read(dest + 0x90, "HHI") == (12, 43, 28 * ton)
plan_port()
plan_port()
assert read(dest + 0x70, "HHI") == (39, 7, 4 * ton)
assert read(dest + 0x80, "HHI") == (48, 41, 20 * ton)
assert read(dest + 0x130, "HHI") == (22, 24, 16 * ton)
cpu.mem_write(gate, saved_gate)
cpu.ctl_remove_cache(gate, gate + 9)
put(ship + 0x150, "BxH", 41, 20 * ton)
before = balances()
assert transfer(dest, 41, 20, True, price=48) == 20 * ton
assert balances() == (before[0] + 960, before[1] - 960)
# Use a whole-ton load after the accounting tick has applied spoilage.
put(bin_at(dest, 24), "I", 24 * ton)
assert transfer(dest, 24, 20, price=22) == 8 * ton
assert read(bin_at(dest, 24), "I") == (16 * ton,)
assert balances() == (before[0] + 784, before[1] - 784)
put(ship + 0x150, "BxH", 0, 0)
# Only rival seats budget existing orders. Exercise the installed
# accounting pass between planning ticks so no new orders are created.
put(dest + 0xE, "H", 8000)
put(dest + 0x70, "HHI", 48, 41, 44 * ton)
put(dest + 0x80, "HHI", 37, 15, 40 * ton)
for seat in [0, 7, 8, 9, 5]:
    put(mayor + 8, "II", seat, 1960)
    plan_port()
    assert read(dest + 0x70, "HHI") == (48, 41, 44 * ton)
    assert read(dest + 0x80, "HHI") == (37, 15, 40 * ton)
put(mayor + 8, "I", 2)
plan_port()
assert read(dest + 0x70, "HHI") == (48, 41, 25 * ton)
assert read(dest + 0x80, "HHI") == (37, 15, 3 * ton)
assert read(bin_at(dest, 41), "I") == (20 * ton,)
assert read(mayor + 12, "I") == (1960,)
# Replay a late bid rewrite observed at 38:30 in Spice Coast. Give
# the trader the actual larger hold. No tick between quote and delivery.
put(spec + 0x200 + 0x110, "BIB", 0xB8, 50 * ton, 0xC3)
cpu.ctl_remove_cache(spec + 0x310, spec + 0x316)
put(mayor + 12, "I", 17408)
put(bin_at(dest, 41), "I", 7 * ton)
put(dest + 0x70, "HHI", 49, 41, 44 * ton)
put(dest + 0x80, "HHI", 37, 15, 32 * ton)
put(ship + 0x150, "BxH", 41, 50 * ton)
before = balances()
assert transfer(dest, 41, 37, True, price=49) == 21 * ton
assert hold() == (41, 29 * ton)
assert read(bin_at(dest, 41), "I") == (28 * ton,)
put(ship + 0x150, "BxH", 15, 31 * ton)
assert transfer(dest, 15, 30, True, price=37) == 10 * ton
assert hold() == (15, 21 * ton)
assert balances() == (before[0] + 1399, before[1] - 1399)
put(mayor + 12, "I", 1000)
put(bin_at(dest, 15), "I", 0)
assert transfer(dest, 15, 10, True, price=37) == 0
put(mayor + 8, "I", 7)
assert transfer(dest, 15, 15, True, price=37) == 15 * ton
put(ship + 0x150, "BxH", 0, 0)
put(spec + 0x310, "BIB", 0xB8, 25 * ton, 0xC3)
cpu.ctl_remove_cache(spec + 0x310, spec + 0x316)
print("Paid tools, sale reserves, late rival bid rewrites and human orders passed.")
# Call the installed city preview with a deterministic site validator
# in the emulator. Its return value echoes the flags so we can detect a
# lost argument, a bypassed rejection or a changed success value.
preview = read(base + 0xFC678 + 0x148, "Q")[0]
validator = base + 0xA99D0
saved_check = bytes(cpu.mem_read(validator, 4))
cpu.mem_write(validator, bytes.fromhex("4489c0c3"))
site = mock + 0x210
for ident, (_, *costs) in BILLS.items():
    put(site, "H", ident)
    goods = MATERIALS[1:]
    flags = 1 << 24
    for g, n in zip(goods, costs):
        put(bin_at(dest, g), "I", n * ton)
    for g, n in zip(goods, costs):
        if not n:
            continue
        put(bin_at(dest, g), "I", n * ton - 1)
        assert not invoke(preview, dest, site, flags)
        put(bin_at(dest, g), "I", n * ton)
    # Hover, cancel and retry, including a rejected native site. Only the
    # final paid command may reduce stock. Keep fractional remainders.
    for g, n in zip(goods, costs):
        put(bin_at(dest, g), "I", n * ton + 17)
    for mode in (flags, 0, flags):
        assert invoke(preview, dest, site, mode) == mode
        assert all(
            read(bin_at(dest, g), "I") == (n * ton + 17,) for g, n in zip(goods, costs)
        )
    cpu.reg_write(UC_X86_REG_RSP, stack - 8)
    cpu.reg_write(UC_X86_REG_RSI, dest)
    cpu.reg_write(UC_X86_REG_R15, site)
    prior = read(dest + 0x3388, "I")[0]
    cpu.reg_write(UC_X86_REG_RAX, 325)
    cpu.emu_start(base + 0xAA01D, base + 0xAA022, count=500)
    assert cpu.reg_read(UC_X86_REG_RIP) == base + 0xAA022
    assert read(dest + 0x3388, "I") == (prior + 325,)
    assert cpu.reg_read(UC_X86_REG_RBX) == 41
    assert all(read(bin_at(dest, g), "I") == (17,) for g in goods)
    assert bool(invoke(preview, dest, site, flags)) == (not any(costs))
    for g in goods:
        put(bin_at(dest, g), "I", 0)
print(
    f"{len(BILLS)} construction recipes checked for shortages and one-time charges."
)
put(site, "H", 809)
put(mock + 0x200, "BIB", 0xB8, 809, 0xC3)
cpu.ctl_remove_cache(mock + 0x200, mock + 0x206)
put(mock + 0x220, "3Q", *([mock + 64] * 3))
put(dest + 0x2E0, "QQ", mock + 0x220, mock + 0x238)
put(dest + 0x2B0, "QQ", mock + 0x240, mock + 0x240)
for seat in (0, 1, 2, 3, 7, 8, 9):
    put(mayor + 8, "I", seat)
    assert invoke(preview, dest, site, 0) == 0
    flags = 1 << 25
    assert invoke(preview, dest, site, flags) == (0 if seat in (1, 2, 3) else flags)
put(mayor + 8, "I", 1)
put(site, "H", 708)
assert invoke(preview, dest, site, flags) == flags
# The AI needs a connected road beside the smokehouse, toolsmith or burner.
# Restore a missing segment and verify both human and computer previews.
tiles = mock + 0x800
put(mock + 8, "4HQ", 0, 0, 12, 12, tiles)
put(tiles + 8 * (12 * 4 + 3), "H", 1303)
put(tiles + 8 * (12 * 4 + 5), "H", 2501)
# Every rotation accepts the very first lane along its north edge.
catalogue = read_entries(game / "Anlagen.dat")
for workshop in (1042, 1043, 1019, 1035, *range(1048, 1054), 1055, 1058):
    for turn in range(4):
        width, _ = dimensions(workshop, turn)
        mask = entry_fields(catalogue[workshop])[b"HEAD"][32 + turn]
        assert mask == (1 << width) - 1
        put(site, "4H", workshop, 5, 5, turn)
        put(tiles + 8 * (12 * 4 + 4), "H", 1)
        put(mayor + 8, "I", 7)
        assert invoke(preview, dest, site, flags) == flags
        put(mayor + 8, "I", 1)
        assert invoke(preview, dest, site, flags, steps=2500) == 0
        put(tiles + 8 * (12 * 4 + 4), "H", 2502)
        put(tiles + 8 * (12 * 4 + 3), "H", 1304)
        assert invoke(preview, dest, site, flags, steps=2500) == 0
        put(tiles + 8 * (12 * 4 + 3), "H", 1303)
        assert invoke(preview, dest, site, flags, steps=2500) == flags
put(site + 6, "H", 0)
# The AI can wait for a supply of iron. Its own deficit must never
# disable a human player's weapon workshop preview.
put(site, "H", 1037)
put(mayor + 8, "II", 1, 9000)
put(bin_at(dest, 41), "I", 12 * ton)
put(bin_at(dest, 42), "I", 10 * ton)
put(bin_at(dest, 15), "I", 7 * ton)
put(dest + 0x748, "III", 200, 30, 7 * 270)
assert invoke(preview, dest, site, flags) == 0
put(bin_at(dest, 15), "I", 8 * ton)
put(bin_at(dest, 23), "I", 2 * ton - 1)
assert invoke(preview, dest, site, flags) == 0
put(bin_at(dest, 23), "I", 2 * ton)
assert invoke(preview, dest, site, flags) == flags
put(dest + 0x750, "I", 7 * 269)
assert invoke(preview, dest, site, flags) == 0
put(mayor + 8, "I", 0)
assert invoke(preview, dest, site, flags) == flags
cpu.mem_write(validator, saved_check)
cpu.ctl_remove_cache(validator, validator + 4)
print("AI farm budget preserved human previews, blocked sites and field orders.")
cpu.mem_write(dest, saved_dest)
cpu.mem_write(mayor, saved_mayor)
cpu.mem_write(mock, bytes(4096))
print(
    "Rival bought six tonnes from a ship and retired its bid without altering an existing order."
)

# Run the free trader's actual decisions at a port. Simulate only its
# world registry, orders, stock and diplomacy.

world, fleet, agent, trader = 0x110000, 0x111000, 0x112000, 0x113000
put(agent, "Q", world)
put(world, "Q", fleet)
put(fleet + 0x208, "Q", base + 0xDDD80)
for slot, value in [
    (0x148, world),
    (0x10, ship),
    (0x48, world),
    (0x1F8, dest),
    (0x150, world),
    (0x18, mayor),
]:
    address = fleet + 0x300 + 2 * slot
    put(fleet + slot, "Q", address)
    put(address, "BIB", 0xB8, value, 0xC3)
put(methods + 0x88, "Q", methods + 0x200 + 2 * 0x140)
for module, buy, sell in [
    ("CompLogic.dll", 0x43500, 0x431A0),
    ("CompLogicClassic.dll", 0x407B0, 0x40430),
]:
    payload = (game / module).read_bytes()
    assert hashlib.sha256(payload).hexdigest() == profile["files"][module]["plus"]
    ai = PE(payload)
    start = 0x200000
    cpu.mem_map(start, ai.image_size)
    for section in ai.sections:
        off = section["raw"]
        cpu.mem_write(start + section["rva"], payload[off : off + section["raw_size"]])

    def visit(rva, start=start, module=module):
        put(stack, "Q", stop)
        for reg, value in [
            (UC_X86_REG_RCX, agent),
            (UC_X86_REG_RDX, trader),
            (UC_X86_REG_R9, trader + 0x90),
            (UC_X86_REG_RSP, stack),
            (UC_X86_REG_XMM2, 0x3F800000),
        ]:
            cpu.reg_write(reg, value)
        try:
            cpu.emu_start(start + rva, stop, count=10000)
        except Exception:
            print(module, hex(rva), hex(cpu.reg_read(UC_X86_REG_RIP) - start))
            raise
        assert cpu.reg_read(UC_X86_REG_RIP) == stop

    for g, price in cargo.PRICES.items():
        put(captain + 12, "I", 10000)
        put(mayor + 12, "I", 10000)
        put(bin_at(dest, g), "I", 12 * ton)
        low, high = price * 70 // 100, price
        put(ask + 8, "HHI", low, g, 2 * ton)
        put(bid + 8, "HHI", high, 0, 12 * ton)
        # Let the merchant calculate its shopping list from a real bid at
        # the other simulated port. A zero-demand visit must leave it empty.
        put(src + 0x50, "Q", base + 0xFC888)
        put(src + 0x58, "QHHI", base + 0xFC850, high, g, 30 * ton)
        put(bin_at(src, g), "I", 0)
        record = trader + 0x90 + 8 * g
        put(record, "Q", 0)
        visit(buy)
        assert hold() == (0, 0)
        for reg, value in [
            (UC_X86_REG_RSP, stack + 8),
            (UC_X86_REG_RSI, trader),
            (UC_X86_REG_RBP, 0),
            (UC_X86_REG_R13, src + 0x50),
            (UC_X86_REG_R12, src),
            (UC_X86_REG_R15, src),
            (UC_X86_REG_XMM6, 0x3F800000),
        ]:
            cpu.reg_write(reg, value)
        scan, end = (
            (0x42CD0, 0x42DC0) if module == "CompLogic.dll" else (0x40170, 0x40291)
        )
        cpu.emu_start(start + scan, start + end, count=300)
        total, quantity, count, disabled = read(record, "IHBB")
        assert (total, count, disabled) == (high, 1, 0) and quantity > 3, (
            module,
            g,
            total,
            quantity,
            count,
        )
        tonnes = min(quantity, 10)
        visit(buy)
        assert hold() == (g, tonnes * ton), (module, g, hold(), balances())
        put(ask + 10, "H", 0)
        put(bid + 10, "H", g)
        visit(sell)
        if module == "CompLogicClassic.dll" and g in (67, 90, 91, 93):
            # Classic offers 97% at a four-coin spread. The remaining tonne
            # stays on the ship until the port improves its bid.
            assert hold() == (g, ton) and read(bin_at(dest, g), "I") == (11 * ton,)
            put(bid + 8, "H", high + (6 if g >= 90 else 1))
            visit(sell)
        assert hold() == (0, 0), (module, g, hold(), balances())
        assert read(bin_at(dest, g), "I") == (12 * ton,)
        profit = tonnes * (high - low)
        if module == "CompLogicClassic.dll" and g in (67, 90, 91, 93):
            profit += 6 if g >= 90 else 1
        assert balances() == (10000 + profit, 10000 - profit)
    cpu.mem_unmap(start, ai.image_size)
    print(module, "free trader completed port exchanges for every Plus good.")

# Serialize and restore the last slot of both order lists. Include the
# native WARETYPE remapping and put a canary after the retail stock array.
put(dest + 0x718, "32I", *([0xA5A5A5A5] * 32))
# Test both live warehouse sizes and the physical boundaries of each
# order array. No stale order may mask the one in the last active slot.
for mode, slot, store, end, load, finish, field in [
    *((1, i, 0xB7640, 0xB76AB, 0xB6339, 0xB63BD, 0x68) for i in (3, 5, 7)),
    *((0, i, 0xB78D0, 0xB7935, 0xB64A5, 0xB6527, 0x70) for i in (5, 7, 11)),
]:
    put(dest + (0x1A8 if mode else 0x118), "B", slot + 1)
    start_order = dest + (0x128 if mode else 0x58)
    for i in range(slot + 1):
        put(start_order + i * 16, "QQ", base + 0xFC850, 0)
    entry = start_order + 16 * slot
    for g, price in cargo.PRICES.items():
        put(entry + 8, "HHI", price, g, 9 * ton)
        bp = stack + 0x200
        put(bp + 0x120, "Q", dest)
        for reg, value in [
            (UC_X86_REG_RSP, stack + 8),
            (UC_X86_REG_RBP, bp),
            (UC_X86_REG_RBX, base + 0xFC850),
            (UC_X86_REG_RSI, order),
            (UC_X86_REG_R15, dest),
            (UC_X86_REG_R12, slot),
            (UC_X86_REG_R13, 1),
        ]:
            cpu.reg_write(reg, value)
        cpu.emu_start(base + store, base + end, count=128)
        assert read(order, "4H") == (price, g, 9, 0)
        put(entry + 8, "Q", 0)
        put(stack + 8 + field, "Q", read(order, "Q")[0])
        cpu.reg_write(UC_X86_REG_R15, remap)
        cpu.reg_write(UC_X86_REG_R14, slot)
        cpu.reg_write(UC_X86_REG_RSI, dest)
        cpu.emu_start(base + load, base + finish, count=128)
        restored = 8 if g == 7 else g
        assert read(entry + 8, "HHI") == (price, restored, 9 * ton)
        put(stack, "Q", stop)
        for reg, value in [
            (UC_X86_REG_RCX, dest),
            (UC_X86_REG_RDX, mode),
            (UC_X86_REG_R8, restored),
            (UC_X86_REG_RSP, stack),
        ]:
            cpu.reg_write(reg, value)
        cpu.emu_start(read(base + 0xFC678 + 0x128, "Q")[0], stop, count=200)
        assert cpu.reg_read(UC_X86_REG_RAX) == slot
    # Keep the marker tests below on the last active slot as well.
    if mode:
        ask = entry
    else:
        bid = entry
assert read(dest + 0x718, "32I") == (0xA5A5A5A5,) * 32
print("Buy and sell slots, price, quantity and remapping survived order reload.")

# TRADE entries are separate from cargo holds and port orders. Execute
# the writer and reader for every ID, including an unknown WORD.
for g in [*range(256), 65535]:
    route_record(g, 50, 1)
print(
    "Automatic route actions preserved product, waypoint, quantity, slot and direction."
)

# Exercise the compiled chooser loops and all four order-price readers.

payload = (game / "View.dll").read_bytes()
assert hashlib.sha256(payload).hexdigest() == profile["files"]["View.dll"]["plus"]
view = PE(payload)
start = 0x300000
cpu.mem_map(start, view.image_size)
for section in view.sections:
    off = section["raw"]
    cpu.mem_write(start + section["rva"], payload[off : off + section["raw_size"]])
# Respect section permissions when replaying the native layout pass.
# It writes a widget number in the second word of each workshop cell.
for section in view.sections:
    flags = section["flags"]
    access = (1 if flags & 0x40000000 else 0) | (2 if flags & 0x80000000 else 0)
    access |= 4 if flags & 0x20000000 else 0
    size = (max(section["raw_size"], section["virtual"]) + 4095) & ~4095
    cpu.mem_protect(start + section["rva"], size, access)
# The text archive is compact. Services still own icon records 76 through 89.
for g, after in [(54, 55), (75, 90), (90, 91), (95, 96)]:
    cpu.reg_write(UC_X86_REG_RSI, g)
    cpu.reg_write(UC_X86_REG_R14, 0x110000)
    cpu.reg_write(UC_X86_REG_RSP, stack + 8)
    cpu.emu_start(start + 0x98E2D, start + 0x98E33, count=20)
    assert cpu.reg_read(UC_X86_REG_RSI) == after
    assert cpu.reg_read(UC_X86_REG_R14) == 0x110000 + 8 * (after - g)
iconmap = 0x118000
put(iconmap, "III", 26, 1000, 2000)
for n, g in enumerate((54, 55, *cargo.GOODS)):
    cpu.reg_write(UC_X86_REG_RAX, iconmap)
    cpu.reg_write(UC_X86_REG_RCX, 3)
    cpu.reg_write(UC_X86_REG_RSI, g)
    put(stack, "Q", stop)
    cpu.reg_write(UC_X86_REG_RSP, stack)
    entry = start + 0x98E1D + read(start + 0x98E19, "i")[0]
    cpu.emu_start(entry, stop, count=240)
    assert read(iconmap + (115 + n) * 12, "III") == (g, 1015 + n, 2015 + n), g
print("Verified 28 item records and the service gap in the native icon and text maps.")
cpu.emu_start(start + 0x34BF6, start + 0x34BFD, count=1)
grid = cpu.reg_read(UC_X86_REG_RDI)
for cell in range(32):
    row = grid + cell * 8
    ident, index = read(row, "II")
    assert not index
    if ident == 1:
        continue
    cpu.reg_write(UC_X86_REG_R12, row)
    cpu.reg_write(UC_X86_REG_R13, 285 + cell)
    cpu.emu_start(start + 0x32AFA, start + 0x32AFF, count=1)
    assert read(row, "II") == (ident, 285 + cell)
print("Workshop layout assigned native widget IDs in writable data.")
# The raw picker starts at y=117. The hall upgrade button starts at
# y=532 and remains clickable even when a trade picker is on top.
pitch = 50 + struct.unpack("<I", view.read(0x39B1E, 4))[0]
rows = (len(set(cargo.RAW) - {5, 6}) + 3) // 4
for site in (0x39ABC, 0x39EDF):
    height = struct.unpack("<I", view.read(site, 4))[0]
    assert rows * pitch == height and 117 + height <= 532
for site, group in [(0x39E9E, cargo.RAW), (0x39677, cargo.CONSUMER), (0x38A09, cargo.BUILD)]:
    cursor = UC_X86_REG_RBX if group == cargo.BUILD else UC_X86_REG_RDI
    cpu.reg_write(cursor, group[0])
    cpu.reg_write(UC_X86_REG_RSP, stack + 8)
    for expected in (*group[1:], cargo.LIMIT):
        cpu.emu_start(start + site, start + site + 5, count=12)
        assert cpu.reg_read(cursor) == expected
        flags = cpu.reg_read(UC_X86_REG_EFLAGS)
        assert bool(flags & 0xC0) == (expected < cargo.LIMIT)
put(fleet + 0x50, "Q", methods + 0x200 + 2 * 0x140)
for site in (0x268D3, 0x28733, 0x29344, 0x2A124):
    for g in (*range(1, 56), *cargo.GOODS):
        cpu.reg_write(UC_X86_REG_RAX, world)
        cpu.reg_write(UC_X86_REG_RCX, world)
        cpu.reg_write(UC_X86_REG_RDX, g)
        cpu.reg_write(UC_X86_REG_RSP, stack + 8)
        cpu.emu_start(start + site, start + site + 7, count=20)
        assert cpu.reg_read(UC_X86_REG_RIP) == start + site + 7
        quote = cpu.reg_read(UC_X86_REG_RAX)
        if g < 56:
            assert quote == 0  # stub for original getter
        else:
            assert read(quote + 4, "H6xH") == tuple(
                cargo.PRICES[g] * ratio // 100 for ratio in (88, 80)
            )
# Execute the replacement instructions between the original getter
# and the order editor. Include the signed slot and product arguments.
panel, prices = 0x116000, 0x117000
put(panel + 0x808, "Q", src)
put(panel + 0x814, "b", -1)
put(src + 0x768, "I", 50 * ton)
put(prices + 4, "H6xH", 100, 80)
for site, default in ((0x268DA, 80), (0x2873A, 100)):
    for g in (26, 63, 95):
        for tonnes, ratio in ((0, 115), (25, 100), (50, 85)):
            put(bin_at(src, g), "I", tonnes * ton)
            cpu.reg_write(UC_X86_REG_RAX, prices)
            cpu.reg_write(UC_X86_REG_RSI, panel)
            cpu.reg_write(UC_X86_REG_RBX, g)
            cpu.reg_write(UC_X86_REG_RSP, stack + 8)
            cpu.emu_start(start + site, start + site + 26, count=500)
            assert cpu.reg_read(UC_X86_REG_RIP) == start + site + 26
            assert read(stack + 8 + 0x24, "H") == (default * ratio // 100,)
            assert cpu.reg_read(UC_X86_REG_RCX) == panel
            assert cpu.reg_read(UC_X86_REG_RDX) == g
            assert cpu.reg_read(UC_X86_REG_R8) == 0xFFFFFFFF

print("Route and warehouse pages, quote defaults and slider limits verified.")

# Execute the actual raw-tab iterator, including the jump across the
# 24..69 gap and the final sentinel outside the catalogue.
for site in (0x79E17, 0x7A208):
    assert view.read(site, 4) == struct.pack("<I", 8 * 54)
for g, nxt in zip(cargo.RAW_STOCK, (*cargo.RAW_STOCK[1:], cargo.LIMIT)):
    cpu.reg_write(UC_X86_REG_RSI, g)
    end = 0x7A1CF if nxt == cargo.LIMIT else 0x79F70 if nxt < 56 else 0x7A00A
    cpu.emu_start(start + 0x7A1C4, start + end, count=12)
    assert cpu.reg_read(UC_X86_REG_RIP) == start + end
    assert cpu.reg_read(UC_X86_REG_RSI) == nxt

# The retail Consumer goods view iterates with ESI. Check the actual
# loop termination and both native grid construction paths at 4x9.
assert view.read(0x78CC1, 5) == struct.pack("<BI", 0xBE, cargo.INVENTORY[0])
assert view.read(0x78D25, 6) == b"\x90" * 6
for site in (0x78B77, 0x78F20):
    assert view.read(site, 4) == struct.pack("<I", 9 * 50)
cpu.reg_write(UC_X86_REG_RSI, cargo.INVENTORY[0])
cpu.reg_write(UC_X86_REG_RSP, stack + 8)
for expected in (*cargo.INVENTORY[1:], cargo.LIMIT):
    cpu.emu_start(start + 0x78EDC, start + 0x78EE1, count=12)
    assert cpu.reg_read(UC_X86_REG_RSI) == expected
    assert bool(cpu.reg_read(UC_X86_REG_EFLAGS) & 0xC0) == (expected < cargo.LIMIT)

# Run the stock button refresh in View.dll against the AnnoWelt city.
# The only stand-in is the final widget setter, recording property values.
panel, button, setter = 0x116000, 0x117000, 0x118000
put(panel + 0x7F8, "Q", dest)
put(button, "Q", button)
put(button + 0xA0, "Q", setter)
cpu.mem_write(setter, bytes.fromhex("418b4008890491c3"))
put(dest + 0x768, "I", 100 * ton)
for g in cargo.INVENTORY:
    for marker in (0, 1, 2):
        put(bin_at(dest, g), "I", g * ton + 123 if marker else 0)
        if g < 56:
            put(bin_at(dest, g) + 10, "Bb", int(marker == 2), 0 if marker else -1)
        else:
            put(bid + 10, "H", g if marker == 1 else 0)
            put(ask + 10, "H", g if marker == 2 else 0)
        put(stack + 8 + 0x28, "I", g)
        cpu.reg_write(UC_X86_REG_RSP, stack + 8)
        cpu.reg_write(UC_X86_REG_R14, panel)
        cpu.reg_write(UC_X86_REG_R15, button)
        cpu.reg_write(UC_X86_REG_RBX, 0)
        cpu.emu_start(start + 0x78346, start + 0x78413, count=500)
        assert cpu.reg_read(UC_X86_REG_RIP) == start + 0x78413
        assert read(button + 4 * 0x1BC, "II") == (100, marker), (g, marker)
        assert read(button + 4 * 0x1C0, "I") == (g if marker else 0,)
print(
    "All 36 native consumer cells passed capacity, quantity and buy/sell marker checks."
)

# Exercise the compiled six-item stand callbacks across a change of world.
# The previous building is deliberately unmapped. Stop at the native base
# dispatcher or live building handler, before either enters the renderer.
preferred = view.unpack("<Q", view.optional + 24)[0]
view_table = start + 0xA6B20
put(panel, "Q", view_table)
put(button, "Q", button)
put(button + 0x30, "Q", setter + 0x100)
# Return the current selection type from the fake object.
cpu.mem_write(setter + 0x100, bytes.fromhex("8b4108c3"))


def view_callback(slot, end, arg=button):
    callback = read(view_table + slot, "Q")[0] - preferred + start
    put(stack, "Q", stop)
    cpu.reg_write(UC_X86_REG_RSP, stack)
    cpu.reg_write(UC_X86_REG_RCX, panel)
    cpu.reg_write(UC_X86_REG_RDX, arg)
    cpu.emu_start(callback, end, count=100)
    assert cpu.reg_read(UC_X86_REG_RIP) == end


for _ in range(10):
    put(panel + 0x7F8, "Q", 0xDEADBEEF)
    put(button + 8, "I", 0x1000)
    view_callback(0xE0, start + 0x1EFC0)
    assert read(panel + 0x7F8, "Q") == (0,)
    view_callback(0x120, stop)
    view_callback(0x148, stop)
    put(button + 8, "I", 0x1A00)
    view_callback(0xE0, start + 0x54300)
    put(panel + 0x7F8, "Q", button)
    view_callback(0x120, start + 0x54440)
    view_callback(0x148, start + 0x4AB90)
print("Food market cleared expired buildings and resumed live updates.")

for table, tick in (
    (0xAD5E0, 0x56080),
    (0xAC6B8, 0x52A00),
    (0xAC918, 0x54440),
    (0xACAE0, 0x56080),
    (0xACCB0, 0x577E0),
    (0xACE48, 0x59300),
    (0xAD040, 0x5ADE0),
):
    view_table = start + table
    put(panel, "Q", view_table)
    put(panel + 0x7F8, "Q", 0)
    view_callback(0x120, stop)
    view_callback(0x148, stop)
    put(panel + 0x7F8, "Q", button)
    view_callback(0x120, start + tick)
print("All seven production views ignored queued refreshes between towns.")

# Loading another world while a house is selected leaves a window where
# queued updates can run before a new home is selected.
view_table = start + 0xB1758
put(panel, "Q", view_table)
put(panel + 0x804, "B", 1)
put(panel + 0x808, "Q", 0xDEADBEEF)
put(button + 8, "I", 0x1000)
view_callback(0xE0, start + 0x804A0)
assert read(panel + 0x804, "B") == (0,)
assert read(panel + 0x808, "Q") == (0,)
view_callback(0x140, start + 0x22110, 1)
view_callback(0x148, stop)
put(panel + 0x808, "Q", button)
view_callback(0x140, start + 0x80460, 1)
view_callback(0x148, start + 0x80490)
print("House cleared its old selection on world change and resumed live updates.")

# Run the actual display filter up to the native button lookup. Every
# staple and locked record must be skipped without consuming a grid cell.
needs, records = 0x11A000, 0x11B000
put(needs + 0x118, "Q", records)
for g in (24, 25, 26, 40, 45, 27, 33, 28, 30, 31):
    put(needs + 0x64, "B", g)
    put(records + 26 * g + 2, "B", 5)
    for mask in (1, 33):
        put(stack + 0x20, "Q", 1)
        put(stack + 0x100 + 0xB8, "I", mask)
        put(stack + 0x100 + 0xC0, "I", 3)
        cpu.reg_write(UC_X86_REG_R13, needs)
        cpu.reg_write(UC_X86_REG_RBP, stack + 0x100)
        cpu.reg_write(UC_X86_REG_RSP, stack)
        visible = mask == 33 and g in (27, 33, 28, 30, 31)
        end = start + (0x80767 if visible else 0x808DE)
        cpu.emu_start(start + 0x80732, end, count=100)
        assert cpu.reg_read(UC_X86_REG_RIP) == end
        if visible:
            assert cpu.reg_read(UC_X86_REG_RSI) == records + 26 * g
            assert cpu.reg_read(UC_X86_REG_R8) == 3
print("House goods retain native unlocks and reserve food for the detail view.")

# Exercise the island loader and the growth calculation before its
# probability lookup. A disabled climate still blocks the crop, and
# poor soil must not become perfect after registering the new fields.
island = 0x119000
for climate in range(6):
    put(island + 0x148, "B", climate)
    cpu.reg_write(UC_X86_REG_RSI, island)
    cpu.reg_write(UC_X86_REG_R14, 0)
    cpu.emu_start(base + 0x4BDBC, base + 0x4BDD8, count=10)
    mask = read(island + 0x134, "I")[0]
    assert mask == (0x6F009 if climate else 0)
    for crop in (56, 57, 68, 73, 74):
        for soil in (0, 40, 100):
            for reg, value in [
                (UC_X86_REG_R14, island),
                (UC_X86_REG_R13, crop),
                (UC_X86_REG_R12, 0),
                (UC_X86_REG_RBX, 1 << climate),
                (UC_X86_REG_RAX, 0x3E),
                (UC_X86_REG_RDI, soil),
            ]:
                cpu.reg_write(reg, value)
            cpu.emu_start(base + 0x41A40, base + 0x41A78, count=24)
            expected = soil if climate else 0
            if crop == 57:  # Tobacco is absent from the default island mask.
                expected //= 2
            assert cpu.reg_read(UC_X86_REG_RCX) == expected, (climate, crop, soil)
print("Crop fertility, terrain and climate checks passed.")

# Exercise the installed status row builder, including capacity and
# the per-island penalty. Bytes adjacent to both arrays are live registers.
frame_bytes = (game / "AnnoFrame.dll").read_bytes()
assert (
    hashlib.sha256(frame_bytes).hexdigest() == profile["files"]["AnnoFrame.dll"]["plus"]
)
frame = PE(frame_bytes)
ui = Uc(UC_ARCH_X86, UC_MODE_64)
ui.mem_map(base, frame.image_size)
for section in frame.sections:
    off = section["raw"]
    ui.mem_write(base + section["rva"], frame_bytes[off : off + section["raw_size"]])
ui.mem_map(0x100000, 0x20000)
for climate, original in enumerate((0x18000, 0xF009, 0xF949, 0xF06B, 0xF6B9, 0xF04D)):
    for mask in (0, 0xF009, 0x6F009, 0x7FFFF, original | 0x60000, 0x6F062, 0x6F698, 0x6F044, 0x6F908):
        ui.mem_write(stack, b"\xcc" * 128)
        for reg, value in (
            (UC_X86_REG_RSP, stack),
            (UC_X86_REG_RBX, 0),
            (UC_X86_REG_RBP, climate),
            (UC_X86_REG_R12, mask),
        ):
            ui.reg_write(reg, value)
        ui.emu_start(base + 0x24ACE, base + 0x24B77, count=500)
        crops = [j for j in range(12) if (original & ~0xF089) & (1 << j)]
        if climate:
            crops += [17, 18]
        bits = mask & 0xFFE
        bonus = ([84] if bits in (0x62, 0x6A, 0x698, 0x6B8) else
                 [85] if bits in (0, 8, 0x44, 0x4C) else [])
        assert ui.reg_read(UC_X86_REG_R9) == len(crops) + len(bonus) <= 7
        for offset, values in [
            (0x68, [j + (56 if j < 12 else 59) for j in crops] + bonus),
            (0x50, [100 if mask & (1 << j) else 50 for j in crops] + [100] * len(bonus)),
        ]:
            assert ui.mem_read(stack + offset, 8) == bytes(values).ljust(8, b"\xcc")
print(
    "Native status row preserved the original crops, both new yields and the surrounding stack."
)

# Edge panning sends mouse events that miss every control. The original
# handler continued from 250h into the old crop array and read [NULL+18h].
# Poison the gap so that even a non-null stale control cannot pass the test.
owner = 0x101000
slots = [owner + bank + 8 * i for bank, size in ((0x228, 6), (0x2F0, 7)) for i in range(size)]
controls = [0x102000 + 0x80 * i for i in range(13)]
gap = bytes([0xCC]) * (0x2F0 - 0x258)
ui.mem_write(owner + 0x258, gap)
for i, (slot, control) in enumerate(zip(slots, controls)):
    ui.mem_write(slot, struct.pack("<Q", control))
    ui.mem_write(control + 0x18, struct.pack("<4i", 200 + 40 * i, 1040, 30, 30))


dispatch = base + 0x86A02
ui.hook_add(UC_HOOK_CODE, lambda machine, *_: machine.emu_stop(),
            begin=dispatch, end=dispatch)


def hit(x, y, button=0):
    ui.reg_write(UC_X86_REG_RBX, owner)
    ui.reg_write(UC_X86_REG_R12, 0)
    ui.reg_write(UC_X86_REG_RBP, button)
    ui.reg_write(UC_X86_REG_RSI, x)
    ui.reg_write(UC_X86_REG_R14, y)
    ui.emu_start(base + 0x86982, base + 0x869C4, count=500)
    stop = ui.reg_read(UC_X86_REG_RIP)
    assert stop in (dispatch, base + 0x869C4)
    return ui.reg_read(UC_X86_REG_RDI) if stop == dispatch else 0


for i, control in enumerate(controls):
    assert hit(200 + 40 * i, 1040) == control
    assert hit(229 + 40 * i, 1069) == control
    assert hit(230 + 40 * i, 1069) == 0
    assert hit(200 + 40 * i, 1070) == 0
    assert hit(200 + 40 * i, 1040, 1) == 0
for x in (0, 960, 1919):
    for y in (0, 540, 1079):
        assert hit(x, y) == 0
ui.mem_write(slots[6], bytes(8))
assert hit(440, 1040) == 0 and hit(640, 1040) == controls[11] and hit(680, 1040) == controls[12]

# The stock destructor must free each present control exactly once. Stub
# only the allocator, leaving the installed traversal and slot clears intact.
freed = []
release = base + 0x978EC
ui.mem_write(release, b"\xc3")
ui.hook_add(UC_HOOK_CODE, lambda machine, *_: freed.append(machine.reg_read(UC_X86_REG_RCX)),
            begin=release, end=release)
ui.reg_write(UC_X86_REG_RSP, 0x11F000)
ui.reg_write(UC_X86_REG_R14, owner)
ui.reg_write(UC_X86_REG_RBP, 0)
for _ in range(2):
    ui.emu_start(base + 0x8646E, base + 0x864D0, count=500)
    assert ui.reg_read(UC_X86_REG_RIP) == base + 0x864D0
    assert ui.reg_read(UC_X86_REG_RBX) == owner + 0x278
    assert ui.reg_read(UC_X86_REG_RDI) == 11
    assert freed == controls[:6] + controls[7:]
    assert all(ui.mem_read(slot, 8) == bytes(8) for slot in slots)
    assert ui.mem_read(owner + 0x258, len(gap)) == gap
print("Edge panning, all thirteen status controls and repeated cleanup passed.")

# Reproduce the Steam reload failure at the address where Proton mapped
# the Frame DLL. The stock upper-bound check accepted the invalid cursor.
runtime = 0x6FFFFC0E0000
scroll = Uc(UC_ARCH_X86, UC_MODE_64)
scroll.mem_map(runtime, frame.image_size)
scroll.mem_write(runtime + 0x60F49, frame.read(0x60F49, 0x80))
scroll.mem_map(src, 0x10000)
first, end = runtime + 0xC5060, runtime + 0xC537A
for cursor in (
    0,
    1,
    0x2501000024FF,
    first - 1,
    first,
    first + 57,
    end - 1,
    end,
    end + 1,
    2**64 - 1,
):
    valid = first <= cursor < end
    scroll.mem_write(src + 0x9048, struct.pack("<Q", cursor))
    scroll.reg_write(UC_X86_REG_RBX, src)
    scroll.reg_write(UC_X86_REG_RBP, 0)
    until = runtime + (0x60F71 if valid else 0x60FC7)
    scroll.emu_start(runtime + 0x60F49, until, count=20)
    assert scroll.reg_read(UC_X86_REG_RIP) == until
    if valid:
        assert scroll.reg_read(UC_X86_REG_RCX) == runtime + 0xC7C48
        assert scroll.reg_read(UC_X86_REG_RDX) == cursor
        assert scroll.reg_read(UC_X86_REG_R8) == 57
    else:
        assert scroll.mem_read(src + 0x9048, 8) == struct.pack("<Q", first)
print("Frame text reader reset the recorded invalid cursor and preserved valid lines.")

# Invoke the installed material refresh with native-style flag 4 (hidden).
# Mode 1 can show a foreign population, mode 5 exposes the local stores.
# The same bar instance crosses settlement borders and enters placement.
def test_material_unlocks():
    # Exercise the installed count reader before testing the layout.
    # Return each good's ID in tonnes to catch swapped material slots.
    bar, table, caller, amounts, city = 0x104000, 0x105000, 0x106000, 0x107000, 0x10D000
    ui.mem_write(city, struct.pack("<Q", table))
    ui.mem_write(caller + 0x28, struct.pack("<Q", bar))

    def account(cpu, address, *_):
        if address == 0x108040:
            cpu.reg_write(UC_X86_REG_RAX, city)
        elif address == 0x108098:
            cpu.mem_write(cpu.reg_read(UC_X86_REG_R8) + 8, struct.pack("<Q", mask))
        else:
            cpu.reg_write(UC_X86_REG_RAX, cpu.reg_read(UC_X86_REG_RDX) * 256)

    hooks = []
    for offset in (0x40, 0x98, 0x100):
        address = 0x108000 + offset
        ui.mem_write(table + offset, struct.pack("<Q", address))
        ui.mem_write(address, b"\xc3")
        hooks.append(ui.hook_add(UC_HOOK_CODE, account, begin=address, end=address))
    for last, expected in ((7, 0xF7), (8, 0x1F7), (11, 0x3F7), (13, 0x3FF)):
        mask = (1 << (last + 1)) - 1
        ui.reg_write(UC_X86_REG_RSP, stack - 8)
        ui.reg_write(UC_X86_REG_RDI, city)
        ui.reg_write(UC_X86_REG_RSI, caller)
        ui.reg_write(UC_X86_REG_RBP, amounts + 9)
        ui.emu_start(base + 0x24F45, base + 0x24FBC, count=2000)
        assert ui.reg_read(UC_X86_REG_RIP) == base + 0x24FBC
        assert struct.unpack("<7I", ui.mem_read(bar + 0x3E8, 28)) == (
            70, 73, 92, 94, 75, 95, expected
        )
    for hook in hooks:
        ui.hook_del(hook)


test_material_unlocks()


def test_material_bar(scale, screen):
    from fertility import (BAR_WIDTH, CROP_COUNT, CROP_STEP, CROP_X, NARROW_STEP,
                           NARROW_X, WIDE_FRAME, WIDE_SCREEN)
    wide = screen >= WIDE_SCREEN
    origin, stride = (CROP_X, CROP_STEP) if wide else (NARROW_X, NARROW_STEP)
    bar, table, caller, amounts = 0x104000, 0x105000, 0x106000, 0x107000
    put_ui = lambda a, value: ui.mem_write(a, struct.pack("<Q", value))
    put_ui(bar, table)
    ui.mem_write(bar + 0x1C0, struct.pack("<f", scale))
    ui.mem_write(bar + 0x194, struct.pack("<i", 1010))
    ui.mem_write(bar + 0x1B4, struct.pack("<i", 70))
    # Run the actual plate selector and all seven crop constructors.
    put_ui(bar + 0x30, table)
    put_ui(table, table)
    ui.reg_write(UC_X86_REG_RSI, bar)
    ui.reg_write(UC_X86_REG_R14, screen)
    ui.reg_write(UC_X86_REG_R13, 1024)
    ui.emu_start(base + 0x84695, base + 0x846C9, count=40)
    assert ui.reg_read(UC_X86_REG_RIP) == base + 0x846C9
    assert ui.reg_read(UC_X86_REG_RDX) == (WIDE_FRAME if wide else 57)
    assert ui.mem_read(bar + 0x40C, 1)[0] == wide
    positions = []

    def crop(cpu, *_):
        positions.append(struct.unpack("<i", cpu.mem_read(stack + 0x20, 4))[0])

    constructor = base + 0x86F30
    ui.mem_write(constructor, b"\xc3")
    hook = ui.hook_add(UC_HOOK_CODE, crop, begin=constructor, end=constructor)
    ui.reg_write(UC_X86_REG_RSP, stack)
    ui.reg_write(UC_X86_REG_RBP, 0)
    ui.reg_write(UC_X86_REG_R15, 34)
    ui.emu_start(base + 0x8584D, base + 0x858AE, count=300)
    ui.hook_del(hook)
    assert positions == [int((origin + j * stride) * scale) for j in range(CROP_COUNT)]
    assert positions[-1] + (30 if scale == 1 else 23) <= int((BAR_WIDTH if wide else 999) * scale)
    gold = 0x10A100
    put_ui(bar + 0x278, gold)
    put_ui(gold, table)
    put_ui(table + 0x28, base + 0x85910)
    put_ui(caller + 0x28, bar)
    ui.mem_write(base + 0x85910, b"\xc3")
    toggle = base + 0x88040
    ui.mem_write(toggle, b"\xc3")
    # Simulate the label methods and return the same label as the text object.
    ui.mem_write(base + 0x99BF0, bytes.fromhex("4889c8c3"))
    for offset in (0x10, 0xB0, 0xB8, 0xF0):
        put_ui(table + offset, 0x108000 + offset)
        ui.mem_write(0x108000 + offset, b"\xc3")
    pictures, labels, costs = [], [], []
    for j in range(10):
        for k, (slots, first, extra) in enumerate((
            (pictures, 0x238, 0x340), (labels, 0x280, 0x388), (costs, 0x2B0, 0x3B8)
        )):
            obj = 0x109000 + 256*j + 0x70*k
            put_ui(obj, table)
            put_ui(bar + (first + 8*j if j < 4 else extra + 8*(j-4)), obj)
            slots.append(obj)
    population, count = 0x10A000, 0x10A080
    put_ui(bar + 0x230, population)
    put_ui(bar + 0x2A0, count)
    put_ui(count, table)
    children = {}
    for j, wrapper in enumerate([*pictures, population]):
        child = 0x10B000 + 32*j
        put_ui(wrapper + 0x48, child)
        put_ui(child, table)
        ui.mem_write(wrapper + 0x18, struct.pack("<ii", -1, 1045 if wrapper == population else 1047))
        children[wrapper] = child
    hidden, printed, moved = {}, {}, {}

    def record(cpu, address, *_):
        obj = cpu.reg_read(UC_X86_REG_RCX)
        arg = cpu.reg_read(UC_X86_REG_RDX)
        if address == toggle:
            hidden[obj] = bool(arg)
        elif address == 0x1080F0:
            assert arg == 4
            hidden[obj] = bool(cpu.reg_read(UC_X86_REG_R8))
        elif address == 0x1080B0:
            moved[obj] = arg, cpu.reg_read(UC_X86_REG_R8)
        elif address == 0x108010:
            printed[obj] = int(bytes(cpu.mem_read(arg, 10)).split(bytes(1))[0])

    hooks = [ui.hook_add(UC_HOOK_CODE, record, begin=a, end=a)
             for a in (toggle, 0x1080F0, 0x108010, 0x1080B0)]
    for mode, available, expected in (
        (5, 3, 3), (7, 3, 11), (5, 3, 3), (5, 0xF7, 0xF7), (5, 0x1F7, 0x1F7), (5, 0x3F7, 0x3F7),
        (5, 1023, 1023), (7, 1023, 1023), (5, 0x37, 0x37), (1, 1023, 0), (0, 0, 0)
    ):
        ui.mem_write(bar + 0x3E8, struct.pack("<7I", 0, 23, 8, 75, 120, 4, available))
        ui.mem_write(amounts, struct.pack("<11I", *([0]*10 + [2])))
        ui.reg_write(UC_X86_REG_RSP, stack - 8)
        ui.reg_write(UC_X86_REG_RSI, caller)
        ui.reg_write(UC_X86_REG_RBP, amounts + 9)
        ui.reg_write(UC_X86_REG_R13, mode)
        ui.emu_start(base + 0x25010, base + 0x25021, count=5000)
        assert ui.reg_read(UC_X86_REG_RIP) == base + 0x25021
        compact = expected.bit_count() > 8
        x = 136 if wide else 104 if compact else 132
        gap = 20 if wide else 8 if compact else 28
        label_dx = 34 if wide else 30
        centre = 1045 + int(8 * scale)
        if mode != 7:
            assert moved[gold] == (35, centre)
        for j in range(10):
            assert hidden[pictures[j]] == hidden[labels[j]] == (not (expected & (1 << j)))
            assert hidden[costs[j]] == (j >= 4 or mode != 7 or hidden[labels[j]])
            if not hidden[pictures[j]]:
                assert moved[children[pictures[j]]] == (int(x * scale), 1047)
                assert struct.unpack("<i", ui.mem_read(pictures[j] + 0x18, 4))[0] == int(x * scale)
                assert moved[labels[j]] == (int((x + label_dx) * scale), 1044 if mode == 7 else centre)
                if j < 4 and mode == 7:
                    assert moved[costs[j]] == (int((x + label_dx) * scale), 1058)
                x += 74 if wide else 56 if compact else 60
        if mode & 1:
            assert moved[children[population]] == (int((x + gap) * scale), 1045)
            assert moved[count] == (int((x + gap + (40 if wide else 36)) * scale), centre)
            assert moved[count][0] + int(56 * scale) <= positions[0]
    for hook in hooks:
        ui.hook_del(hook)
    assert [printed[label] for label in labels[4:]] == [0, 23, 8, 75, 120, 4]


for screen in (1280, 1599, 1600, 1920):
    test_material_bar(1.0, screen)
    test_material_bar(25 / 32, screen)
print("Materials, construction costs and foreign town visibility passed.")
