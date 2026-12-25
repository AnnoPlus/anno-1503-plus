"""Read-only local layout proof. See docs/ui-preview.md for the command."""

import argparse
import base64
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parents[1]
import fertility
import market
import ui_catalog
import status_preview
import atlas as art

# Texture offsets in the installed Plus inventory.
SLOTS = [
    ("BEDARF", 0),
    ("BEDARF", 2),
    ("ROHSTOFF", 23),
    ("BEDARF", 14),
    ("ROHSTOFF", 24),
    ("BAUMATERIAL", 4),
]


def sprite(data, frame):
    w, h, idx = struct.unpack_from("<HHH", art._parts(frame)["HEAD"])
    pixels = art._decode(frame, additional_sizes=((w, h),))[2]
    pal = art._palette(data, idx)[1]
    result = Image.new("RGBA", (w, h))
    result.putdata([pal[p] + (255,) if p >= 0 else (0, 0, 0, 0) for p in pixels])
    return result


def status_icons(game, suffix, *, installed=False):
    data = (game / f"ToolGfx/statusbaraddon{suffix}.tex").read_bytes()
    if installed:
        frames = art._frames(data)
        if fertility.WIDE_FRAME in frames:
            return {n: sprite(data, frame) for n, frame in frames.items() if n < 58 or n >= 61}
    # Render from the untouched stock frames even on a previously patched PC.
    blocks = [
        data[a:b]
        for tag, a, b in art._chunks(data)
        if tag != "TEXTURE" or struct.unpack_from("<I", data, a + 20)[0] < 61
    ]
    data = fertility.texture(art._chunk("ANNO", b"".join(blocks)))
    frames = art._frames(data)
    return {n: sprite(data, frame) for n, frame in frames.items() if n < 58 or n >= 61}


def yields(status):
    icons = [status[n] for n in (41, 42, 44, 46, 47, 49, 50, 61, 62, 69, 70)]
    strip = Image.new(
        "RGBA",
        (sum(i.width + 4 for i in icons), max(i.height for i in icons)),
        "#ff00ff",
    )
    x = 0
    for icon in icons:
        strip.paste((50, 47, 44), (x, 0, x + icon.width + 4, strip.height))
        strip.alpha_composite(icon, (x, 0))
        x += icon.width + 4
    return strip


def portrait_from(capture, original):
    # Find the top edge of the recess, which moves between builds.
    ref = original.convert("RGB").crop((52, 79, 196, 86))

    def score(lift):
        edge = capture.crop((52, 130 - lift, 196, 137 - lift)).convert("RGB")
        return sum(ImageStat.Stat(ImageChops.difference(edge, ref)).mean)

    lift = min(range(61), key=score)
    if score(lift) > 12:
        raise ValueError("Cannot locate portrait in this capture")
    return capture.crop((58, 140 - lift, 188, 275 - lift))


def render(game, suffix, plan, capture=None):
    path = game / f"ToolGfx/fenster{suffix}"
    data = path.with_suffix(".tex").read_bytes()
    access = dict(art._access(path.with_suffix(".inc").read_bytes()))
    if art.SUMMARY_ACCESS not in access:
        raise ValueError(f"{path} requires a Plus installation")
    frames = art._frames(data)
    img = sprite(data, market.backdrop(frames[access[market.BACKGROUND]], plan))
    scale = 25 / 32 if suffix else 1

    def pos(x, y):
        return round(x * scale), round((y - market.TOP) * scale)

    def draw_sprite(name, xy, offset=0):
        img.alpha_composite(sprite(data, frames[access[name] + offset]), pos(*xy))

    font = ImageFont.load_default(size=round(14 * scale))
    draw = ImageDraw.Draw(img)

    def number(x, y, value):
        draw.text(
            pos(x, y),
            str(value),
            fill="white",
            font=font,
            stroke_width=1,
            stroke_fill="black",
            anchor="mm",
        )

    if capture:
        # Keep a sample of the live building only. The square, inventory,
        # upkeep border and price frames are always from the actual atlas.
        lift = 133 - plan[market.PARTS][2][1]
        portrait = capture
        img.alpha_composite(
            portrait.resize((round(130 * scale), round(135 * scale))),
            pos(58, 144 - lift),
        )
    for i, (group, offset) in enumerate(SLOTS):
        x, y = plan[market.GOODS][i]
        draw_sprite("WARENICONS_" + group, (x, y), offset)
        number(x + 10, y + 41, [47, 0, 83, 0, 0, 0][i])
        draw_sprite("MARKTSTAND_RAHMEN_1", plan[market.PRICES][i])
        x, y = plan[market.LABELS][i]
        number(x + 20, y + 7, [45, 35, 45, 45, 45, 45][i])
    draw_sprite("PROUDUKTION_STILLLEGEN", (190, 449))
    number(96, 460, 5)
    annotated = img.copy()
    draw = ImageDraw.Draw(annotated)
    for name, (x, y, w, h) in market.boxes(plan).items():
        l, t = pos(x, y)
        draw.rectangle(
            (l, t, l + round(w * scale) - 1, t + round(h * scale) - 1),
            outline="#00ffcc" if "price" in name else "#ffbf42",
        )
    return img, annotated


