"""Grow the two History Edition free trader planners without changing saved ships."""

import struct

import cargo
from pe import checksum
from pe import PE
from capstone import CS_ARCH_X86, CS_MODE_64, Cs
from capstone.x86 import X86_OP_MEM, X86_REG_RIP


def trade(data, classic):
    pe = PE(data)
    result = bytearray(data)
    decoder = Cs(CS_ARCH_X86, CS_MODE_64)
    decoder.detail = True

    def change(site, original, code):
        if (
            not pe.executable(site, len(original))
            or pe.read(site, len(original)) != original
            or len(code) != len(original)
        ):
            raise ValueError(f"Unknown merchant instruction at {site:#x}")
        at = pe.offset(site, len(code))
        result[at : at + len(code)] = code

    # Each free trader has a temporary demand record (8 bytes per good).
    # Enlarge the allocation and both the initial and per-trip clears.
    alloc, init, clear, write, read = (
        (0x6E51C, 0x6E700, 0x7068E, 0x3FC99, 0x3FEA5)
        if classic
        else (0x7158C, 0x71770, 0x73731, 0x427E9, 0x429F5)
    )
    for site, prefix, header in [
        (alloc, b"\xb9", 0x90),
        (init, b"\x41\xb8", 0),
        (clear, b"\x41\xb8", 0),
    ]:
        change(
            site,
            prefix + struct.pack("<I", header + 56 * 8),
            prefix + struct.pack("<I", header + cargo.LIMIT * 8),
        )

    # Route selection's temporary array only carries a WORD quantity.
    # Pack it at 4-byte spacing inside the already cleared stack region.
    for site in [write, read]:
        ins = next(decoder.disasm(pe.read(site, 10), site))
        if "rsp +" not in ins.op_str or "*8 + 0x34" not in ins.op_str:
            raise ValueError("Unexpected route cargo scratch space")
        code = bytearray(ins.bytes)
        code[ins.disp_offset - 1] -= 0x40
        change(site, ins.bytes, code)

    # Ordinary settlement AIs share the order reader but have unrelated
    # per-industry and construction arrays. Exclude out-of-domain entries
    # only at those array accesses. Free traders use the full list below.
    section = pe.sections[-1]
    if section["name"] != ".demand" or section["raw"] + section["raw_size"] != len(data):
        raise ValueError("Unexpected AI layout")
    extra = bytearray()
    start = section["rva"] + section["virtual"]
    for site in (
        [0x38BB7, 0x38C47, 0x3EBC1, 0x3EC67, 0x3EDA6, 0x3EE34, 0x3F208, 0x3F31A, 0x529F5, 0x66255]
        if classic
        else [
            0x3A437,
            0x3A4C7,
            0x415B1,
            0x41657,
            0x41796,
            0x41824,
            0x41D88,
            0x41E9A,
            0x55495,
            0x69055,
        ]
    ):
        seq = list(decoder.disasm(pe.read(site, 20), site))
        before = seq[0].mnemonic == "movsxd"
        test, jump = seq[1:3] if before else seq[:2]
        if test.op_str != "eax, eax" or jump.mnemonic != "je":
            raise ValueError(f"Unexpected planner loop at {site:#x}")
        length = jump.address + jump.size - site
        copy = bytearray()
        if before or length < 5:
            move = seq[0] if before else seq[2]
            if move.mnemonic != "movsxd" or not move.op_str.endswith(", eax"):
                raise ValueError("Unexpected planner index")
            copy = move.bytes
            if not before:
                length += move.size
        # Leaf with two continuations. EAX and all other live registers
        # survive the check except volatile ECX and the copied destination.
        target = start + len(extra)
        extra += bytes.fromhex("8d48ff83f9370f83")
        extra += struct.pack("<i", jump.operands[0].imm - (start + len(extra) + 4))
        extra += copy + b"\xe9"
        extra += struct.pack("<i", site + length - (start + len(extra) + 4))
        change(
            site,
            pe.read(site, length),
            (b"\xe9" + struct.pack("<i", target - site - 5)).ljust(length, b"\x90"),
        )

    # Price averages are six DWORDs per product. Globals immediately follow
    # the original table, so move the entire table into its own RW section.
    old, new = (0x91760 if classic else 0x94780), pe.image_size
    refs = set()
    for a, b, *_ in pe.function_table():
        if a >= section["rva"]:
            continue
        for ins in decoder.disasm(pe.read(a, b - a), a):
            # A 66h-prefixed MOVD can report disp_size=2 even for a
            # four-byte displacement. Verify the four actual bytes below.
            if not ins.disp_offset:
                continue
            for op in ins.operands:
                if op.type != X86_OP_MEM:
                    continue
                addr = op.mem.disp + (ins.address + ins.size if op.mem.base == X86_REG_RIP else 0)
                if old <= addr < old + 56 * 24:
                    at = ins.address + ins.disp_offset
                    change(
                        at,
                        struct.pack("<i", op.mem.disp),
                        struct.pack("<i", op.mem.disp + new - old),
                    )
                    refs.add(at)
    if len(refs) != (37 if classic else 40):
        raise ValueError(f"Unexpected price reference count {len(refs)}")

    prices = bytearray(24 * cargo.LIMIT)
    # Native init skips carrots, apples, milk and cheese. Seed these and
    # the additional goods at the same buy/sell ratios as ordinary goods.
    for g, price in cargo.PRICES.items():
        bid, ask = price * 88 // 100, price * 80 // 100
        struct.pack_into("<6I", prices, 24 * g, 1, bid, bid, 1, ask, ask)

    offset = section["raw"] + section["virtual"]
    if any(result[offset:]) or start + len(extra) > new:
        raise ValueError("Insufficient planner section padding")
    result[offset:] = extra
    result += bytes(-len(result) % 512)
    count = len(pe.sections)
    header = pe.optional + pe.unpack("<H", pe.pe + 20)[0] + count * 40
    if header + 40 > pe.sections[0]["raw"] or any(result[header : header + 40]):
        raise ValueError("No room for price section")
    struct.pack_into("<I", result, header - 40 + 8, section["virtual"] + len(extra))
    struct.pack_into("<I", result, header - 40 + 16, len(result) - section["raw"])
    struct.pack_into(
        "<I", result, pe.optional + 4, pe.unpack("<I", pe.optional + 4)[0] + len(result) - len(data)
    )
    size = (len(prices) + 511) & ~511
    struct.pack_into(
        "<8sIIII12xI", result, header, b".quotes", len(prices), new, size, len(result), 0xC0000040
    )
    struct.pack_into("<H", result, pe.pe + 6, count + 1)
    struct.pack_into("<I", result, pe.optional + 8, pe.unpack("<I", pe.optional + 8)[0] + size)
    struct.pack_into("<I", result, pe.optional + 56, new + 4096)
    result += prices.ljust(size, b"\0")
    struct.pack_into("<I", result, pe.optional + 64, checksum(bytes(result)))
    return bytes(result)
