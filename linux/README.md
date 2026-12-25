# Two Steam entries on Linux

This source-build installer is for native Linux Steam, one local Steam profile and the default Steam library under `~/.local/share/Steam`. It was tested with Proton Experimental and English History Edition build 13895867. It needs Bash, GNU cp, procps, Python and uv. The downloadable installers patch one installation in place.

1. Restore the original game with the uninstaller that installed Plus, if necessary. Keep your saves and any custom world codes. Start the stock game once, choose English and exit Anno and Steam completely.
2. Follow the [native build instructions](../CONTRIBUTING.md) to create a matching set of tools and game changes in `dist/`.
3. From the project root run `uv run linux/steam-library.py`. Allow space for a second installation. The copy can share unchanged disk blocks on a filesystem that supports reflinks.
4. Restart Steam. Keep the **Anno 1503 Plus** shortcut set to run natively. Choose Proton on **Anno 1503 - History Edition**. Both entries launch the licensed Steam app through the same Steam and Ubisoft sessions.

**History Edition** has the original files, tutorials, missions, campaigns and continuous games. **Plus** has separate files, three preset worlds and a custom slot for each of solo and LAN. Every new Plus world uses the same Plus rules. The original interface still has a Tutorials heading and an empty Campaign page. Select **Singleplayer → New game**. Use separate player profiles for the two editions. They share the Proton save directory. Avoid Continue after switching.

Wait for Steam to show Play again before switching. Both entries use the same Steam app ID for playtime and presence. On quit, the launcher waits briefly for the Ubisoft client. If the same client is still open, it asks Wine to end only Anno's Proton session normally. If Steam still shows Running after Anno has closed, stop History Edition in Steam.

## What changes

The helper installs a Steam shortcut, artwork, a desktop launcher and a launch option for app 2820110. It keeps local configuration backups under `~/.local/share/anno-1503-plus/backup/`. These can contain private Steam information. Never share them. Existing custom launch options cause setup to stop. The original game files stay in place. The Plus copy stores the 55 verified stock scenarios in `PlusBackups/WorldTemplates` so world generation can still read templates. The test lab's Ore Monopoly fixture needs a separate full-catalogue test copy.

For LAN use identical builds and catalogues on every PC. The pairing worker changed to support archived templates. This build cannot pair with beta.1.

To undo the integration, remove the Plus non-Steam shortcut, clear only the Plus launch wrapper in History Edition's launch options, and remove `~/.local/share/applications/anno-1503-plus.desktop`. Move the separate `steamapps/common/Anno 1503 Plus` folder out of the library, keeping it for custom worlds or old saves. Leave History Edition and its Proton folder intact.
