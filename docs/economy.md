# Measuring a single-player town

The Linux recorder observes the English Steam History Edition running under Proton. It requires the matching Plus installation, one running game and permission to read that process under the same user. It never writes to the game, sends commands, changes a save or opens an overlay. Use it only in single-player test games. It can see rival inventories and does not check the lobby mode.

## Record and review

1. Start a new Plus continuous game and enter the world.
2. Run `./launch economy` from the repository. Use `./launch economy 600` for ten simulation minutes from the first observed town. Pausing the game stops the clock. Ctrl+C ends the recording. The recorder also stops when the game closes or the world changes.
3. Run `./launch report` to build an offline HTML report beside the latest nonempty recording. Open the printed path in a browser. Repeat the command to refresh a report during play. To select a specific recording, use `./launch report target/economy/NUMBER.jsonl`. This replaces the generated HTML file with that name.
4. Choose the town, select a chart and click a point or move the time slider. Click a milestone to jump to its first observation. Open **Building changes** to check for repeated losses. **Port orders** shows current bids, sale reserves, quoted prices and stocks when an active order is recorded. Jump to **First salt bid** and compare it with **Salt delivered to settlers**. An open order alone does not establish a delivery. Choose the interval for the goods table. **Download CSV** exports those quantities.

The packaged Linux binary accepts the same arguments in place of `./launch`. The output directory is `target/economy` relative to the working directory. Keep the recordings private. The report embeds the full recording. Neither command needs a network connection. The Windows launcher does not include these diagnostics.

## What the numbers mean

- The recorder checks the simulation every 250 milliseconds of real time. It follows active towns in seats 0 through 3. Seat 0 is the human in the tested scenarios. Towns appear after founding.
- It writes one row per town at the first sample and at each observed accounting cycle, normally every four simulation seconds. A gap breaks the line chart. Missing accounting cycles have no derived income, expense or food sales.
- Population comes from occupied homes. Underfed counts homes below half the combined ration from staples and delivered meals. This measure cannot predict all upgrade requirements or identify the reason a particular buyer failed.
- The settler charts count occupied homes at the selected time. The 5.3 chart adds vegetable deliveries, cloth, leather and the number of homes simultaneously meeting the citizen food requirements. Preserved food means a current smoked meat, salted fish or cheese timer. A house with two of them counts once. Tobacco and spices also share a count. Actual promotion also depends on services, other needs and construction. Older recordings only show the charts for which they have data.
- Compare the two drink charts to trace supplies from town stores to taverns. Tavern stock counts only drinks that have reached the service building. Older recordings without tavern samples only show the town ledger.
- Stock is the town ledger. Made and workshop use sum observed increases in producer output bins and decreases in input bins. A cart pickup and production between reads can cancel. Food bought measures counter purchases, including products in transit. Goods are stored as 256 units per tonne. The report keeps fractional quantities so individual orders remain visible.
- Town sales are the game's smoothed rate. Upkeep is the quoted building cost. Estimated receipts reverse the game's sales smoothing each cycle. Estimated charges use whole coins per cycle. Player cash is shared by all the player's islands and includes expenses such as construction and ships. Avoid summing it across towns.

## Spice Coast progression test on December 23, 2026

Fresh Steam single-player games used the same world code, `S2-1503-24-2-1-30000-1-1-2-2-c6d6fe59ad70dbc1`. I used the game controls and fast forward. No stock, treasury, needs or population values were edited. These timings describe one playthrough, including time spent inspecting buildings.

### Human settlement after the stand fix

| First observed milestone | Simulation time |
| --- | ---: |
| 30 pioneers | 3m 08s |
| 80 pioneers | 15m 12s |
| 125 pioneers | 23m 48s |
| First manually upgraded house | 29m 12s |
| 25 settlers | 41m 01s |
| Smokehouse built | 42m 30s |
| 50 settlers | 52m 18s |
| 60 settlers | 52m 59s |

