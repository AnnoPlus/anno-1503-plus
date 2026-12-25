# Anno 1503 Plus roadmap

The aim is an empire that still needs careful management long after the first Aristocrats move in. Every tier should be able to pay its bills. Getting to the next tier should demand better logistics, planning and investment. Keep one ruleset, the original interface and physical deliveries. No direct warehouse credits or privileged supplies for rivals.

This is the agreed development order. Individual recipes, numbers and designs are candidates until tested. See the [design notes](design.md), [campaign rules](rules.md) and [playtest log](validation.md). A local implementation is separate from a public release.

## Phases 1–8 · foundations and unfinished tests

| Phase | In the development build | Work still to do |
| --- | --- | --- |
| 1 · Multiplayer | Native LAN host and join, matching rules and worlds | Play on separate licensed PCs with AI. Check cancellation, seat identity, synchronized saves, restart and recovery after disconnects on Windows and Proton. |
| 2 · Worlds | Repeatable seeds, climate mixes and layouts | Verify every start, usable coasts, deposits and navigation in actual solo and multiplayer worlds. |
| 3 · Food | Twenty products, shopping, diets and promotion | Trace deliveries and recovery after shortages through every tier. |
| 4 · Agriculture | Fields, livestock, dairy, tavern drinks, byproducts | Verify long campaigns, secondary goods, imports and spoilage on two computers. |
| 5 · Industry | Fuel, metals, timber, lighting, education and construction | Test production bottlenecks and positive operating margins at each population level. |
| 6 · Logistics | Three road grades, storage protection, port limits and shipping | Compare routes, test two simultaneous arrivals, long hauls, interrupted connections and recovery. |
| 7 · Fleet supply | Magazines, rations, repairs, escorts and blockades | Test a sustained siege, exhausted ships, neutral traffic, allied support and relief. |
| 8 · Prosperity and conquest | Recurring supplies and individual victory checks | Complete both objectives from fresh starts, verify persistence and balance in solo and LAN play. |

## Phase 9 · Large cities and urban development

