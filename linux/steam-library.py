# /// script
# requires-python = ">=3.10"
# dependencies = ["vdf==3.4"]
# ///
"""Register a local Plus copy with native Linux Steam, while Steam is closed."""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import zlib
from pathlib import Path

import vdf

name = "Anno 1503 Plus"
home = Path.home()
data = home / ".local/share/anno-1503-plus"
steam = home / ".local/share/Steam"
repo = Path(__file__).resolve().parents[1]
router = data / "steam-launch"
option = f'"{router}" %command%'


def write(path, content, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(content)
        os.fchmod(out.fileno(), mode)
    os.replace(out.name, path)


def configure(config):
    text = config.read_bytes()
    marker = re.compile(rb'(?m)^([ \t]+)"2820110"\s*\{[^{}]*?\n\1\}')
    hits = list(marker.finditer(text))
    if len(hits) != 1:
        raise SystemExit("Expected one installed Anno entry in localconfig.vdf")
    item = hits[0]
    existing = re.search(rb'(?i)"LaunchOptions"\s+"(.*)"', item[0])
    escaped = option.replace('"', '\\"').encode()
    if existing:
        if existing[1] != escaped:
            raise SystemExit(
                "Anno already has custom Steam launch options. Left them intact."
            )
        return text
    pos = item.end() - len(item[1]) - 1
    return (
        text[:pos] + item[1] + b'\t"LaunchOptions"\t\t"' + escaped + b'"\n' + text[pos:]
    )


def shortcut(path):
    raw = path.read_bytes() if path.exists() else None
    entries = vdf.binary_loads(raw) if raw else {"shortcuts": {}}
    if raw and vdf.binary_dumps(entries) != raw:
        raise SystemExit("Cannot safely preserve existing shortcuts.")
    shortcuts = entries["shortcuts"]
    exe = f'"{router}"'
    appid = zlib.crc32((exe + name).encode()) | 0x80000000
    signed = appid - (1 << 32)
    for entry in shortcuts.values():
        fields = {k.lower(): v for k, v in entry.items()}
        if fields.get("appid") == signed and fields.get("exe") == exe:
            return appid, raw
        if fields.get("appname") == name or fields.get("appid") == signed:
            raise SystemExit("Conflicting shortcut found. Left it intact.")
    idx = max(map(int, shortcuts), default=-1) + 1
    shortcuts[str(idx)] = {
        "appid": signed,
        "AppName": name,
        "Exe": exe,
        "StartDir": f'"{data}"',
        "icon": str(data / "icon.png"),
        "ShortcutPath": "",
        "LaunchOptions": "",
        "IsHidden": 0,
        "AllowDesktopConfig": 1,
        "AllowOverlay": 0,
        "OpenVR": 0,
        "Devkit": 0,
        "DevkitGameID": "",
        "DevkitOverrideAppID": 0,
        "LastPlayTime": 0,
        "FlatpakAppID": "",
        "tags": {},
    }
    return appid, vdf.binary_dumps(entries)


def hide_stock_worlds(game):
    """Keep local, hash-verified template files for world generation, outside Scenes."""
    archive = game / "PlusBackups/WorldTemplates"
    pending = []
    for line in (repo / "linux/stock-worlds.sha256").read_text().splitlines():
        digest, rel = line.split("  ", 1)
        source, saved = game / rel, archive / rel
        current = saved if saved.exists() else source
        if (
            current.resolve() != current
            or not current.is_file()
            or hashlib.sha256(current.read_bytes()).hexdigest() != digest
        ):
            raise SystemExit(f"Unrecognized or missing stock scenario: {rel}")
        if source.exists():
            if saved.exists():
                raise SystemExit(f"Duplicate template: {rel}")
            pending.append((source, saved))
    if pending:
        cache = game / "Scenes/Scenes.cach"
        if cache.exists():
            if cache.is_symlink() or cache.stat().st_size > 4194304:
                raise SystemExit("Unexpected scenario cache")
            write(game / "PlusBackups/stock-index.bak", cache.read_bytes())
            cache.unlink()
        for source, saved in pending:
            saved.parent.mkdir(parents=True, exist_ok=True)
            source.rename(saved)


def install_copy():
    common = steam / "steamapps/common"
    original = common / "Anno 1503 - History Edition"
    copy = common / name
    tool = repo / "dist/anno-1503-plus"
    if not tool.is_file():
        raise SystemExit("Build dist/ first.")
    if (original / "PlusLan.dll").exists():
        raise SystemExit(
            "Restore History Edition with the version that installed Plus first."
        )
    if not (original / "Anno1503.exe").is_file() or original.resolve() != original:
        raise SystemExit(
            "Expected History Edition in the default native Steam library."
        )
    if not copy.exists():
        with tempfile.TemporaryDirectory(dir=common) as work:
            stage = Path(work) / name
            subprocess.run(["cp", "-a", "--reflink=auto", original, stage], check=True)
            subprocess.run(
                [tool, "setup"],
                env=dict(os.environ, ANNO1503_DIR=str(stage)),
                check=True,
            )
            hide_stock_worlds(stage)
            subprocess.run(
                [tool, "check"],
                env=dict(os.environ, ANNO1503_DIR=str(stage)),
                check=True,
            )
            write(stage / ".plus-library", b"2820110\n")
            stage.rename(copy)
    else:
        if copy.resolve() != copy or not (copy / ".plus-library").is_file():
            raise SystemExit("An unrelated Plus folder already exists.")
        subprocess.run(
            [tool, "check"], env=dict(os.environ, ANNO1503_DIR=str(copy)), check=True
        )
        hide_stock_worlds(copy)


def main():
    if (
        subprocess.run(
            ["pgrep", "-x", "-u", str(os.getuid()), "steam"],
            stdout=subprocess.DEVNULL,
            check=False,
        ).returncode
        != 1
    ):
        raise SystemExit("Exit Steam before installing the shortcut.")
    configs = list(steam.glob("userdata/*/config/localconfig.vdf"))
    if len(configs) != 1:
        raise SystemExit("Expected a single Steam profile.")
    config = configs[0]
    path = config.with_name("shortcuts.vdf")
    options = configure(config)
    appid, shortcuts = shortcut(path)
    install_copy()
    grid = config.parent / "grid"
    grid.mkdir(exist_ok=True)
    backup = data / "backup"
    backup.mkdir(parents=True, exist_ok=True, mode=0o700)
    for original in (config, path):
        if original.exists() and not (backup / original.name).exists():
            write(backup / original.name, original.read_bytes())
    write(router, (repo / "linux/steam-launch").read_bytes(), 0o755)
    art = repo / ".github/branding"
    shutil.copyfile(art / "anno-1503-plus.png", data / "icon.png")
    for suffix, image in [
        ("", art / "social.png"),
        ("p", art / "anno-1503-plus.png"),
        ("_hero", repo / "website/public/original/harbour.png"),
        ("_logo", art / "anno-1503-plus.png"),
    ]:
        target = grid / f"{appid}{suffix}.png"
        if not target.exists():
            shutil.copyfile(image, target)
    write(path, shortcuts)
    write(config, options)
    gameid = (appid << 32) | 0x02000000
    apps = home / ".local/share/applications"
    apps.mkdir(parents=True, exist_ok=True)
    write(
        apps / "anno-1503-plus.desktop",
        f"""[Desktop Entry]
Name={name}
Exec=steam steam://rungameid/{gameid}
Icon={data}/icon.png
Terminal=false
Type=Application
Categories=Game;
""".encode(),
        0o755,
    )
    print(f"Added {name} via steam://rungameid/{gameid}")


if __name__ == "__main__":
    main()
