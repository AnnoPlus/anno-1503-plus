"""One catalogue for the installer, rival forecasts and player handbook."""
from pathlib import Path
import re


def _catalogue(source):
    balance, upkeep, seen = {}, {}, set()
    for line in re.sub(r"/\*.*?\*/", "", source, flags=re.S).splitlines():
        if not line.strip():
            continue
        row = re.fullmatch(r"LINE\(([^)]+)\)", line.strip())
        if not row:
            raise ValueError(f"Invalid production row {line!r}")
        ident, out, second, raw, other, paused, active = map(str.strip, row[1].split(","))
        key = int(ident)
        if key in seen:
            raise ValueError(f"Duplicate production row {key}")
        seen.add(key)
        rates = [float(rate) for rate in (out, second, raw, other)]
        if any(not 0 <= n < 256 or not (n * 256).is_integer() for n in rates):
            raise ValueError(f"Unrepresentable production rate for {key}")
        while rates and not rates[-1]:
            rates.pop()
        if rates:
            if not rates[0]:
                raise ValueError(f"Missing primary output for {key}")
            balance[key] = tuple(rates)
        costs = int(paused), int(active)
        if costs != (-1, -1):
            if min(costs) < 0:
                raise ValueError(f"Incomplete operating cost for {key}")
            upkeep[key] = costs
    return balance, upkeep


BALANCE, UPKEEP = _catalogue(Path(__file__).with_suffix(".def").read_text())
