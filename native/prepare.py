"""Build the Plus game integration from a verified installation."""

from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import pefile
import food
import lan

ROOT = Path(__file__).resolve().parents[1]


def adapter(dist):
    dist.mkdir(exist_ok=True)
    binary = dist / "PlusLan.dll"
    subprocess.run(
        [
            "x86_64-w64-mingw32-gcc",
            "-std=c11",
            "-shared",
            "-O2",
            "-static",
            "-s",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-Wl,--no-insert-timestamp,--image-base,0x235000000",
            "native/adapter.c",
            "-o",
            binary,
            "-lws2_32",
            "-luser32",
        ],
        cwd=ROOT,
        check=True,
    )
    with pefile.PE(str(binary)) as module:
        exports = {
            entry.name.decode() for entry in module.DIRECTORY_ENTRY_EXPORT.symbols
        }
        if exports != set(lan.METHODS):
            raise ValueError(f"Unexpected LAN exports {exports}")
    print("LAN adapter", sha256(binary.read_bytes()).hexdigest())


if __name__ == "__main__":
    game, zig = map(Path, sys.argv[1:])
    display = sha256((game / "AnnoDisplay.dll").read_bytes()).hexdigest()
    if display != "5e4159fe5b59c8109d92c446117639f12865a011205d086cac1d657b4bd777b5":
        raise SystemExit("Expected the stock English Steam display library")
    dist = ROOT / "dist"
    adapter(dist)
    food.prepare(game, zig, dist, lan.frame)