def compare(proof, screenshot, plan):
    # Compare independent visible details. Ignore quantities, animated
    # portraits, cursor highlights and the font used for sample prices.
    regions = [
        ("square", (52, market.TOP + 79 - (133 - plan[market.PARTS][2][1]), 144, 7)),
        ("upkeep", (37, market.TOP + 391, 125, 5)),
    ]
    for i, (x, y) in enumerate(plan[market.GOODS]):
        regions.append((f"good {i + 1}", (x + 3, y + 3, 44, 29)))
        x, y = plan[market.PRICES][i]
        regions.append((f"coin {i + 1}", (x + 3, y + 4, 22, 23)))
    diff = ImageChops.difference(
        proof.convert("RGB"), screenshot.crop((0, 51, 245, 519)).convert("RGB")
    )
    errors = []
    for name, (x, y, w, h) in regions:
        area = diff.crop((x, y - market.TOP, x + w, y - market.TOP + h))
        error = sum(ImageStat.Stat(area).mean) / 3
        if error > 4:
            errors.append(f"{name} differs from game ({error:.1f}/255)")
    return errors


def panel(path):
    if path:
        image = Image.open(path).convert("RGBA")
        if image.width != 245 or image.height < 519:
            raise ValueError(
                "Use a 245px-wide sidebar capture from the start of the title strip"
            )
        return image


