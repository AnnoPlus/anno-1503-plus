"""Offline views of installed Anno artwork and source-driven Plus controls."""

import base64
import io
import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import cargo
from construction import BILLS
import farms
import house_preview
import plus_art
from footprints import dimensions
import production_art
import ships
import stand_preview
import atlas as art
from anno_formats import (
    StructureArt,
    _chunks,
    _decode_frame,
    entry_fields,
)
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

HERE = Path(__file__).parent
PAGES = ("LAN", "Map", "Layout", "Rivals", "Supplies", "Events", "Sea", "Players", "Solo")
RANKS = ("Pioneer", "Settler", "Citizen", "Merchant", "Aristocrat")


def record(archive):
    # Compile the portable portion of the selector without its Win32 message loop.
    plus = (HERE / "plus.h").read_text()
    world = (HERE / "world.h").read_text()
    search = plus[
        plus.index("static void search_failed(") : plus.index(
            "static void CALLBACK poll_search("
        )
    ]
    started = plus[
        plus.index(
            "    describe(selector);", plus.index("MenuRequest req =")
        ) : plus.index("    until = GetTickCount64()")
    ]
    captions = "\n".join(
        [
            "typedef unsigned long DWORD;",
            plus[: plus.index("} WorldOptions;") + len("} WorldOptions;")],
            world[
                world.index("#define PLUS_DEFAULTS") : world.index(
                    "typedef void (*Action)"
                )
            ],
            world[
                world.index("static unsigned page;") : world.index("static int typing;")
            ],
            world[
                world.index("static void describe(") : world.index(
                    "static void page_back("
                )
            ],
            "static const WorldOptions defaults = PLUS_DEFAULTS; enum {TRIAL_HOST = 1}; static DWORD desired; static void stop_search(void) {}",
            search,
            "static void searching(unsigned char *selector, DWORD role) {",
            started,
            "}",
        ]
    )
    requests = {}
    for i, rates in farms.BALANCE.items():
        requests["P", i, 0] = [round(n * 256) for n in rates]
    for i in (820, 827):
        requests["P", i, 1] = requests["P", i, 0]
    for i in (1043, 1040):
        for straw in (0, 1):
            requests["P", i, straw] = []
    for i in (*BILLS, 1048, 2500, 2520):
        record = entry_fields(archive._entries[i])
        head = record[b"HEAD"]
        upkeep = struct.unpack_from("<H", record[b"PROD3"], 2)[0]
        requests["J", i, upkeep] = [head[j] for j in (5, 4, 3, 6)] + [struct.unpack_from("<H", head, 8)[0]]
    requests["T", 0, 0] = []
    for stand in range(4):
        requests["S", stand, 0] = []
    for kind, ids in (("H", [501, 520, 540, 560, 580]), ("M", [1301, 1303, 1305])):
        for i in ids:
            if i == ids[-1]:
                requests[kind, i, 0] = []
                continue
            head = entry_fields(archive._entries[ids[ids.index(i) + 1]])[b"HEAD"]
            for ready in (0, 1):
                requests[kind, i, ready] = [head[j] for j in (5, 4, 3, 6)] + [
                    struct.unpack_from("<H", head, 8)[0]
                ]
    for (kind, i, enabled), args in list(requests.items()):
        if kind == "H":
            requests["D", i, enabled] = args
    for page in "LIAFBCVQRNU":
        requests[page, 1301, 1] = requests["M", 1301, 1]
    for page, count in enumerate([9, 4, 13, 13, 10, 7, 4, 9, 1]):
        for n in range(count):
            requests["W", page, n] = []
    lines = [
        " ".join(map(str, (*key, *args, *([0] * (5 - len(args))))))
        for key, args in requests.items()
    ]
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "ui_captions.h").write_text(captions)
        # Mark stock slots while flow() still has their product IDs.
        # This keeps the recorder independent of positions and widget order.
        production = (HERE / "production.h").read_text()
        anchor = "place(v, icons[j],"
        if production.count(anchor) != 1:
            raise ValueError("Check the production flow recorder against production.h")
        marker = "widget(v, icons[j])->good=items[j].good; "
        (Path(tmp) / "ui_production.h").write_text(
            production.replace(anchor, marker + anchor)
        )
        host = Path(tmp) / "record"
        compile_host = subprocess.run(
            ["cc", "-std=c11", "-I", tmp, "-I", HERE, HERE / "ui_host.c", "-o", host],
            capture_output=True,
            text=True,
            check=False,
        )
        if compile_host.returncode:
            raise ValueError(compile_host.stderr)
        output = subprocess.run(
            [host],
            input="\n".join(lines) + "\n",
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    names, *scenes = output.split("scene\n")
    goods = {int(i): name for _, i, name in (r.split("\t") for r in names.splitlines())}
    return goods, {
        k: [row.split("\t") for row in s.splitlines()]
        for k, s in zip(requests, scenes, strict=True)
    }


def icon(good):
    if 1 <= good <= 25:
        return "WARENICONS_ROHSTOFF", good - 1
    if 41 <= good <= 45:
        return "WARENICONS_BAUMATERIAL", good - 41
    if 46 <= good <= 53:
        return "WARENICONS_WAFFEN", good - 46
    return "WARENICONS_BEDARF", (26, *range(27, 41), 54, 55, *cargo.GOODS).index(good)


def check_box(box, others, width, height):
    name, x, y, w, h = box
    if min(x, y) < 0 or x + w > width or y + h > height:
        yield f"{name} outside panel"
    for label, l, t, a, b in others:
        dx, dy = min(x + w, l + a) - max(x, l), min(y + h, t + b) - max(y, t)
        if dx > 0 and dy > 0:
            yield f"{name} overlaps {label} by {dx} × {dy} px"


def png(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", compress_level=2)
    return buffer.getvalue()


def source_atlas(inc, tex, path):
    # Reuse the packaging transformations. Nothing is written to the game.
    index, texture = art.base(inc, tex)
    import market

    base_path = path.with_name("fenster")
    stone = production_art.sidebar_stone(
        base_path.with_suffix(".inc").read_bytes(),
        base_path.with_suffix(".tex").read_bytes(),
    )
    return production_art.add(*market.add_plate(*farms.sprites(index, texture)), stone)


class Atlas:
    def __init__(self, path, decode, source=False):
        self.data = path.with_suffix(".tex").read_bytes()
        index = path.with_suffix(".inc").read_bytes()
        if source:
            index, self.data = source_atlas(index, self.data, path)
        self.index = dict(art._access(index))
        self.frames = art._frames(self.data)
        self.decode = decode
        self.cache = {}

    def get(self, name, n, allow_shared=False):
        i = self.index[name] + n
        if (
            n < 0
            or not allow_shared
            and any(self.index[name] < v <= i for v in self.index.values())
        ):
            raise ValueError(f"{name} frame {n} crosses a texture boundary")
        if (name, n) not in self.cache:
            self.cache[name, n] = self.decode(self.data, self.frames[i])
        return self.cache[name, n]


class Catalog:
    def __init__(self, game, captures, decode, stock=None):
        self.game = game
        self.captures = captures
        self.atlases = [
            Atlas(
                (stock or game) / f"ToolGfx/fenster{suffix}", decode, stock is not None
            )
            for suffix in ("", "8")
        ]
        self.startup = Atlas(game / "ToolGfx/Startup", decode)
        self.assets = {}
        self.pages = {}
        self.errors = []
        self.warnings = set()
        self.live = {}
        self.checked = 0
        self.labels = {}
        data = (game / "Languages/Eng/Texte.dat").read_text("cp1252", errors="replace")
        for i, label in re.findall(r"^(\d+):([^\r\n]+)", data, re.MULTILINE):
            self.labels.setdefault(int(i), label.strip())
        self.labels.update({i: v[0] for i, v in farms.BUTTONS.items()})
        self.labels[1040] = "Chicken farm (legacy)"

    def reset_views(self):
        self.pages.clear()
        self.errors.clear()
        self.warnings.clear()
        self.checked = 0

    def name(self, i):
        return self.labels.get(i, f"Building {i}")

    def asset(self, key, image):
        if key not in self.assets:
            self.assets[key] = base64.b64encode(png(image)).decode()
        return key

    def capture(self, key, size):
        if not key or not self.captures:
            return None
        path = self.captures / (key + ".png")
        if not path.is_file():
            return None
        if key not in self.live:
            with Image.open(path) as raw:
                if raw.format != "PNG" or raw.size != size:
                    raise ValueError(f"{path} must be a {size[0]} × {size[1]} PNG")
                self.live[key] = raw.convert("RGB")
            self.assets["live/" + key] = base64.b64encode(path.read_bytes()).decode()
        return self.live[key]

    def scene(
        self, group, title, state, source, capture=None, world=False, artwork=False
    ):
        self.title = f"{title} · {state}"
        page = self.pages.setdefault(
            title, {"group": group, "title": title, "source": source, "states": []}
        )
        self.state = {"name": state, "views": [], "checks": 0, "errors": []}
        page["states"].append(self.state)
        self.shot = self.capture(capture, (910, 565) if world else (245, 750))
        if self.shot is not None:
            self.state["live"] = "live/" + capture
        if artwork:
            return []
        views = [View(self, j, world) for j in range(1 if world else 2)]
        self.state["views"] = [v.data for v in views]
        return views

    def fail(self, error):
        self.state["errors"].append(error)
        self.errors.append(f"{self.title} · {error}")


class View:
    def __init__(self, cat, compact, world=False):
        self.cat = cat
        self.atlas = cat.startup if world else cat.atlases[compact]
        self.scale = 25 / 32 if compact else 1
        self.w, self.h = (
            (910, 565) if world else ((191, 532) if compact else (245, 681))
        )
        self.prefix = "world" if world else str(compact)
        self.data = {"w": self.w, "h": self.h, "layers": [], "boxes": []}
        self.logical = []
        if not world:
            tile = cat.atlases[0].get("SIDE_BAR_TILEABLE", 0)
            self.image("stone", tile, 0, 0, 245, 681)
            self.sprite("PLANKEGROSS", 2, 0)
            self.text(cat.state["name"].split(" · ")[0], 4, 6, 237, 32, 16, fit=True)

    def image(
        self,
        key,
        img,
        x,
        y,
        w=None,
        h=None,
        label="",
        solid=False,
        compare=False,
        ink=None,
    ):
        l, t = round(x * self.scale), round(y * self.scale)
        a, b = (
            img.width if w is None else round(w * self.scale),
            img.height if h is None else round(h * self.scale),
        )
        self.data["layers"].append([self.cat.asset(key, img), l, t, a, b])
        if label:
            box = [label, l, t, a, b]
            self.data["boxes"].append(box)
            # Check intentional flush seams before integer rounding in the
            # compact atlas. A shared edge can rasterize to the same pixel.
            original = [
                label,
                x,
                y,
                w or round(a / self.scale),
                h or round(b / self.scale),
            ]
            if ink:
                original = [label, x + (w - ink) // 2, y, ink, h]
            for problem in check_box(box, [], self.w, self.h):
                self.cat.fail(f"{self.w}px · {problem}")
            for problem in check_box(
                original,
                self.logical if solid else [],
                round(self.w / self.scale),
                round(self.h / self.scale),
            ):
                if "outside panel" in problem:
                    continue
                self.cat.fail(f"{self.w}px · {problem}")
            if solid:
                self.logical.append(original)
        if compare and self.scale == 1 and self.cat.shot is not None:
            # Exclude stock, availability bars, borders and mouse highlights.
            rect = (6, 6, 40, 31)
            actual = self.cat.shot.crop((l + 6, t + 6, l + 40, t + 31))
            expected = img.crop(rect).convert("RGB")
            error = (
                sum(ImageStat.Stat(ImageChops.difference(actual, expected)).mean) / 3
            )
            if error > 4:
                self.cat.fail(f"{label} differs from game ({error:.1f}/255)")
            self.cat.checked += 1
            self.cat.state["checks"] += 1

    def sprite(self, name, x, y, n=0, label="", solid=True, compare=False):
        atlas = self.atlas
        # Existing 18-row atlases put the 19th mine button in the
        # first military slot. Keep it visible for inspection.
        shared = (
            name == "THUMBNAILBERGBAU"
            and 54 <= n < 57
            and atlas.index[name] + 54 == atlas.index["THUMBNAILMILITAR"]
        )
        if shared:
            warning = f"{label} shares the first military button’s texture frames."
            self.cat.warnings.add(warning)
            self.cat.state["warning"] = warning
        img = atlas.get(name, n, allow_shared=shared)
        self.image(
            f"{self.prefix}/{name}/{n}",
            img,
            x,
            y,
            label=label,
            solid=solid,
            compare=compare,
        )

    def good(self, g, x, y, compare=True):
        name, n = icon(g)
        self.sprite(name, x, y, n, self.cat.goods[g], compare=compare)

    def text(self, s, x, y, w, h, size=14, fit=False, check=False):
        font = ImageFont.load_default(size=size)
        while fit and font.getlength(s) > w - 2 and size > 9:
            size -= 1
            font = ImageFont.load_default(size=size)
        if font.getlength(s) > w - 1:
            self.cat.fail(f"Label “{s}” too wide for {w}px")
        key = f"text/{w}/{h}/{size}/{s}"
        if key not in self.cat.assets:
            img = Image.new("RGBA", (w, h))
            ImageDraw.Draw(img).text(
                (w // 2, h // 2),
                s,
                anchor="mm",
                fill="white",
                font=font,
                stroke_width=2 if size > 20 else 1,
                stroke_fill="black",
            )
            self.cat.asset(key, img)
        self.image(
            key,
            None,
            x,
            y,
            w,
            h,
            s if check else "",
            check,
            ink=round(font.getlength(s)) + 2,
        )


def bill_preview(cat, archive, i, rows):
    name = cat.name(i)
    header = entry_fields(archive._entries[i])[b"HEAD"]
    extra = BILLS.get(i, (0,) * 6)[1:]
    levels = [header[j] for j in (5, 4, 3, 6)] + list(extra)
    expected = [n for n in levels if n]
    # The five extra stock slots are not in the same order as home upgrades.
    layout = [("PLUS_COST", n) for n in range(4)] + [("PLUS_JOINERY", 0)] + [
        ("PLUS_COST", n) for n in (4, 6, 7, 8)
    ]
    icons = [key for key, n in zip(layout, levels) if n]
    try:
        model = archive.sprite(i, zoom=1)
    except (KeyError, ValueError):
        model = None
    if model:
        model.thumbnail((134, 134))
    for v in cat.scene("Construction", "Building costs", f"{name} · {i}", "construction_view.h · construction.def"):
        v.sprite("INFOUNTERGRUND", 18, 48, solid=False)
        v.text(name, 33, 63, 190, 20, fit=True)
        if model:
            v.image(f"bill/{i}", model, 128 - model.width//2, 173 - model.height//2)
        numbers, goods = [], []
        for row in rows:
            _, left, top, width, height, key, index, label, *_ = row
            x, y, w, h, n = map(int, (left, top, width, height, index))
            if y < 309 and label:
                numbers.append(int(label))
            if y < 309 and key and key != "PLUS_PRICE":
                goods.append((key, n))
            if (y >= 421 and x + w > 180) or y + h > 466:
                cat.fail("Construction bill covers cancel or leaves the stone panel")
            if label:
                v.text(label, x + 18, y + 48, w, h, check=True, fit=True)
            elif key:
                v.sprite(key, x + 18, y + 48, n, key, solid=key != "PLUS_PRICE")
        if numbers != expected or goods != icons:
            cat.fail(f"Inconsistent material bill for {i}")


def building_views(cat, archive, records):
    groups = (cat.game / "Data/BGruppen.dat").read_text("cp1252", errors="replace")
    homes = re.split(r"BGruppeNr:\s+", groups)[1:6]
    for (kind, i, enabled), rows in records.items():
        if kind == "W":
            continue
        shot = None
        if kind == "J":
            bill_preview(cat, archive, i, rows)
            continue
        if kind == "S":
            stand_preview.draw(cat, i, rows)
            continue
        if kind in ("P", "T"):
            category = (
                "Tavern"
                if kind == "T"
                else "Farms"
                if i < 1000 or i in (1040, 1043)
                else "Workshops"
                if i < 1200
                else "Mines"
            )
            title = "Production · " + category
            name = "Tavern" if kind == "T" else cat.name(i) + f" · {i}"
            if i in (1040, 1043):
                name += " · " + ("Straw supplied" if enabled else "No straw")
            if i in (820, 827):
                name += " · " + ("Supplied" if enabled else "Pasture")
            shot = {825: "production-825", 0: "tavern"}.get(i)
            source = "production.h · rates.h · farms.BALANCE"
            model = i or 1335
            fields = entry_fields(archive._entries[model])
            cost = struct.unpack_from("<H", fields[b"PROD3"], 2)[0]
            try:
                building = archive.sprite(model, zoom=1)
            except ValueError:
                if i not in (1203, 1205):
                    raise
                building = None
            if building:
                building.thumbnail((130, 134))
        else:
            title = "Residences" if kind in ("H", "D") else "Market halls"
            rank = (i - 500) // 20 if kind in ("H", "D") else (i - 1301) // 2
            label = (
                RANKS[rank] + " house"
                if kind in ("H", "D")
                else f"Market hall {rank + 1}"
            )
            name = (
                label
                + " · "
                + (
                    "Final tier"
                    if i in (580, 1305)
                    else "Ready"
                    if enabled
                    else "Locked"
                )
            )
            source = "residence.h · Anlagen.addon · BGruppen.dat"
            if kind == "D":
                name += " · Food details"
            elif kind in "LIAFBCVQRNU":
                name += {"L": " · Domestic supplies", "I": " · Cargo", "A": " · Accounts", "F": " · Fleet", "B": " · Payments", "C": " · Supplies", "V": " · Prosperity", "Q": " · Victory", "R": " · Minerals", "N": " · District", "U": " · Shopping"}[kind]
            elif not enabled:
                shot = {501: "home-0", 1301: "hall-1"}.get(i)
        for v in cat.scene("Buildings", title, name, source, shot):
            if kind in ("P", "T"):
                workshop = kind == "P" and rows[0][1] != "0"
                shift = 15 if workshop else 0
                v.sprite(
                    "PLUS_WORKSHOP" if workshop else "PROUDUKTION_HINTERGRUND", 0, 51
                )
                # HEAD+40 links the farm to the crop planted by the
                # native shortcut. Potato farms combine two land types.
                if kind == "P" and (
                    i == 809 or struct.unpack_from("<H", fields[b"HEAD"], 40)[0] > 1
                ):
                    v.sprite(
                        "ADDON_FELDERBAUEN",
                        198 if v.scale == 1 else 197,
                        210,
                        label="Build fields",
                    )
                if not building:
                    cat.state["note"] = (
                        "This mine uses a landscape model. Only its production controls are previewed."
                    )
                if building:
                    v.image(
                        f"building/{model}",
                        building,
                        124 - building.width // 2,
                        207 + shift - building.height // 2,
                        building.width,
                        building.height,
                        "Portrait",
                    )
                v.sprite("PROUDUKTION_STILLLEGEN", 190, 445, label="Pause")
                v.text(str(cost), 61, 446, 70, 20, check=True)
                if kind == "T":
                    v.sprite("PROD_INLEFT", 115, 102)
                    v.sprite("PROD_INLEFT", 115, 282, 1)
                    v.sprite("WARENICONS_INFRA", 100, 327, 0, "Tavern", compare=True)
            elif kind in ("H", "D"):
                draw_home(v, homes[rank], enabled or i == 580, rank, kind == "D")
            else:
                v.sprite("STADT_BILANZ_BK", 0, 51)
            draw_widgets(v, rows, kind)


def draw_home(v, group, full, rank, detail):
    v.sprite("PLUS_HOME", 0, 51)
    v.sprite(group.split()[0] + "_LAUNE", 4, 51, 4 if full else 2)
    stand_preview.stamp(v, (8, 15, 28, 42, 60)[rank] if full else 7, 200, 74, 55)
    stand_preview.stamp(v, 842, 200, 109, 55)
    if detail:
        return
    # Display all needs for this tier, including ones hidden at low population.
    needs = {
        "NAHRUNG": 26,
        "WILD2": 24,
        "KART2": 40,
        "BROT2": 25,
        "MEAT2": 45,
        "LEDER": 27,
        "STOFFE": 33,
        "SALZ": 28,
        "TABAKWAREN": 30,
        "GEWUERZE": 31,
        "LAMPENOEL": 35,
        "SEIDESTOFFE": 34,
        "KLEIDUNG": 36,
        "SCHMUCK": 37,
        "WEIN": 39,
    }
    services = {
        "WIRTSHAUS": 0,
        "KAPELLE": 6,
        "SCHULE": 4,
        "KIRCHE": 7,
        "BADEHAUS": 1,
        "HOCHSCHULE": 5,
        "THEATER": 2,
        "PARK": 9,
    }
    goods = re.findall(r"^\s*Ware:\s+(\w+)", group, re.MULTILINE)

    def meter(j, top):
        bar = v.atlas.get("BALKENWOHNHAUS", 0)
        height = bar.height if full or j in (0, 1, 3) else bar.height // 3
        v.image(
            f"{v.prefix}/satisfaction/{height}",
            bar.crop((0, bar.height - height, bar.width, bar.height)),
            59 + 54 * (j % 4),
            top + 54 * (j // 4) + 49 - round(height / v.scale),
        )

    for j, key in enumerate(
        k for k in goods if k in needs and needs[k] not in (26, 24, 40, 25, 45)
    ):
        v.good(needs[key], 15 + 54 * (j % 4), 275 + 54 * (j // 4), compare=j < 5)
        meter(j, 275)
    top = 420 if rank == 2 else 444
    for j, key in enumerate(k for k in goods if k not in needs):
        v.sprite(
            "WARENICONS_INFRA",
            15 + 54 * (j % 4),
            top + 54 * (j // 4),
            services[key],
            key.title(),
        )
        meter(j, top)


def draw_widgets(v, rows, kind):
    expected = []
    rendered = []
    connectors = {}
    quantities = intervals = clocks = bars = inputs = outputs = 0
    stock_boxes, arrow_boxes = [], []
    outputs = 0
    for row in rows:
        if row[0] == "hit-error":
            v.cat.fail("Upgrade hit area does not match the button")
            continue
        if row[0] == "flow":
            expected = [int(g) for g in row[1:] if g != "0"]
            inputs = sum(g != "0" for g in row[1:4])
            outputs = sum(g != "0" for g in row[4:])
            continue
        _, left, y, width, height, key, index, label, tip, product, direction = row
        x, top, w, h, n, g, arrow = (
            int(left),
            int(y) - 4,
            int(width),
            int(height),
            int(index),
            int(product),
            int(direction),
        )
        if kind == "M" and key in ("PLUS_MASONRY", "PLUS_BOARD_SMALL") and int(y) < 524:
            v.cat.fail("Hall ledger clips the upgrade bill")
        if kind in ("H", "D"):
            if label:
                stand_preview.stamp(v, label, x + w / 2, top + h / 2, w, "MainSmall")
            elif key == "PLUS_HUNGER":
                v.sprite(key, x, top, n, "Food details")
            elif key == "PLUS_GROUP":
                v.sprite(key, x, top, solid=False)
            elif key == "VIEWINFOSCHIFFMAIN_SEPERATOR":
                v.sprite(key, x, top, label="Divider")
            else:
                v.sprite(key, x, top, n, tip or key)
            continue
        if key in ("PLUS_PERISHABLE", "PLUS_MOVEMENT", "PLUS_ORDER"):
            v.sprite(key, x, top, n, tip or key, compare=False)
            continue
        if label:
            # Stock is intentionally printed over the lower icon edge.
            timer = ":" in label
            if kind in ("P", "T") and "." in label:
                v.cat.fail("Fractional stock or rate")
            tonnes = label.endswith(" t")
            v.text(label, x, top, w, h, check=timer or tonnes, fit=kind == "M")
            if tonnes:
                if not re.fullmatch(r"[1-9][0-9]* t", label):
                    v.cat.fail("Invalid cycle quantity")
                quantities += 1
            if timer and kind != "M":
                if tip or not re.fullmatch(r"[0-9]+:[0-5][0-9]", label):
                    v.cat.fail("Unexpected rate or tooltip")
                intervals += 1
        elif g:
            rendered.append(g)
            stock_boxes.append((x, top, 50, 50))
            if key and (key.removesuffix("_GREY"), n) != icon(g):
                v.cat.fail(f"Wrong icon for {v.cat.goods[g]}")
            if key.endswith("_GREY"):
                v.sprite(key, x, top, n, v.cat.goods[g])
            else:
                v.good(g, x, top)
            if not key:
                v.text("3", x + 1, top + 32, 15, 17)
        elif key in ("PROD_INLEFT", "PLUS_JOIN", "PLUS_FEED"):
            output = top > 200
            count = outputs if output else inputs
            optional = not output and any(r[5] == "PLUS_FEED" for r in rows if r[0] == "widget")
            if optional:
                required = (key, 0, 36 if key == "PLUS_FEED" else 20, 32)
                if key == "PLUS_JOIN":
                    v.cat.fail("Optional input on mandatory rail")
                connectors[output] = connectors.get(output, 0) + 1
            else:
                if count > 1:
                    variant = count - 2 + ((4 if not inputs else 2) if output else 0)
                    required = "PLUS_JOIN", variant, (118 if count == 2 else 168), (
                        (25 if inputs else 40) if output else 51)
                else:
                    required = "PROD_INLEFT", int(not inputs), 20, 32 if inputs else 47
                if x + w // 2 != 124 or output in connectors:
                    v.cat.fail("Off-centre or duplicate production connector")
                connectors[output] = count
            if (key, n, w, h) != required:
                v.cat.fail("Incorrect production connector")
            arrow_boxes.append((x, top, w, h))
            label = "Optional supplement" if key == "PLUS_FEED" else "Flow arrow"
            v.sprite(key, x, top, n, label, solid=False)
        elif key == "PLUS_CYCLE":
            v.sprite(key, x, top, solid=False)
        elif key == "PLUS_PROGRESS":
            v.sprite(key, x, top, n, "Progress", solid=False)
            bars += 1
        elif key == "PLUS_HOURGLASS":
            v.sprite(key, x, top, n, "Cycle time")
            clocks += 1
        elif key:
            v.sprite(key, x, top, n, tip or key, compare=not tip.startswith("Upgrade"))
        elif kind == "P":
            v.text("100%", x, top, 50, 18, check=True)
        elif kind == "T":
            v.good(29, x, top)
        else:
            v.cat.fail(f"Unknown control at {x}, {top}")

    # The engine draws native good buttons on top of the arrows, while
    # Plus goods are created in a different order. Check both identically.
    def bounds(rect):
        x, y, w, h = (round(value * v.scale) for value in rect)
        return x, y, x + w, y + h

    for a in arrow_boxes:
        x, y, right, bottom = bounds(a)
        for b in stock_boxes:
            l, t, r, bottom2 = bounds(b)
            if min(right, r) > max(x, l) and min(bottom, bottom2) > max(y, t):
                v.cat.fail("Stock icon covers a production arrow")
    if expected and (
        intervals != 1 or clocks != 1 or quantities != len(expected)
        or bars != outputs or sum(connectors.values()) != len(expected)
    ):
        v.cat.fail("Missing or duplicated connector, quantity or shared clock")
    if sorted(expected) != sorted(rendered):
        v.cat.fail("Missing or duplicated product button")


def construction(cat):
    view = farms.PE((cat.game / "View.dll").read_bytes())
    public = struct.unpack("<32Q", view.read(0xCB140, 256))
    squares = struct.unpack("<12Q", view.read(0xCB860, 96))
    for menu, ids in {**farms.MENUS, "DIVERSES": public, "WEG": squares}.items():
        if len(ids) > (32 if menu in ("DIVERSES", farms.WORKSHOP) else 28) or len(ids) % 4:
            raise ValueError(f"Invalid construction grid size for {menu}")
        title = {
            farms.FARM: "Farms",
            farms.WORKSHOP: "Workshops",
            farms.MINES: "Mines",
            "DIVERSES": "Public buildings",
            "WEG": "Squares and streets",
        }[menu]
        for n, state in enumerate(("Available", "Pressed", "Locked")):
            shot = title.lower().replace(" ", "-") if n == 0 else None
            for v in cat.scene(
                "Construction",
                title,
                title + " · " + state,
                ("farms.MENUS" if menu in farms.MENUS else "View.dll")
                + " · THUMBNAIL"
                + menu,
                shot,
            ):
                v.sprite("ABRISSICON", 191, 462, label="Demolish")
                for j, i in enumerate(ids):
                    if i != 1:
                        v.sprite(
                            "THUMBNAIL" + menu,
                            29 + 52 * (j % 4),
                            57 + 52 * (j // 4),
                            3 * j + n,
                            cat.name(i) + f" · {i}",
                        )


def route_preview(cat, goods, action=0):
    """Reconstruct the native ship route editor from the routes.png reference."""
    unload = action >= 2
    title = "Automatic routes"
    direction = "Unload" if unload else "Load"
    name = "Empty"
    if goods:
        group = "II" if action % 2 else "I"
        name = f"{direction} {group} · " + ", ".join(cat.goods[g] for g in goods)
    for v in cat.scene(
        "Trade",
        title,
        name,
        "Native route controls · sample cargo",
        None if goods else "routes",
    ):
        # The ship name occupies the plank in Anno. Use the original bitmap type.
        del v.data["layers"][1:]
        v.sprite("PLANKEGROSS", 4, 4)
        stand_preview.stamp(v, "Santa Maria" if goods else "Elagabalus", 124, 22, 152)
        v.sprite("GRNATIVESCHILDER", 203, 1, 1)
        v.sprite("ROUTE_SCROLL_PFEILE", 95, 50)
        v.sprite("ROUTE_SCHTEENPLATTE", 28, 75, label="Route points")
        v.sprite("ROUTE_SCROLL_PFEILE", 92, 217, 2)
        ports = ("Porto", "Lisbon", "New entry") if goods else ("New entry",)
        for i, port in enumerate(ports):
            stand_preview.stamp(v, port, 32, 89 + 28 * i, 150, left_align=True)
        if goods:
            v.sprite("SLIDER_MENGENPFEILE", 197, 77 + 28 * int(unload))
        v.sprite("ROUTEAKTIV", 28, 228)
        v.sprite("ROUTENPUNKT_SETZEN", 146, 238)
        v.sprite("ROUTENPUNKT_SETZEN", 198, 238, 2)
        for i, label in enumerate(("Load I", "Load II", "Unload I", "Unload II")):
            v.sprite(
                "ROUTENACTIONS_TAB",
                25 + i * 55,
                277,
                i + 4 if i == action else i,
                label,
                compare=not goods,
            )
        # This plate sits *behind* the four slots, below the action tabs.
        v.sprite("ROUTE_HINTERGRUND", 25, 337)
        for j in range(4):
            x, y = 60 + 108 * (j % 2), 345 + 60 * (j // 2)
            amount = (12, 8, 6, 4)[j] if j < len(goods) else 0
            v.sprite("VERLADEPFEILE", x - 32, y + 6, int(unload))
            stand_preview.stamp(v, amount, x - 16, y + 44, 30, "MainSmall")
            if amount:
                v.good(goods[j], x, y, compare=False)
            else:
                v.sprite(
                    "VKEK_WARENFACH_LEER",
                    x,
                    y,
                    label=f"Slot {j + 1}",
                    compare=not goods,
                )
            if j == 0:
                v.sprite("WARENRAHMEN", x, y)
            v.sprite("MENGENBALKEN", x + 50, y)
            v.sprite("SLIDER_MENGENPFEILE", x + 51, y - 6 + round(29 * amount / 20))
        v.sprite("ROUTENPUNKT_VERWERFEN", 155, 466)
        v.sprite("ROUTENPUNKT_VERWERFEN", 195, 466, 2)
    if goods:
        cat.state["note"] = (
            "Example ports and tonnes. The gold pointer marks the selected stop."
        )


def commerce(cat):
    # The stock raw picker skips stone and uncut marble (IDs 5 and 6).
    raw = tuple(g for g in cargo.RAW if g not in (5, 6))
    inventory = tuple(g for g in raw if g <= 23)
    for name, ids in [
        ("Stock", inventory + cargo.MATERIALS + cargo.INVENTORY),
        ("Trade", raw + cargo.CONSUMER + cargo.BUILD),
        ("Transfer", inventory + tuple(g for g in cargo.CELLS if g)),
    ]:
        if len(ids) != len(set(ids)) or not cargo.PRICES.keys() <= set(ids):
            raise ValueError(f"{name} has missing or duplicate goods")
    if len(cargo.INVENTORY) > 36 or len(raw) > 32 or len(cargo.CONSUMER) > 32:
        raise ValueError("Goods outside the native inventory or trade grid")
    for title, lists, shots in [
        (
            "Warehouse",
            (inventory + cargo.MATERIALS, cargo.INVENTORY),
            ("inventory", "inventory-consumer"),
        ),
        ("Order & route picker", (raw, cargo.CONSUMER, cargo.BUILD), ("picker", "picker-consumer")),
        ("Ship transfer", (inventory, cargo.CELLS), ("ship-load", None)),
    ]:
        for tab, items in enumerate(lists):
            pages = max(1, (len(items) + 3) // 4 - 1) if title == "Ship transfer" else 1
            for page in range(pages):
                name = ("Raw materials", "Consumables", "Construction")[tab]
                if pages > 1:
                    name += f" · {page + 1} of {pages}"
                shot = (
                    shots[tab]
                    if not page and tab < len(shots)
                    else "ship-bottom"
                    if tab and page == pages - 1
                    else None
                )
                for v in cat.scene(
                    "Trade", title, name, "cargo.py · native inventory order", shot
                ):
                    y = {
                        "Warehouse": 55,
                        "Ship transfer": 368,
                        "Order & route picker": 115,
                    }[title]
                    picker = title == "Order & route picker"
                    step = 50 if (title == "Warehouse" and tab) or picker else 54
                    if picker:
                        # The market upgrade remains clickable behind port orders.
                        v.sprite("THUMBNAILDIVERSES", 14, 532, 30, "Upgrade market")
                        for n in range(3):
                            v.good(41 + n, 71 + n * 55, 532, compare=False)
                    if title != "Warehouse":
                        for j in range(4):
                            v.sprite(
                                "CHOOSEWAREN_TAB",
                                25 + 55 * j,
                                273 if pages > 1 else 54,
                                j + (4 if j == (0, 2, 1)[tab] else 0),
                                f"Category {j + 1}",
                            )
                    if pages > 1:
                        for j in range(4):
                            v.sprite(
                                "VKEK_WARENFACH_LEER",
                                28 + j * 54,
                                55,
                                label=f"Hold {j + 1}",
                            )
                    for j, g in enumerate(
                        items[4 * page : 4 * page + 8] if pages > 1 else items
                    ):
                        if g:
                            v.good(g, 28 + 54 * (j % 4), y + step * (j // 4))
    products = list(cargo.PRICES)
    for title, shot, x, y, cols, count, dx, dy in [
        ("Cargo holds", "ship", 28, 55, 4, 4, 54, 54),
        ("Port orders", "trade", 28, 272, 4, 6, 54, 54),
    ]:
        for start in range(-count, len(products), count):
            name = (
                title
                + " · "
                + (
                    "Empty"
                    if start < 0
                    else ", ".join(
                        cat.goods[i] for i in products[start : start + count]
                    )
                )
            )
            for v in cat.scene(
                "Trade",
                title,
                name,
                "cargo.PRICES · sample slots",
                shot if start < 0 else None,
            ):
                for j in range(count):
                    l, t = x + dx * (j % cols), y + dy * (j // cols)
                    if start < 0 or start + j >= len(products):
                        v.sprite("VKEK_WARENFACH_LEER", l, t, label=f"Slot {j + 1}")
                    else:
                        v.good(products[start + j], l, t, compare=False)
    route_preview(cat, ())
    # Show each product under both directions. Each stop has two actions per
    # direction, each accepting up to four goods.
    for start in range(0, len(products), 4):
        manifest = products[start : start + 4]
        if manifest == [94, 95]:
            manifest += [70, 73]  # Ship glass and furniture with planks and nails.
        for offset in (0, 2):
            route_preview(cat, manifest, offset + (start // 4) % 2)


def selector(cat, records):
    seen = set()
    for (kind, page, n), rows in records.items():
        if kind != "W":
            continue
        labels = tuple(row[1] for row in rows)
        if labels in seen:
            continue
        seen.add(labels)
        name = PAGES[page] + (" · " + " / ".join(labels[:2]) if n else " · Default")
        for v in cat.scene(
            "Multiplayer",
            "LAN & world",
            name,
            "world.h · describe()",
            None if n else f"world-{page}",
            world=True,
        ):
            for j, (x, y) in enumerate([(310, 45), (360, 180), (360, 316), (30, 459)]):
                img = v.atlas.get("PLANKEN_MULTIAUSWAHL", 2 * j)
                w, h = round(img.width * 1.67), round(img.height * 1.67)
                v.image("plank" + str(j), img, x, y, w, h, labels[j], True)
                v.text(labels[j], x + 24, y + 12, w - 48, 46, 32)


def products(cat):
    for grey in (False, True):
        for v in cat.scene(
            "Trade",
            "Plus goods",
            "Disabled" if grey else "Available",
            "cargo.PRICES · WARENICONS",
        ):
            for j, (g, price) in enumerate(cargo.PRICES.items()):
                x, y = 15 + 55 * (j % 4), 55 + 76 * (j // 4)
                key, n = icon(g)
                v.sprite(
                    key + ("_GREY" if grey else ""),
                    x,
                    y,
                    n,
                    cat.goods[g] + f" · {price} G",
                )
                v.text(str(price) + " G", x, y + 52, 50, 18, check=True)
    for v in cat.scene("Trade", "Plus goods", "Source artwork", "plus_art.provision"):
        for j, g in enumerate(cargo.PRICES):
            img = plus_art.provision(g, 46)
            v.image(
                "provision/" + str(g),
                img,
                15 + 55 * (j % 4),
                55 + 60 * (j // 4),
                46,
                46,
                cat.goods[g],
                True,
            )


def depth_image(data, w, h, alpha):
    # Signed per-pixel Z, with the original transparent runs left unpainted.
    img = Image.new("RGBA", (w, h))
    pos = x = y = 0
    while pos < len(data):
        skip = data[pos]
        pos += 1
        if skip == 255:
            return img
        if skip == 254:
            x = 0
            y += 1
            continue
        count = data[pos] & (63 if alpha else 255)
        pos += 1
        x += skip
        for z in data[pos : pos + count * 2 : 2]:
            d = (z + 128) % 256
            img.putpixel((x, y), (d, 205 - abs(d - 128), 255 - d, 255))
            x += 1
        pos += count * 2
    raise ValueError("Missing depth terminator")


def art_view(cat, name, key, img, box=None):
    cat.state["views"].append(
        {
            "name": name,
            "w": img.width,
            "h": img.height,
            "layers": [[cat.asset(key, img), 0, 0, img.width, img.height]],
            "boxes": [box] if box else [],
        }
    )


def models(cat, archive):
    for i in (*plus_art.BUILDINGS, *plus_art.PLOTS, *plus_art.STANDS):
        fields = entry_fields(archive._entries[i])
        model = fields[b"HAEUSER"]
        (_, start, stop), *_ = _chunks(model, 0, len(model))
        tables = {
            struct.unpack_from("<I", model, a + 16)[0]: a + 24
            for tag, a, b in _chunks(model, start + 32, stop)
            if tag == b"TEXTURES"
        }
        # The same palette and generator as the package build, before installation.
        name = (
            cat.name(i)
            if i not in plus_art.PLOTS
            else ("Vegetable beds" if i < 764 else "Orchard")
            + " · stage "
            + str(i % 4 + 1)
        )
        if i == 1040:
            name = "Chicken farm"
        for turn in range(4):
            w, h = dimensions(i, turn) if i not in plus_art.PLOTS else (1, 1)
            cat.scene(
                "Artwork",
                "Fields" if i in plus_art.PLOTS else "Buildings",
                name + f" · {i} · Turn {turn + 1} · {w}×{h}",
                "plus_art.sprite · three native zooms",
                artwork=True,
            )
            for z in range(3):
                idx = turn * plus_art.CYCLES.get(i, 1)
                count = struct.unpack_from("<I", model, tables[z] - 4)[0]
                slot = struct.unpack_from(
                    "<H", model, tables[z] + (turn if count == 4 else idx % count) * 36 + 4
                )[0]
                palette = archive._palettes[
                    struct.unpack_from("<I", fields[b"COLORS"], 4 * slot)[0]
                ]
                w, h, anchor, buf = plus_art.sprite(i, idx, z, palette)
                size, rgba = _decode_frame(buf, palette, True)
                img = Image.new("RGBA", (w, h))
                img.paste(Image.frombytes("RGBA", size, rgba))
                if not img.getbbox() or not 0 < anchor < h:
                    cat.fail(f"Invalid frame at zoom {z}")
                key = f"art/{i}/{turn}/{z}"
                art_view(cat, f"Zoom {z}", key, img, ["Ground", 0, anchor, w, 1])
                if z == 0:
                    art_view(cat, "Depth", key + "/depth", depth_image(buf, w, h, True))
                    if i in plus_art.CYCLES:
                        cat.state["views"][-2]["animation"] = [key]
                        for step in range(1, plus_art.CYCLES[i]):
                            _, _, _, body = plus_art.sprite(i, idx + step, z, palette)
                            dims, pixels = _decode_frame(body, palette, True)
                            frame = Image.new("RGBA", (w, h))
                            frame.paste(Image.frombytes("RGBA", dims, pixels))
                            cat.state["views"][-2]["animation"].append(
                                cat.asset(key + "/" + str(step), frame)
                            )


def hulls(cat):
    header = (cat.game / "FigurenHeader.dat").read_bytes()
    frames = list(ships.frames(header))
    for zoom in range(3):
        banks = sorted(cat.game.glob(f"Figuren{zoom}??.dat"))
        # Sample the small, median and large hulls without loading the figure banks.
        rows = sorted((r for r in frames if r[0] == zoom), key=lambda r: r[3] * r[4])
        for z, offset, length, w, h, anchor, alpha in (
            rows[0],
            rows[len(rows) // 2],
            rows[-1],
        ):
            buf = b""
            for path in banks:
                if offset >= path.stat().st_size:
                    offset -= path.stat().st_size
                    continue
                with path.open("rb") as f:
                    f.seek(offset)
                    buf += f.read(length - len(buf))
                offset = 0
                if len(buf) == length:
                    break
            if len(buf) != length:
                raise ValueError("Missing figure data")
            name = f"Zoom {z} · {w} × {h}"
            cat.scene(
                "Artwork",
                "Ship depth",
                name,
                "ships.frames · installed hull samples",
                artwork=True,
            )
            art_view(
                cat,
                "Signed depth",
                name,
                depth_image(buf, w, h, alpha),
                ["Waterline", 0, anchor, w, 1],
            )


def mission_paths(game):
    solo = game / "Languages/Eng/Scenes/0010SingleEndlos"
    multi = game / "Scenes/0500MultiEndlos"
    return sorted(
        [
            *solo.glob("Solo*.htm"),
            *multi.glob("AP*.htm"),
            *multi.glob("PlusCustom01.htm"),
        ]
    )


def missions(cat):
    for path in mission_paths(cat.game):
        # Preserve the five chart bytes as indices into the Startup font.
        body = path.read_text("latin1")
        lines = re.findall(r"<p>([^<]+)</p>", body)
        if not lines or not lines[0].startswith("Plus - "):
            continue
        cat.scene(
            "Scenarios",
            "Mission briefings",
            lines[0],
            "Installed .htm · AUFTRAGSTEXT",
            artwork=True,
        )
        img = cat.startup.get("AUFTRAGSTEXT", 0).copy()
        pen = ImageDraw.Draw(img)
        y = 105
        boxes = []
        for j, s in enumerate(lines):
            if s == "&nbsp;":
                continue
            if len(s) >= 6 and all(ord(ch) in (129, 141, 143, 144, 157) for ch in s[:6]):
                x = 165
                for ch in s:
                    glyph, advance = stand_preview.glyphs(cat.game, "Startup")[ch]
                    img.alpha_composite(glyph, (x, y))
                    x += advance
                if x > 635:
                    cat.fail("Chart legend reaches past the parchment")
                boxes.append([f"Chart row {j}", 165, y, x-165, 24])
                y += 24
                continue
            font = ImageFont.load_default(size=24 if j == 0 else 17)
            line = ""
            start = y
            for word in s.split():
                if font.getlength(line + " " + word) > 470:
                    pen.text((165, y), line, font=font, fill="#251409")
                    y += 23
                    line = ""
                line = (line + " " + word).strip()
            pen.text((165, y), line, font=font, fill="#251409")
            y += 30
            boxes.append([f"Paragraph {j + 1}", 165, start, 470, y - start])
            y += 10
        if y > 525:
            cat.fail("Briefing reaches below the parchment")
        art_view(cat, "Sample typesetting", path.stem, img)
        cat.state["views"][0]["boxes"] = boxes


def build(cat, stock=None, art_cache=None):
    cat.reset_views()
    with StructureArt(cat.game / "Anlagen.addon") as archive:
        cat.goods, records = record(archive)
        building_views(cat, archive, records)
        stand_preview.comparison(cat)
        house_preview.draw(cat)
        construction(cat)
        commerce(cat)
        products(cat)
        selector(cat, records)
        missions(cat)
        if art_cache:
            cat.pages.update(art_cache)
        else:
            models(cat, archive)
            hulls(cat)
            if art_cache is not None and not cat.errors:
                art_cache.update(
                    {k: v for k, v in cat.pages.items() if v["group"] == "Artwork"}
                )
    return {
        "mode": "Source textures" if stock else "Installed textures",
        "pages": list(cat.pages.values()),
        "goods": cat.goods,
        "assets": cat.assets,
        "checks": cat.checked,
        "errors": cat.errors,
        "warnings": sorted(cat.warnings),
    }
