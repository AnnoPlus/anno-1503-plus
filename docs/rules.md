# Anno 1503 Plus · Rules for a complete campaign

The [world selector](../README.md#set-up-a-custom-world), [domestic rules](phase-6.md), [military supplies](phase-7.md) and [victory rules](phase-8.md) have playable implementations. The goals below include further playtests and work still needed before the economy can be used to train opponents.

The central question for a player is how to keep a wealthy capital supplied when the cheapest supplier disappears. A player should be able to solve that with a colony, a trading partner, a substitute product or a convoy.

## Rules worth keeping

- One economy across solo and LAN. Use the original build menu, building panels, ship orders and statistics. Show stocks and recipe quantities in whole tonnes. Use one interval per building, join required ingredients and mark optional inputs with a gold +.
- Workers collect materials, ships carry cargo, merchants pay, and shoppers bring food home. Inventory in a warehouse cannot feed a house by itself. A bid is never proof of delivery.
- A single staple can prevent starvation. Promotion depends on food actually delivered, required groups, occupancy, services, other goods and building materials. Human players promote each home manually.
- Keep the [food targets](phase-3.md#shopping-and-advancement) of 1, 3, 5, 8 and 12 varieties from Pioneers to Aristocrats. Keep the four specialist counters and three larger markets, three tavern drinks, separate wine stand and preserved foods.
- Keep competition between industries for grain, timber, charcoal, iron, salt and barrels. Keep [construction and education costs](phase-5.md#construction-and-education). Keep [storage protection and voyage losses](phase-6.md#keep-food-longer).

## Campaign rules and playtests

### Economic balance targets

Every rank should be a viable place to stop growing temporarily. A well-run, supplied town should cover its recurring bills and earn enough to invest in the next rank. At comparable population and service levels, making a sustained profit should take at least as much planning as in the original game. Test this separately from [the extra work to advance](phase-3.md#shopping-and-advancement).

- **Reward efficiency.** Compare two towns of the same size before and after a shorter collection route, better field coverage or removal of redundant capacity. Compare total operating profit and gold per 100 residents. When a town grows with comparable efficiency and supplies, total profit should grow too. Allow a temporary dip when a new workshop or ship opens.
- **Make promotion the investment.** Measure time and cost to become eligible, then the effects of actually upgrading. Track the first home, a full district and the time it takes to recover the construction and supply costs. Test food groups, school books, service coverage and materials together. A profitable town must still have a reason to build new chains.
- **Keep mature towns vulnerable to disruption.** Include outlying ports, imports, ships, recurring supplies and spoilage in the budget. Test the loss of a supplier or a missed convoy and the cost of recovery. Avoid an automatic income bonus per resident or a penalty triggered solely by accumulating gold.

Use [matched trials and recorded purchases](validation.md#profitability-and-promotion) before adjusting prices. For each rank, repeat with small and large populations, cover at least 30 settled minutes after opening purchases and separate operating income from construction, stock liquidation and the initial grant. Compare treasury growth as well as shop receipts. A settlement consuming its starting stock cannot establish sustainability.

### Progression and geography

| Rank | Main player decision | Proposed test |
| --- | --- | --- |
| Pioneers | Where will workers, carts and shoppers travel? | Establish a viable first settlement from a normal start without a lucky trade. |
| Settlers | How much land and fuel can industry take from food? | Sustain the town, make tools and recover from a broken road. |
| Citizens | Which goods should come from another island? | Keep at least one regional supply chain running by colony or paid trade. |
| Merchants | Which imports and industries pay for the capital? | Maintain education, lighting and varied food while paying for regular deliveries. |
| Aristocrats | Can the network survive disruption? | Maintain advanced services and a luxury diet through a missed shipment and recovery. |

Guarantee a usable coast, building room and a route to basic supplies for each intended start. Check actual ports and sailing access on generated maps. Let the starting island support a viable Settler town. Distribute advanced resources so that no starting island can supply every upper-tier need. Allow either commerce or expansion. Avoid requiring ownership of a specific island.

On custom islands the deposit bands now vary with island position and size. Starting sites are screened for a landing lane, inland space and basic resources. Verify actual construction on each terrain type. The solo and LAN selectors share the same controls. The Mission parchment lists the island count by quarter. The optional editor shows exact coastlines with hidden resources. The three sector layouts also show a graphical chart on the Mission parchment. The local warehouse survey marks clay and stone. A prospecting tool before founding a port remains open. Defer larger maps until the current size passes performance tests.

### Phase 6 · Domestic supplies and commerce

The warehouse offers separate Keep, Fill and Make values for each selected product. Public trade stays independent. See [setting up a supply run](phase-6.md#set-up-a-supply-run).

For example, an island with 45 t of tools keeps 25 t. A ship may take 20 t. The receiving island has 25 t and wants 35 t. It accepts 10 t and the ship keeps the other 10 t. Neither town needs to offer a deal to a foreign merchant. Check the same case with two ships arriving together, a lost return route and a reload.

The product picture shows loadable tonnes and landing room. The accounts pages separate retail, upkeep, trade and building expenses. Local warnings now flag missing roads, pending pickups and insufficient funds. Verify long routes and remote buyers in play.

### Phase 7 · Military supply

The existing costs for swords, ships and fortifications remain in place. Heavier weapons and ammunition compete for iron and charcoal. Own ports replenish armed ships and issue planks and nails for repairs. Test a fleet withdrawing after running out in live combat.

Use physical interception for blockades. A blockade matters because loaded ships cannot get through. The departure policy lets merchants wait for an escort or stay in harbour. A convoy that gets through delivers its real cargo. Test neutral shipping, allied ports, lost escorts and a siege lifted by a relief fleet.

### [Phase 8 · Prosperity and victory](phase-8.md)

Promotion still costs materials. Schools need fresh books. Wealthy towns order furniture, lighting and luxuries. Public buildings need repairs, and Aristocrats need spices. Missed deliveries slow growth and block advancement. Only missing food affects hunger.

In one town, sustain at least 120 Aristocrats, 90% dietary coverage, current deliveries, solvency and a positive operating balance for 30 consecutive simulation minutes. Credited exports are capped at half of retail receipts. Conquest requires seeing a rival first and then passing two consecutive minute checks with no surviving rival ships or towns. Both results allow continued play.

## Evidence needed before training

1. **Play the entire economy.** Reach Aristocrats from a fresh start without injected goods. Repeat with a trading partner and with self-supplied colonies. Test an interrupted route, failed harvest and recovery. Confirm a real foreign purchase of a Plus product. The [live tools route](validation.md#two-island-trading-24-december-2026) covers the existing port rules only.
2. **Trace shortages.** Follow a load from farm to cart to warehouse to tavern or stand and home. The [rival trials](economy.md#rival-logistics-24-december-2026) found empty taverns, uneven food delivery and deficits. Separate bad planning from transport failures and unsustainable prices. Retain the current planners as opponents for comparison.
3. **Prove stability.** Create a new named save for each live run at regular speed. Compare town, ship and household state before and after reloads. Run [separate-PC LAN matches](validation.md#what-still-needs-real-matches) with simultaneous orders, AI, disconnects, recovery and different guest arrival orders. Measure frame times, memory and stalls on busy maps. Check compact screens and Windows alongside Proton.
4. **Build the training interface.** Extend the [test lab](lab.md) with repeatable resets, player-visible observations, legal orders, command results, replay checks and explicit match outcomes. Keep unexplored resources and hidden rival stocks out of the input. Reserve unseen world seeds for evaluation. Compare against the current planners under equal starting conditions.
5. **Keep multiplayer reproducible.** Train offline. Validate that the same match and model produce the same orders on supported machines, or synchronize one authoritative stream of orders. Include the rules and model versions in compatibility checks. Keep training out of live LAN matches.
