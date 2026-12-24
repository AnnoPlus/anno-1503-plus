#!/usr/bin/env bash
# Run from the repository root with the MinGW-w64 compiler on PATH.
set -euo pipefail
: "${1:?Supply the stock English Steam game folder}"
uv run --no-project --with pillow==12.2.0 --with pefile --with capstone --with bsdiff4==1.4.4 --with ziglang==0.16.0 \
  python -c 'import pathlib,runpy,sys,ziglang
sys.path.insert(0,"native")
sys.argv.append(str(pathlib.Path(ziglang.__file__).parent / "zig"))
runpy.run_path("native/prepare.py", run_name="__main__")' "$1"
# Avoid leaking local directories in panic locations. Suppress PE timestamps
# so builds made with the same toolchain can be compared byte for byte.
export RUSTFLAGS="${RUSTFLAGS:-} --remap-path-prefix=$HOME=/builder --remap-path-prefix=$PWD=/plus"
windows_build() {
  RUSTFLAGS="$RUSTFLAGS -C link-arg=-Wl,--no-insert-timestamp,--strip-all" \
    cargo build --locked --release --target x86_64-pc-windows-gnu --bin "$1"
}
windows_build plus-pair
cp target/x86_64-pc-windows-gnu/release/plus-pair.exe dist/PlusPair.exe
sha256sum dist/PlusLan.dll dist/PlusPair.exe | cut -d' ' -f1 | paste -sd ' ' >native/payload.sha256
windows_build anno-1503-plus
cargo build --locked --release --bin anno-1503-plus
cp target/x86_64-pc-windows-gnu/release/anno-1503-plus.exe dist/
# An economy recorder may still be using the previous CLI.
cp target/release/anno-1503-plus dist/.anno-1503-plus.new
mv -f dist/.anno-1503-plus.new dist/anno-1503-plus
