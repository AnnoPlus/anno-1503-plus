"""Bundle only our tools, the MIT adapter, documentation and licenses."""
import hashlib
import json
import pathlib
import tomllib
import zipfile

root = pathlib.Path(__file__).resolve().parents[1]
dist = root / "dist"
assets = ["PlusLan.dll", "PlusPair.exe"]
pins = (root / "native/payload.sha256").read_text().split()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if [digest(dist / name) for name in assets] != pins:
    raise SystemExit("Payload mismatched. Rebuild the launchers with native/build.sh.")

if digest(dist / "Plus.patch") != json.loads((root / "native/profile.json").read_text())["digest"]:
    raise SystemExit("Rebuild the Plus delta and launchers together.")

registry = pathlib.Path.home() / ".cargo/registry/src"
licenses = []
for dep in tomllib.loads((root / "Cargo.lock").read_text())["package"]:
    if "source" not in dep or dep["name"] == "r-efi":  # UEFI-only target
        continue
    folder = dep["name"] + "-" + dep["version"]
    sources = list(registry.glob("*/" + folder))
    if not sources:
        raise SystemExit("Missing Cargo source for " + folder)
    notices = sorted(f for f in sources[0].iterdir() if f.name.lower().startswith("license"))
    if not notices:
        raise SystemExit("Missing license for " + folder)
    for notice in notices:
        licenses.extend([folder + " / " + notice.name, notice.read_text()])
checks = []
for system in ("Windows", "Linux"):
    windows = system == "Windows"
    output = dist / f"Anno-1503-Plus-{system}-x64.zip"
    tool = "anno-1503-plus" + (".exe" if windows else "")
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for name in [tool, *assets, "Plus.patch"]:
            z.write(dist / name, name)
        for doc in ["README.md", "LICENSE", "SECURITY.md"]:
            z.write(root / doc, doc)
        for doc in sorted((root / "docs").glob("*.md")):
            z.write(doc, "docs/" + doc.name)
        z.writestr("Rust-dependencies.txt", "\n\n".join(licenses))
        if windows:
            for label, action in [("Install Plus", "setup"), ("Restore", "uninstall")]:
                script = ['@echo off', 'cd /d "%~dp0"', f'{tool} {action}']
                if action == "setup":
                    script += ['if not errorlevel 1 start "" "steam://rungameid/2820110"']
                script += ["if errorlevel 1 pause", ""]
                z.writestr(label + ".cmd", "\r\n".join(script))
        else:
            script = zipfile.ZipInfo("install.sh")
            script.external_attr = 0o100755 << 16
            z.writestr(script, '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n./anno-1503-plus setup\nexec ./anno-1503-plus play\n')
    with zipfile.ZipFile(output) as z:
        # Remap panic paths and strip local build symbols before publishing.
        home = str(pathlib.Path.home()).encode()
        for name in z.namelist():
            data = z.read(name)
            if home in data or home.replace(b"/", b"_") in data:
                raise SystemExit("Local home directory exposed in " + name)
        if z.testzip():
            raise SystemExit("Damaged archive")
    checks.append(digest(output) + "  " + output.name + "\n")
(dist / "SHA256SUMS").write_text("".join(checks))
