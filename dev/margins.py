"""Reprice recorded purchases without changing any game or save files."""

from collections import defaultdict
from statistics import mean

from diagnostics import GOODS

# Fourth column of goods in src/economy.rs. Salt and non-food sales do
# not have individual purchase counters and cannot be repriced here.
FOODS = {26, 40, 24, 25, 45, 54, 55, 7, 8, 56, 57, 58, 59, 60, 62, 63, 64, 65, 66}


def price_changes(pairs):
    result = {}
    for good, change in pairs:
        if good not in FOODS or good in result:
            raise ValueError(f"Expected a distinct recorded food ID, got {good}")
        result[good] = change
    return result


def estimate(rows, seat, skip, seconds, changes):
    """Use a common window for all ports, including uninhabited colonies."""
    if skip < 0 or seconds <= 0:
        raise ValueError("Choose a nonnegative warmup and a positive duration")
    ports = defaultdict(list)
    for row in rows:
        if row["seat"] == seat and not row["buildings"].get("3311"):
            ports[row["island"]].append(row)
    if not ports:
        raise ValueError("No matching player towns")
    start = min(port[0]["tick"] for port in ports.values()) + skip * 500
    stop = start + seconds * 500
    result = {}
    for island, port in ports.items():
        if port[-1]["tick"] < start or port[0]["tick"] > stop:
            continue
        if port[0]["tick"] > start or port[-1]["tick"] < stop:
            raise ValueError(f"Island {island} does not cover the full comparison")
        samples = []
        for previous, row in zip(port, port[1:]):
            if row["tick"] <= previous["tick"]:
                raise ValueError("Use one continuous recording per comparison")
            if row["tick"] <= start or previous["tick"] >= stop:
                continue
            if (
                row["tick"] - previous["tick"] > 4000
                or row.get("income") is None
                or row.get("expense") is None
            ):
                raise ValueError(f"Accounting gap on island {island}")
            if row["tick"] <= stop:
                samples.append(row)
        if not samples:
            raise ValueError("No complete accounting cycles in this interval")
        # Each recorded settlement accounts for 1/15 of a budget minute.
        net = 15 * mean(r["income"] - r["expense"] for r in samples)
        delta = 15 * mean(
            sum(
                change * r["goods"].get(str(good), (0,) * 4)[3]
                for good, change in changes.items()
            )
            for r in samples
        ) / 256
        population = [
            mean(r["population64"][i] for r in samples) / 64 for i in range(5)
        ]
        result[island] = (population, net, net + delta)
    if not result:
        raise ValueError("Requested interval outside the recording")
    return result


def report(rows, seat, skip, seconds, changes):
    ports = estimate(rows, seat, skip, seconds, changes)
    print("Estimated gold/min from recorded retail and building charges only")
    if changes:
        print("Gold/t changes", ", ".join(f"{GOODS[g]} {d:+}" for g, d in changes.items()))
    print("Island   Pioneers Settlers Citizens Merchants Aristocrats   Recorded    Repriced")
    for island, (population, net, trial) in sorted(ports.items()):
        counts = " ".join(f"{n:8.1f}" for n in population)
        print(f"{island:6}  {counts}         {net:+9.1f}   {trial:+9.1f}")
    net = sum(r[1] for r in ports.values())
    trial = sum(r[2] for r in ports.values())
    people = sum(sum(r[0]) for r in ports.values())
    print(f"Total {net:+.1f} → {trial:+.1f}")
    if people:
        print(f"Per 100 residents {100*net/people:+.1f} → {100*trial/people:+.1f}")
