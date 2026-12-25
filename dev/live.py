"""Drive disposable single-player tests on the calibrated the test PC display only."""

import ctypes as c
import io
import json
import subprocess as sp
import time
from hashlib import sha256
from pathlib import Path

from PIL import Image

# Digests of static English text, including the disposable profile name.
# No image templates or original game art in the repository.
LABELS = {
    "High score": ((850, 72, 1110, 134), "35f4b76d23e807728871"),
    "Profile plustest52": ((790, 180, 1180, 235), "e63584a10ac3a3d1691f"),
    "New game": ((818, 525, 1100, 580), "8bec19085872342b691e"),
    "Plus library": ((680, 447, 1080, 635), "12f270ceffb6e015d6a6"),
    "Tutorials": ((680, 372, 1130, 584), "1e21a591940395b70a8b"),
    "Plus worlds": ((680, 447, 1080, 585), "0862cfa8294b89061f30"),
    "Ore Monopoly": ((680, 541, 1090, 587), "f9f16933485dda4d7508"),
    "Briefing": ((451, 120, 1435, 216), "7872c5f55b209a9766df"),
    "Choose a flag": ((517, 710, 1400, 765), "1ec5341505704b131256"),
    "Pits, Mines": ((1716, 254, 1895, 284), "9d646c8508365f91dc0b"),
    "Save": ((1716, 254, 1895, 284), "bc3889b55a18eddba272"),
    "Options": ((1716, 254, 1895, 284), "dad6f7edba383162901b"),
    "Really quit": ((882, 477, 1040, 524), "3d6b827645ae72fd068d"),
    "Rating": ((906, 76, 1082, 180), "d603b6ac33d9181ad434"),
}
PROFILE = "Profile plustest52"
CASES = {"production": 360, "shortage": 480, "rivals": 900, "progression": 1200}


SAVES = (
    Path.home()
    / ".local/share/Steam/steamapps/compatdata/2820110/pfx/drive_c/users/steamuser/Documents/Anno 1503 History Edition/SaveGame/plustest52"
)


def valid_checkpoint(path, title):
    if path.is_symlink() or path.name.lower() == "lastgame.sav":
        return False
    with path.open("rb") as stream:
        header = stream.read(272)
    return (
        len(header) == 272
        and header.startswith(b"ANNOADDON1")
        and int.from_bytes(header[12:16], "little") + 16 <= path.stat().st_size
        and header[128:137] == b"ALIASNAME"
        and header[144:].split(b"\0", 1)[0] == title.encode("ascii")
    )


def active_window():
    w = json.loads(sp.check_output(["hyprctl", "activewindow", "-j"], timeout=3))
    if (
        w.get("class") == "steam_app_2820110"
        and "crashreporter" in w.get("title", "").lower()
    ):
        raise RuntimeError("The Ubisoft crash reporter replaced Anno. Input stopped.")
    if (
        w.get("class") != "steam_app_2820110"
        or w.get("title") != "Anno1503 History Edition"
        or w["at"] != [0, 0]
        or w["size"] != [1920, 1080]
        or not w.get("visible")
    ):
        raise RuntimeError("Focus the 1920×1080 Anno window on the test PC first")
    return w


def active():
    return active_window()["address"]


def matches(image, label):
    box, digest = LABELS[label]
    mask = image.crop(box).convert("L").point(lambda p: 255 if p > 253 else 0, "1")
    return sha256(mask.tobytes()).hexdigest()[:20] == digest


