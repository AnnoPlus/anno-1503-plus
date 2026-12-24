# Phase 6 · Storage and shipping

## Set up a supply run

1. In a warehouse or main market building click the coin beside the market figures at the bottom. The **Domestic supplies** row opens on tools. Choose a product with the two arrows.
2. Use **Keep** at the source, **Fill** at the destination and **Make** for the workshop limit. The left and right sides decrease or increase a value. Click a heading to clear it. Zero leaves that operation unrestricted. Each town can retain rules for 26 products.
3. On the ship, use **Automatic Trading Routes** to load at the first port and unload at the second. Set the largest amount to carry and activate the route with the anchor.

An island with 45 t of tools and **Keep 25** can release 20 t. A second island with 25 t and **Fill 35** accepts 10 t. The ship keeps 10 t. Each hold checks the actual stock again. Partial tonnes stay ashore. Manual transfers remain available. The private limits are independent of public buy and sell offers.

**Make** pauses new input requests at single-output workshops when the town has enough finished goods. Workers already out finish their trips. Goods in the workshop can still be processed, so the final total may exceed the limit. The rule does not recall workers or block residential purchases.

Click the product picture to compare stock, available load and landing room. The captions on this page include the [departure order](phase-7.md#departures). Click the product again to edit limits. **Town accounts** shows the retail rate, upkeep and difference per minute. This is an operating estimate. Choose **Trade and building** to see separate import and export rates and the cumulative construction gold paid for building placement on this island. Older saves start the construction counter at zero. It stops at 16,777,215 gold. The next four pages show [town supplies, prosperity, victory](phase-8.md) and mineral prospects. Choose **Market sales** to return.

The cargo page shows **Room** in whole tonnes. Each automatic delivery uses the smaller of the remaining physical space and any Fill target. The order itself stays intact. The stock heading changes when there is a constraint. **Full** means less than one tonne of physical room, **Held** means the reserve protects the stock, **Limit** is a production cap and **Filled** indicates the import target. **Funds** means the town cannot afford one tonne at its bid. **Road** flags a product waiting without a nearby road. **Pickup** flags at least four tonnes waiting with a road nearby. This is a local check and cannot prove an unbroken path all the way to a cart.

The mineral page samples nine columns and three rows, five tiles apart, around the selected hall. Hover an icon for world coordinates. Clay and stone use the same test as placement. Terrain, roads and building space still matter.

## Keep food longer

The first 2 t of each of the [19 perishable goods](phase-3.md#storage-and-preservation) remain safe in town. Each market building protects an additional amount **per eligible product**. Protected food has one quarter of normal exposure before rounding, climate and salt. Excess food ages at the ordinary rate.

| Upgrade | Main market building | Harbour warehouse |
| --- | ---: | ---: |
| I | 2 t | 2 t |
| II | 6 t | 6 t |
| III | 12 t | 12 t |

Main markets protect potatoes, carrots, onions, cabbage, apples, pears, bread, pastries and dried fruit. Warehouse cellars protect fish, game, beef, poultry, eggs, milk, cheese, smoked meat, salted fish and spiced meat. Buildings in the same town add their protection. An upgrade replaces the previous tier. The build tooltips show the amount. The market's red cross forecasts losses with the same calculation used by the simulation.

No extra stock is created. Grain and flour already keep indefinitely. Smoked meat, dried fruit and salted fish now keep longer in town. Salt in storage can slow raw fish losses, but it does not turn fresh fish into a saleable preserved product.

## At sea

Each moving ship checks its holds every 16.384 simulation seconds. The loss is always a whole tonne or a multiple of one. A deterministic schedule spreads the rounding across time, products and holds. Departure time and hold position therefore matter, especially for small shipments. A short voyage can lose a tonne. The game stores the remaining cargo in the ordinary hold record. There is no separate freshness timer to reset on reload.

For a sense of the difference, the test voyage below started with 24 t in each hold and lasted about eleven simulation minutes. It used the same departure time for all three simulation step sizes.

| Cargo | On arrival |
| --- | ---: |
| Milk | 10 t |
| Fish | 12 t |
| Salted fish | 23 t |
| Clay | 24 t |

Stopped ships and carts are exempt. Salt elsewhere aboard does not preserve fish. Process it ashore before a long trip.

## Prices

When selecting a good for a new warehouse order, the suggested price ranges from 15% above the game's base at empty stock to 15% below at full stock. Recent household purchases add five percentage points. Two local producers of that good subtract five. The total adjustment stays within 15% and rounds toward the base in whole coins. Both buy and sell suggestions use this rule. The player can still change the gold slider.

Existing player orders keep their confirmed prices. Retail stand prices are unchanged. No extra save bytes or separate settings are required. Use the same build on all LAN machines.

## Rival logistics

Rivals use the same physical warehouses, ship holds, order quantities and whole-tonne trade commands as players. These decisions run for rival seats 1 to 3. The four human seats keep their manual control.

- **Food.** Protect 4 t plus twice the last complete cycle of staple sales. Fish, potatoes, game, bread and beef count together. A town with potatoes to spare can sell more fish. Food still on a ship does not count. A visiting merchant can only sell staples up to this reserve plus 4 t.
- **Construction.** Keep at least 24 t of bricks and 16 t each of wood and tools. Protect 4 t each of cut stone, nails, grain, salt and iron and 2 t each of glass, barrels, books and spirits. A higher posted reserve wins.
- **Purchases.** Recheck the treasury at arrival. A food emergency may use half the gold above 500. Other orders leave at least 1,000 gold. Wood, bricks, salt and tools may each use a quarter of the remaining money per transaction. Other orders use an eighth. The previous ceilings for tools and iron still apply. A town with under 2 t of salt and at least 1,500 gold will raise a low salt bid to 43 gold.
- **Sales.** Use one available listing to compare 45 products. Rank surplus by available tonnes and forecast spoilage. Require 6 t above the standard offer reserve before opening a sale. Keep a current listing until less than 2 t remain above the reserve or a stronger candidate replaces it. At three quarters of capacity, lower its asking price by 10% rounded down to whole coins. Release a stale listing only if the product, price and target still match.
- **Taverns.** If the town has under a tonne of drinks and every tavern is empty, the rival can request spirits on alternate planning passes. This applies even when potato farms are standing. Food emergencies still take precedence.
- **Workshops.** The sawmill, charcoal burner, cooper and nail maker stop requesting new loads when town stocks reach 24 t of planks, 20 t of charcoal, 12 t of barrels or 14 t of nails respectively. Earlier pauses protect timber for building, iron for tools and nails for construction. Dairies and fish curing wait below 2 t of salt. Smokehouses and drying sheds wait below 8 t of wood. Existing workers continue their trips and loaded inputs can finish processing.
- **Ships.** Existing automatic routes use the port targets and additional rival reserves. Foreign shipments still require a merchant or trading partner, cargo, docking rights and payment. The new rules do not assign ships to new routes or found colonies.

The [live route test](validation.md#two-island-trading-24-december-2026) covers the player controls. See the [rival comparison](economy.md#rival-logistics-24-december-2026) for the automated ports.
