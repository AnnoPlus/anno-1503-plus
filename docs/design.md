# Anno 1503 Plus design and roadmap

See the [full roadmap through Phase 20](roadmap.md) for the agreed development order, artwork program and remaining campaign tests.

The goal is a harder, longer History Edition campaign for experienced players, inspired by the way Satisfactory Plus reworks progression. A veteran should have to learn the economy again. This document records the design proposal. [Test results](validation.md) track actual behavior. All quantities below are starting points for balancing.

## Principles

- Keep early industries useful through the endgame. Give islands different strengths and make each civilization level introduce a new problem.
- Offer several solutions. A poor harvest might lead to imports, a second colony or a deliberate pause in growth.
- Keep the original market economy. Households visit stands and their purchases pay operating costs. Delivery to homes matters even when the warehouse is full.
- Ship one Plus ruleset. Every completed system is part of the expansion for all players. World settings shape the map and its challenges. Never put the economy, AI or other Plus features behind separate switches. Use a fresh world and keep old saves separate. Uninstall restores the original game.
- Use Anno's original controls, fonts and sounds. Show household satisfaction through goods and service icons. Put stocks on warehouses, input and output on factories, shortages in statistics and new goods in trade routes. Keep all normal play inside Anno.
- Use Rust for deterministic generation, checks and planning where possible. Measure large saves and multiplayer performance. Use integer quantities and simulation ticks for shared calculations. Avoid per-item timers. Prove engine support for new goods, animated buildings, AI and synchronized simulation changes before relying on them.

See the [draft rules for the first complete version](rules.md) for the open decisions on trade, military supply and victory before training opponents.

## Order of work

