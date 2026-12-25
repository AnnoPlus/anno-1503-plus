# Phase 6 · Storage and shipping

## Freight roads

Open **Squares, Streets**. Pave the shared stretch between your workshops and the market hall first. Carts and porters travel faster there, even on their return trips.

| Surface | How to build it | Freight speed | Upkeep |
| --- | --- | ---: | --- |
| Dirt road | Use the dirt road tool | 90% | Free |
| Cobblestone street | Pave one tile wide from 50 settlers | 115% | Free |
| Avenue | Lay two adjacent rows of cobblestones | 135% | 1 gold per started 12 avenue tiles per town per minute |

Every paved tile in a solid two-by-two block within the same town counts once. A two-by-six avenue costs one gold a minute. Extend it to two-by-seven and the cost rises to two. A single bend or narrow crossing stays a regular street. Wide paved plazas also count. The **Town accounts** cost includes the last bill after the next accounting minute.

Speeds are relative to the original game. Shoppers, field workers, ships and production timers keep their usual pace. Carriers follow their existing routes, so watch where your carts actually travel before spending bricks.

## Set up a supply run

1. In a warehouse or main market building click the coin beside the market figures at the bottom. The **Domestic supplies** row opens on tools. Choose a product with the two arrows.
2. Use **Keep** at the source, **Fill** at the destination and **Make** for the workshop limit. The left and right sides decrease or increase a value. Click a heading to clear it. Zero leaves that operation unrestricted. Each town can retain rules for 26 products.
3. On the ship, use **Automatic Trading Routes** to load at the first port and unload at the second. Set the largest amount to carry and activate the route with the anchor.

An island with 45 t of tools and **Keep 25** can release 20 t. A second island with 25 t and **Fill 35** accepts 10 t. The ship keeps 10 t. Each hold checks the actual stock again. Partial tonnes stay ashore. Manual transfers remain available. The private limits are independent of public buy and sell offers.

**Make** pauses new input requests at single-output workshops when the town has enough finished goods. Workers already out finish their trips. Goods in the workshop can still be processed, so the final total may exceed the limit. The rule does not recall workers or block residential purchases.

Click the product picture to compare stock, available load and landing room. The captions on this page include the [departure order](phase-7.md#departures). Click the product again to edit limits. **Town accounts** shows the retail rate, upkeep and difference per minute. This is an operating estimate. Choose **Trade and building** to see separate import and export rates and the cumulative construction gold paid for building placement on this island. Older saves start the construction counter at zero. It stops at 16,777,215 gold. The next six pages show [town supplies, prosperity, victory](phase-8.md), mineral prospects, the district census and local shopping. Choose **Market sales** to return.

The cargo page shows **Room** in whole tonnes. Each automatic delivery uses the smaller of the remaining physical space and any Fill target. The order itself stays intact. The stock heading changes when there is a constraint. **Full** means less than one tonne of physical room, **Held** means the reserve protects the stock, **Limit** is a production cap and **Filled** indicates the import target. **Funds** means the town cannot afford one tonne at its bid. **Road** flags a product waiting without a nearby road. **Pickup** flags at least four tonnes waiting with a road nearby. This is a local check and cannot prove an unbroken path all the way to a cart.

## Scouting minerals

Send a ship to explore an island. Once you can see its fertility, point at the land and look at the right end of the crop row. Clay on prairie or jungle and stone on steppe, polar or tundra islands mark extra deposits. The green strip means the island has that bonus. Each pit or quarry produces at its usual rate. Northern islands have a mix of both resources and no bonus icon.

The mineral page samples nine columns and three rows, five tiles apart, around the selected hall. Hover an icon for world coordinates. Clay and stone use the same test as placement. Terrain, roads and building space still matter. Hover the centre marker to identify the region.

## Local shopping

Select **District census** for occupied homes, headcount and the percentage of people living in homes meeting the same food and variety targets as the prosperity census. The circle extends 24 tiles from the hall, measured between building anchors. Two circles can include the same home. The figures describe nearby residents and cannot tell which stand they visited. An empty district reads zero in all three columns.

Choose **Local shopping** to see the last complete game minute. After loading, **Counting orders...** stays on screen until the first full minute has ended.

- **Filled** counts food orders supplied in full at stands within the circle. The picture shows the food with the most filled orders.
- **Short** counts partial or refused orders at those stands. A resident looking for a stand has yet to place an order.
- **Home** counts food deliveries accepted by homes within the circle. Shoppers can cross the boundary or arrive in a later minute.

Each food in a basket counts separately. Salt is excluded. The same shopper can account for several entries. The stand's item hint gives its own filled and short counts for that food. To check for supply problems, compare **Short** with the district census over several minutes. A home that cannot reach any stand can go hungry even when **Short** is zero.

Choose **Market sales** to return to the island totals.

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
- **Ships.** Existing automatic routes use the port targets and additional rival reserves. Foreign shipments still require a merchant or trading partner, cargo, docking rights and payment.
- **Expeditions under test.** From the 80-settler unlock, a rival with at least 5,000 gold can stage a voyage for spices or tobacco on a vacant island. It looks for a legal warehouse site with an open approach. It loads a free merchant vessel in stages, aiming for 23 t of timber, 13 t of tools, 9 t of bricks and 3 t of planks. The home port keeps at least 16 t each of wood and tools, 24 t of bricks and 12 t of planks during loading. Other town spending can still draw these stocks down. The ship must reach the coast and pay the normal warehouse bill. An inland hall, road, fields, plantation and return shipment are separate steps. Competition for sites and ships can interrupt the sequence.

The [live route test](validation.md#two-island-trading-24-december-2026) covers the player controls. See the [rival comparison](economy.md#rival-logistics-24-december-2026) for the automated ports.
