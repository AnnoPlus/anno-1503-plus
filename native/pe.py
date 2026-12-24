"""Checked access to the PE32+ images used by the English History Edition."""

from struct import unpack_from, iter_unpack, pack_into, pack


class PE:
    def __init__(self, data):
        self.data = data
        if data[:2] != b"MZ":
            raise ValueError("Expected Windows executable")
        (self.pe,) = self.unpack("<I", 60)
        sig, cpu, count = self.unpack("<4sHH", self.pe)
        self.optional = self.pe + 24
        (length,) = self.unpack("<H", self.pe + 20)
        if (sig, cpu, self.unpack("<H", self.optional)[0]) != (b"PE\0\0", 0x8664, 523):
            raise ValueError("Expected x64 PE32+")
        (self.image_base,) = self.unpack("<Q", self.optional + 24)
        self.image_size, self.header_size = self.unpack("<II", self.optional + 56)
        self.table = self.optional + length
        if self.table + count * 40 > self.header_size or self.header_size > len(data):
            raise ValueError("Invalid section table")
        self.sections = []
        for n in range(count):
            name, mem, rva, size, raw, flags = self.unpack(
                "<8sIIII12xI", self.table + 40 * n
            )
            if raw + size > len(data):
                raise ValueError("Truncated section")
            self.sections.append(
                dict(
                    name=name.rstrip(b"\0").decode(),
                    rva=rva,
                    raw=raw,
                    raw_size=size,
                    virtual=mem,
                    flags=flags,
                )
            )

    def unpack(self, fmt, offset):
        return unpack_from(fmt, self.data, offset)

    def directory(self, index):
        if not 0 <= index < self.unpack("<I", self.optional + 108)[0]:
            raise ValueError("Invalid directory number")
        return self.unpack("<II", self.optional + 112 + index * 8)

    def section(self, addr, size=1):
        for s in self.sections:
            if 0 <= addr - s["rva"] <= s["raw_size"] - size and size >= 0:
                return s
        raise ValueError(f"No file data at RVA {addr:#x} (+{size})")

    def offset(self, addr, size=1):
        if size >= 0 and 0 <= addr <= self.header_size - size:
            return addr
        s = self.section(addr, size)
        return s["raw"] + addr - s["rva"]

    def read(self, addr, size):
        first = self.offset(addr, size)
        return self.data[first : first + size]

    def executable(self, addr, size):
        return bool(self.section(addr, size)["flags"] & 0x20000000)

    def function_table(self):
        return tuple(iter_unpack("<III", self.read(*self.directory(3))))


def checksum(data):
    # The PE checksum omits the checksum field itself.
    skip = unpack_from("<I", data, 60)[0] + 88
    total = sum(memoryview(data)[: len(data) & ~1].cast("H")) - sum(
        unpack_from("<HH", data, skip)
    )
    if len(data) % 2:
        total += data[-1]
    while total > 65535:
        total = (total & 65535) + (total >> 16)
    return total + len(data)


def relocation_entries(pe):
    records = pe.read(*pe.directory(5))
    offset, addresses = 0, set()
    while offset < len(records):
        page, length = unpack_from("<II", records, offset)
        if length < 8 or length % 4 or offset + length > len(records):
            raise ValueError("Malformed relocation block")
        for (code,) in iter_unpack("<H", records[offset + 8 : offset + length]):
            if code >> 12 == 10:
                addresses.add(page + (code & 4095))
            elif code >> 12:
                raise ValueError("Unexpected relocation type")
        offset += length
    return addresses


def finished(data):
    pe = PE(data)
    pack_into("<I", data, pe.optional + 64, checksum(data))
    return bytes(data)


