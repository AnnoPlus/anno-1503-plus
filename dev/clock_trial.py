"""Experimental single-player timing trial for the supported Linux installation."""

import fcntl
import hashlib
import json
import os
import signal
import subprocess as sp
import tempfile
import time
from pathlib import Path

FRAME = "AnnoFrame.dll"
SITE = 0x79EF3
BASE = bytes.fromhex("0f1f4000 660f1f840000000000")
FACTORS = (2, 4, 8, 16)


def trial_image(original, factor):
    if factor not in FACTORS:
        raise ValueError("Unsupported clock factor")
    expected = json.loads(Path("native/profile.json").read_text())["files"][FRAME][
        "plus"
    ]
    if hashlib.sha256(original).hexdigest() != expected:
        raise ValueError("Expected the regular installed Plus frame")
    from pe import PE

    image = PE(original)
    if image.read(SITE, len(BASE)) != BASE:
        raise ValueError("Unexpected solo update loop")
    # After the normal pause check and 100 ms clamp, repeat the complete
    # AI + world loop. EBP holds one original step and EBX the remaining
    # budget. Both registers are already preserved by the game. Leave
    # the network scheduler and the size of every update unchanged.
    code = bytes.fromhex("89dd 6bdb") + bytes([factor])
    at = image.offset(SITE, len(BASE))
    return (
        original[:at]
        + code
        + bytes([0x90]) * (len(BASE) - len(code))
        + original[at + len(BASE) :]
    )


def games():
    for comm in Path("/proc").glob("[0-9]*/comm"):
        try:
            if comm.read_bytes().strip() == b"Anno1503.exe":
                yield comm.parent
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue


SESSION = Path("target/lab/clock-session.json")


def batch():
    if SESSION.is_file():
        state = json.loads(SESSION.read_text())
        for proc in games():
            if (
                proc.name == state["pid"]
                and proc.joinpath("stat").read_text().split()[21] == state["start"]
            ):
                return state["factor"]
    return 1


def launch(game, factor):
    def interrupted(signum, frame):
        raise InterruptedError("Clock trial interrupted")

    SESSION.parent.mkdir(parents=True, exist_ok=True)
    with SESSION.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        prev = signal.signal(signal.SIGTERM, interrupted)
        try:
            _launch(game, factor)
        finally:
            signal.signal(signal.SIGTERM, prev)


def _launch(game, factor):
    path = game / FRAME
    backup = game / (FRAME + ".lab-original")
    if list(games()):
        raise RuntimeError("Exit Anno before starting the solo timing trial")
    if backup.exists():
        original = backup.read_bytes()
        current = path.read_bytes()
        if current == original:
            backup.unlink()
        elif any(trial_image(original, f) == current for f in FACTORS):
            os.replace(backup, path)
        else:
            raise RuntimeError("Unrecognized frame next to the lab backup")
    SESSION.unlink(missing_ok=True)
    if factor is None:
        return
    original = path.read_bytes()
    trial = trial_image(original, factor)
    with tempfile.NamedTemporaryFile(dir=game, delete=False) as tmp:
        tmp.write(trial)
        staged = Path(tmp.name)
    try:
        os.link(path, backup)
        try:
            os.replace(staged, path)
            inode = path.stat().st_ino
            launch_args = (["-applaunch", "2820110", "--anno-1503-plus"]
                           if (game / ".plus-library").is_file() else ["steam://rungameid/2820110"])
            sp.run(["steam", *launch_args], check=True, timeout=30)
            deadline = time.monotonic() + 100
            seen = {}
            while time.monotonic() < deadline:
                for proc in games():
                    try:
                        maps = (proc / "maps").read_text()
                    except FileNotFoundError:
                        continue
                    if any(
                        line.endswith("/" + FRAME) and int(line.split()[4]) == inode
                        for line in maps.splitlines()
                    ):
                        # Steam can start a short-lived Anno process before
                        # Ubisoft Connect launches the actual game.
                        if (
                            time.monotonic()
                            - seen.setdefault(proc.name, time.monotonic())
                            < 10
                        ):
                            continue
                        SESSION.write_text(
                            json.dumps(
                                {
                                    "pid": proc.name,
                                    "start": (proc / "stat").read_text().split()[21],
                                    "factor": factor,
                                }
                            )
                        )
                        print(
                            f"Solo clock trial ×{factor} in process {proc.name}. Exit Anno to end the trial."
                        )
                        return
                time.sleep(0.25)
            raise TimeoutError("Steam did not load the trial frame")
        finally:
            if path.read_bytes() == trial:
                os.replace(backup, path)
            if path.read_bytes() != original:
                raise RuntimeError("Check the installed frame and lab backup")
            print("Regular frame restored and verified on disk.")
    finally:
        staged.unlink(missing_ok=True)
