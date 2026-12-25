# Anno 1503 Plus interface workshop

Run `./ui-preview --open --watch` in the repository. The browser opens the local report at `target/ui-preview/index.html`. Use the search box to find a panel, recipe, building ID or good. For example, search for **Straw** and switch between the chicken farm states or compare the pasture and supplied variants of cattle and milk farms. Point at a control for coordinates or click it to highlight both sizes. **Show bounds** outlines the controls and **Zoom** enlarges individual pixels. Download links preserve original capture bytes and export clean previews without debug outlines.

The report needs the English Plus installation, a C11 compiler available as `cc` and uv. Use `ANNO1503_DIR` or `--game` for another Plus installation. The compiler builds a local recorder in a temporary directory. It does not load Anno or write to the installation. Keep the report, screenshots and game assets out of source control and packages.

## Bottom bar

Choose **Edit bottom bar** or open `target/ui-preview/status.html` after generating the workshop. The editor reproduces the standard 1920 × 1080 layout across the 1675-pixel map area. The 245-pixel sidebar is separate. The default preview uses all ten construction materials and the seven-cell jungle row. Quantities are editable examples. Switch to **999 t · 99,999 residents** to check crowding, then compare **Try wider material spacing** with **Show current game layout**. Changes stay in browser storage. Reset restores the full sample.

At screen widths of 1600 pixels and above the game uses a longer stone background. The detail view marks the 1300-pixel redraw limit when **Show bounds** is on. Smaller screens retain the original background and tighter spacing. PNG downloads omit the guides. Export settings saves a JSON draft for review. The editor does not patch Anno.

For local map context, add `--bar-scene PATH.png` to the preview command. Capture the unobscured region at x=0, y=861, width=1675, height=219 on the game PC. Only the terrain above the bar and the empty stone filler to the right of the island cells are used. Without a capture the workshop renders a standalone bar. Keep all generated previews and screenshots private.

## Checking building footprints

