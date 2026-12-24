# Contributing to Anno 1503 Plus

Join [Discord](https://discord.gg/xpNZ7CXT8X) or open an issue before a major change so others can share test cases. Read our [code of conduct](CODE_OF_CONDUCT.md). Report vulnerabilities [privately](SECURITY.md).

## Pick a starting point

- **Playtesting** — Describe one reproducible issue. Include version, rank, map settings, the last working action and whether it happens after a reload. Keep a separate save before an experiment.
- **Balance** — Compare towns over the same number of game minutes. Record population, stock, deliveries, cash flow, trade and upkeep. Explain which choice felt trivial or impossible.
- **Handbook** — Start in [website](website/README.md). Edit the rule or guide source. Run the sync test and preview your changes with the repository URL prefix.
- **Rust** — The installer, generator and LAN pairing worker live in `src/`. Keep generation deterministic and handle failed installs and disconnected peers.
- **C and game formats** — Use the portable economy fixture first. Validate stock inputs and check assumptions before modifying game data. For game-specific work, document the build number, test scenario and recovery steps.
- **Art** — See [the source sheets](native/art/README.md). Supply original artwork and provenance. Test all zooms and rotations, and inspect the controls with [the UI workshop](docs/ui-preview.md).

## Checks without Steam

Use Linux x86-64, a stable Rust toolchain with rustfmt and Clippy, Python 3.11+, GNU binutils and a C11 compiler.

```sh
cargo fmt --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
python3 native/test_ai.py
cc -std=c11 -O2 -fno-strict-aliasing native/test_household.c -o target/test_household
target/test_household
```

You can work on the handbook, original art, Rust tools and portable game logic without the Steam build. CI runs the portable checks. A successful CI run alone cannot validate a release.

## Pull requests

Keep one behavior change per PR. Explain how to reproduce it, list tests and untested cases, and document changes to saves, gameplay and multiplayer compatibility. Update the handbook sources in the same PR. Contribute your original code and artwork under [MIT](LICENSE). Keep commercial game data, generated patches, private logs, saves and credentials out of Git.

## Local builds and releases

A complete installer requires a licensed English Steam build 13895867. Do not mix the previous installer, DLLs, manifest or patch with this tree. Maintainers build on Linux with MinGW-w64, uv, the Rust Windows GNU target and a separate stock copy. They generate the delta locally. GitHub Actions never needs game files.

Install Rust, uv and the x86-64 MinGW-w64 compiler. Supply a stock game directory and keep it separate from the installation used for playtests.

```sh
rustup target add x86_64-pc-windows-gnu
cargo fetch --locked
native/build.sh "$ANNO1503_STOCK"
ANNO1503_DIR="$ANNO1503_STOCK" cargo test --release --locked stage_local_build -- --ignored
python3 native/package.py
(cd dist && sha256sum -c SHA256SUMS)
```

The build verifies stock files and checks the resulting game files against `native/profile.json`. Set `PLUS_UPDATE_PROFILE=1` only when intentionally changing the patch. Review all manifest changes before committing. Different toolchains can change the pairing worker hash. Keep each release together. For installed tests, set `ANNO1503_DIR` to a separate Plus copy and run `./lab check`.

See [release checks](docs/releasing.md) for verification and publication. Use [the test lab](docs/lab.md) to compare simulated and installed behavior.
