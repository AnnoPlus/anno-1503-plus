"""Read the mod's own rules only. No imports from the patcher or Steam."""
import sys
import ast
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

site = Path(__file__).resolve().parents[1]
native = site.parent / "native"
sys.path.insert(0, str(native))
from footprints import dimensions
from construction import BILLS, MATERIALS, HULLS
from industry import BALANCE, UPKEEP
tables = {"BALANCE": BALANCE, "UPKEEP": UPKEEP}
for stmt in ast.parse((native / "farms.py").read_text()).body:
    if isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name):
        key = stmt.targets[0].id
        if key in {"BUTTONS", "FARM_MODELS", "GOODS"}:
            tables[key] = ast.literal_eval(stmt.value)
        if key == "MILESTONES":
            # Ignore field variants expanded with *range(). Buildings use literal IDs.
            gates = {n.value: k.value.decode().split("_")[-1]
                     for k, v in zip(stmt.value.keys, stmt.value.values)
                     for n in v.elts if isinstance(n, ast.Constant)}

# Display names for original buildings. The new buildings are named by BUTTONS.
names = {
    801: "Forester’s hut", 803: "Marble stonemason", 804: "Stonemason",
    805: "Hunting lodge", 807: "Sheep farm", 808: "Hemp plantation",
    809: "Potato farm", 810: "Fishing hut", 811: "Grain farm", 812: "Spice plantation",
    813: "Tobacco plantation", 814: "Sugarcane plantation", 815: "Hops farm",
    817: "Silk plantation", 818: "Indigo plantation", 819: "Cotton plantation",
    820: "Cattle farm", 821: "Whaler", 822: "Winery", 823: "Medicinal herb plantation",
    824: "Trapper", 1001: "Weaver’s hut", 1002: "Mill", 1004: "Bakery", 1005: "Weaving mill",
    1006: "Bowyer", 1008: "Tobacco manufactory", 1009: "Dye works",
    1012: "Heavy weapons workshop", 1013: "Rum distillery", 1014: "Brewery",
    1017: "Ore smelter", 1018: "Butcher’s shop", 1019: "Smith",
    1022: "Salt works", 1023: "Tannery", 1027: "Tailor’s shop", 1028: "Whale oil manufactory",
    1029: "Armourer", 1030: "Rope maker", 1034: "Large ore smelter", 1035: "Charcoal burner",
    1036: "Axe and lance workshop", 1037: "Swordsmith", 1039: "Goldsmith",
    1203: "Salt mine", 1205: "Ore mine", 1206: "Gold mine", 1210: "Ore mine II",
    1212: "Gold mine II", 1214: "Gem mine", 1216: "Large ore mine", 1217: "Large ore mine II",
}
names.update({i: pair[0] for i, pair in tables["BUTTONS"].items()})
names.update({
    1010: "War machine builder", 1021: "Large shipyard", 1038: "Cannon foundry",
    1040: "Chicken farm", 1218: "Marble quarry", 1220: "Marble quarry II",
    1303: "Market hall II", 1304: "Warehouse II", 1305: "Market hall III", 1306: "Warehouse III",
    1313: "Jewellery stand", 1316: "Wine stand", 1317: "Lamp oil stand", 1318: "Clothing stand",
    1321: "Chapel upgrade", 1322: "Town market", 1323: "Grand market", 1324: "Aristocrats’ market",
    1325: "Church", 1326: "Gallows", 1327: "Gallows", 1330: "Cathedral", 1336: "Large tavern",
    1337: "Doctor", 1339: "District court", 1346: "School", 1347: "Upgraded school", 1350: "Fire brigade",
    1376: "Theatre", 1377: "Public bath", 1378: "Library", 1379: "University", 1380: "Main palace",
    1381: "Palace wing", 1382: "Palace corner", 1383: "Palace archway", 1386: "Pavilion",
    2221: "Medium fortress", 2223: "Large fortress", 2230: "Cannon tower", 2233: "Large city gate",
    2234: "Small city gate", 2246: "Watchtower",
})
milestones = {"1A":"30 Pioneers","1B":"80 Pioneers","1C":"125 Pioneers","2A":"25 Settlers",
              "2B":"50 Settlers","2C":"80 Settlers","2D":"120 Settlers","2E":"170 Settlers",
              "2F":"240 Settlers","3A":"120 Citizens"}
rates = tables["BALANCE"] | {1043: ()}  # Native coop has a separate feed cycle.
requests = []
for i, row in rates.items():
    if len(row) > 4 or any(n * 256 != int(n * 256) for n in row):
        raise ValueError(f"Unknown batch format for {i}")
    requests.append(" ".join(map(str, [i] + [int(n*256) for n in row + (0,)*(4-len(row))])))
