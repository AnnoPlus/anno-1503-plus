# Security

## Report privately

Use [Report a vulnerability](https://github.com/AnnoPlus/anno-1503-plus/security/advisories/new). If private reporting is unavailable, contact a project moderator privately through [Discord](https://discord.gg/xpNZ7CXT8X) to arrange a private handoff. Keep exploit details out of public issues and chat.

Include the affected release, Steam build, OS and Proton version, what you observed, and the smallest safe reproduction. Remove addresses, account names, tokens and local paths from attachments. Send saves only when requested over a private channel.

## Before installing

Download the ZIP for your platform and `SHA256SUMS` from the same [project release](https://github.com/AnnoPlus/anno-1503-plus/releases). Verify before extracting or running any executable. Compare the entire hash with the entry for that filename.

Windows PowerShell

```powershell
Get-FileHash -Algorithm SHA256 .\Anno-1503-Plus-Windows-x64.zip
Get-Content .\SHA256SUMS
```

Linux

```sh
sha256sum --check --ignore-missing SHA256SUMS
```

Require an OK result for your archive. A matching checksum checks file integrity. Confirm the publisher and release URL separately. Stop if anything differs. Back up your saves and retain the original uninstaller.

## LAN

Use trusted private networks only. Limit TCP and UDP 51503 and UDP 41503–41504 to the private subnet during play. Avoid public port forwarding. Keep the firewall enabled and remove temporary rules after the session. All peers should use the same verified release.
