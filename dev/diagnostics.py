"""Accounting samples are observations. Only controlled fixtures prove conservation."""

import json
import re
from collections import defaultdict
from itertools import pairwise
from math import ceil
from pathlib import Path


def names():
    table = (
        Path("native/rates.h").read_text().split("good_names[]", 1)[1].split("};", 1)[0]
    )
    labels = re.findall('"([^"]+)"', table)
    labels[75:75] = [""] * 14
    if len(labels) != 95:
        raise ValueError("Check the updated goods catalogue")
    return dict(enumerate(labels, 1))


GOODS = names()


def read_trace(path):
    rows = []
    with path.open() as f:
        for line in f:
            if line.endswith("\n"):
                rows.append(json.loads(line))
    if not rows:
        raise ValueError("No complete accounting samples")
    return rows


def rival_benchmark(towns, last):
    """Three hours since founding, with no free credit for missing observations."""
    live = [town for town in towns if not town[0]["buildings"].get("3311")]
    # A town lost and refounded late in the run cannot inherit the
    # original settlement's age. Allow a single missed four-second sample.
    occupied = sorted({
        v["tick"] for town in live for v in town if sum(v["population64"])
    })
    founded = last
    for tick in reversed(occupied):
        if founded - tick > 4500:
            break
        founded = tick
    end = [town[-1] for town in live if last - town[-1]["tick"] <= 4000]
    elapsed = (last - founded) // 500
    cash = min((v["cash"] for v in end), default=0)
    citizens = sum(sum(v["population64"][2:]) for v in end) // 64
    # Charge all islands including uninhabited ports. A missing accounting
    # cycle is not a zero-cost day. Require near-complete coverage.
    rates = []
    for town in live:
        recent = [v for v in town if v["tick"] > last - 600 * 500]
        if not recent:
            continue
        cycles = [
            v["income"] - v["expense"]
            for v in recent
            if v.get("income") is not None and v.get("expense") is not None
        ]
        if len(cycles) < 140:
            break
        rates.append(15 * sum(cycles) / len(cycles))
    else:
        if rates:
            net = sum(rates)
            return (
                elapsed >= 10800 and citizens > 0 and cash > 0 and net > 0,
                f"{elapsed // 60} min continuously inhabited · {citizens} Citizens or higher · "
                f"{cash:,} gold · last ten minutes {net:+.1f} gold/min across islands",
            )
    return False, "Incomplete final ten minutes of town accounts"