Run `npm run dev:game -- --port 15806` from [the handbook](../website/README.md) and open [Building footprints](http://127.0.0.1:15806/footprints/). **Rotate all** turns the buildings and their tile outlines together. **Tile grid** fades the artwork to reveal the occupied tiles. Pause the animation for still comparisons. Each download matches the current angle and animation setting. **Original artwork** opens the full source sheets.

## Editing a house draft

Choose **Edit house layouts** in the workshop or open the generated `houses.html`. The two views share the same controls for each rank. Drag an icon, choose a control from the list, or use the arrow keys to nudge the selection. Shift moves five pixels. Switch between standard and compact sizes to check both. **Show original layout** compares the draft with the recorded coordinates. Overlap warnings cover the editable groups in the current pair.

The browser stores offsets and feedback locally. **Download layout and notes** exports a JSON file for review. Each preview also has a full-resolution PNG download. Review the affected ranks, agree on the design, then implement the approved changes and test them in Anno. Drafts never write to the game. Keep screenshots and generated HTML local.

To check the editor with Chromium installed, run the following command after generating the report.

```sh
uv run --no-project --with playwright python native/test_house_editor.py target/ui-preview/houses.html
```

## Reviewing production changes

Design new production layouts in the browser first. Review both sizes with Browser MCP, including the longest timer and any optional inputs. Check the original field shortcut on farms. Check the joined arrows on both sides of the portrait. Each input line must touch the bottom of its icon, with the amount beside the shaft. Each optional feed needs its own straight arrow and gold + even with an empty bin. Verify one clock below efficiency. After layout approval, switch between recipes in Anno and save a separate test checkpoint.

## Reviewing the settler house

Open **Residences** under Buildings for all five ranks at both sizes. Switch between a house and its **Food details** state. The recorder runs the same layout code as the installed game and checks that the original lists stay within the sidebar while hidden. **House food** compares three merchant views recorded by the same code. The middle example has a full ration and 11/12 variety. Apples, pears and dried fruit have gold outlines. Delivering any of the three supplies the missing fruit group. The ready example uses apples and assumes all other conditions are met.

The original plate and the bottom row both open food details. The upgrade button and material quantities remain in the same positions. Check the original population fields and both rows of services in the live game as the browser uses example values.

## Reviewing the split market design

Open **Food stands** in Buildings to compare the four counters side by side at standard or compact size. The next four states show each stand separately. The old six-slot panel remains under **Legacy food market** for comparisons with earlier screenshots.

The recorder reads the twenty products, locations and retail prices from [food_stands.h](../native/food_stands.h). Every good has one owner and a unique rate in gold per tonne. Salt goes to the produce stand. Stock counts are examples. A shopper buying 1/256 tonne of cheese at 112 gold per tonne contributes 112/256 gold and the town carries the fractional balance forward until it can pay a whole coin.

## Working from source

Use `./ui-preview --stock target/stock --watch --open` with a separate unmodified Steam game folder to regenerate goods and construction icons using the packaging code. A normal run reads those icons from the installed Plus game. The market, crop strip, rates, upgrade controls, LAN captions and Plus model sheets use current project sources in both modes. Model colours come from the installed archive.

* Editing [market.json](../native/market.json) updates the legacy six-slot layout and the source plate. The preview and patch use the same positions and reserve the upkeep border. Use `--config` to try a separate layout.
* Save a native header, Python generator, art sheet, capture or HTML template to refresh the report. The watcher reuses decoded textures and model frames for C layout changes. It preserves the selection, search, zoom and bounds. Stop with Ctrl+C. Omit `--watch` to produce a standalone offline HTML file. Use `--out` for a separate report.
* A failed layout or live comparison returns a nonzero exit code. Use `--strict` to fail on warnings too. The mine grid needs 19 sets of button textures. A warning on an older installation identifies the brewery and military button conflict. Click it to inspect the grid. The preview leaves installed files untouched.

## Coverage

| Area | Preview and checks |
| --- | --- |
| Food market and island fertility | Four specialist stands and a legacy reference, both atlas sizes, layout collisions, price frames, upkeep clearance, crop texture and spacing |
| Production and tavern | Every balanced recipe, both coop IDs with and without straw, planting shortcuts, extra goods, joined arrows, optional feed, whole tonnes, progress strips, shared clock, efficiency and upkeep |
| Homes and market halls | Every tier, extra food deliveries, sales, spoilage, sample need bars, ready and locked upgrades, costs, no button at the final tier, upgrade hit areas |
| Construction | Farm, workshop, mine, public building and Squares and Streets grids in normal, pressed and locked states, including clearance from demolition |
| Storage and shipping | Warehouse tabs, raw and consumer pickers, all transfer scroll positions, cargo holds, port orders, automatic routes, product prices and disabled goods |
| LAN and scenarios | Native selector captions, search and error states, limit values and installed Plus mission briefings on parchment |
| Map artwork | Plus buildings and field stages in four orientations at three zooms, animated coops, model depth and selected installed ship depth frames |

[ui_host.c](../native/ui_host.c) runs the production, upgrade and caption functions on example game data. [ui_catalog.py](../native/ui_catalog.py) assembles the recorded controls, native sprites and representative inventory layouts. The food stands, house controls and automatic routes use Anno’s bitmap fonts. Other panels use a substitute font. Examples include all house needs even if population thresholds would hide some. The salt and ore mine models 1203 and 1205 have controls only. Ship depth colours visualize signed sprite values. The actual water, terrain and building layers require a live game.

Verify dynamic text, availability, scrolling, clicks, placement, animations and simulation behavior in Anno after rebuilding. A comparison covers only the regions counted above the live panel. **Live reference** means visual inspection only. A preview of a lobby state does not test networking.

### Automatic routes

Open **Trade → Automatic routes** to compare the two load and two unload tabs. The example ship loads in Porto and unloads in Lisbon. The waypoint names, gold pointer, cargo quantities and slider positions illustrate the selected action. To check the native layout, select Load I on an empty route and supply `routes.png`. The comparison checks the four tabs and four empty slots. The layout tests also check that the cargo stays on its own plate below the waypoint list at both sidebar sizes.

## Comparing screenshots

At 1920 × 1080 capture the sidebar from x=1675, y=248 at 245 × 750 pixels. Keep the original PNG resolution. For the market, enable all products. For the fertility test keep the mouse over a discovered island and crop the bottom bar from x=0, y=1020 at 1000 × 60 pixels, including both new crops and any mineral bonus. Adjust crop origins for the display.

```sh
./ui-preview --open --captures target/ui-live \
  --sample target/review/first.png --compare target/review/restored.png \
  --bar target/review/first-crops.png
```

All four inputs are optional. Use `--sample` and `--compare` only with the legacy six-slot panel. The sample supplies just the original market building. The comparison independently checks the stone edge, goods, coins and upkeep border. Without a sample the market recess stays empty. The fertility test ignores the variable yield bars.

Place any of the following original PNGs in the directory supplied to `--captures`. Missing files leave the corresponding preview available without a live image.

| Files | View |
| --- | --- |
| `stand-meat.png`, `stand-produce.png`, `stand-dairy.png`, `stand-baker.png` | All products at each active stand with sales enabled |
| `production-825.png`, `tavern.png`, `home-0.png`, `hall-1.png` | Vegetable farm, tavern, locked pioneer house and first market hall |
| `farms.png`, `workshops.png`, `mines.png`, `public-buildings.png` | Construction grids |
| `inventory.png`, `inventory-consumer.png`, `picker.png`, `picker-consumer.png` | Raw materials and consumables in storage and trade |
| `ship-load.png`, `ship-bottom.png`, `ship.png`, `trade.png`, `routes.png` | First raw and last consumer transfer pages, holds, port orders and automatic routes |
| `world-0.png` through `world-6.png` | 910 × 565 selector crops from LAN through Players |

## Adding a Plus screen

Add a scene in the catalog alongside the feature. Use the actual layout function or product list, exercise its boundary states and test both sidebar sizes where applicable. Add named native captures for comparison when available. Run the regression tests against a local installation.

```sh
uv run --no-project --with pillow==12.2.0 --with capstone python native/test_ui_preview.py -v
```

The tests check coverage and inject broken layouts, hit areas, missing goods and mismatched captures into temporary fixtures. They do not touch game saves.