class Driver:
    def __init__(self, out):
        self.out = out
        self.address = active()
        self.x = c.CDLL("libX11.so.6")
        self.test = c.CDLL("libXtst.so.6")
        self.x.XOpenDisplay.restype = c.c_void_p
        self.display = c.c_void_p(self.x.XOpenDisplay(None))
        if not self.display:
            raise RuntimeError("XWayland unavailable")
        self.expect(PROFILE)

    def guard(self):
        if active() != self.address:
            raise RuntimeError("Anno window changed")

    def expect(self, *labels, timeout=5):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            self.guard()
            data = sp.check_output(
                ["grim", "-g", "0,0 1920x1080", "-t", "ppm", "-"], timeout=3
            )
            with Image.open(io.BytesIO(data)) as frame:
                if frame.size != (1920, 1080):
                    raise RuntimeError("Unexpected capture size")
                for label in labels:
                    if matches(frame, label):
                        return label
            time.sleep(0.18)
        raise RuntimeError(f"Screen mismatch. Expected {' or '.join(labels)}")

    def press(self, code, button=False):
        self.guard()
        send = self.test.XTestFakeButtonEvent if button else self.test.XTestFakeKeyEvent
        for value in (1, 0):
            send(self.display, code, value, 0)
            self.x.XFlush(self.display)
            time.sleep(0.065)

    def key(self, name):
        code = self.x.XKeysymToKeycode(
            self.display, self.x.XStringToKeysym(name.encode())
        )
        if not code:
            raise RuntimeError(name)
        self.press(code)

    def move(self, x, y):
        self.guard()
        self.test.XTestFakeMotionEvent(self.display, -1, x, y, 0)
        self.x.XFlush(self.display)
        time.sleep(0.09)

    def click(self, x, y, button=1):
        self.move(x, y)
        self.press(button, True)

    def start(self, case, factor=1, speed_key="F7"):
        self.click(966, 412)
        self.expect("New game")
        self.click(956, 554)
        self.move(460, 648)
        short_list = self.expect("Tutorials", "Plus library") == "Plus library"
        industry = case in ("production", "shortage")
        if short_list and industry:
            raise RuntimeError("Ore Monopoly requires the full test catalogue")
        if not short_list:
            self.move(820, 514)
            for _ in range(12):
                self.press(5, True)
            self.move(460, 648)
            self.expect("Plus worlds")
        if industry:
            self.move(820, 514)
            for _ in range(9):
                self.press(5, True)
            self.move(460, 648)
            self.expect("Ore Monopoly")
        # Both verified lists include First Harvest above Spice Coast.
        # The short list still has the Tutorials and Continuous games headers.
        row = 564 if industry else 606 if case == "rivals" else 522
        self.click(822, row)
        time.sleep(0.35)
        self.click(1384, 975)
        self.expect("Briefing" if industry else "Choose a flag", timeout=30)
        if industry:
            self.click(950, 539)
            time.sleep(0.9)
        else:
            self.click(700, 78)
            time.sleep(4)
        # Cold starts can still be loading the world after the flag screen.
        # The recorder needs both modules in the same foreground process.
        self.guard()
        maps = Path("/proc") / str(active_window()["pid"]) / "maps"
        deadline = time.monotonic() + 30
        while True:
            self.guard()
            modules = maps.read_bytes()
            if all(name in modules for name in (b"/AnnoWelt.dll", b"/CompLogic.dll")):
                break
            if time.monotonic() >= deadline:
                raise TimeoutError("Anno has not loaded its world and AI modules")
            time.sleep(0.25)
        # Aim for 4× during construction. The fastest trial starts at 8×.
        self.key(
            ({2: "F6", 4: "F5", 8: "F8", 16: "F8"}.get(factor, "F7"))
            if industry
            else speed_key
        )
        time.sleep(0.5)

    def build(self, case, recover=False):
        self.key("b")
        time.sleep(0.45)
        self.click(1687, 554)
        self.expect("Pits, Mines")
        if not recover:
            self.guard()
            shots = self.out / "captures"
            shots.mkdir()
            sp.run(
                ["grim", "-g", "1675,248 245x750", shots / "mines.png"],
                check=True,
                timeout=3,
            )

        def place(i, j, x, y, rotate=False):
            self.click(i, j)
            if rotate:
                self.key("period")
            self.click(x, y)
            time.sleep(0.25)
            self.click(x, y, 3)

        if case == "production" or recover:
            place(1833, 431, 866, 316)
        if not recover:
            # Turn the pits to keep their long sides along the road.
            # Leave both central lanes outside the larger brickworks clear.
            place(1729, 591, 936, 343, rotate=True)
            place(1835, 591, 656, 280, rotate=True)
            place(1729, 641, 714, 232)
            place(1886, 591, 671, 328)
            place(1780, 591, 915, 277)
            self.click(1687, 368)
            place(1729, 329, 884, 306)
        self.click(868, 337, 3)
        self.move(460, 648)

    def checkpoint(self, case):
        """Keep a distinct F5 save. Never accept an overwrite prompt."""
        existing = set(SAVES.glob("*.sav"))
        if not (SAVES / "user.dat").is_file():
            raise RuntimeError("Missing test profile folder")
        prefix = {
            "progression": "spice",
            "rivals": "north",
            "production": "works",
            "custom": "isles",
            "fleet": "fleet",
            "shortage": "fuel",
        }[case]
        title = f"{prefix} {time.strftime('%m%d %H%M%S')}"
        self.key("F5")
        self.key("o")
        self.expect("Options")
        self.click(1684, 420)
        self.expect("Save")
        self.click(1787, 578)
        self.key("End")
        # A previous save title may already be in the edit box.
        for _ in range(24):
            self.key("BackSpace")
        for char in title:
            self.key("space" if char == " " else char)
        # The edit box consumes the first click to commit its text.
        self.click(1774, 533)
        self.expect("Save")
        self.click(1861, 625)
        self.move(460, 648)
        until = time.monotonic() + 15
        while time.monotonic() < until:
            self.guard()
            for path in set(SAVES.glob("*.sav")) - existing:
                if valid_checkpoint(path, title):
                    (self.out / "checkpoint.txt").write_text(f"{title}\n{path}\n")
                    return title
            time.sleep(0.25)
        raise RuntimeError("New save not verified. World left open.")

    def finish(self):
        self.click(1682, 322)
        self.expect("Options")
        self.click(1862, 711)
        self.expect("Really quit")
        self.click(848, 677)
        self.move(460, 648)
        self.expect("Rating", timeout=12)
        time.sleep(0.5)
        self.click(476, 967)
        self.move(460, 648)
        if self.expect(PROFILE, "High score", timeout=15) == "High score":
            time.sleep(0.5)
            self.click(476, 967)
            self.move(460, 648)
            self.expect(PROFILE, timeout=15)