def append_section(data, name, block, flags=0x40000040):
    """Append one named section to a checked game module without moving existing sections."""
    pe = PE(data)
    certificate, length = pe.directory(4)
    if certificate or length:
        # Edits invalidate Authenticode. Only discard a trailing signature on
        # the in-memory mod copy, preserving the original in the installer backup.
        last = max(s["raw"] + s["raw_size"] for s in pe.sections)
        if certificate != last or certificate + length != len(data):
            raise ValueError("Unexpected data following game image")
        data = bytearray(data[:certificate])
        pack_into("<II", data, pe.optional + 112 + 4 * 8, 0, 0)
        pe = PE(data)
    n = len(pe.sections)
    header = pe.table + 40 * n
    if (
        header + 40 > pe.header_size
        or any(data[header : header + 40])
        or len(name) > 8
        or not block
        or pe.unpack("<II", pe.optional + 32) != (4096, 512)
        or len(data) % 512
        or pe.image_size % 4096
        or pe.directory(4) != (0, 0)
    ):
        raise ValueError(f"Unsupported layout for {name}")
    length = (len(block) + 511) & ~511
    result = bytearray(data)
    result.extend(block)
    result.extend(bytes(length - len(block)))
    pack_into(
        "<8sIIII12xI",
        result,
        header,
        name.encode(),
        len(block),
        pe.image_size,
        length,
        len(data),
        flags,
    )
    pack_into("<H", result, pe.pe + 6, n + 1)
    pack_into(
        "<I", result, pe.optional + 56, pe.image_size + ((len(block) + 4095) & ~4095)
    )
    count = pe.optional + (4 if flags & 32 else 8)
    pack_into("<I", result, count, pe.unpack("<I", count)[0] + length)
    return result


def relocation_block(addresses):
    pages = {}
    for address in sorted(addresses):
        pages.setdefault(address & ~4095, []).append(0xA000 | (address & 4095))
    result = bytearray()
    for page, offsets in pages.items():
        if len(offsets) % 2:
            offsets.append(0)
        result += pack("<II" + "H" * len(offsets), page, 8 + 2 * len(offsets), *offsets)
    return bytes(result)


def compose(stock, payload, section, hooks, reserve=0):
    """Link the freestanding x64 Plus code and read-only constants as one unit.

    Inputs use only relative references. Copy no generated debug directories.
    Keep the game's complete runtime function table, with sorted new entries.
    """
    import pefile

    game, lib = PE(stock), PE(payload)
    if any(lib.directory(i) != (0, 0) for i in (1, 9, 13)):
        raise ValueError("Plus code must be self-contained and position independent")
    start = game.image_size
    shift = start - 4096
    memory = bytearray()
    for part in lib.sections:
        if part["name"] in (".pdata", ".buildid", ".reloc"):
            continue
        if part["name"] not in (".text", ".rdata") or part["flags"] & 0x80000000:
            raise ValueError(f"Unsupported payload section {part['name']}")
        offset = part["rva"] - 4096
        if offset < len(memory):
            raise ValueError("Overlapping code")
        memory.extend(bytes(offset - len(memory)))
        memory.extend(lib.read(part["rva"], part["virtual"]))
    relocated = set()
    for rva in relocation_entries(lib):
        raw = lib.unpack("<Q", lib.offset(rva, 8))[0] - lib.image_base
        if not (4096 <= raw < len(memory) + 4096 and 4096 <= rva <= len(memory) + 4088):
            raise ValueError("Invalid linked address")
        pack_into("<Q", memory, rva - 4096, game.image_base + shift + raw)
        relocated.add(rva + shift)
    if relocated:
        memory.extend(bytes(-len(memory) % 4))
        reloc_start = start + len(memory)
        packed = relocation_block(relocation_entries(game) | relocated)
        memory.extend(packed)
    memory.extend(bytes(-len(memory) % 16))
    scratch = start + len(memory)
    memory.extend(bytes(reserve))
    records = bytearray(game.read(*game.directory(3)))
    for a, b, info in lib.function_table():
        if lib.read(info, 1) != b"\x01" or not lib.executable(a, b - a):
            raise ValueError("Unsupported unwind information")
        records.extend(pack("<III", a + shift, b + shift, info + shift))
    table = start + len(memory)
    memory.extend(records)
    result = append_section(stock, section, memory, 0x60000020)
    if relocated:
        pack_into("<II", result, game.optional + 112 + 5 * 8, reloc_start, len(packed))
    pack_into("<II", result, game.optional + 112 + 3 * 8, table, len(records))
    with pefile.PE(data=payload) as obj:
        methods = {
            e.name.decode(): e.address + shift
            for e in obj.DIRECTORY_ENTRY_EXPORT.symbols
        }
    reloc = relocation_entries(game)
    for slot, (name, expected) in hooks.items():
        if slot not in reloc or game.read(slot, 8) != pack(
            "<Q", game.image_base + expected
        ):
            raise ValueError(f"Unexpected function for {name} at {slot:#x}")
        pack_into("<Q", result, game.offset(slot, 8), game.image_base + methods[name])
    return finished(result), methods, scratch