**Local build.** The [district census and shopping report](phase-6.md#local-shopping) cover a 24-tile radius around each hall. Compare nearby residents' food targets with filled orders, short orders and food delivered home in the last complete minute. The first [one versus two greengrocer trial](validation.md#underfort-with-one-and-two-greengrocers) reached every occupied home in both runs. The second stand increased household receipts from 159 to 205. Next, repeat in a larger district with homes beyond the normal service radius, trace shoppers who turn back before ordering and compare the result with a Town market. Keep the existing rules until those measurements are in.

Start with evidence of how well each neighborhood is served. Measure households, food deliveries, failed shopping trips, local trade and the effects of adding a second market. Make it possible to spot a weak district even when the island has plenty of stock.

- Support multiple residential districts with independent shopping, civic space and street plans. Reserve room for schools, worship and taverns before filling lots. Separate heavy industry and farms from neighborhoods.
- Compare specialist stands, Town, Grand and Aristocrats’ markets by actual throughput and reach. Differentiate their capacity and size where measurements justify it. Test larger halls, more carts, storage, paved trunk roads and wide avenues.
- Develop town statistics and consumption forecasts. Differentiate wealth and service requirements visually. Make redevelopment a meaningful choice.
- Test towns at 5,000, 10,000 and 15,000 residents if the engine permits. The proposed planning ranges are 200–400 Pioneers, 500–1,200 Settlers, 1,200–2,500 Citizens, 2,500–5,000 Merchants and 5,000+ Aristocrats. These are ambitions, never hard population caps or promotion requirements.

## Phase 10 · Resources and island specialization

**Local build.** [Scout a coast](phase-6.md#scouting-minerals) to see extra clay or stone sites before settlement. The first 54 generated worlds passed the space check for both extraction lots and road margins at all 378 starts. Next, test actual placement on slopes and wooded ground, then check access from a working port.

Give every starting island room, safe landfall and a sustainable early economy. Advanced settlements should benefit from colonies or paid trade. Keep multiple routes to the same need.

| Region | Target strengths |
| --- | --- |
| Northern | Timber, grain, hops and cattle |
| Prairie | Livestock, horses and leather |
| Steppe | Cotton, salt and minerals |
| Jungle | Sugar, spices, tobacco and exotic goods |
| Tundra | Furs, timber and iron |
| Polar | Whaling, lamp oil and rare resources |

Start with regional geology and an accurate survey. Add prospecting before founding a port, variation in deposit quality and extraction yields, richer and poorer farmland, island-size trade-offs and contested resources. Verify all six regions, starting parity and save stability. Test maps above 1024 × 1024 only after measuring memory, pathfinding and save times on crowded maps.

## Phase 11 · Advanced industries

First prove the engine can represent more independent goods in stores, households, ships, trade orders, saves and LAN. Then prototype steel, copper and bronze, mortar, roof tiles and reinforced beams, linen, yarn, dyes and fine clothing, pottery and porcelain, honey, beeswax and fertilizer, rope, sails and tar, perfume, decorated furniture and fine glassware.

For shipbuilding, try hemp into rope, flax into linen and sails, timber into planks and tar, iron into nails, and iron with charcoal into steel for cannons. Vary bills by hull. Keep early workshops useful and provide outlets for byproducts. Every good needs independent inventory, worker and cart pickup, trade, artwork, statistics, handbook coverage and a legal purchasing path for opponents.

## Phase 12 · Population and public services

Test medicine and hospitals, wells, sanitation and disease prevention, entertainment, culture, higher education, clothing and neighborhood appeal. Scale civic buildings to their function. Keep material upkeep occasional and legible, with a way to recover after a missed shipment.

Pioneers learn survival and roads. Settlers establish self-sufficiency. Citizens organize education and regional industry. Merchants fund a trading capital. Aristocrats depend on a resilient network of services and luxuries.

## Phase 13 · Trade and economic simulation

Introduce regional supply and demand, responsive prices, large contracts, long-term agreements, specialized exports and more capable foreign merchants. Improve automatic route controls, cargo priorities and per-island and per-industry accounts. Measure profitability separately from starting funds, construction and one-off trades. Reward scale and efficiency while keeping investment and disruption costly.

## Phase 14 · Maritime development

Extend shipbuilding recipes, merchant specializations and cargo hulls. Test harbor facilities, berth capacity, loading time, repairs, fleet provisioning, convoy control and strategic naval bases. Investigate wind and weather only if navigation and synchronization remain reliable.

## Phase 15 · Warfare and diplomacy

Add land army supply, weapons and ammunition chains, siege logistics and fortification choices. Extend naval interception and relief, treaties, alliances, embargoes, sanctions, tribute and peace agreements. Define cooperative victory and test control of strategic resources as an alternative to outright conquest.

## Phase 16 · Disasters and resilience

Test failed harvests, drought, epidemics, fires, storms, piracy and disrupted trade. Give each challenge warning signs, practical prevention and a recovery path through reserves, diverse suppliers, redundant routes, healthcare or escorts.

## Phase 17 · Architecture and immersion, continuous

Keep the original Anno designs for existing buildings and ships. The forester and fishing hut use the licensed game’s original models and menu icons. The separate handbook illustrations stay clearly labelled. The earlier plan to replace every building and ship has been retired.

- Design Plus additions to fit the original visual style. Keep stock palettes and backgrounds local to each licensed install. Never publish extracted game art.
- Preview new artwork with browser MCP. Verify footprint, rotation, depth, road access, ground contact, shadows and three zoom levels. Check new ships for bearings, sails, rigging, loading, wakes, damage and sinking.
- Publish approved Plus artwork in the game and static handbook together. Make the full-resolution original downloadable and keep page loads light.

## Phase 18 · Scenarios, monuments and endgame

Prototype staged construction of a grand cathedral, royal palace, grand university, international harbor, naval arsenal and great lighthouse. Add commercial dominance, monumental and cooperative objectives alongside prosperity, conquest and endless play. Build Plus missions teaching food and manual promotion, inter-island supply and contested shipping. Check objectives, failure, recovery and reloads.

## Phase 19 · Campaign balance, stability and release

Keep testing throughout development. Complete unassisted Pioneer-to-Aristocrat campaigns through both colony and trade strategies. Compare against original History Edition. Measure every tier, large cities, busy harbors and fleets, long saves, memory, frame times and stalls. Resolve crashes and verify the interface at both scales. Repeat on separate LAN PCs with simultaneous orders, different arrival orders and checkpoint recovery. Publish measured results and known limitations with each release.

## Phase 20 · Opponents and offline training

Resume AI changes after the relevant game rules settle. Replace the supplementary planner’s fixed housing stops with demand-led expansion. Reserve civic lots, extend streets, establish additional market districts, build ahead of food demand, separate industry, specialize islands and settle new ones when justified. Test profitable growth, trade, diplomacy, military strategy and crisis recovery. Compare Merchant, Industrialist, Expansionist and Admiral behavior under equal economic rules.

Build repeatable resets, player-visible observations, legal orders, recorded outcomes and deterministic replays. Train offline, evaluate on unseen seeds against the existing planners and verify identical orders across machines or an authoritative synchronized order stream. Include rules and model versions in compatibility checks. Keep training out of live play.
