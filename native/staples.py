"""Five staple records derived from the English Steam game definitions."""

import re
from anno_formats import entry_fields, make_entry

# Fish retains the stock primary food identifier. Keep the existing slots of
# alcohol, hides and salt intact in multi-output buildings.
NAMES = {24: b"WILD2", 25: b"BROT2", 26: b"NAHRUNG", 40: b"KART2", 45: b"MEAT2"}
SLOTS = {0x23C78: 24, 0x23C80: 25, 0x235D0: 40, 0x22F18: 45}
OUTPUTS = {805: 24, 1004: 25, 810: 26, 809: 40, 1018: 45}


def producers(entries):
    for ident, good in OUTPUTS.items():
        src = entries[ident]
        pair = entry_fields(src)[b"WARE"].split(b"\0")
        if pair.count(NAMES[26]) != 1:
            raise ValueError(f"Unknown staple producer {ident}")
        pair[pair.index(NAMES[26])] = NAMES[good]
        entries[ident] = make_entry(src, ident, {b"WARE": b"\0".join(pair)})


def replace_once(data, key, replacement):
    if data.count(key) != 1:
        raise ValueError(f"Unexpected stock field {key!r}")
    return data.replace(key, replacement)


def groups(stock):
    before, body = stock.split(b"[BGRUPPE]")
    tiers, after = body.split(b"[BAUSTUFEN]")
    row = re.search(rb"  Id: +NAHRUNG\r\n(?:  [^\r]+\r\n)+\r\n", before)
    if row is None:
        raise ValueError("Missing stock food price")

    def expand(template):
        return b"".join(
            template.replace(NAMES[26], NAMES[g]) for g in (26, 24, 40, 25, 45)
        )

    before = replace_once(before, row[0], expand(row[0]))
    parts = tiers.split(b"  BGruppeNr:  ")
    if len(parts) != 6:
        raise ValueError("Expected five resident tiers")
    for n in range(1, 6):
        # The simulation reads one shared consumption rate. Preserve each
        # tier's own quantity instead of assigning percentages per staple.
        tier = parts[n]
        need = re.search(rb"  Ware: +NAHRUNG\r\n(?:  [^\r]+\r\n)+\r\n", tier)
        if need is None:
            raise ValueError("Missing stock food requirement")
        tier = replace_once(tier, need[0], expand(need[0]))
        if tier.count(b"Ware:") > 16:
            raise ValueError("Household requirements exceed 16 slots")
        if tier.startswith(b"BUERGER\r\n"):
            tier = replace_once(
                tier,
                b"BedarfTab:  -2,-2,-2,-2,-1,-1,-1,-1,-1,0,0,0,0,1,1,1,2,2,2,2,2",
                b"BedarfTab:  -2,-2,-2,-2,-1,-1,-1,-1,-1,0,0,0,1,1,1,1,2,2,2,2,2",
            )
        parts[n] = tier
    return (
        before + b"[BGRUPPE]" + b"  BGruppeNr:  ".join(parts) + b"[BAUSTUFEN]" + after
    )


def labels(data):
    data = data.replace(b"Food and salt stand", b"Food market").replace(
        b"food and salt stand", b"food market"
    )
    for marker, value in (
        (b"[WARE_WAFFEN]", b"Beef\r\n[WARE_WAFFEN]"),
        (
            b"[WARE_BEDARF]\r\nFood\r\n",
            b"Game meat\r\nBread\r\n[WARE_BEDARF]\r\nFish\r\n",
        ),
        (b"[WARE_ANBAU]", b"Potatoes\r\n[WARE_ANBAU]"),
    ):
        data = replace_once(data, marker, value)
    return data


def fallback(data):
    """Maintain the German fallback table lengths when English is active."""
    import cargo

    for old, new in (
        (b"[WARE_WAFFEN]", b"Rindfleisch\r\n[WARE_WAFFEN]"),
        (
            b"[WARE_ROHSTOFF]",
            b"Milch\r\nK\xe4se\r\n"
            + b"\r\n".join(n.encode() for n in cargo.NAMES)
            + b"\r\n[WARE_ROHSTOFF]",
        ),
        (b"Marmorstein\r\nWolle", b"Marmorstein\r\nKarotten\r\n\xc4pfel\r\nWolle"),
        (
            b"[WARE_BEDARF]\r\nNahrung\r\n",
            b"Wild\r\nBrot\r\n[WARE_BEDARF]\r\nFisch\r\n",
        ),
        (b"[WARE_ANBAU]", b"Kartoffeln\r\n[WARE_ANBAU]"),
    ):
        data = replace_once(data, old, new)
    return data