At 61m 12s the town had 96 pioneers and 60 settlers across 16 homes. All 894 accounting samples had zero underfed homes. The town sold game, potatoes, smoked meat, carrots, onions and cabbage. The second shipment of tools came from the starting ship. The port orders for tools, salt and bricks remained unfilled. With two chapels, five inland market halls and several farms, this settlement had one tonne of tools left and no bricks. The last displayed rates were 176 gold in sales and 388 in upkeep per minute. This layout was expensive. It does not establish a general balance target or an unavoidable shortage.

### Computer opponents

Before the stand fix both opponents built only the produce stand despite starting with fish. The first lost its entire population after reaching 48, with more than 49 t of fish and game still in town. Neither sold any food during that 14-minute test.

After the stand fix both sold food and reached 168 pioneers. Neither reached settlers in 61 minutes. The first had no recorded hunger. The second had one underfed home in 11 samples and recovered. The second grew grain, used straw and sold poultry. Both towns ended with ten tools, surplus food and no tavern or chapel. The recordings show repeated losses of newly purchased vegetable farms. The exact reason for removal is unknown.

### Follow-up with service priority

I dropped the starting ship's cargo by mistake in the follow-up game. Only the two AI towns were measured in that run. It used the same scenario, with no human settlement competing for goods or land. The timing differences between runs cannot be attributed solely to the changes in the planner.

The first rival bought a tavern at 17m 34s and a chapel at 26m 18s. Its tavern cost five tools and nine wood. The second bought a tavern at 24m 08s. During a separate four-minute recording beginning at 26m 37s, the farm outputs included approximately 19 t and 23 t of potatoes respectively. Neither town recorded potato spirit output or stock, and all 121 tavern samples across the towns were empty.

The follow-up recorder received a termination signal before its requested end time. The 897 completed rows cover the towns from founding until approximately 34m 08s with no missing accounting intervals. No occupied home was observed below half rations. Neither town reached settlers, and neither purchased a vegetable farm during that window. Both ran operating deficits.

| Rival | Pioneers | Potato farms | Sales per minute | Upkeep per minute |
| --- | ---: | ---: | ---: | ---: |
| 1 | 168 | 9 | 133 | 482 |
| 2 | 104 | 12 | 75 | 507 |

### Potato farms and tool reserves