with tempfile.TemporaryDirectory() as work:
    exe = Path(work) / "rules"
    subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-I", native,
                    site / "scripts/guide.c", "-o", exe], check=True)
    lines = subprocess.check_output([exe], text=True, input="\n".join(requests)).splitlines()

groups = ["Protein", "Processed", "Dairy", "Luxury", "Baked", "Vegetables", "Fruit"]
def labels(mask):
    if mask >> len(groups):
        raise ValueError("Missing food group name")
    return [name for n, name in enumerate(groups) if mask & (1 << n)]

goods, buildings, ranks = {}, [], []
for line in lines:
    tag, num, *parts = line.split()
    i = int(num)
    if tag == "G":
        goods[i] = dict(id=i, name=" ".join(parts))
    elif tag == "M":
        goods[i].update(stand=["Butcher & fishmonger", "Greengrocer", "Dairy stall", "Baker's stall"][int(parts[0])],
                        price=int(parts[1]))
    elif tag == "D":
        tier, mask, cycles = map(int, parts)
        goods[i].update(tier=tier, groups=labels(mask), cycles=cycles)
    elif tag == "W":
        goods[i].update(divisor=int(parts[0]))
    elif tag == "T":
        costs = [{"name": goods[int(g)]["name"], "tons": int(n)}
                 for g, n in (part.split("/") for part in parts[2:])]
        ranks.append(dict(name=["Pioneers","Settlers","Citizens","Merchants","Aristocrats"][i],
                          count=int(parts[0]), groups=labels(int(parts[1])), costs=costs))
    elif tag == "V":
        victory = dict(population=i, minutes=int(parts[0]))
    elif tag == "U":
        maintenance = dict(bookPeriod=i, repairPeriod=int(parts[0]), group=int(parts[1]), schools=[], civic=[])
    elif tag == "A":
        books, repairs = map(int, parts)
        if books:
            maintenance["schools"].append(names[i])
        if repairs:
            maintenance["civic"].append(names[i])
    elif tag == "B":
        item = dict(id=i, name=names[i], lot=dimensions(i), inputs=[], outputs=[], upkeep=tables["UPKEEP"].get(i),
                    unlock=milestones[gates[i]] if i in gates else None)
        for part in parts:
            g, rate, time = part[1:].split("/")
            kind = "inputs" if part[0] == "i" else "outputs"
            item[kind].append(dict(id=int(g),name=goods[int(g)]["name"],rate=int(rate),time=time))
        if not item["outputs"]:
            raise ValueError(f"Missing output for {i}")
        buildings.append(item)
    else:
        raise ValueError(line)
if not ranks or len(buildings) != len(rates) or not any("price" in g for g in goods.values()):
    raise ValueError("Incomplete rules export")
# Match the trade picker by name, so row additions cannot silently shift IDs.
products = next(ast.literal_eval(s.value) for s in ast.parse((native / "cargo.py").read_text()).body
                if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name)
                and s.targets[0].id == "PRODUCTS")
for name, price, category in products:
    entry, = [g for g in goods.values() if g["name"] == name]
    label = {"raw":"Raw materials", "consumer":"Consumer goods", "construction":"Construction"}
    entry.update(picker=label[category], buy=price * 88 // 100, sell=price * 80 // 100)
out = site / ".generated"
out.mkdir(exist_ok=True)
construction = [dict(id=i, name=names[i], materials=[
    dict(id=g, name=goods[g]["name"], tons=n) for g, n in zip(MATERIALS, amounts, strict=True) if n
]) for i, amounts in BILLS.items() if i not in (1040, 1327)]
hulls = [dict(name=name, planks=p, nails=n) for name, (p, n) in zip(
    ("Small trader", "Medium trader", "Large trader", "Small warship", "Medium warship", "Large warship"),
    HULLS, strict=True)]
data = dict(maintenance=maintenance, construction=construction, hulls=hulls, goods=list(goods.values()), buildings=buildings, ranks=ranks, victory=victory)
(out / "rules.json").write_text(json.dumps(data, ensure_ascii=False))
print(f"Exported {len(goods)} goods, {len(buildings)} buildings and {len(ranks)} ranks.")

# Ship attribution alongside the self-hosted fonts and icons.
licenses = site / "public/licenses"
licenses.mkdir(exist_ok=True)
for dep in ["@fontsource/alegreya","@fontsource/cinzel","@fontsource-variable/source-sans-3","lucide-astro"]:
    shutil.copyfile(site / "node_modules" / dep / "LICENSE", licenses / (dep.split("/")[-1]+".txt"))

from art import export
export(data, tables["FARM_MODELS"], tables["GOODS"])