def check_bar(path, strip):
    # The rightmost pixels carry a changing yield bar. Match the rest
    # of each icon to the native sprite, at the live island spacing.
    bar = Image.open(path).convert("RGB")
    if bar.width > 2048 or bar.height > 128:
        raise ValueError("Supply a bottom-bar crop, not a desktop capture")
    raw = bar.tobytes()
    for i in range(2):
        x = (7 + i) * 34
        tile = strip.crop((x, 0, x + 24, 30)).convert("RGB")
        if not i:
            at = raw.find(tile.crop((0, 0, 24, 1)).tobytes())
            if at < 0 or at % 3:
                return ["Carrot fertility tile is missing or changed"]
            top, left = divmod(at // 3, bar.width)
        x = left + i * fertility.CROP_STEP
        if bar.crop((x, top, x + 24, top + 30)).tobytes() != tile.tobytes():
            return ["Live fertility icons differ from the preview"]
    return []


def preview(args, catalog):
    plan = market.layout(args.config)
    errors = []
    args.out.mkdir(exist_ok=True, parents=True)
    portrait = None
    if args.sample:
        path = args.game / "ToolGfx/fenster"
        data = path.with_suffix(".tex").read_bytes()
        access = dict(art._access(path.with_suffix(".inc").read_bytes()))
        portrait = portrait_from(
            panel(args.sample),
            sprite(data, art._frames(data)[access[market.BACKGROUND]]),
        )
    for suffix in ("", "8"):
        scale = 25 / 32 if suffix else 1
        errors.extend(
            f"{round(245 * scale)}px • {e}" for e in market.collisions(plan, scale)
        )
        proof, boxes = render(args.game, suffix, plan, portrait)
        proof.save(args.out / f"market{suffix}.png")
        boxes.save(args.out / f"bounds{suffix}.png")
        status = status_icons(args.game, suffix)
        if not suffix:
            draft = args.out / "status.tmp"
            installed = status_icons(args.game, suffix, installed=True)
            draft.write_text(status_preview.editor(args.game, installed, catalog["goods"], args.bar_scene))
            draft.replace(args.out / "status.html")
        strip = yields(status)
        strip.save(args.out / f"crops{suffix}.png")
        if args.bar and not suffix:
            errors.extend(check_bar(args.bar, strip))
        if args.compare and not suffix:
            errors.extend(compare(proof, panel(args.compare), plan))
    assets = catalog["assets"].copy()
    states = []
    for title, filename, source, live, checks in [
        ("Legacy food market", "market", "market.json · market.py", args.compare, 14),
        ("Island fertility", "crops", "fertility.py", args.bar, 2),
    ]:
        state = {
            "name": title,
            "views": [],
            "checks": checks if live else 0,
            "errors": [],
        }
        states.append(
            {"title": title, "group": "Essentials", "source": source, "states": [state]}
        )
        for suffix in ("", "8"):
            file = args.out / (filename + suffix + ".png")
            assets[file.name] = base64.b64encode(file.read_bytes()).decode()
            with Image.open(file) as img:
                w, h = img.size
            scale = 25 / 32 if suffix else 1
            if filename == "market":
                boxes = [
                    [
                        name,
                        round(x * scale),
                        round((y - market.TOP) * scale),
                        round(a * scale),
                        round(b * scale),
                    ]
                    for name, (x, y, a, b) in market.boxes(plan).items()
                ]
            else:
                size = h
                boxes = [
                    [name, j * (size + 4), 0, size, size]
                    for j, name in enumerate(
                        [*(f"Crop {i + 1}" for i in range(7)), "Carrots", "Apples", "Clay", "Stone"]
                    )
                ]
            state["views"].append(
                {"w": w, "h": h, "layers": [[file.name, 0, 0, w, h]], "boxes": boxes}
            )
        if live:
            dest = args.out / ("live.png" if filename == "market" else "bar.png")
            with Image.open(live) as original:
                if original.format != "PNG":
                    raise ValueError(f"{live} must be a PNG")
            if live.resolve() != dest.resolve():
                shutil.copyfile(live, dest)
            assets[dest.name] = base64.b64encode(dest.read_bytes()).decode()
            state["live"] = dest.name
    pages = states + catalog["pages"]
    errors.extend(catalog["errors"])
    if args.strict:
        errors.extend(catalog["warnings"])
    count = sum(len(p["states"]) for p in pages)
    checks = sum(s["checks"] for p in pages for s in p["states"])
    status = (
        " · ".join(errors)
        or f"{len(pages)} panels · {count} states · {checks} live regions checked"
    )
    version = str(time.time_ns())
    data = json.dumps(
        {
            "pages": pages,
            "assets": assets,
            "warnings": catalog["warnings"],
            "mode": catalog["mode"],
        },
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    page = (
        Path(__file__)
        .with_name("ui_preview.html")
        .read_text()
        .replace("{{version}}", version)
        .replace("{{watch}}", json.dumps(args.watch))
        .replace("{{status}}", json.dumps(status).replace("<", "\\u003c"))
        .replace("{{state}}", "bad" if errors else "ok")
        .replace("{{catalog}}", data)
    )
    homes = next((p for p in pages if p["title"] == "Residences"), None)
    if homes:
        draft = args.out / "houses.tmp"
        draft.write_text(ui_catalog.house_preview.editor(homes, assets))
        draft.replace(args.out / "houses.html")
    tmp = args.out / "index.tmp"
    tmp.write_text(page)
    tmp.replace(args.out / "index.html")
    # A local timestamp script allows file:// reloads without a web server.
    revision(args.out, version, status, bool(errors))
    for warning in catalog["warnings"]:
        print("Warning ·", warning, file=sys.stderr)
    print(status, args.out / "index.html", flush=True)
    return bool(errors)


def revision(out, version, status, failed, ready=True):
    update = out / "revision.tmp"
    update.write_text("updated(" + json.dumps([version, status, failed, ready]) + ")")
    update.replace(out / "revision.js")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--game",
        type=Path,
        default=Path(
            os.environ.get(
                "ANNO1503_DIR",
                Path.home()
                / ".steam/steam/steamapps/common/Anno 1503 - History Edition",
            )
        ),
    )
    parser.add_argument("--bar-scene", type=Path, help="Local 1675 × 219 gameplay strip for the status editor")
    parser.add_argument("--out", type=Path, default=ROOT / "target/ui-preview")
    parser.add_argument("--config", type=Path, default=market.CONFIG)
    parser.add_argument(
        "--sample", type=Path, help="Use the portrait from a native Food market capture"
    )
    parser.add_argument(
        "--compare", type=Path, help="Check a current native panel capture"
    )
    parser.add_argument(
        "--bar", type=Path, help="Compare a live 30px fertility bar PNG"
    )
    parser.add_argument(
        "--stock",
        type=Path,
        help="Generate goods and construction icons from this stock game folder",
    )
    parser.add_argument(
        "--open", action="store_true", help="Open the local preview in your browser"
    )
    parser.add_argument("--watch", action="store_true")
    parser.add_argument(
        "--captures", type=Path, help="Directory of named native PNG captures"
    )
    parser.add_argument(
        "--strict", action="store_true", help="Fail on known atlas warnings too"
    )
    args = parser.parse_args()
    stamp = source_stamp = None
    catalog = None
    native = Path(__file__).parent
    while True:
        sources = sorted(
            [
                *native.glob("*.h"),
                native / "economy.c",
                native / "ui_host.c",
                native / "material_bar.c",
                args.game / "ToolGfx/HelpNormal.zei",
                *native.glob("*.py"),
                *native.glob("art/*.png"),
                *(args.captures.glob("*.png") if args.captures else []),
                *ui_catalog.mission_paths(args.game),
                *(args.stock.glob("ToolGfx/fenster*") if args.stock else []),
                *args.game.glob("ToolGfx/statusbaraddon*.tex"),
                *args.game.glob("ToolGfx/fenster*"),
                *args.game.glob("ToolGfx/Startup.*"),
                *args.game.glob("ToolGfx/Main*.zei"),
                args.game / "ToolGfx/Startup.zei",
                args.game / "Anlagen.addon",
                args.game / "Data/BGruppen.dat",
                args.game / "Languages/Eng/Texte.dat",
                *args.game.glob("Figuren*.dat"),
            ]
        )
        changes = tuple(
            (p, p.stat().st_mtime_ns if p.exists() else None) for p in sources
        )
        now = (
            changes,
            tuple(
                path.stat().st_mtime_ns if path.exists() else None
                for path in (
                    args.config,
                    args.compare,
                    args.sample,
                    args.bar,
                    native / "ui_preview.html",
                    native / "house_editor.html",
                    native / "status_editor.html",
                    args.bar_scene,
                )
                if path
            ),
        )
        if stamp != now:
            try:
                if source_stamp != changes:
                    if source_stamp and any(
                        (p.suffix == ".py" or p.name == "footprints.h")
                        for p, _ in set(changes) ^ set(source_stamp)
                    ):
                        os.execv(
                            sys.executable,
                            [sys.executable, *[a for a in sys.argv if a != "--open"]],
                        )
                    # Reuse decoded textures and model frames while iterating on native controls.
                    if source_stamp is None or any(
                        p.suffix not in {".c", ".h"}
                        for p, _ in set(changes) ^ set(source_stamp)
                    ):
                        cache = ui_catalog.Catalog(
                            args.game, args.captures, sprite, args.stock
                        )
                        artwork = {}
                    catalog = ui_catalog.build(cache, args.stock, artwork)
                    source_stamp = changes
                failed = preview(args, catalog)
                if args.open:
                    webbrowser.open((args.out / "index.html").resolve().as_uri())
                    args.open = False
                if not args.watch:
                    return int(failed)
            except (
                ValueError,
                KeyError,
                TypeError,
                OSError,
                subprocess.SubprocessError,
                struct.error,
            ) as error:
                if not args.watch:
                    print(error, file=sys.stderr)
                    return 1
                if (args.out / "index.html").exists():
                    revision(
                        args.out, str(time.time_ns()), str(error), True, ready=False
                    )
                print(error, file=sys.stderr)
            stamp = now
        time.sleep(0.35)


if __name__ == "__main__":
    sys.exit(main())