In the failing towns, the farm switches allowed both outputs. The terrain around the farms contained pasture for potatoes and no planted beds for spirits. The first change let the AI pay for beds around existing farms and reduced upkeep on [seven early industries](phase-3.md#placement-and-upkeep) for all players. The human ship stayed at sea.

Both rivals produced spirits. The first tavern received a delivery at approximately 23m 47s. The second town had spirits in storage by 29m 24s, but only 56 pioneers. It needed 80 for a tavern. By 30m 33s the two rivals had built 12 and 13 potato farms respectively. Each had just 11 t of tools left. The first had 104 pioneers. Neither had the 125 pioneers needed for a chapel.

### Rival progression with farm limits

The next fresh game used the same scenario and left the human ship at sea again. This build also limited new potato farms and hunting lodges according to the number of residents on each AI island. Times are the first observation in minutes and seconds of simulation. A drink in a tavern records delivery. Sales are reflected separately in the town accounts.

| Milestone | Rival 1 | Rival 2 |
| --- | ---: | ---: |
| First potato farm | 7:36 | 11:19 |
| Spirits in the farm bin | 13:57 | 18:29 |
| Tavern built | 17:35 | 19:46 |
| Spirits in town storage | 19:38 | 25:39 |
| Spirits delivered to tavern | 19:58 | 26:07 |
| Chapel built | 24:09 | 21:56 |
| First settlers | 24:33 | 26:23 |
| 50 settlers | 24:45 | 27:28 |

At minute 40 both towns had held their settler populations for ten minutes. All 1,069 samples through minute 40 had zero homes below half rations, with no missing accounting cycles. The two taverns each received at least six more deliveries between minutes 30 and 40. They still ran dry. The first was empty in 51% of those samples and the second in 18%.

| At minute 40 | Rival 1 | Rival 2 |
| --- | ---: | ---: |
| Pioneers | 112 | 136 |
| Settlers | 105 | 60 |
| Potato farms | 3 | 4 |
| Tools remaining | 0 t | 2 t |
| Estimated receipts per minute, minutes 30–40 | 242 | 219 |
| Estimated building charges per minute, minutes 30–40 | 272 | 222 |
| Operating balance per minute, minutes 30–40 | −30 | −3 |

These results confirm the supply chain and first promotions on one map. Both towns still ran a deficit in the final ten minutes. Low tool stocks and intermittent tavern supply warrant further testing before drawing conclusions about sustained growth.

### Venetian trade

The previous generator discarded the Venetian controller. Fresh solo and LAN worlds now retain it. Older codes still produce their original worlds. The following runs used a fresh Spice Coast game, `S2-1503-24-2-1-30000-1-1-2-2-02a356e8547528f1`, with the human ship at sea. I compared the trader's cargo and gold with the two port ledgers. The separate ship observations are outside the town recorder.

| Simulation time | Transaction | Gold transferred |
| --- | --- | ---: |
| 19:24 | Trader sold 16 t of tools to rival 1 | 768 |
| 24:19 | Trader sold 32 t of tools to rival 2 | 1,536 |
| 29:17 | Trader bought 6 t of cloth from rival 1 | 330 |

Both rivals reached settlers by 23:06. In 60:23 of play the two towns built schools, salt works and iron smelters. Only the first had toolsmiths by the end. I saw no citizens. The second rival had five smokehouses, and one home fell below half rations in three of its 813 samples. The first rival had no underfed homes in 860 samples. Neither recorder stream missed an accounting cycle.

At 60:23 the towns held 34 t and 8 t of tools, and 3,804 and 4,312 gold respectively. Their estimated operating balances over the last ten minutes were −187 and −106 gold per minute. At 39:05 the first town paid 3,032 gold for a single delivery of 43 t of tools and 25 t of iron. Construction and trade affect the treasury separately from operating income.

### Checking the import budget

In a second fresh game the town on island 1 had 25 t of tools when the merchant arrived at 23:49. It bought 3 t for 144 gold. The town on island 8 replenished from 7 to 28 t at 28:42. Both received a school, but only island 8 recorded preserved food at home in the first 50 minutes. On island 1 the smokehouse filled its local bin with 5 t and there was no short road connection to the nearby warehouse.

The first version limited open bids once per accounting cycle. At 38:30 the original AI rewrote the tool target to 44 t and the iron target to 32 t before a delivery. The merchant sold 37 t of tools at 49 gold and 30 t of iron at 37, costing 2,923 gold. That transaction became a regression test for the delivery check. With the new check, the same order buys 21 t of tools and 10 t of iron. Its 1,524 gold saving is measured in the controlled replay.

### Following a delivery through the market

The next Spice Coast game reproduced a late order change at 39:06. The first town had 2 t of tools and no iron. Its bids targeted 44 t of each. The ship delivered 26 t of tools at 49 gold and 10 t of iron at 37. The town exported 11 t of timber, 9 t of bricks, 15 t of cloth and 11 t of leather during the visit. The purchases cost 1,644 gold and the exports brought in 1,614. By minute 50 both rivals had toolsmiths producing tools from imported iron.

Both towns had preserved food at home by 39:21. The first rival opened a salt mine at 59:00 and salt works at 60:05. Its first observed delivery of salt to a settler home was at 61:38. The trader collected 23 t of salt there and sold 7 t at the second town at 73:27. Salt reached the second town's homes by 73:48.

The first rival lost six potato farms around minute 57. Replacements also disappeared. Food remained above half rations, but the tavern ran dry and the town fell back to pioneers. Both rivals also opened three weapons workshops with a combined active upkeep of 105 gold per minute per town. These observations prompted the potato demand and weapons budget changes described in [Computer opponents](phase-3.md#computer-opponents-and-implementation).

### Inland workshops

The next 80-minute run kept both towns at settler rank. At the final sample before minute 80 the two towns had 314 and 285 settlers. Both toolsmiths produced exactly 5 t and stalled with full bins. Those sites had roads to coastal warehouses. Neither town recorded sales of smoked meat. The planner now requires a local road connection to an inland market hall when siting smokehouses and toolsmiths. The native cart dispatcher still decides whether and when to visit.

For the next run I used the same map and let the two rivals develop unassisted. The first town reached settlers at 24:31 and the second at 28:54. When the game lost foreground focus, the simulation ran very slowly. Times below use only the simulation clock. They do not measure PC performance.

| Last accounting sample before minute 80 | Rival 1 | Rival 2 |
| --- | ---: | ---: |
| Pioneers | 24 | 16 |
| Settlers | 287 | 210 |
| Citizens | 0 | 0 |
| Tools in town, whole tonnes | 27 | 23 |
| Treasury, gold | 3,495 | 4,732 |
| Estimated operating balance per minute over minutes 70–80 | −63 | −136 |
| Inland market halls | 8 | 9 |
| Settler homes with preserved food | 14 of 20 | 0 of 14 |
| Accounting samples since founding | 1,149 | 1,102 |
| Samples with less than 1 t of tools in town | 0 | 12 |

Neither town missed an accounting cycle or recorded an occupied home below half rations. The second town temporarily ran out of tools and received a merchant delivery. The first town produced over 15 t of tools and sold smoked meat to residents. The second toolsmith filled its 5 t bin and stalled. The second town rebuilt its smokehouse without recording a smoked meat sale. Both toolsmith bins were full at the end. A nearby market road alone does not ensure timely collection.

Neither town recorded salt, tobacco or spices, or church service at a settler home. Both had schools, taverns and chapels. The first town ran out of cloth, the second out of leather. Track cart assignments and repeated demolition, check the cost of expanding market coverage, and trace the supply of those goods before judging the promotion rules. The two towns retained their settler populations but did not demonstrate sustained solvency or the first citizen promotion. These are individual runs on one seed. They are not a controlled comparison of the impact of each change.

### Industry baseline

This Spice Coast solo game used the industry build at `71b3663`, before bid rotation and construction materials. Both rivals settled independently. The final accounting sample was at 71 minutes 45 seconds. Times below are simulation time from world start.

| Measure | Rival 1 | Rival 2 |
| --- | ---: | ---: |
| First sample with a full settler | 31 min 09 s | 29 min 08 s |
| Settlers at the end | 330 | 225 |
| Citizens at the end | 0 | 0 |
| Cash at the end | 10,839 | 4,667 |
| Estimated operating balance per minute over the final 150 cycles | +13 | −139 |
| Samples with an occupied home below half rations | 0 | 0 |
| Accounting samples | 1,029 | 982 |

Both towns had settler homes with access to a chapel, tavern and school. Neither recorded a settler home with salt, preserved meals, tobacco or spices, or a church. A zero in this report describes delivery to homes. It cannot establish why a trade order failed. Repeat the same map with the new planner to check the first citizen, cash and coverage of these needs.

The recorder now tracks local clay, sand and rock output, each workshop input including upholstery cloth, and all six new stocks. Use the recorder from the matching release because the location of recent sales in memory changed.

### Warehouse upgrades

The Spice Coast test exposed a gap in both the planner and the recorder. The first warehouse had six buy slots and four sell slots. Its upgrade had eight and six. Plus previously skipped the entire order list after that change, even if the original slots still held valid orders. Both components now read the active counts within the bounds of the two arrays. Tests include orders in the extra slots, invalid counts and price markers after an upgrade.

### Two-hour rival tests on the test PC, 23 December 2026

These are fresh single-player Steam worlds on the disposable test profile. The observer ship stayed at sea. The [test lab](lab.md) ran each scenario for 7,200 simulation seconds after the first town sample. The baseline uses `37d3d6a`. Each map and build combination represents one run. Rivals in the same world share trading partners. Map seeds and starting settings are the same within each pair, but sites and timing can change across games. A single pair per map cannot isolate the effect of any individual rule.

The earlier grain warning did not always mean a broken road. Both original Spice Coast towns put grain in storage. At one farm 7.12 t waited for over two minutes before the bin decreased. The second rival's one-tile coop filled both 4 t bins without any recorded stock of eggs or poultry in town. An intermediate build required an inland road but still stranded a different coop nine road tiles from its hall. The revised search counts bends and limits these small workshops to five road tiles.

The original first town lost all six potato farms and its tannery. It fell from 375 settlers to zero despite keeping over half its peak total population. A separate intermediate run saw up to 14 underfed homes in one town despite more than 50 t of game in storage. The new planner can respond by paying for a second animal stand when local homes lack protein. The controlled fixture checks service distance, low funds, depleted stores, adequate existing diets and duplicate stands.

An intermediate version deferred inland expansion at six halls. In North Wind the third rival dropped from 384 people to 56 and lost all its potato farms. It regained potato farming 13 times only to lose it again within 30 seconds. The same town had a full egg bin and no recorded deliveries to the town ledger despite a one-tile road link. Short paths alone do not ensure pickup. The revised planner spaces out supplementary farm purchases and only defers expansion at nine inland halls if cash is below 6,000 and upkeep exceeds sales.

In the following trial the first North Wind town lost all 427 residents. Its last hunting lodge disappeared and its potato farms came and went. It ran out of fish, game and potatoes despite having grain, eggs and poultry. The latter three cannot fill the staple ration. This led to the separate emergency hunting lodge check. The third town held up to 3.75 t of cut stone and 9.63 t of glass. The old trade planner stopped requesting cut stone at 1 t. The revised planner keeps the material eligible for bids until the full 4 t is available and does the same for 2 t of glass.

Balances are estimated gold per minute over the final ten minutes, excluding construction and trade. Halls count inland market buildings. Grain, eggs and poultry are peak town stocks in tonnes. They can include imports. Town stock alone cannot identify an individual cart.

| Map and seat | Build | Residents | Settlers | Gold | Balance | Halls | Peak hungry homes | Grain | Eggs | Poultry |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Spice Coast 1 | Baseline | 200 | 0 | 4117 | -183 | 11 | 0 | 53.0 | 13.03 | 4.82 |
| Spice Coast 1 | Revised | 300 | 300 | 3463 | -70 | 9 | 0 | 9.0 | 12.96 | 5.41 |
| Spice Coast 2 | Baseline | 291 | 195 | 4196 | -167 | 10 | 0 | 43.0 | 0.0 | 0.0 |
| Spice Coast 2 | Revised | 326 | 294 | 4422 | -126 | 10 | 0 | 67.0 | 14.52 | 6.02 |
| North Wind 1 | Baseline | 369 | 329 | 3599 | -49 | 7 | 0 | 28.0 | 19.1 | 7.89 |
| North Wind 1 | Revised | 325 | 309 | 7720 | -195 | 10 | 0 | 36.0 | 15.11 | 5.96 |
| North Wind 2 | Baseline | 276 | 222 | 7442 | -152 | 11 | 0 | 82.0 | 0.0 | 0.0 |
| North Wind 2 | Revised | 176 | 24 | 23179 | -23 | 3 | 0 | 5.0 | 5.89 | 2.03 |
| North Wind 3 | Baseline | 341 | 310 | 5960 | -58 | 10 | 0 | 39.0 | 17.75 | 7.14 |
| North Wind 3 | Revised | 342 | 255 | 7950 | -90 | 10 | 9 | 15.0 | 9.7 | 5.45 |

Spice Coast ran at 63.96× over 112.5 seconds. The towns reached 25 settlers later than before, at 1,496 and 2,286 seconds versus 1,200 and 1,508. At the end they had 594 settlers combined versus 195. Their estimated combined operating deficit fell from 350 to 196 gold per minute. Neither recorded hungry homes. Both had grain, eggs and poultry in stores. Both supplied salt and schools to at least 20 settler homes at some point. Neither recorded any cut stone or glass. An earlier revision finished with 311 and 255 settlers but no salt in either town despite bids. Individual deliveries and build choices vary across trials.

North Wind ran at 63.61× over 113.1 seconds. All three rivals survived and stocked both coop products. The combined settler count fell from 861 in the baseline to 588. The estimated combined operating deficit grew from 259 to 308 gold per minute. The second rival finished with more than 23,000 gold but only 24 of its peak 140 settlers. The third finished with six underfed homes. Over the run it recorded 53 samples with underfed homes and at least 6 t of fish and game combined. This warrants a closer look at delivery times and stand access.

None of the five revised towns reached citizens. No town that reached 240 settlers recorded a full church masonry bill in stores. Check actual quarry and glass shipments, stand access, preserved food and services before raising starting resources or changing rank requirements. Both revised runs used the same AI. The Spice Coast run preceded the status row repair. The North Wind run followed it and included all eight screen edges and corners. Earlier North Wind trials interrupted by crashes are excluded. The [lab notes](lab.md) explain the regular-speed reproduction and the limits of the crash evidence. These runs do not test multiplayer.

### Phase 5.3 industrial supply

On 23 December 2026 I ran two fresh two-hour sessions per revision on the test PC, one on Spice Coast and one on North Wind. The human stayed at sea. The final revision ran at 63.94× and 63.43× respectively. The 95th percentile town read took 401 and 402 microseconds respectively. These are accelerated solo runs. The timings measure the recorder, and the population figures are observations from individual runs.

The table covers the installed revision. “Materials” means that 4 t of cut stone and 2 t of glass were present together at least once. Church, salt and preserved food count the peak number of occupied settler houses served at a single observation for each category. The last column estimates sales minus upkeep per minute over the last ten minutes. It excludes construction and trade.

| Rival | Final residents | Final settlers | Materials | Church | Salt | Preserved food | Gold/min |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Spice Coast 1 | 288 | 240 | Yes | 17 | 0 | 17 | −129 |
| Spice Coast 2 | 272 | 240 | Yes | 0 | 0 | 0 | −129 |
| North Wind 1 | 339 | 195 | Yes | 0 | 23 | 0 | −115 |
| North Wind 2 | 258 | 210 | No | 0 | 14 | 14 | −136 |
| North Wind 3 | 200 | 0 | No | 0 | 25 | 0 | −151 |

All five towns survived. Three assembled the masonry bill, up from zero in the earlier two-hour benchmark. The combined final operating estimates fell from −196 to −258 gold/min on Spice Coast and from −308 to −402 gold/min on North Wind. No rival reached citizens. Repeat runs differ even with the same scenario, so these changes do not isolate the effect of an individual rule.

- **Vegetables.** Every town built a vegetable farm. No warehouse recorded carrots, onions or cabbage. The recorder counted 9 and 6 episodes on Spice Coast and 5, 7 and 2 on North Wind where a town gained vegetable farms and lost all of them within 30 seconds. The record does not identify which command removed the farms. During an earlier development run a North Wind rival briefly had 12 homes meeting the citizen diet requirement.
- **Trade.** All five towns posted orders for spices and tobacco goods. Neither product appeared in their sampled stores or home deliveries. The starting islands had temperate fertility without tobacco or spices. Check how a trading partner with a producing island can deliver to these orders.
- **Recovery.** In the previous revision North Wind 3 had up to nine underfed homes and ended with 14 t of smoked meat and under 2 t of game. With the new food reserve the peak was one underfed home. The town still fell from a peak of 375 settlers to zero. It repeatedly lost potato farms and ran out of tavern drinks. This remains a progression failure even though the town survived.

Interrupted recordings were excluded. The [controlled advancement test](validation.md#industrial-supply-and-advancement) checks the payment and promotion path when the home already has supplies.

### Rival logistics, 24 December 2026

On the test PC I ran fresh [Spice Coast and North Wind](../README.md) worlds with the human ship stationary, once per revision for 90 simulation minutes each. The commands were `./lab live progression --seconds 5400` and `./lab live rivals --seconds 5400` under the solo ×16 clock trial and F7. The baseline was 3add73a. The intermediate revision tested port orders and reserves. The installed revision adds workshop priorities, restores vacant managed sale slots and checks the actual drinks in taverns. The six completed runs cover nine simulation hours. Each run used a disposable profile.

Final population and settlers are rounded down from the town records. Hunger is the highest number of underfed homes in one sample. Planks are peak tonnes in the warehouse rounded to the nearest tonne. The last column estimates operating income less expenses over the last ten minutes. It excludes construction and trade.

| World and rival | Revision | Population | Settlers | Gold | Hunger | Planks | Gold/min |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Spice Coast 1 | Baseline | 328 | 312 | 6,060 | 0 | 70 | -111 |
| Spice Coast 1 | Ports | 240 | 240 | 4,525 | 0 | 50 | -168 |
| Spice Coast 1 | Installed | 307 | 195 | 4,737 | 0 | 27 | -80 |
| Spice Coast 2 | Baseline | 272 | 240 | 4,306 | 0 | 69 | -88 |
| Spice Coast 2 | Ports | 228 | 60 | 3,780 | 0 | 69 | -161 |
| Spice Coast 2 | Installed | 264 | 240 | 6,081 | 0 | 27 | -59 |
| North Wind 1 | Baseline | 407 | 343 | 5,098 | 0 | 90 | +37 |
| North Wind 1 | Ports | 238 | 191 | 6,548 | 0 | 53 | -89 |
| North Wind 1 | Installed | 317 | 277 | 10,103 | 0 | 30 | -112 |
| North Wind 2 | Baseline | 337 | 329 | 11,750 | 0 | 103 | -116 |
| North Wind 2 | Ports | 322 | 186 | 7,567 | 0 | 96 | -102 |
| North Wind 2 | Installed | 213 | 165 | 3,916 | 7 | 28 | -282 |
| North Wind 3 | Baseline | 168 | 0 | 20,072 | 6 | 0 | -172 |
| North Wind 3 | Ports | 315 | 270 | 4,994 | 0 | 64 | -115 |
| North Wind 3 | Installed | 296 | 224 | 10,723 | 0 | 28 | -109 |

The comparison uses one completed run per revision per world. Two North Wind recordings that stopped early were excluded. Different runs of the same world can produce different settlements, so the table cannot isolate the effect of a single rule. The human ship stayed at sea and the rivals had access to the Venetian trader. A quote in the recorder shows willingness to trade. Confirm a delivery separately through stock, payment and cargo.

- **Timber.** Peak plank stocks on Spice Coast dropped from 70 and 69 t to 27 t each. The 24 t threshold stops new dispatches. Materials already in a workshop or on the road can take the total above it.
- **Treasury.** The two Spice Coast towns together went from an estimated −199 to −139 gold per minute in the closing ten minutes. They still ran deficits and finished with 435 settlers combined, down from 552 at baseline.
- **Drinks.** With only the port changes, the second Spice Coast rival fell to 60 settlers after reaching more than 350. The installed build finished at 240 and both towns posted bids for spirits. The new recorder warning still found stretches of two minutes with empty taverns and less than 1 t in town on both islands. Check the road from the potato farms to the market hall, cart pickup and the last porter trip to the tavern before attributing these gaps to production.
- **Progression.** The installed Spice Coast rivals posted higher salt bids but the recorder saw no salt reaching settler homes. Reliable supply from a producing island and promotion beyond settlers still need work.
- **North Wind.** All three rivals finished with settlers, up from two at baseline. The third finished with 224 settlers. The second fell from 329 to 165, had up to seven hungry homes and lost an estimated 282 gold per minute in the closing ten minutes. All three triggered the empty tavern warning. The next delivery test should track food and drink from the producer to the stand and tavern in the second town.

### Progression checks during Phase 5

Track [charcoal and iron](phase-5.md) alongside tool shortages. Compare wood use at the two smelters, the charcoal balance in town and deliveries to the small weapons smithy. The recorder now counts its iron and charcoal separately.

1. Repeat the AI test on other seeds, with competing human settlements. Check the effect of farm limits on remote production islands, low-yield sites and trade surpluses.
2. Repeat a human run with fewer market halls and one chapel. Reserve tools for the school and the next industry chain. Check the first purchase from a visiting trader and the citizen requirements at a full house. Compare the operating balance before and after the first promotions.
3. Follow the rivals beyond settlers. Trace access to tools, salt and bricks, and compare long-term sales, building upkeep, construction and ship expenses.
