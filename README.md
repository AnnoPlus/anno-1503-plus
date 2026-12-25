![Anno 1503 Plus — Build a town. Feed an empire.](.github/branding/social.png)

# Anno 1503 Plus

Build a settlement where every meal has a supply chain. Grow crops, keep livestock, trade between islands and supply market stands within walking distance of your homes. Design a custom world, compete with computer opponents or plan a LAN game with friends.

[Download v0.1.0-beta.2](https://github.com/AnnoPlus/anno-1503-plus/releases/tag/v0.1.0-beta.2) · [Player handbook](https://annoplus.github.io/anno-1503-plus/) · [Roadmap](docs/roadmap.md) · [Join Discord](https://discord.gg/xpNZ7CXT8X)

**Single-player beta.** LAN is experimental. Local tests reached multiplayer scenario selection. Starting a match, keeping separate PCs synchronized, full progression and long AI sessions still need testing.

- **Farming and industry.** Connect orchards, dairies and kitchens to stocked stalls. Compare inputs, outputs and production times in the original sidebar.
- **Growing towns.** Give residents a varied diet, stock building materials and choose which houses to upgrade.
- **Trade and exploration.** Design island layouts and plan trade routes around fertility, cargo space and spoilage.
- **Multiplayer.** Host and join from the game menu. Use the same build on all PCs.

Anno 1503 Plus is an unofficial, non-commercial fan project unaffiliated with Ubisoft or Related Designs. Each player needs a licensed **Anno 1503 History Edition** installation, English Steam build **13895867** (app 2820110). Start a new game and keep saves from different versions separate.

## Install

**Upgrading from beta 1?** Close Anno and restore the original game from your extracted beta 1 folder first. Run **Restore.cmd** on Windows or `./anno-1503-plus uninstall` on Linux. Keep your saves, extract beta 2 to its own folder and start a fresh world. The new building sizes and production rules can break old towns. Use the same version on every PC.

1. Each player needs a licensed installation and their own Steam and Ubisoft sessions. Start the unmodified game once, select English and quit. Avoid combining this release with other mods.
2. Extract the Plus archive for your release outside the game folder. Keep all files together. Use the same release on every PC.
3. On Windows run **Install Plus.cmd**. On Linux with Steam and Proton run `sh install.sh`. Both install all Plus features and request a normal Steam launch.
4. For subsequent games, start Anno in Steam. No editor or separate lobby is required.

The release contains tools and patch instructions. Each PC generates the game content from its own installation. To override Steam library detection, set `ANNO1503_DIR` to the directory containing `Anno1503.exe`.

**[Fleet supply](docs/phase-7.md)** adds naval provisions, iron and charcoal ammunition, material costs for repairs and departure orders for automatic traders.

For a Linux source build, the [separate Steam entries](https://github.com/AnnoPlus/anno-1503-plus/blob/main/linux/README.md) keep History Edition and Plus in different folders. The downloadable installers patch one installation in place. In either setup the Plus economy applies to every new game launched with Plus. Presets determine the world and starting conditions. Keep separate profiles and saves for the two editions.

## Set up a custom world

Open **Multiplayer → Custom → World settings**. Click the top two wooden buttons to change values. Use the third to advance and **Back** to revisit a page. The same pages configure solo and LAN worlds. Menu selections reset on exit. The last generated world stays on disk.

| Page | Top button | Second button |
| --- | --- | --- |
| Map | Click to roll a seed, or type digits on this page. Backspace removes a digit. | 16, 24 or 32 islands |
| Layout | Even spread, Archipelago, Open sea or Classic Plus | Mixed, Cool or Warm climates. Classic Plus uses fixed climates |
| Rivals | 0–3 computer rivals | Standard, Hard or Admiral |
| Supplies | 15,000, 30,000 or 50,000 gold | Rich (50 t), Regional (25 t) or Scarce (10 t) |
| Events | All disasters, fire and plague, or none | One ship or Armed escort |
| Sea | Pirates on or off | Free trader on or off |
| LAN | Auto players or exactly 2, 3 or 4 humans | Use settings or Use last world |
| Solo | Create solo | Recall solo |

**Solo** — choose **Create solo** and wait for **Solo ready**. Choose **Done** and return to **Singleplayer → New game → Plus - Custom**. Open **Mission** for the seed, island distribution and starting rules. **Recall solo** restores the last published recipe for editing. This slot and the LAN slot have separate files.

**LAN** — choose **Done → Host LAN**. Guests just choose **Join LAN**. Their own settings are ignored when joining. After pairing, select **New game → Plus - Custom**. Scroll down one row if needed. Check **Mission** for the seed and settings. The three named presets remain independent.

Even spread favors distant islands, Archipelago groups islands near the four human starting areas and Open sea keeps the middle free. Each new layout uses six climates. Cool and Warm change the proportion of additional islands. Starting islands are northern, have a similar amount of land and support grain, iron and salt. Gold, gems and marble are available elsewhere. These are starting opportunities. Players still choose where to settle. Classic Plus reproduces the P1 generator used in Alpha 2 and the three presets.

The host transmits nine numbers and the scenario checksum. Each PC reads its own local game content, generates a 1024 × 1024 world, checks the digest and acknowledges the result. A mismatch stops the connection. A full room can replace the custom slot before the match starts. Cancelling while waiting for players keeps the previous slot. Keep your seed and settings. Keep the same build for older saves.

## Host a LAN party

**Experimental in this beta.** The steps below describe the intended flow. A test host reached scenario selection. A local simulated guest could not verify the transition to a playable match.

Use one trusted private IPv4 network and one host. Everyone should install the same set of multiplayer worlds, including any extra scenarios installed via the optional editor. The shared custom slot is checked separately. Pairing compares the native mod, key game libraries, multiplayer scenario files and Plus islands. A matching fingerprint checks compatibility. Anyone on the LAN with the same files can join.

1. Open **Multiplayer → Custom**. One player chooses **Host LAN**. The others choose **Join LAN** around the same time. Keep that screen open. The selected button shows the search status.
2. Auto waits up to 110 seconds for the first guest and then about 10 seconds for others. A fixed room waits up to 110 seconds for the requested number, including the host. A missing player stops a fixed room from starting. **Stop search** cancels. Pairing stops automatically before entering the game.
3. The host confirms the session name, chooses **New game** and selects a Plus scenario. **Mission** shows its settings on the original parchment.
4. Join the host's session in Anno. Wait for every human to appear, choose different flags, then start. The host is Admiral. Plus assigns Merchant, Navigator and Explorer by sorting persistent random guest IDs. With the same host and guest installations, arrival order does not change those names. Each guest keeps its own ID in `PlusBackups/lan-seat`. Do not copy this file to another PC. Computer rivals are part of the selected scenario.

| World | Islands | Computer rivals | Gold per human | Food per ship | Disasters |
| --- | ---: | --- | ---: | --- | --- |
| Plus - Safe Haven | 16 | None | 50,000 | 50 t, abundant grain | Off |
| Plus - Trade Winds | 24 | 2 hard | 30,000 | 25 t, regional grain | Fire and plague |
| Plus - Iron Tide | 32 | 3 hard with bonuses | 15,000 | 10 t, scarce grain | All |

Iron Tide gives each AI 20,000 extra gold, 50 t of food and 100 t of tools. These are Anno's original computer opponents. Food settings affect starting cargo and where grain grows. All home islands support grain. LAN starting cargo uses fish. The same household rules apply to every Plus world.

On the **Mission** parchment for Even spread, Archipelago and Open sea, a six-by-six chart shows the sectors, island sizes and potential human starts. The anchor symbol marks a possible start. Northern starting islands have grain, iron and salt. Prairie cotton, jungle cane and silk, and steppe spices reward expansion and trade. Click the warehouse coin, then **Town accounts → Trade and building → Town supplies → Prosperity → Victory → Mineral survey** to check local clay and stone. The coin in the middle of the survey represents the selected hall.

### Testing a saved game

Use a named manual multiplayer save on all PCs. Keep the same host, guest installations, profiles, release and world settings. After relaunching, set the same human count. **Use last world** reads the latest custom scenario on this PC. It does not load a save or keep a history of generated maps. If the slot has changed, re-enter the original settings instead. Pair again and select **Load game** in Anno. Check the names and flags before starting. This procedure is awaiting verification on separate computers. Keep original saves.

### If discovery fails

- Check `PlusLAN.log` in the game directory for the latest worker status. Cancelling may leave the last status there.
- Use the primary network adapter and avoid guest Wi-Fi with client isolation. Allow inbound **TCP 51503**, **UDP 51503** and **UDP 41503–41504** only from the trusted local subnet. The installer leaves firewall settings alone. No router port forwarding is required.
- Confirm identical releases and world packs. Remove extra custom scenarios on the PC that has them, or share their codes with everyone. If a guest drops out, restart the room.
- A virtual interface can cause Proton to report a different source address. The host checks its UDP route before opening the native session. A failed check cancels pairing.
- There is no account-free launcher. LAN discovery uses the local network. Steam and Ubisoft may still need Internet access.

## Optional world authoring

With the game closed, run `anno-1503-plus.exe ui` on Windows or `./anno-1503-plus ui` on Linux. This opens a local browser editor only on request. Choose a seed, layout, climate mix, 16, 24 or 32 islands, up to three computer players, difficulty, gold, food and disasters. Copy the world code and use **Import code → Install world** on the other PCs. Keep the codes with your saves. The editor exits after an hour of inactivity or Ctrl+C. **My worlds → Solo** and **My worlds → LAN** show the two installed custom charts without changing them. Resources are hidden by default. Choose **Show resources** and move over land to inspect grain, minerals and possible clay or rock sites. The game still checks terrain and access when placing a building. The shipping selector supports pirates, the trader and an escort. Recipes with these changes use P3 codes.

## Follow a test economy

On Linux with Steam and Proton, start a fresh single-player Plus game, then run `./launch economy` in this repository. Stop recording with Ctrl+C. Run `./launch report` to generate an offline, interactive [town report](docs/economy.md). It opens no game panels and changes no saves.

## Restore or update

Close the game. Use **Restore.cmd** or `./anno-1503-plus uninstall` from the release that installed the mod before upgrading. This restores all modified files, removes the matching LAN tools and removes the six verified presets and the custom slot. Remove individually authored worlds through **My worlds** or `remove CODE`. Saves are left in place.

The installer checks file hashes, backs up the original modules, text, interface, building and household data and the scenario index under `PlusBackups`, and lets Anno rebuild the index. Retain the backups. If it reports an unfamiliar file, preserve a copy and check your game version and other mods. Steam's file verification can restore stock files. It may leave added mod files behind.

## Start a single-player game

Choose **Singleplayer → New game**. Scroll down to the four Plus entries under **Continuous games/Add-on**. Select **Mission** to read the settings. Use **OK**, then click a flag. New features are built in. There is no list of modules to switch on.

| World | Islands | Computer rivals | Gold | Starting food |
| --- | ---: | --- | ---: | ---: |
| Plus - First Harvest | 16 | None | 50,000 | 50 t fish |
| Plus - Spice Coast | 24 | 2 Hard | 30,000 | 25 t potatoes |
| Plus - Custom, first launch | 24 | 2 Hard | 30,000 | 25 t fish and an armed escort |
| Plus - North Wind | 32 | 3 Admiral | 15,000 | 10 t fish |

Build a warehouse on the coast. Move the ship next to it and transfer its cargo using **Load/unload ship**. For [all sixteen additional products](docs/phase-3.md#shipping-between-your-own-ports), scroll to the bottom of **Consumer goods**. Place the right food stand within walking distance of your homes. Select a house to see satisfaction by item. Click the upgrade button at the bottom right to advance a house when it is ready. Select a main market building to upgrade it in place. See [manual upgrades and island fertility](docs/phase-3.md#manual-upgrades). On Spice Coast, potatoes feed pioneers. Add a fishing hut or hunting lodge for protein and a vegetable farm for a third food.

The food plate beside a house portrait shows how much of the ration is covered. Click the plate or the segmented variety bar to see [which foods count toward promotion](docs/phase-3.md#shopping-and-advancement). Gold outlines mark choices for missing groups. Upgrade costs stay beside the button at the bottom.

A shopper has to buy each extra food at an open counter and bring it home. Under **Public buildings**, start with the Greengrocer for potatoes or the Butcher & fishmonger for fish. Find the Dairy stall, Baker's stall and [larger markets](docs/phase-3.md#food-stands-and-retail-prices) in **Squares, Streets**. Each product has its own switch and price per tonne. Market halls show the fastest sales and projected losses in minutes per tonne.

**[Storage and shipping](docs/phase-6.md)** give market buildings extra protection for produce and harbour warehouses cellars for animal foods. Fresh food spoils during voyages. Choose preserved cargo for long trips. Use the warehouse coin to set private loading reserves, delivery targets and workshop limits. Public offers are independent. Local supply and demand affect the suggested opening price. [Rival ports](docs/phase-6.md#rival-logistics) protect food and construction stocks, check cash at delivery and offer surplus goods before they spoil.

Use **Automatic Trading Routes** on a ship or **Buy goods** and **Sell goods** at a warehouse. The [trade picker](docs/phase-3.md#automatic-routes-and-foreign-trade) groups onions through poultry, straw, planks, barrels, nails and paper under raw materials. Tallow, prepared foods, beer, rum, candles and books appear under consumer goods. The construction page adds clay, quarried stone, cut stone, sand, glass and furniture. New solo and LAN worlds include the Venetian free trader. A ship can buy and sell these products when its route, cargo and prices allow it. [Spice Coast testing](docs/economy.md#venetian-trade) confirmed paid tool deliveries and cloth exports in single player. Older world codes still reproduce the original scenario, including the absence of the trader. Start a newly generated world for the new trading opportunities.

**[Industry](docs/phase-5.md)** starts with a sawmill at 50 settlers. In **Workshops**, turn wood into planks, then use planks and nails at the cooper from 120 settlers. Beer, rum, smoked meat and salted fish use barrels. Candle makers process tallow and hemp. Shipyards need deck planks and nails. Printing presses use paper, charcoal and binding cloth. In **Pits, Mines**, the charcoal burner unlocks at 80 settlers and the large ore smelter at 240 settlers. Keep the wood-fired smelter for early tools. A burner can supply one large smelter or two swordsmiths. Swords now need both charcoal and iron.

**[Construction](docs/phase-5.md#52-construction)** starts at 50 settlers. Look in **Pits, Mines** for all six buildings. Keep sand for the glassworks and process quarried stone at the masonry yard. Click a plan to see materials, purchase price and recurring costs below its portrait. Allow extra planks for schools, larger markets and ships. Churches require glass and cut stone. The top two house upgrades also require furniture. **Start a fresh world for this build.** Worlds from before 5.2 use a different town data layout.

**[Rival progression](docs/phase-5.md#53-rival-progression)** connects industry to the first citizen upgrades. Rivals can reserve bricks, build a church, supply vegetables and preserved food, and grow or import spices and tobacco goods. The [live results](docs/economy.md#phase-53-industrial-supply) distinguish deliveries from stock on hand.

**Agriculture** connects harvesting, brewing and livestock. Grain farms supply straw for chicken, milk and cattle farms. Cattle farms can also use surplus grain. The brewery consumes grain, hops and barrels. Taverns serve potato spirits, beer and rum from separate local stocks. The wine stand still sells wine. See [production rates and tavern supply](docs/phase-3.md#planning-a-chain).

**Farming** starts with potato fields, hunting and fishing. A separate distillery turns harvested potatoes into spirits. In **Farms, Plantations**, 30 pioneers unlock vegetables, 80 unlock orchards and grain, and 125 unlock chicken and milk farms. Select the vegetable farm or orchard and click **Build fields** to fill nearby open land. For individual plots, use the button immediately to the right of the farm in the build menu. Place the chicken farm within reach of a grain farm. The chicken farmer collects grain and warehouse carts collect eggs and poultry by road. Previously built coops gain their worker when the town loads. At 25 settlers, open **Workshops** for the dairy, smokehouse, fish salter, fruit dryer, spice kitchen and pastry shop. Connect producers to a nearby warehouse by road. Each product waits in its own local bin for collection. Supply milk and salt to make tradable cheese. Open **Consumer goods** at a marketplace or warehouse for stock levels. The rows below wine contain onions through rum. See [production chains](docs/phase-3.md#farms-and-processors) for stock categories and household requirements.

**Building controls** use `,` for left and `.` for right before placement. The gold arrows beside the preview do the same thing. Hold Ctrl for automatic street alignment. Operating costs are quoted in gold per minute at normal speed (F5). Hover over the cost for the unit.

**Planning production** uses [time per tonne at full efficiency](docs/phase-3.md#planning-a-chain). Follow the arrows from ingredients to products. Each hourglass shows minutes and seconds. The number on each icon counts whole tonnes in that building. The orange strip shows progress towards the next tonne. A grain farm producing one tonne every 30 seconds can supply four coops, each consuming one tonne every two minutes. Two animated hens walk and peck around each coop.

## Join the project

Read the [contribution guide](CONTRIBUTING.md) to work on the handbook, game rules, tools or artwork. See the [security policy](SECURITY.md) for private reporting and download checks.

## License and artwork

The [MIT license](LICENSE) covers the original Plus code, documentation and art, including our logos and the original AI-generated sheets and illustrations in [native/art](native/art/README.md) and [the handbook](website/README.md), to the extent we hold rights. Keep the copyright and permission notice when reusing them. Game files, trademarks, extracted sprites, screenshots, fonts and other third-party material stay with their respective owners and licenses.
