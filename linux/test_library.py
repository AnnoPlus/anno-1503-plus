"""Run without Steam or game files via uv run --with vdf==3.4 linux/test_library.py."""

import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path

import vdf

here = Path(__file__).parent
library = runpy.run_path(here / "steam-library.py")


class SteamLibrary(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_existing_shortcuts_and_launch_options(self):
        config = self.root / "localconfig.vdf"
        config.write_bytes(b'\t"2820110"\n\t{\n\t\t"LastPlayed" "11"\n\t}\n')
        updated = library["configure"](config)
        self.assertIn(b'"LastPlayed" "11"', updated)
        config.write_bytes(updated)
        self.assertEqual(updated, library["configure"](config))
        config.write_bytes(updated.replace(b"%command%", b"custom"))
        with self.assertRaises(SystemExit):
            library["configure"](config)
        path = self.root / "shortcuts.vdf"
        other = {"appid": -100, "AppName": "Other", "Exe": "/bin/false"}
        path.write_bytes(vdf.binary_dumps({"shortcuts": {"0": other}}))
        appid, entries = library["shortcut"](path)
        self.assertEqual(vdf.binary_loads(entries)["shortcuts"]["0"], other)
        path.write_bytes(entries)
        self.assertEqual((appid, entries), library["shortcut"](path))

    def test_edition_routing(self):
        base = self.root / "Anno 1503 - History Edition"
        copy = self.root / "Anno 1503 Plus"
        copy.mkdir()
        for filename in (".plus-library", "PlusLan.dll", "Anno1503.exe"):
            (copy / filename).touch()
        command = [
            here / "steam-launch",
            "/bin/echo",
            str(base / "Anno1503.exe"),
            "-uplay_steam_mode",
        ]
        original = subprocess.check_output(command, text=True)
        modified = subprocess.check_output(command + ["--anno-1503-plus"], text=True)
        self.assertEqual(
            original.strip(), str(base / "Anno1503.exe") + " -uplay_steam_mode"
        )
        self.assertEqual(
            modified.strip(), str(copy / "Anno1503.exe") + " -uplay_steam_mode"
        )

    def test_refuse_modified_stock_scenario(self):
        first = (
            (here / "stock-worlds.sha256").read_text().splitlines()[0].split("  ")[1]
        )
        world = self.root / first
        world.parent.mkdir(parents=True)
        world.write_bytes(b"custom world")
        with self.assertRaisesRegex(SystemExit, "Unrecognized"):
            library["hide_stock_worlds"](self.root)
        self.assertEqual(world.read_bytes(), b"custom world")


if __name__ == "__main__":
    unittest.main()