1. **Multiplayer foundation.** Reversible installation, native Host and Join, compatible builds, stable identities, predictable group size, cancellation, failure recovery and identical scenarios. Validate actual play, AI, manual saves, relaunch and resume on separate licensed computers. Test recovery from a disconnect separately from fresh pairing.
2. **World generation.** Balanced starting opportunities, geography, climate, strategic resources and repeatable world codes. Verify the scenario in the real lobby and play it through a save cycle.
3. **Food.** Separate products, flexible diets and household feedback. The development build includes hunger, food groups, [four food counters with twenty product prices](phase-3.md#food-stands-and-retail-prices), home deliveries and city spoilage. Test each tier and AI before release.
4. **Agriculture.** Livestock, dairy, grain, alcohol and useful byproducts. The [development build](phase-3.md#planning-a-chain) includes straw collection, supplemental feed, three tavern drinks, separate cargo ledgers and farm, workshop and import orders for the computer players. Validate the chains in long campaigns and on two computers.
5. **Industry.** The [development build](phase-5.md) connects fuel, metal, timber, lighting, printing and [construction](phase-5.md#52-construction) to food, housing, civic buildings, fortifications, ships and trade. [5.3](phase-5.md#53-rival-progression) covers industrial supply for rival towns through the first citizen promotion. Track real household deliveries, promotions and operating balances in the [solo trials](economy.md#phase-53-industrial-supply).
6. **[Logistics](phase-6.md).** Storage upgrades, preserved cargo, port limits, local pricing and rival trade decisions are in single-player testing. A live two-port route passed. The three [road grades](#road-upgrades) are in single-player testing. Next test rival expansion, fleet assignment and LAN synchronization.
7. **[Military](phase-7.md).** Test the new metal and charcoal demand, magazines, repairs and escorted departures in a sustained blockade.
8. **[Prosperity and conquest](phase-8.md).** The development build charges recurring supplies and tracks both goals. Measure balance in full solo and LAN campaigns.

The development build now includes private port limits, custom solo worlds and naval supply. Settle the rules for the remaining phases before training opponents. Use the existing rivals as a baseline while testing the economy. Finish the separate-PC qualification for phases 1 and 2 when a second machine is available. Preserve an uninstall path.

## Next steps in Phases 3 and 4

1. **Island fertility bar implemented.** When the pointer is over a discovered island, show carrots for vegetable beds and apples for fruit trees beside the existing crop icons in Anno’s bottom information bar. Use the original vertical yield bars and read the same island fertility values used by the simulation. Keep the placement bar for local soil quality and the building percentage for actual productivity. Apply the same rule to future field crops.
2. **Check the display in game at additional resolutions.** Move between islands and open water. Check all six climates, including polar land where neither crop grows. Verify that every original crop stays visible on a crowded bar at each supported interface size. Compare two plots on the same island to confirm that the island bars stay constant when local suitability changes.
3. **Play through the food economy.** Use the [town recorder](economy.md) to compare natural progression before and after each industry change. Grow a settlement from pioneers to aristocrats. Trace deliveries through the new workshops, run a player route between two islands and check a foreign purchase of a Plus product. The [Venetian trader](economy.md#venetian-trade) has delivered tools and purchased cloth in a live solo game. Check how shortages, spoilage and recovery affect advancement.
4. **Test rival farms and import orders.** Both rivals produced potato spirits, supplied a tavern and reached settlers in the [Spice Coast test](economy.md#rival-progression-with-farm-limits). The [extended trials](economy.md#inland-workshops) confirmed paid tool imports and exports. Measure the first natural citizen promotion alongside the industry changes. Trace cart assignment to full workshops, restore local output of cloth and leather after a loss, and measure access to salt, tobacco, spices and churches. Verify that both towns can cover their upkeep after the first promotions. Repeat on other islands and check recovery after an interrupted trade route.

Run the [LAN tests](validation.md#what-still-needs-real-matches) alongside this work as soon as a second PC is available.

## Road upgrades

**Phase 6 · local playtest.** [Freight roads](phase-6.md#freight-roads) change the movement budget of carriers and market carts on the current surface. One cobblestone tool makes both single streets and double-width avenues. An avenue trades frontage, paving material and gold for faster deliveries. Smaller settlements should be profitable on dirt alone.

- Measure First Harvest across the same layout with original speeds, dirt, a paved trunk and an avenue. Compare tonnes delivered, full output bins, missed meals, time to Settlers, construction cost and operating margin. A 60-second travel leg at the old speed now takes roughly 67, 52 or 44 seconds respectively. The time spent loading and producing stays the same.
- The original route finder still chooses the path. Test a longer avenue against a direct dirt shortcut before adding travel-time costs, with deterministic tie breaking. Check mixed surfaces, bridges, demolition under carts, rival paving decisions, large-island frame times and two-PC LAN synchronization.

## Markets and town squares

Four [food counters](phase-3.md#food-stands-and-retail-prices) divide twenty products among the butcher, greengrocer, dairy and baker. The Town and Grand markets combine all four counters on a 4×4 lot. The Aristocrats’ market uses 5×5. The 24-tile highlight reflects the household search range. Double-clicking any of the three shows their combined coverage. The Grand market requires 250 Merchants and the Aristocrats' market requires 500 Aristocrats. Compare failed shopping trips, walking time, purchases per minute and households served with identical housing and stocks. Count delivered goods before raising throughput. Keep warehouse carts separate from retail shopping.

## Farms, artwork and construction

- Grow potatoes on planted beds. The separate distillery competes with households for harvested potatoes.
- Schools and upgraded schools both occupy 5×4 tiles. Universities use 6×5. Verify in-place upgrades next to roads and neighbours.
- Reveal materials as the town unlocks production. Check both interface scales and stock visibility on foreign islands.

- Preserve original Anno models and their construction icons, including the fishing hut and forester. Use separate labelled handbook illustrations for stock models. For new Plus buildings, share one approved source between the game and handbook and check four orientations, three zoom levels, shadows, worker entrances, depth and working states.
- Check selected ship and house costs against the materials strip when expanding the construction system.

## The world and trade

W1 proposes an in-game preview with hidden resources as an option, repeatable seeds and saved settings. W2 offers an even spread, archipelagos and an open central sea. W3 guarantees viable starting land, navigable approaches, space between rivals and basic supplies. W4 varies climate proportions, fertility and island sizes. W5 starts at 1024 × 1024 and defers larger worlds until memory, load and save tests pass. W6 covers fleet, cargo, rivals, cultures, pirates and neutral traders. W7 starts unexplored by default. W8 gives individual disaster controls.

| Region | Proposed strengths |
|---|---|
| Northern | Grain, timber, hops, cattle |
| Prairie | Livestock, horses, leather |
| Steppe | Cotton, salt, minerals |
| Jungle | Sugarcane, spices, tobacco and exotic goods |
| Tundra | Furs, timber and minerals |
| Polar | Whaling, lamp oil and rare resources |

Aim for large capitals, agricultural colonies, mountain mining districts, tropical exports, small naval bases and rare deposits between players. Everyone can establish a town. Advanced prosperity should require expansion or trade. A blockade of a salt island could threaten preserved food exports and eventually overseas industry.

## Food and population

The [current economy](phase-3.md#shopping-and-advancement) uses the variety targets and food groups below. The growth bands and product examples further down are earlier proposals.

Vanilla combines fishing, hunting, small farms, cattle and baking into one food stock. It pools potato spirits, beer and rum as alcohol. In Plus, F1 separates goods and F2 rewards a choice of diets. F3 distinguishes hunger from lack of variety. F4 separates tavern supplies.

| Tier | Varieties | Food groups |
|---|---:|---|
| Pioneers | 1 | Any staple |
| Settlers | 3 | Protein |
| Citizens | 5 | Protein, processed food and vegetables |
| Merchants | 8 | Citizen groups plus baked goods, dairy and fruit |
| Aristocrats | 12 | Merchant groups plus a luxury dish |

Keep survival possible on one sufficient staple during an emergency. Measure delivered quantity separately from variety. Count meaningful portions over time and exclude locked products. Test 100% satisfaction for full growth and promotion, 85–99% for normal growth, 70–84% for slow growth without advancement, 50–69% for stagnation, 30–49% for gradual losses and below 30% for severe loss and possible downgrades. Reserve starvation for actual shortages. Tune thresholds and grace periods in playtests.

| Product | Proposed chain | Unlock | Storage life |
|---|---|---|---|
| Fish | Fishing hut | Pioneers | Very short |
| Game meat | Hunting lodge, also hides | Pioneers | Short |
| Potatoes | Small farm with planted fields | Pioneers | Long |
| Beef | Cattle → butcher | Settlers | Short |
| Cheese | Milk → dairy | Settlers | Long |
| Bread | Grain → mill → flour → bakery | Citizens | Medium |
| Salted fish | Fish + salt → smokehouse | Citizens | Very long |
| Preserved meat | Beef + salt → smokehouse | Citizens | Very long |

Start with one preservation decision. Fish can feed the port today or be salted for a long voyage. Make salt, processing time and a second island matter. Test the trade-off on routes of different lengths and let the AI react to reserve levels. Calculate spoilage in batches per warehouse. Show expected losses and reserves. A coastal town can sell preserved fish while another exports cheese and beef.

## Interconnected industries

- Cattle supply milk and livestock. Butchers produce beef, hides for tanneries and tallow for candles. Give surplus byproducts an outlet so a full store cannot silently stop all food.
- Grain competes between flour and brewing. Straw can become feed that improves livestock yields.
- Wood supplies sawmills for planks, charcoal burners, paper mills and coopers. Use barrels for commercial drinks, preserved foods and selected exports.
- Iron ore and charcoal supply smelters. Iron goes to tools for industry, nails for ships, weapons for armies and naval cannons.
- Potato spirits serve pioneers, grain and hops make beer for settlers, sugarcane makes rum for citizens and grapes make wine for the upper tiers. Increase demand for variety with wealth. Check how wine interacts with the existing wine stand.

### Phase 8 construction balance

A first warehouse, forester, sawmill, ore mine, charcoal burner and nail smithy can all be built before any finished joinery is available. Planks compete with barrels and ships once sawmills open. Reinforced platforms add nails. Dressed stone, glazing and furniture distinguish the larger market halls and civic buildings.

The Town market now spends 4 t of wood and 6 t of planks. Producing those planks at full speed takes three minutes and 9 t of logs. Including the raw framing brings the total timber budget to 13 t. Two sawmills can supply a busy cooper and still leave a surplus for construction.

See [construction and education](phase-5.md#construction-and-education) for the controls and upkeep. The building and ship rules live in `native/construction.def` and `native/hulls.def`. Keep future costs reachable from the starting chains and measure delays in each promotion, including rivals on islands that must trade for materials.

### Building upkeep

Keep routine upkeep light. Use gold for ordinary buildings. Reserve recurring goods for a few clear uses, currently books for education and a shared supply of planks and nails for civic repairs. Keep glass, cut stone and furniture as one-time building costs. Furniture demand from wealthy households is a separate town expense.

A late delivery should give players time to recover. Keep buildings open, retry the outstanding bill without piling up debt, and show shortages in Town supplies. Put most of the challenge in planning construction, production chains and promotions.

## Opponents

The Merchant seeks profitable routes and buys shortages. The Industrialist develops mining and manufacturing. The Expansionist races for strategic islands. The Admiral builds fleets and threatens vulnerable supply routes. All four must feed their towns, adapt to scarce inputs, expand and recover after disruption. Prefer better planning, response and strategy at higher difficulty. Use the same economic rules as human players. Audit inherited bonuses before comparing opponents.

## Dedicated Plus scenarios

Keep the original missions available in History Edition. In the separate Plus installation, start with sandbox presets and the custom world generator. Scenarios should be written for the Plus economy and progression rules. The first proposed mission teaches two food stands and manual promotion. A second should require reliable trade between islands with different crops. A later challenge should test fleet supply while a rival contests a route. Before publishing each mission, verify the opening resources, reachable objectives, failure conditions, save and reload, and recovery after a supply interruption. The mission ideas are future work.
