# Maintainer release checks

## Before the first public push

1. Confirm ownership of AnnoPlus and create an empty anno-1503-plus repository. Check the initial commit has no parents, uses a GitHub noreply address and contains only reviewed project files. Leave the old private repository intact.
2. Verify provenance of all native sources and art. Remove legacy notices only after replacing all derived work. Build from a fresh checkout with no previous dependencies, caches or payloads. Validate all stock file hashes and the generated patch manifest.
3. Enable private security reports, Discussions and GitHub Pages with the Actions source. Set `HANDBOOK_PAGES_BRANCH=main` after the handbook passes under `/anno-1503-plus/`. Verify the live link. Use the avatar and social card in [.github/branding](../.github/branding).
4. Set the repository topics to anno-1503, anno, mod, rust, c, astro and city-builder. Create Announcements, Gameplay & Strategy, Multiplayer / LAN and Development discussions.

## Every milestone

Run the [portable checks](../CONTRIBUTING.md) and build the native payload and both installers together on the maintainer machine. Test a new installation, launch, new world, saving, reloading and restoring a stock copy. Verify hashes after restore. Run the installed farm, cargo, AI and UI checks. Record human player count, separate PCs, AI ranks, match duration and any desyncs. Report all missing coverage.

From the repository root, run `python3 native/package.py`. Check the following files in `dist/` and verify `sha256sum -c SHA256SUMS` from there.

- Anno-1503-Plus-Windows-x64.zip
- Anno-1503-Plus-Linux-x64.zip
- SHA256SUMS

Inspect the ZIP contents and license notices. Install and restore the packaged copies before uploading to a draft GitHub release. Compare the downloadable assets with local hashes and name the tested Steam build. Update the handbook version notice once the release matches the guide. Publish, verify the release links, then announce it.

## Community channels

Create #announcements with maintainer-only posting, #getting-started, #support-and-bugs, #multiplayer-lfg, #economy-and-balance, #screenshots and #development. Pin installation and checksum instructions. Configure a Discord webhook in #announcements and use its GitHub-compatible endpoint in GitHub repository webhook settings with JSON payloads and only release events. Treat the URL as a secret. Test delivery and check for duplicate posts before announcing.

Draft announcement for the first verified build

> Anno 1503 Plus is ready for playtesting on English Steam build 13895867. [Download the release and checksums](https://github.com/AnnoPlus/anno-1503-plus/releases) and read the testing notes before playing. Start a fresh world and use the same build on all PCs. Tell us where your town first struggled in #economy-and-balance.
