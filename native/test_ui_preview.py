"""Offline regression checks. Run with the environment in docs/ui-preview.md."""

import base64
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ui_preview
from PIL import Image

ui = ui_preview.ui_catalog

GAME = Path(
    os.environ.get(
        "ANNO1503_DIR",
        Path.home() / ".steam/steam/steamapps/common/Anno 1503 - History Edition",
    )
)


class LayoutTests(unittest.TestCase):
    def test_status_bar(self):
        bar = ui_preview.status_preview
        layout = bar.layout()
        self.assertEqual(layout["goods"], [41, 42, 43, 44, 70, 73, 92, 94, 75, 95])
        digits = bar.glyphs(GAME, "HelpNormal")
        widest = max(digits[n][1] for n in "0123456789")
        self.assertGreaterEqual(layout["step"] - layout["label"] - 3*widest, 6)
        population = layout["first"] + 10*layout["step"] + layout["gap"]
        self.assertGreaterEqual(layout["island"] - population - layout["population"] - 5*widest, 40)
        self.assertGreaterEqual(layout["stride"] - 30, 8)
        self.assertEqual(layout["centre"], 8)
        regions = bar.regions()
        self.assertEqual(regions["Northern"], [47, 49, 52, 61, 62])
        self.assertEqual(regions["Jungle"], [45, 46, 50, 51, 61, 62, 69])
        self.assertEqual(regions["Steppe"][-1], 70)
        self.assertEqual(regions["Open water"], [])
        icons = ui_preview.status_icons(GAME, "", installed=True)
        self.assertEqual(icons[layout["plate"]].width, layout["limit"] + 2)
        for row in regions.values():
            for i, frame in enumerate(row):
                self.assertLessEqual(layout["island"] + layout["stride"] * i + icons[frame].width, layout["limit"])
        page = bar.editor(GAME, icons, {n: str(n) for n in layout["goods"]})
        self.assertNotIn("{{data}}", page)
        self.assertIn('id="download"', page)

    def test_bounds_and_seams(self):
        left = ["tool", 28, 55, 50, 50]
        self.assertFalse(
            list(ui.check_box(["wood", 28, 105, 50, 50], [left], 245, 630))
        )
        self.assertIn(
            "overlaps", next(ui.check_box(["wood", 28, 104, 50, 50], [left], 245, 630))
        )
        self.assertIn(
            "outside", next(ui.check_box(["tool", 196, 55, 50, 50], [], 245, 630))
        )

    def test_product_ranges(self):
        frames = {ui.icon(i) for i in (*range(1, 56), *ui.cargo.GOODS)}
        self.assertEqual(len(frames), 81)
        self.assertEqual(ui.icon(45), ("WARENICONS_BAUMATERIAL", 4))
        self.assertEqual(ui.icon(69), ("WARENICONS_BEDARF", 30))
        self.assertEqual(ui.icon(70), ("WARENICONS_BEDARF", 31))
        self.assertEqual(ui.icon(71), ("WARENICONS_BEDARF", 32))

    def assert_input_connections(self, view, assets):
        # Sprite bounds alone can hide a transparent gap above the shaft.
        layers = view["layers"]
        split = 200 if view["w"] == 245 else 156
        stems = [(key, x, y, w) for key, x, y, w, _ in layers
                 if y < split and any(t in key for t in ("/PROD_INLEFT/", "/PLUS_FEED/", "/PLUS_JOIN/"))]
        for key, x, y, w, h in layers:
            if "/WARENICONS_" not in key or y >= split:
                continue
            centre = x + w // 2
            matches = [(k, centre - left) for k, left, top, width in stems
                       if left <= centre < left + width and top == y + h]
            self.assertEqual(len(matches), 1, (key, centre, y + h, stems))
            stem, offset = matches[0]
            with Image.open(io.BytesIO(base64.b64decode(assets[stem]))) as arrow:
                alpha = arrow.convert("RGBA").getchannel("A")
                self.assertIsNotNone(alpha.crop((offset - 2, 0, offset + 3, 1)).getbbox(), stem)

    def test_host_and_catalog(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            catalog = ui.Catalog(GAME, directory, ui_preview.sprite)
            cache = {}
            result = ui.build(catalog, art_cache=cache)
            self.assertEqual(result["errors"], [])
            pages = catalog.pages
            production = [
                s
                for p in pages.values()
                if p["title"].startswith("Production")
                for s in p["states"]
            ]
            for i in ui.farms.BALANCE:
                self.assertTrue(any(f" · {i}" in s["name"] for s in production), i)
            for page in pages.values():
                for state in page["states"]:
                    self.assertTrue(state["views"])
                    for view in state["views"]:
                        self.assertTrue(view["layers"])
                        for key, *_ in view["layers"]:
                            self.assertIn(key, catalog.assets)
            for g in ui.cargo.PRICES:
                for title in (
                    "Warehouse",
                    "Ship transfer",
                    "Order & route picker",
                    "Cargo holds",
                    "Automatic routes",
                    "Port orders",
                ):
                    goods = {
                        b[0]
                        for s in pages[title]["states"]
                        for b in s["views"][0]["boxes"]
                    }
                    self.assertIn(catalog.goods[g], goods, title)
            # The waypoint list and the four action tabs must stay above the
            # cargo plate. Previously the preview drew cargo on the list.
            directions = {0: set(), 1: set()}
            for state in pages["Automatic routes"]["states"]:
                for view in state["views"]:
                    layers = view["layers"]
                    def parts(key):
                        return [b for b in layers if f"/{key}/" in b[0]]

                    [points] = parts("ROUTE_SCHTEENPLATTE")
                    [plate] = parts("ROUTE_HINTERGRUND")
                    tabs = parts("ROUTENACTIONS_TAB")
                    self.assertEqual(len(tabs), 4)
                    [active] = [int(b[0][-1]) - 4 for b in tabs if int(b[0][-1]) >= 4]
                    direction = active // 2
                    self.assertLessEqual(points[2] + points[4], tabs[0][2])
                    self.assertLessEqual(tabs[0][2] + tabs[0][4], plate[2])
                    self.assertEqual(len(parts("MENGENBALKEN")), 4)
                    arrows = parts("VERLADEPFEILE")
                    self.assertEqual(len(arrows), 4)
                    self.assertTrue(all(int(a[0][-1]) == direction for a in arrows))
                    slots = parts("VKEK_WARENFACH_LEER")
                    for key, x, y, w, h in layers:
                        if "/WARENICONS_" in key:
                            directions[direction].add(key.split("/", 1)[1])
                            slots.append([key, x, y, w, h])
                    self.assertEqual(len(slots), 4)
                    for _, x, y, w, h in slots:
                        self.assertGreaterEqual(x, plate[1])
                        self.assertGreaterEqual(y, plate[2])
                        self.assertLessEqual(x + w, plate[1] + plate[3])
                        self.assertLessEqual(y + h, plate[2] + plate[4])
            expected = {f"{k}/{n}" for k, n in map(ui.icon, ui.cargo.PRICES)}
            self.assertEqual(directions, {0: expected, 1: expected})
            # Every panel has a gold clock. Only the six institutions get material clocks.
            upkeep = {1321: 1, 1325: 1, 1330: 1, 1346: 1, 1347: 2, 1379: 2}
            seen = set()
            for state in pages["Building costs"]["states"]:
                building = int(state["name"].rsplit(" · ", 1)[1])
                seen.add(building)
                for view in state["views"]:
                    clocks = sum("/PLUS_HOURGLASS/" in key for key, *_ in view["layers"])
                    self.assertEqual(clocks, 1 + upkeep.get(building, 0), state["name"])
            self.assertTrue(seen.issuperset(upkeep))
            for state in pages["House food"]["states"]:
                overview, missing, ready = state["views"]
                for panel, count, marks in ((overview, 11, 0), (missing, 11, 3), (ready, 12, 0)):
                    keys = [k for k, *_ in panel["layers"]]
                    self.assertTrue(any(k.endswith(f"/{count}/12") for k in keys))
                    self.assertTrue(any(k.endswith(f"/PLUS_VARIETY/{19 + count}") for k in keys))
                    self.assertEqual(sum("/PLUS_GROUP/" in k for k in keys), marks)
                    self.assertTrue(any(k.endswith("/PLUS_HUNGER/48") for k in keys))
                    self.assertEqual(sum("/PLUS_MASONRY/" in k for k in keys), 9)
            stands = pages["Food stands"]["states"]
            self.assertEqual(len(stands), 6)
            expected = [
                {26, 24, 45, 63, 62, 65, 60},
                {40, 28, 7, 56, 57, 8, 58, 64},
                {59, 54, 55},
                {25, 66},
            ]
            for scale, pair in enumerate(stands[:2]):
                prices = set()
                for kind, view in enumerate(pair["views"]):
                    self.assertEqual(
                        view["offers"], stands[2 + kind]["views"][scale]["offers"]
                    )
                    self.assertEqual({g for g, _ in view["offers"]}, expected[kind])
                    self.assertEqual(len(view["offers"]), len(expected[kind]))
                    icon_size = (50, 39)[scale]
                    icons = [
                        item for item in view["layers"] if "/WARENICONS_" in item[0]
                    ]
                    borders = [
                        item
                        for item in view["layers"]
                        if "/MARKTSTAND_RAHMEN_1/" in item[0]
                    ]
                    self.assertFalse(
                        any(
                            "PLUS_BASKET" in k or "KREUZ" in k
                            for k, *_ in view["layers"]
                        )
                    )
                    for (g, p), (key, x, y, w, h), (_, l, t, width, height) in zip(
                        view["offers"], icons, borders, strict=True
                    ):
                        self.assertEqual(key, "{}/{}/{}".format(scale, *ui.icon(g)))
                        self.assertEqual((w, h), (icon_size, icon_size))
                        self.assertLessEqual(abs(x + w / 2 - l - width / 2), 1)
                        self.assertGreaterEqual(t, y + h)
                        prices.add(p)
                        labels = [
                            v
                            for k, *v in view["layers"]
                            if k == f"stand/MainMedium{'8' if scale else ''}/{p}"
                        ]
                        self.assertEqual(len(labels), 1)
                        tx, ty, tw, th = labels[0]
                        self.assertTrue(
                            l + width * 0.3 <= tx
                            and tx + tw <= l + width
                            and t <= ty
                            and ty + th <= t + height
                        )
                    occupied = []
                    for box in view["boxes"]:
                        self.assertEqual(
                            list(ui.check_box(box, occupied, view["w"], view["h"])), []
                        )
                        occupied.append(box)
                self.assertEqual(len(prices), 20)
            for state in pages["Market halls"]["states"]:
                for view in state["views"]:
                    keys = [k for k, *_ in view["layers"]]
                    if state["name"].endswith("Domestic supplies"):
                        self.assertEqual(sum("/PLUS_ORDER/" in k for k in keys), 3)
                    elif state["name"].endswith("Cargo"):
                        self.assertTrue(any("/WARENICONS_BAUMATERIAL/" in k for k in keys))
                    elif state["name"].endswith("Fleet"):
                        self.assertTrue(any("/WARENICONS_WAFFEN/" in k for k in keys))
                    elif state["name"].endswith("District"):
                        values = {k.split("/", 4)[-1] for k in keys if k.startswith("text/")}
                        self.assertTrue({"Homes", "People", "Fed %", "21", "308", "93",
                                         "Local shopping"} <= values, values)
                    elif state["name"].endswith("Shopping"):
                        values = {k.split("/", 4)[-1] for k in keys if k.startswith("text/")}
                        self.assertTrue({"Filled", "Short", "Home", "34", "2", "31",
                                         "Market sales"} <= values, values)
                        self.assertFalse(any("/PLUS_SURVEY/" in k for k in keys))
                    elif state["name"].endswith("Minerals"):
                        self.assertTrue(any(k.endswith("/District census") for k in keys))
                        self.assertTrue(any("/PLUS_SURVEY/" in k for k in keys))
                    elif state["name"].endswith(" · Supplies"):
                        self.assertEqual(sum("/PLUS_CIVIC/" in k for k in keys),6)
                    elif state["name"].endswith(("Accounts", "Payments", "Prosperity", "Victory")):
                        self.assertTrue(any("/PLUS_MOVEMENT/" in k for k in keys))
                    else:
                        self.assertEqual(sum("/PLUS_PERISHABLE/" in k for k in keys), 6)
            for kind in (820, 827):
                states = [s for s in production if f" · {kind} · " in s["name"]]
                self.assertEqual(len(states), 2)
                clocks = {b[0] for s in states for b in s["views"][0]["boxes"] if ":" in b[0]}
                self.assertEqual(clocks, {"2:00", "8:00"} if kind == 820 else {"2:00"})
            homes = pages["Residences"]["states"]
            self.assertEqual(len(homes), 18)
            for summary, detail, count in zip(
                homes[:9], homes[9:], (7, 7, 13, 13, 19, 19, 19, 19, 19), strict=True
            ):
                self.assertEqual(detail["name"], summary["name"] + " · Food details")
                for a, b in zip(summary["views"], detail["views"], strict=True):
                    for panel in (a, b):
                        self.assertTrue(
                            any(x[0] == "Food details" for x in panel["boxes"])
                        )
                        self.assertFalse(
                            any("PLUS_BASKET" in k for k, *_ in panel["layers"])
                        )
                    self.assertTrue(
                        any("WARENICONS_INFRA" in k for k, *_ in a["layers"])
                    )
                    self.assertFalse(
                        any("WARENICONS_INFRA" in k for k, *_ in b["layers"])
                    )
                    limit = round(590 * a["w"] / 245)
                    costs = [r for r in a["layers"] if r[2] >= limit]
                    self.assertEqual(costs, [r for r in b["layers"] if r[2] >= limit])
                    rank = ui.RANKS.index(summary["name"].split(" house")[0])
                    goal = (3, 5, 8, 12, 12)[rank]
                    for panel in (a, b):
                        keys = [k for k, *_ in panel["layers"]]
                        self.assertTrue(any(k.endswith(f"/{goal}") and k.startswith("stand/") for k in keys))
                        self.assertEqual(sum("/PLUS_HUNGER/" in k for k in keys), 1)
                        self.assertEqual(sum("/PLUS_VARIETY/" in k for k in keys), 1)
                        self.assertEqual(sum("/THUMBNAILDIVERSES/" in k for k in keys), int(rank < 4))
                    self.assertEqual(any("/PLUS_MATERIAL/" in k or "/PLUS_COST/" in k or "/PLUS_MASONRY/" in k for k, *_ in costs), rank < 4)
                    food = [
                        r
                        for r in b["layers"]
                        if "/WARENICONS_" in r[0] and r[2] < limit
                    ]
                    self.assertEqual(len(food), count)
                    self.assertEqual(
                        {(r[3], r[4]) for r in food},
                        {(50, 50)} if b["w"] == 245 else {(39, 39)},
                    )
            self.assertEqual(len(pages["Market halls"]["states"]), 16)
            self.assertEqual(
                len(pages["Buildings"]["states"]),
                (len(ui.plus_art.BUILDINGS) + len(ui.plus_art.STANDS)) * 4,
            )
            self.assertEqual(len(pages["Fields"]["states"]), len(ui.plus_art.PLOTS) * 4)
            self.assertTrue(
                any("Files differ" in s["name"] for s in pages["LAN & world"]["states"])
            )
            self.assertTrue(
                any("4294967295" in s["name"] for s in pages["LAN & world"]["states"])
            )
            self.assertTrue(
                any(
                    "Straw supplied" in s["name"]
                    and {"32:00", "16 t", "4 t", "10 t", "5 t"} <= {b[0] for b in s["views"][0]["boxes"]}
                    for s in production
                )
            )
            for state in production:
                if state["name"] == "Tavern":
                    continue
                for view in state["views"]:
                    layers = view["layers"]
                    self.assert_input_connections(view, catalog.assets)
                    self.assertEqual(sum("/PLUS_HOURGLASS/" in k for k, *_ in layers), 1)
                    self.assertEqual(sum("/PLUS_CYCLE/" in k for k, *_ in layers), 1)
                    scale = 1 if view["w"] == 245 else 25 / 32
                    for below in (False, True):
                        products = sorted(x + w/2 for k, x, y, w, h in layers
                                          if "/WARENICONS_" in k and (y > 200*scale) == below)
                        connectors = [(k, x, w) for k, x, y, w, h in layers
                                      if ("/PROD_INLEFT/" in k or "/PLUS_JOIN/" in k)
                                      and (y > 200*scale) == below]
                        if not below:
                            feeds = [(x, w) for k, x, y, w, h in layers if "/PLUS_FEED/" in k]
                            optional = next((count for i, count in ((820, 2), (827, 1), (1043, 1), (1040, 1))
                                             if f" · {i} · " in state["name"]), 0)
                            self.assertEqual(len(feeds), optional)
                            if optional:
                                self.assertTrue(all("/PROD_INLEFT/" in key for key, *_ in connectors))
                                centres = [x + w - 10*scale for x, w in feeds]
                                centres.extend(x + w/2 for _, x, w in connectors)
                                for actual, expected in zip(sorted(centres), products, strict=True):
                                    self.assertLessEqual(abs(actual - expected), 1.5)
                                continue
                        self.assertEqual(len(connectors), int(bool(products)))
                        if not products:
                            continue
                        k, x, width = connectors[0]
                        self.assertLessEqual(abs(x + width/2 - 124*scale), 1)
                        if len(products) == 1:
                            self.assertIn("/PROD_INLEFT/", k)
                        else:
                            self.assertIn("/PLUS_JOIN/", k)
                            self.assertLessEqual(abs(x + 4*scale - products[0]), 1.5)
                            self.assertLessEqual(abs(x + width - 4*scale - products[-1]), 1.5)
                        labels = [box for box in view["boxes"] if box[0].endswith(" t")
                                  and (box[2] > 200*scale) == below]
                        self.assertEqual(len(labels), len(products))
                    self.assertFalse(
                        any("THUMBNAILLANDWIRTSCHAFT" in k for k, *_ in layers)
                    )
            # Mutate temporary source copies only. The game and worktree are read-only.
            for f in (*ui.HERE.glob("*.h"), *ui.HERE.glob("*.def")):
                (directory / f.name).write_bytes(f.read_bytes())
            (directory / "ui_host.c").write_bytes((ui.HERE / "ui_host.c").read_bytes())
            (directory / "economy.c").write_bytes((ui.HERE / "economy.c").read_bytes())
            residence = directory / "residence.h"
            residence.write_text(
                residence.read_text().replace("hall ? 14 : UPGRADE_X", "hall ? 14 : 164")
            )
            production = directory / "production.h"
            production.write_text(
                production.read_text().replace(
                    "seconds, output_top + 81", "seconds, output_top + 25"
                )
            )
            Image.new("RGB", (245, 750)).save(directory / "inventory.png")
            with patch.object(ui, "HERE", directory):
                failed = ui.build(catalog, art_cache=cache)
            for message in ("hit area", "overlaps", "differs from game"):
                self.assertTrue(any(message in e for e in failed["errors"]), message)
            with (
                patch.object(ui.cargo, "INVENTORY", ui.cargo.INVENTORY[:-1]),
                self.assertRaisesRegex(ValueError, "missing or duplicate"),
            ):
                ui.commerce(catalog)


if __name__ == "__main__":
    unittest.main()