def inspect(rows, case=None):
    results = []

    def add(status, title, detail):
        results.append({"status": status, "title": title, "detail": detail})

    def require(ok, title, detail):
        add("pass" if ok else "fail", title, detail)

    groups = defaultdict(list)
    for row in rows:
        groups[row["seat"], row["island"]].append(row)
    start = min(r["tick"] for r in rows)
    last = max(r["tick"] for r in rows)
    readings = sorted(
        r["lab"]["read_us"] for r in rows if r.get("lab", {}).get("read_us") is not None
    )
    timed = [r for r in rows if "elapsed_ms" in r.get("lab", {})]
    if len(timed) > 1:
        a, b = timed[0], timed[-1]
        ms = b["lab"]["elapsed_ms"] - a["lab"]["elapsed_ms"]
        if ms > 0 and readings:
            speed = (b["tick"] - a["tick"]) * 2 / ms
            add(
                "watch" if case and speed < 3.5 else "info",
                "Measured game speed",
                f"{speed:.2f}× over {ms / 1000:.1f} wall seconds. Town read p95 {readings[ceil(0.95 * len(readings)) - 1]} µs.",
            )
        # Construction may start at a slower speed. Measure the settled
        # part of a run separately from its setup and menu changes.
        tail = [r for r in timed if r["tick"] >= b["tick"] - 180 * 500]
        first = tail[0]
        duration = b["lab"]["elapsed_ms"] - first["lab"]["elapsed_ms"]
        if duration > 0 and last - start > 180 * 500:
            actual = (b["tick"] - first["tick"]) * 2 / duration
            add(
                "info",
                "Final three simulation minutes",
                f"{actual:.2f}× over {duration / 1000:.2f} wall seconds",
            )
    add(
        "info",
        "Recording",
        f"{(last - start) / 500:.1f} simulation seconds · {len(rows):,} samples · {len(groups)} towns",
    )

    def summarize(seat, island, town):
        name = f"{'Player' if seat == 0 else f'Rival {seat}'} · island {island}"
        if town[0]["buildings"].get("3311"):
            name = f"Village · island {island}"
        seen = {}
        held = {}
        moved = set()
        previous = None
        peak = gaps = 0

        def warn(key, text):
            if key not in seen:
                add("watch", name, f"+{int((r['tick'] - start) / 500)} s · {text}")
                seen[key] = results[-1]

        for r in town:
            tick = r["tick"]
            if previous is not None and (
                tick - previous > 4000 or tick <= previous or r.get("income") is None
            ):
                gaps += 1
                held = {}
            previous = tick
            population = sum(r["population64"]) // 64
            peak = max(peak, population)
            if any(stock < 0 for stock, *_ in r["goods"].values()):
                warn("negative", "Negative stock in the town ledger")
            if r["cash"] <= 0:
                warn("cash", "Treasury exhausted")
            if peak >= 40 and population * 2 <= peak:
                warn("loss", f"Population fell from {peak} to {population}")
            current = {}

            def stuck(key, value, seconds, text, held=held, current=current, tick=tick):
                old, since = held.get(key, (None, tick))
                if old != value:
                    since = tick
                current[key] = (value, since)
                if tick - since >= seconds * 500:
                    warn(key, text)

            if r["hungry"]:
                stuck("hunger", True, 120, "Underfed households for two minutes")
            # Stock is not access. Mixed markets include an animal counter.
            if (
                r["hungry"]
                and not r["buildings"].get("3311")
                and not any(r["buildings"].get(b) for b in ("1310", "1322", "1323", "1324"))
                and sum(r["goods"].get(g, [0])[0] for g in ("24", "26")) >= 6 * 256
            ):
                stuck(
                    "no-counter",
                    True,
                    120,
                    "Underfed homes with stored meat or fish and no animal counter for two minutes",
                )
            overdue = r.get("lab", {}).get("overdue")
            if overdue is not None:
                # Bit order matches Campaign.missed in native/campaign.h.
                for bit, label in enumerate(
                    ("School books", "Furniture", "Lighting", "Luxury goods", "Repairs", "Spices")
                ):
                    if overdue & (1 << bit):
                        stuck(f"bill-{bit}", True, 120, f"{label} overdue for two minutes")
            # A potato farm can still be standing while no drinks reach the
            # counter. Ignore old traces without the three independent bins.
            if (
                sum(r["population64"][1:]) >= 64
                and not r["buildings"].get("3311")
                and not r["buildings"].get("1336")
                and r["buildings"].get("1335")
                and r.get("drinks") == [0, 0, 0]
                and sum(r["goods"].get(g, [0])[0] for g in ("29", "68", "69")) < 256
            ):
                stuck(
                    "tavern",
                    True,
                    120,
                    "Empty taverns and under 1 t of drinks in town for two minutes",
                )
            if seat and population and not r["buildings"].get("3311"):
                stuck(
                    "growth",
                    (tuple(p // 64 for p in r["population64"]), r["buildings"]),
                    600,
                    "No population or building change for ten minutes",
                )
            for job in r.get("lab", {}).get("workshops", []):
                loc = (job["id"], job["x"], job["y"])
                label = f"Building {loc[0]} at ({loc[1]}, {loc[2]})"
                for good, q in job["outputs"]:
                    key = (*loc, good)
                    if (
                        key in seen
                        and key in held
                        and held[key][0] > q
                        and key not in moved
                    ):
                        seen[key]["detail"] += (
                            f" Stock later decreased at +{int((tick - start) / 500)} s."
                        )
                        moved.add(key)
                    if q >= 256:
                        stock = r["goods"].get(str(good), [0])[0]
                        capacity = r.get("capacity", 0)
                        # A full store cannot take another load. Omitting the
                        # key from current restarts the timer once space opens.
                        if capacity > 0 and stock >= capacity:
                            continue
                        room = f" of {capacity / 256:g} t" if capacity else ""
                        stuck(
                            key,
                            q,
                            120,
                            f"{label} · {GOODS[good]} unchanged for two minutes. Check pickup and storage. Local {q / 256:.2f} t · town {stock / 256:.2f} t{room}.",
                        )
                if job["inputs"] and not any(q for _, q in job["outputs"]):
                    empty = tuple(g for g, q in job["inputs"] if not q)
                    if empty:
                        stuck(
                            loc,
                            empty,
                            120,
                            f"{label} · no output and empty inputs {', '.join(GOODS[g] for g in empty)} for two minutes",
                        )
            held = current
        if "lab" in town[-1]:
            remaining = {
                (j["id"], j["x"], j["y"]) for j in town[-1]["lab"].get("workshops", [])
            }
            for key, warning in seen.items():
                if isinstance(key, tuple) and key[:3] not in remaining:
                    warning["detail"] += " Building absent from final sample."
            # A brief wait for a cart is common. Surface persistent
            # backlogs separately, even if an earlier load was collected.
            blocked = []
            for key, (quantity, since) in held.items():
                if not isinstance(key, tuple) or len(key) != 4:
                    continue
                minutes = (tick - since) // 30000
                if minutes >= 10 and quantity >= 2 * 256:
                    ident, x, y, good = key
                    blocked.append(
                        f"{ident} at ({x}, {y}) · {GOODS[good]} {quantity/256:.2f} t "
                        f"unchanged for {minutes} min"
                    )
            if blocked:
                add("watch", name + " · persistent pickup delays", " / ".join(blocked))
        ranks = ("pioneers", "settlers", "citizens", "merchants", "aristocrats")
        milestones = []
        for i, rank in enumerate(ranks):
            first = next((v["tick"] for v in town if v["population64"][i] >= 64), None)
            if first is not None:
                milestones.append(f"{rank} +{(first - start) // 500} s")
        add(
            "info",
            name,
            f"{population} residents · peak {peak} · {r['cash']:,} gold · {r['hungry']} underfed homes · {gaps} gaps"
            + (" · " + ", ".join(milestones) if milestones else ""),
        )

        # An established rival can fall back to pioneers while retaining
        # more than half its population. Count every rank above pioneer.
        if (
            case in ("rivals", "progression")
            and seat
            and not town[0]["buildings"].get("3311")
        ):
            established = [sum(v["population64"][1:]) // 64 for v in town]
            if peak >= 40 and town[-1]["tick"] - town[0]["tick"] >= 900 * 500:
                counters = {
                    k
                    for v in town
                    for k, n in v["buildings"].items()
                    if n and k in ("1310", "1311", "1322", "1323", "1324")
                }
                def sold(ids):
                    return sum(
                        amounts[3]
                        for v in town
                        if v.get("income") is not None
                        for good, amounts in v["goods"].items()
                        if good in ids and amounts and len(amounts) >= 4
                    )

                fish, game, potatoes = (sold({g}) for g in ("26", "24", "40"))
                add(
                    "info" if counters and fish + game + potatoes else "watch",
                    name + " · staple sales",
                    f"Food counters observed {', '.join(sorted(counters)) or 'none'}"
                    f" · fish {fish / 256:.2f} t · game {game / 256:.2f} t"
                    f" · potatoes {potatoes / 256:.2f} t",
                )
                peak_stock = max(v["goods"].get("40", [0])[0] for v in town)
                if peak_stock >= 8 * 256 and potatoes < 256:
                    add(
                        "watch", name + " · potato access",
                        f"Peak stores {peak_stock / 256:.2f} t · recorded potato sales {potatoes / 256:.3f} t. "
                        "Compare access, competing foods and distillery use.",
                    )
                starts = sum(
                    max(0, b["buildings"].get("825", 0) - a["buildings"].get("825", 0))
                    for a, b in pairwise(town)
                    if 0 < b["tick"] - a["tick"] <= 4000
                )
                if starts:
                    vegetables = {"7", "56", "57"}
                    peak_stores = max(
                        sum(v["goods"].get(g, [0])[0] for g in vegetables)
                        for v in town
                    )
                    purchases = sold(vegetables)
                    add(
                        "watch" if starts >= 2 and not purchases else "info",
                        name + " · vegetable supply",
                        f"{starts} observed farm additions · peak stores {peak_stores / 256:.2f} t"
                        f" · purchases {purchases / 256:.2f} t",
                    )
            # Count complete, continuous episodes only. A gap could
            # hide the harvest or a change to a different district.
            for farm, crop in (("809", "potato"), ("825", "vegetable")):
                losses = 0
                added = None
                for prev, now in pairwise(town):
                    if (
                        not 0 < now["tick"] - prev["tick"] <= 4000
                        or now.get("income") is None
                    ):
                        added = None
                    elif not prev["buildings"].get(farm) and now["buildings"].get(farm):
                        added = now["tick"]
                    elif added is not None and not now["buildings"].get(farm):
                        losses += now["tick"] - added <= 30 * 500
                        added = None
                if losses >= 2:
                    add(
                        "watch",
                        name + f" · {crop} farms",
                        f"The town gained and lost all {crop} farms within 30 seconds on {losses} occasions. Check rebuilding costs and deliveries.",
                    )
            # Compare simultaneous stocks. Separate peaks can suggest
            # that a town could afford masonry it never had together.
            if max(established) >= 240 and not any(
                v["buildings"].get(k) for v in town for k in ("1321", "1325")
            ):
                masonry = [
                    (v["goods"].get("92", [0])[0], v["goods"].get("94", [0])[0])
                    for v in town
                ]
                ready = any(a >= 4 * 256 and b >= 2 * 256 for a, b in masonry)
                stone, glass = (max(values) / 256 for values in zip(*masonry))
                add(
                    "info" if ready else "watch",
                    name + " · church materials",
                    f"No church observed. Peak cut stone {stone:.2f} t · glass {glass:.2f} t. "
                    + (
                        "Both stocks reached the 4 t and 2 t requirements together. Check the school, cash, other materials and space."
                        if ready
                        else "No sample had 4 t cut stone and 2 t glass together."
                    ),
                )
            observations = [
                v["settlers"]
                for v in town
                if (v.get("settlers") or {}).get("occupied")
                and "citizen_diet" in v["settlers"]
            ]
            if observations and max(established) >= 25:
                checks = {
                    "vegetables": "vegetables",
                    "preserved": "preserved food",
                    "cloth": "cloth",
                    "leather": "leather",
                    "salt": "salt",
                    "school": "school",
                    "church": "church",
                    "luxuries": "tobacco or spices",
                    "citizen_diet": "citizen diet",
                }
                missing = [
                    label
                    for key, label in checks.items()
                    if not any(o.get(key) for o in observations)
                ]
                peak = max(o["citizen_diet"] for o in observations)
                add(
                    "watch" if missing and max(established) >= 240 else "info",
                    name + " · settler deliveries",
                    f"Peak homes with a citizen diet {peak}. "
                    + (
                        "Never observed at occupied homes — " + ", ".join(missing)
                        if missing
                        else "Every category reached a home at least once."
                    ),
                )
            if (
                max(established) >= 25
                or town[-1]["tick"] - town[0]["tick"] >= 3600 * 500
            ):
                citizens = [sum(v["population64"][2:]) // 64 for v in town]
                stalled = (
                    town[-1]["tick"] - town[0]["tick"] >= 3600 * 500
                    and max(established) >= 240
                    and not max(citizens)
                )
                add(
                    "watch" if established[-1] < 25 or stalled else "info",
                    name + " · advancement",
                    f"Settler or higher {established[-1]} · peak {max(established)} · citizens or higher {citizens[-1]} · peak {max(citizens)}",
                )
            if town[-1]["tick"] - town[0]["tick"] >= 600 * 500:
                recent = [v for v in town if v["tick"] > town[-1]["tick"] - 600 * 500]
                # Whole-coin charges and estimated sales are observations
                # per four-second accounting cycle. Exclude incomplete cycles.
                balances = [
                    v["income"] - v["expense"]
                    for v in recent
                    if v.get("income") is not None and v.get("expense") is not None
                ]
                if balances:
                    rate = 15 * sum(balances) / len(balances)
                    add(
                        "watch" if rate < 0 else "info",
                        name + " · last ten minutes",
                        f"Estimated operating balance {rate:+.0f} gold/min · {len(balances)} cycles · excludes construction and trade",
                    )
            coverage = [
                v
                for v in town
                if v["hungry"]
                and sum(v["goods"].get(g, [0])[0] for g in ("24", "26")) >= 6 * 256
            ]
            if coverage:
                add(
                    "watch",
                    name + " · food access",
                    f"{len(coverage)} samples with underfed homes and at least 6 t of game or fish in storage. Check stand coverage and deliveries.",
                )
            for good, label in ((13, "Grain"), (59, "Eggs"), (60, "Poultry")):

                def stock(v, good=good):
                    return v["goods"].get(str(good), [0])[0]

                local = max(
                    (
                        q
                        for job in r.get("lab", {}).get("workshops", [])
                        for g, q in job["outputs"]
                        if g == good
                    ),
                    default=0,
                )
                peak = max(stock(v) for v in town)
                if peak or local:
                    add(
                        "watch" if not peak and local >= 4 * 256 else "info",
                        name + " · " + label,
                        f"Largest current producer bin {local / 256:.2f} t · town {stock(r) / 256:.2f} t · peak town stock {peak / 256:.2f} t",
                    )

    for (seat, island), town in sorted(groups.items()):
        summarize(seat, island, town)
    if case in ("production", "shortage"):
        human = [r for r in rows if r["seat"] == 0]
        if human:
            counts = [sum(r["population64"][1:]) // 64 for r in human]
            # Ore Monopoly begins with 53 fully occupied settler houses.
            # Residents can leave a partly supplied house without demoting it.
            homes = [(r.get("settlers") or {}).get("occupied", 0) for r in human]
            require(
                counts[0] == 795
                and min(homes) >= 53
                and min(counts) * 100 >= counts[0] * 95,
                "Settler retention",
                f"Minimum {min(homes)} occupied settler houses · residents {counts[0]} → low {min(counts)} → {counts[-1]}",
            )
            if min(counts) < 790:
                add(
                    "watch",
                    "Settler occupancy",
                    f"Down by {counts[0] - min(counts)} residents at the lowest point",
                )
            if last - start >= 600 * 500:
                require(
                    counts[-1] >= counts[0],
                    "Settler recovery",
                    f"{counts[-1]} of {counts[0]} residents at the end of the run",
                )
        village = [r for r in rows if r["buildings"].get("3311")]
        if (last - start) >= 300 * 500:
            sales = sum(r["goods"].get("26", [0] * 4)[3] for r in village)
            hungry = max((r["hungry"] for r in village), default=0)
            end = sum(village[-1]["population64"]) // 64 if village else 0
            require(
                sales > 0
                and not hungry
                and end >= 56
                and last - village[-1]["tick"] <= 4000,
                "Village food",
                f"{sales / 256:.2f} t fish bought · peak {hungry} underfed homes · {end} residents",
            )
        ids = {int(i) for r in human for i, n in r["buildings"].items() if n}
        missing = {1035, *range(1054, 1059)} - ids
        require(
            not missing,
            "Construction",
            f"Missing {sorted(missing)}"
            if missing
            else "Burner, pit, quarry and three workshops observed",
        )
        shops = [
            ((r["tick"] - start) / 500, dict(job["inputs"]), dict(job["outputs"]))
            for r in human
            for job in r.get("lab", {}).get("workshops", [])
            if job["id"] == 1058
        ]
        fuel = next((sec for sec, inputs, _ in shops if inputs.get(23)), None)
        glass = next((sec for sec, _, outputs in shops if outputs.get(94)), None)
        storage = next(
            ((r["tick"] - start) / 500 for r in human if r["goods"].get("94", [0])[0]),
            None,
        )
        if case == "shortage":
            early = [r for r in human if 60 <= (r["tick"] - start) / 500 <= 120]
            require(
                len(early) >= 10
                and any(sec <= 60 for sec, _, _ in shops)
                and all(not r["buildings"].get("1035") for r in early)
                and all(t is None or t >= 140 for t in (fuel, glass, storage)),
                "Charcoal withheld",
                "Expect an idle glassworks before the burner is built at +140 s",
            )

        def stamp(t):
            return "unobserved" if t is None else f"+{int(t)} s"

        require(
            None not in (fuel, glass, storage) and fuel <= glass <= storage,
            "Glass delivery",
            f"Fuel in workshop {stamp(fuel)} · local output {stamp(glass)} · town stock {stamp(storage)}",
        )
        for good, title in (("92", "Cut stone"), ("94", "Glass")):
            peak = max((r["goods"].get(good, [0])[0] for r in human), default=0)
            require(peak >= 256, title, f"Peak town stock {peak / 256:.2f} t")
        made = sum(r["goods"].get("43", [0, 0])[1] for r in human)
        require(made > 0, "Bricks", f"{made / 256:.2f} t observed output")
    elif case in ("rivals", "progression"):
        expected = 3 if case == "rivals" else 2
        require(
            not any(r["seat"] == 0 for r in rows),
            "Observer",
            "Human ship should remain at sea without a town",
        )
        growing = {
            r["seat"]
            for r in rows
            if r["seat"]
            and not r["buildings"].get("3311")
            and sum(r["population64"]) >= 40 * 64
        }
        require(
            len(growing) == expected,
            "Settlement",
            f"{len(growing)} of {expected} rivals reached 40 residents",
        )
        # A rank reached on another island can unlock the same market.
        # Missing samples or an older save can hide the unlock, so only
        # flag a market that precedes any evidence of the required rank.
        for seat in sorted(growing):
            empire = [
                r for r in rows if r["seat"] == seat and not r["buildings"].get("3311")
            ]
            for ident, rank, title in (
                ("1322", 1, "Town market"),
                ("1323", 3, "Grand market"),
                ("1324", 4, "Aristocrats' market"),
            ):
                opened = min(
                    (r["tick"] for r in empire if r["buildings"].get(ident)), default=None
                )
                if opened is not None and not any(
                    r["tick"] <= opened and sum(r["population64"][rank:]) for r in empire
                ):
                    add(
                        "watch",
                        f"Rival {seat} · early market",
                        f"{title} appeared before any residents of the required rank were observed.",
                    )
        if last - start >= 3600 * 500:
            retained = {
                seat
                for (seat, _), town in groups.items()
                if seat in growing
                and town[-1]["tick"] >= last - 4000
                and not town[-1]["buildings"].get("3311")
                and sum(town[-1]["population64"]) >= 40 * 64
            }
            add(
                "info" if len(retained) == expected else "watch",
                "Rival survival",
                f"{len(retained)} of {expected} rivals finished with a town of at least 40 residents",
            )
        if last - start >= 10800 * 500:
            for seat in range(1, expected + 1):
                passed, detail = rival_benchmark(
                    [town for (owner, _), town in groups.items() if seat == owner], last
                )
                add("pass" if passed else "watch", f"Rival {seat} · three hours", detail)
    return results
