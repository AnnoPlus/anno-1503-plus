"""Run the installed solo update loop with controlled AI and world callbacks."""

import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import clock_trial as clock
from pe import PE
from unicorn import UC_ARCH_X86, UC_HOOK_CODE, UC_MODE_64, Uc
from unicorn.x86_const import (
    UC_X86_REG_RCX,
    UC_X86_REG_RDX,
    UC_X86_REG_RSP,
)


def steps(image, delta):
    pe = PE(image)
    cpu = Uc(UC_ARCH_X86, UC_MODE_64)
    cpu.mem_map(0x70000, 0x50000)
    cpu.mem_write(0x79EB0, pe.read(0x79EB0, 0xA8))
    cpu.mem_write(0xAC358, pe.read(0xAC358, 4))
    # Frame, AI, world, vtables and stack. Return the same mask on
    # each world query and record the actual arguments to each update.
    for slot, address in [
        (0x80008, 0x82000),
        (0x80010, 0x81000),
        (0x81000, 0x83000),
        (0x82000, 0x84000),
        (0x830F0, 0x85000),
        (0x84048, 0x85010),
        (0x83110, 0x85020),
        (0x90008, 0x86000),
    ]:
        cpu.mem_write(slot, struct.pack("<Q", address))
    cpu.mem_write(0x80434, struct.pack("<f", 1))
    cpu.mem_write(0x85000, bytes.fromhex("b8 37 00 00 00 c3"))
    cpu.mem_write(0x85010, b"\xc3")
    cpu.mem_write(0x85020, b"\xc3")
    calls = []

    def record(machine, ip, size, data):
        if ip in (0x85010, 0x85020):
            calls.append(
                (machine.reg_read(UC_X86_REG_RCX), machine.reg_read(UC_X86_REG_RDX))
            )

    cpu.hook_add(UC_HOOK_CODE, record, begin=0x85010, end=0x85020)
    cpu.reg_write(UC_X86_REG_RSP, 0x90008)
    cpu.reg_write(UC_X86_REG_RCX, 0x80000)
    cpu.reg_write(UC_X86_REG_RDX, delta)
    cpu.emu_start(0x79EB0, 0x86000, count=2000)
    return calls


class ClockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = (Path(os.environ["ANNO1503_DIR"]) / clock.FRAME).read_bytes()

    def test_native_steps(self):
        for factor in (1, *clock.FACTORS):
            image = (
                self.original
                if factor == 1
                else clock.trial_image(self.original, factor)
            )
            for delta in (0, 1, 16, 100, 300):
                expected = (
                    [(0x82000, 0x37), (0x81000, min(delta, 100))] * factor
                    if delta
                    else []
                )
                self.assertEqual(steps(image, delta), expected)

    def test_session_identity(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(clock, "SESSION", Path(d) / "session.json"),
        ):
            game = Path(d)
            path = game / clock.FRAME
            path.write_bytes(self.original)
            proc = game / "123"
            proc.mkdir()
            stat = proc / "stat"
            stat.write_text("0 " * 21 + "124")

            def steam(*args, **kwargs):
                self.assertEqual(
                    path.read_bytes(), clock.trial_image(self.original, 16)
                )
                (proc / "maps").write_text(
                    f"0-1 r--p 00000000 00:01 {path.stat().st_ino} {path}"
                )

            with (
                patch.object(clock, "games", side_effect=[[], [proc], [proc]]),
                patch.object(clock.sp, "run", steam),
                patch.object(clock, "time") as timer,
                patch("builtins.print"),
            ):
                timer.monotonic.return_value = 0

                def advance(seconds):
                    timer.monotonic.return_value += 12

                timer.sleep.side_effect = advance
                clock.launch(game, 16)
            self.assertEqual(path.read_bytes(), self.original)
            with patch.object(clock, "games", return_value=[proc]):
                self.assertEqual(clock.batch(), 16)
                with self.assertRaises(RuntimeError):
                    clock.launch(game, 8)
                stat.write_text("0 " * 21 + "125")
                self.assertEqual(clock.batch(), 1)

    def test_rollback(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(clock, "games", return_value=[]),
            patch.object(clock, "SESSION", Path(d) / "session.json"),
        ):
            game = Path(d)
            path = game / clock.FRAME
            path.write_bytes(self.original)
            backup = game / (clock.FRAME + ".lab-original")
            with (
                patch.object(clock.sp, "run", side_effect=FileNotFoundError),
                self.assertRaises(FileNotFoundError),
            ):
                clock.launch(game, 8)
            self.assertEqual(path.read_bytes(), self.original)
            self.assertFalse(backup.exists())
            backup.write_bytes(self.original)
            path.write_bytes(b"unknown")
            with self.assertRaises(RuntimeError):
                clock.launch(game, None)
            self.assertEqual(path.read_bytes(), b"unknown")
            path.write_bytes(clock.trial_image(self.original, 4))
            clock.launch(game, None)
            self.assertEqual(path.read_bytes(), self.original)
            self.assertFalse(backup.exists())


if __name__ == "__main__":
    unittest.main()
