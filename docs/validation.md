# Anno 1503 Plus validation

> These are historical development notes. They describe earlier playtests and local checkpoints. See release notes for tests performed on each public build.

[Phases 3 and 4](phase-3.md) are in single-player testing. Multiplayer qualification is still open. Target the English Steam History Edition build 13895867 on every PC. Do not mix Plus versions.

## Underfort with one and two greengrocers

Lab2, 25 December 2026. Loaded `prestock 1225 145418` twice on profile `plustest52`. The control had a butcher at (714, 748) and a greengrocer at (714, 749). For the second run, built one more greengrocer at (728, 749) beside the existing road before the first full measurement window. No road or production changes. Used [the shopping recorder](lab.md#comparing-food-stands) for six complete game minutes in each run, ending on municipal pulses 30, 45, 60, 75, 90 and 105. Both runs had 158 residents in the same 18 homes.

| Observation | One greengrocer | Two greengrocers |
| --- | ---: | ---: |
| Filled orders at original greengrocer | 147 | 60 |
| Filled orders at new greengrocer | — | 119 |
| Filled orders at butcher | 20 | 22 |
| All filled food orders | 167 | 201 |
| Short orders | 0 | 0 |
| Home receipts | 159 | 205 |
| Receipts in the three homes at y = 763 | 13 | 21 |
| Homes with at least one receipt | 18 | 18 |
| Underfed homes at minute boundaries | 0 | 0 |

The new counter took some demand from the old one. Total home receipts rose by 46, about 29%. These counts measure individual foods received, so they cannot establish tonnes consumed, unique trips or profit. A receipt can arrive in a different minute from its purchase. This is one small-town comparison. There was no observed hunger or loss of coverage to justify increasing stand radii. Test longer with larger settlements and a covered Town market before changing capacity. The normal-speed review saves are `onestand 1225 145929` and `twostands 1225 150311`.

## Original fishing hut and forester restored, 25 December 2026

Reloaded Underfort on Lab2 and checked both original models at the water and in the woods. Compared model records and their texture bytes between the stock installation and all three installed Plus archives. Each archive matched all 72 forester frames including timber stacks and 12 fishing hut frames. All three states of both construction icons matched in each of the three menu atlases after accounting for the shifted frame numbers. The guide uses separate illustrations. The following two earlier art trials are historical. Save files use the currently installed art.

## Earlier shoreline and woodland artwork, 25 December 2026

Lab2, solo, profile `plustest52`. Reopened Underfort with the redesigned huts. The 3 × 4 fishing hut at (707, 742) kept the road connection. The audit found 13/13 producers connected. Rotated the camera around the shore at full zoom and inspected the front and back of the foresters. The braces reach the water in the seaward view and the bank hides the lower posts from inland. The test covers this stretch of shore. Try steep banks and other orientations on new islands as well.

The earlier build tested continuous pier supports on the replacement art. Those checks and the source sheet were retired with the replacement models.

## First districts, mineral regions and redesigned huts, 25 December 2026

Lab2, solo, English Steam build 13895867, profile `plustest52`. The open Spice Coast world was preserved as `preurban 1225 132126`. After installing Plus, the game reloaded it and ran at 1.00× for a 15.6-second sample with 308 and 407 residents in the two rival towns. The later checkpoint is `urban 1225 132602`.

Underfort had an occupied player district. Open a market hall and advance through the lower ledger to the mineral survey, then choose **District census**. The first reading was 18 occupied homes, 158 residents and 70% meeting food targets. A separate live household count verified the first two figures. The percentage can change with shopping and population. Use `census 1225 132819` to revisit the town before the fishing hut.

The fishing hut at (707, 742) started without a road. Completing the connection at (711, 743) and (712, 743) took the road audit from 12/13 to 13/13. Load `huts 1225 133034` to inspect the shore and nearby foresters. The boat, both build buttons and selected production panels were visible. Automated checks decoded all three zoom levels in each archive, including the new hut views, and verified the timber stack still has five stages per direction.

The mineral test covers all six generated climates, both fertility settings, grain on and off, and an unknown pattern. It checks that existing deposits remain valid and only empty ground receives additional sites. Still open are usable extraction sites across seeds, repeated deliveries, every coastal orientation, large districts and multiplayer. The 535 interface states are offline renders. The two live market pages were checked manually.

## Rival budgets and freight, 25 December 2026

Lab2, solo, profile `plustest52`, accelerated simulation. Opponents used normal prices, construction costs, roads and deliveries. The recorder measured elapsed simulation time separately from the wall clock. These runs do not establish multiplayer synchronization.

The first forecast build ran North Wind from a fresh start for 187 simulated minutes (`north 1225 120733`). The three main towns ended with 302, 120 and 413 residents and no underfed homes in the last sample. Rival 2 never left Pioneers. No town reached Citizens. The first build also required bricks in reserve to consider paving. The revised build checks the cash budget, tools and staple stocks without requiring bricks for that gold purchase.

All three comparison runs started from `north 1225 105922` and recorded 30 simulated minutes. Each used the same any-side cart access rules. Clock start offsets and game decisions can vary. The operating balance covers seconds 1,180 to 1,780, including both islands. It estimates retail sales less building charges, excluding trade, shipping and construction. The table shows the first Citizen time after recording started and the end state of Rival 1.

| Planner | First Citizens | Citizens | Total residents | Treasury | Operating balance (gold/min) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier planner | 7 min 00 s | 127 | 329 | 11,034 | −183.0 |
| Revised forecast | 7 min 30 s | 97 | 313 | 17,175 | −143.1 |
| Revised repeat, `planagain 1225 121324` | 7 min 02 s | 84 | 314 | 14,637 | −143.3 |

The revised planner retained more cash and fewer Citizens in this sample. Rivals 2 and 3 stayed at Settlers. A live road survey found 102 of 102 connected producers over five islands. One stone tile appeared on island 0 between minutes 23 and 25. Each of four toolsmiths had repeated output drops of at least half a tonne. The recorder also flagged overdue school books and a timber shortage at a sawmill. A connected road cannot guarantee supply or promotion. After the recording the game stalled during saving, with the main thread waiting in Proton's X11 display code and the DXVK submit thread waiting in XFindContext. The recorded comparison is separate from the repeat checkpoint.

A fresh Spice Coast game on the revised build ran 185 simulated minutes at 63.74× measured speed (`spice 1225 121648`). Rival 1 reached Settlers 28 min 26 s into recording and Rival 2 took 164 min 50 s. The recorder started about two minutes into the world. Rival 2 had a tavern but lacked a chapel and a distillery for much of the run. Both appeared before the first promotion. Nine stone tiles appeared on Rival 1's main island. A road survey near world minute 182 found all 53 producers connected. The towns ended with 308 and 263 residents and no underfed homes in the final sample. Neither reached Citizens. The last ten minutes of retail sales minus building charges averaged −93.0 and +47.8 gold/min respectively. Neither met the full three-hour target.

The installer and handbook share all 75 production rows and 31 operating cost overrides with the planner. The values match the previous build. Tests cover a two-mill pause and restart, reserved pickups, stock projections, multi-input demand, purchase gates, cash limits, bridge avoidance and incremental paid paving. The installed workshop placement tests kept their original instruction budget. These checks do not imply that every opponent makes a profit or that every shortfall is recoverable.

A later reload of North Wind on the regular clock exposed a coastal road problem. On island 23 a new tobacco plantation at (253, 933) and processor at (258, 936) shared the warehouse road but could not reach an inland hall. The problem persisted for six simulated minutes. The layout is saved as `coastgap 1225 122017`. The route around the fields took nine steps including five existing road tiles. The old repair search stopped at eight. The final patch allows up to twelve steps within the same 21 by 21 survey, with one normal road order per decision.

With that change the AI built the four missing dirt tiles in order at (254, 929), (255, 929), (256, 929) and (256, 930), leaving all the adjacent tobacco fields in place. The island went from 16 to 20 dirt tiles and from one connected producer out of three to three out of three. The live survey then counted 103 connected producers across five islands. Both new buildings also had output drops before completion. The road test measures continuous access to an inland hall. A nearby processor or warehouse can still collect without it. The repaired checkpoint is `coastfix 1225 122450`. The regular clock ran at 4.00× during the road test and 1.00× before saving. In that last recording Rivals 1 and 3 had 112 and 28 Citizens respectively.

## All-side cart collection, 25 December 2026

Lab2, solo, profile `plustest52`. Replayed `north 1225 103657` twice, for 3,600 simulated seconds each. The control already had the new frontage data and priority scoring. The game still registered worker entrances as freight stops in that build. The second build registered stops on the inside of road-facing edge tiles and included the small hall upgrade decision. No additional roads were required at the two toolsmiths. Neither town changed its number of small or upgraded inland halls during the recording.

| Toolsmith | Control, 63.08× | New freight stops, 59.47× | Final bin with new stops |
| --- | ---: | ---: | ---: |
| 283, 285 | 0 | 46 | 0.8 t |
| 283, 400 | 0 | 28 | 0.5 t |

Counts are sampled output drops of at least 0.5 t. They show repeated collection. They do not measure delivered tonnage or individual cart trips. Both control bins ended at 5 t. The named checkpoints after these recordings are `edgecontrol 1225 113219` and `edgefreight 1225 113654`.

Also replayed `north 1225 105922` for 1,800 simulated seconds at 63.58×. A road audit during the run found routes for all 102 producers across five towns. The farm at (255, 241) had six observed drops and ended with 1.2 t of carrots. Its town reached Citizens at +420 s and had 127 Citizens at the end. The other rivals remained at Settlers. Checkpoint after the run is `edgeveg 1225 113808`. The control and later replay use different worlds, so the Citizens result alone cannot establish what caused advancement.

In the player town on the regular clock (F5 measured 1.00×), the dirt road tool no longer displayed the producer entrance markers. Placed a rotated sheep farm at (724, 730). The panel displayed `Road?` both without a road and with an isolated road tile. Joining the road to the network cleared the warning and brought the road audit from 11/12 to 12/12. At F7 (4.00×) the farm showed two output drops in 151 simulated seconds. Load `regedge 1225 114213` to inspect the connected farm. The live panel survey follows streets within 16 tiles of the building centre. If a road continues outside the survey, the panel leaves the status undecided. Use `./lab roads` for the whole island.

The hall upgrade purchase was exercised in the native fixtures. No second cart upgrade was observed during these replays. Multiplayer and full-game progression remain unverified.

## Rival cart access, 25 December 2026

On Lab2, load `north 1225 103657` under `plustest52` to reproduce a pair of stalled toolsmiths. Before the entrance fix both had a continuous street beside the building, 5 t of finished tools and room in town storage. Neither showed a pickup across 123 and 100 observed minutes respectively. The road touched the blank side of each workshop.

Replaying that save with the entrance fix for 3,600 simulated seconds at a measured 62.09× yielded the checkpoint `fixedcart 1225 104436`. The first rival added three road tiles along the east edge to the street south of the toolsmith. The second rival reached an east entrance from the north. No buildings or fields were removed by the repair.

| Toolsmith tile | Output drops of at least 0.5 t in the replay | Final bin |
| --- | ---: | ---: |
| 283, 285 | 20 | 1.0 t |
| 283, 400 | 37 | 0.1 t |

These are sampled changes in the workshop bins. Production and collection can occur between samples, so the drops show that collection resumed. They do not give an exact cart count. The observer made no purchases, placed no roads and added no stock.

A fresh 11,220-second North Wind game with the same door rules reached a measured 62.43×. At minute 182 the map audit found paths for all 85 producers to an inland market hall. Each of the three toolsmiths moved tools. Two vegetable farms and a grain farm still had persistent pickup warnings at the end. Road access alone did not guarantee timely collection. This test also exposed an empty housing slot in a new warehouse town. The first rival kept opening more ports. The subsequent build checks for actual houses and lands the remaining building supplies at the first port.

### Comparing access from any side

The read-only `./lab roads` check compares the existing streets with a hypothetical loading point at every edge tile. The snapshots below use the same maps, buildings, rotations and roads for both calculations. A shorter path need not mean a faster delivery. These are geometric comparisons, with no change to in-game entrances or arrows.

| Map at approximately 180 simulation minutes | Connected by current entrances | Newly connected | Shorter routes | Total tiles saved |
| --- | ---: | ---: | ---: | ---: |
| Spice Coast | 57/57 | 0 | 17 | 22 |
| North Wind | 101/101 | 0 | 32 | 37 |

The later Spice Coast run saved as `spice 1225 105545` at 11,220 seconds. Both rivals reached Settlers and neither reached Citizens. The first rival founded a warehouse on island 7 and added an inland hall. No spice delivery reached an occupied house. The test driver stopped on the rating screen after saving. We checked the complete simulation trace with `./lab review`. The new settlement had less than ten minutes of accounts, so the first rival lacks a final cross-island balance.

Load `north 1225 105922` for the North Wind run, or `tradecart 1225 110102` for its continuation. Two rivals founded ports, built inland halls and planted spices on island 8 and tobacco on island 23. The observer saw spices unloaded at the first rival’s home port. The other ship carried tobacco leaf, but a household sale of processed tobacco was not verified. During the run a shipyard had a disconnected stub. By the late snapshot its road was connected. The subsequent build added the two shipyards and two cannon workshops to the explicit footprint and entrance tables. That build reloaded North Wind at a measured 1.00× and saved the observer game as `regularcart 1225 110421`.

| North Wind rival | Settlers at the end | Balance in the final ten minutes, gold/min | Missing deliveries at Settler homes |
| --- | ---: | ---: | --- |
| 1 | 315 | −85.2 | Vegetables |
| 2 | 300 | −13.2 | Church, tobacco or spices |
| 3 | 315 | +26.6 | Tobacco or spices |

None reached Citizens. The first rival’s farm at (255, 241) had a continuous road and 7 t of carrots still in the building. A market hall and enough storage are necessary, but cart scheduling and route length can still limit collection. The snapshots compare geometry only and cannot show how changing entrances would affect simultaneous pickups or progression.

## Rival planning and three-hour survival, 25 December 2026

Lab2 ran the English Steam build 13895867 under Proton. These fresh single-player games used the harder rules. Settlers and Citizens again need the stock 0.5 tavern ration. A distillery at full efficiency needs 2 t of potatoes and two minutes for 1 t of spirits. The stand and market unlock fixes remain. The observer stayed at sea and made no purchases, gifts or population edits.

Each map ran for 11,220 simulated seconds. Load `spice 1225 090621` or `north 1225 090953` under `plustest52` after a regular Steam launch. These are observer saves. The camera starts with a ship and the player has no town. North Wind reloaded at a measured 1.00× with the same rank counts in all three towns. The follow-up checkpoint is `regularai 1225 091200`.

| Map | Rival | Final Pioneers | Final Settlers | Vegetable farm additions | Peak Settler homes with vegetables | Final gold | Last 10 min, gold/min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Spice Coast | 1 | 0 | 345 | 7 | 0 | 4,974 | -29.5 |
| Spice Coast | 2 | 0 | 345 | 7 | 0 | 4,776 | -16.2 |
| North Wind | 1 | 0 | 345 | 7 | 18 | 4,144 | -10.6 |
| North Wind | 2 | 24 | 270 | 9 | 0 | 3,406 | -73.7 |
| North Wind | 3 | 88 | 150 | 8 | 0 | 32,381 | -42.2 |

All five rivals retained Settlers for the final sample and stayed inhabited for at least 182 minutes. None reached Citizens. All five lost money on operations during the last ten minutes. Spice Coast ran at 63.83× and North Wind at 62.38×.

The [three-hour target](lab.md#comparing-rival-economies) requires continuous habitation, retained Citizens, positive cash and a positive operating balance. Gold/min estimates sales less upkeep across the rival’s islands. Trade and construction also affect the treasury. Farm additions count observed increases in the building count and can miss very short-lived farms. The records do not identify the command that removed a farm.

The first run with the restored recipe and new planner (`spice 1225 085435` and `north 1225 085826`) recorded 62 vegetable farm additions on Spice Coast and 66 on North Wind. The revision spaces out retries and looks for surviving beds before planting more. Both Spice Coast towns supplied a church and a school to 23 Settler homes at peak. Neither recorded vegetables in stores. North Wind had orders for carrots, salt and spices at all three ports in the same live inspection. Posting a bid alone cannot guarantee a shipment.

Across both maps the count fell from 128 to 38 farm additions. Only North Wind seat 1 recorded purchases of vegetables (1.50 t of cabbage). The third North Wind rival sold 0.074 t of potatoes despite finishing with over 100 t in stores. That town sold 0.363 t in the earlier run. The report now shows purchases separately and flags less than a tonne of potato sales with at least eight tonnes in stock. No occupied Settler house recorded tobacco or spices. Check farm removals, overlapping food deliveries and viable overseas suppliers before judging any upgrade costs.

These are individual runs. The native controller can change placement and timing between starts. The fixture tests verify the paid cart road command and blocked routes. The live recordings do not establish which road tiles this planner built. Multiplayer remains untested.

## Food counters and supply timing, 25 December 2026

Lab2 used the English Steam build 13895867 under Proton. These were accelerated solo games with ordinary building commands. No inventory or population edits were used. The runs below supersede the earlier unlock schedule in the historical notes.

### Rival towns

The earlier two maps had three towns with no food counter and two with an immediate Aristocrats' market. Replaying those recordings through the revised lab flagged all five cases. In a first retest all five reached Settlers. A second build allowed a surplus-producing rival to add a second distillery and let the AI order a paper mill as soon as it unlocks. The table shows fresh games on this second build, in profile `plustest52`.

| Map and checkpoint | Seat | Fish, game and potatoes sold (t) | Final Pioneers | Final Settlers | Estimated gold/min, last 10 min |
| --- | ---: | ---: | ---: | ---: | ---: |
| North Wind · north 1225 051158 | 1 | 73.09 | 168 | 0 | +52 |
| North Wind · north 1225 051158 | 2 | 127.24 | 72 | 300 | +215 |
| North Wind · north 1225 051158 | 3 | 75.73 | 168 | 0 | +42 |
| Spice Coast · spice 1225 051347 | 1 | 207.16 | 64 | 330 | +130 |
| Spice Coast · spice 1225 051347 | 2 | 137.19 | 56 | 225 | +78 |

North Wind ran for 60 game minutes and Spice Coast for 90. Each town built both basic food stands. None opened a covered market early or showed a home below half a ration in the samples. North Wind seat 2 and Spice Coast seat 1 each built a second distillery. Estimated operating balances exclude trade and construction. Several treasuries fell despite positive recent operating balances.

No rival reached Citizens. North Wind seat 1 stocked spirits but never built a tavern. Seat 3 had a chapel and tavern but stayed at Pioneer. The two towns that passed 240 Settlers never held the church bill of 4 t cut stone and 2 t glass together. Neither Spice Coast town recorded a qualifying Citizen diet at a Settler house. Placement and deliveries remain variable between runs.

### Underfort

From `underfort 1224 210004` in `plustest52`, both one-hour trials started with 120 Pioneers and 45 Settlers. Neither had a home below half a ration. The control had two potato farms and no distillery. Only 4/256 t of spirits remained in the tavern throughout. The town finished with 144 Pioneers and no Settlers at −16.7 gold/min (`settledqa 1225 050913`).

With a distillery built at (718, 743), the town produced 58.7 t of potato spirits, retained all 45 Settlers and averaged +44.2 gold/min (`distilledqa 1225 051521`). The earlier recipe retained 30 Settlers at +25.6 gold/min in the same test. Both the recipe and demand changed between builds. The added building cost is outside these estimates.

The distilled checkpoint reloaded in a fresh Steam session at measured 1.00× speed. All five observations showed 120 Pioneers and 45 Settlers. The follow-up save is `underfortqa 1225 051915`.

### Citizen upkeep and service

Both recordings used `costpanel 1225 004210` in `anagnose`. They began after setup with 208 Pioneers, 75 Settlers and 123 Citizens. Account figures use observed cycles, exclude construction and trade, and include 45 gold/min for the uninhabited second island in the last column. The saves were made after recording and can show later balances.

| Checkpoint | Added distilleries | Final Pioneers / Settlers / Citizens | Main island sales/min | Main island charges/min | Both islands net/min |
| --- | ---: | --- | ---: | ---: | ---: |
| cityqa 1225 051611 | 0 | 288 / 0 / 0 | 369.7 | 601.0 | −276.4 |
| pairedqa 1225 051703 | 2 | 248 / 15 / 112 | 494.1 | 616.0 | −166.9 |

The two distilleries at (730, 760) and (713, 741) made 18.5 t over 12 game minutes. Both taverns were empty together in 148 of 179 samples. In the control the bins were empty in all 178 samples. In a separate read of the homes during each trial, tavern service was the lowest service in 205 of 205 negative service observations in the control and 141 of 141 with distilleries. These are repeated observations, not distinct homes. No home was recorded below half a ration. Books were overdue throughout the two-distillery recording. The older city had no printing press. Moving an unlock does not add an existing factory or restock a school.

Both branches ran out of cash. The main island included eleven main market buildings, two taverns, two upgraded chapels, a church and several industries with stalled deliveries. The brickworks lacked charcoal for two minutes and the tobacco workshop lacked leaf. The next comparison should supply the school, verify the tavern delivery routes and pause idle production one change at a time. This test does not justify reducing operating charges across the board.

## Economy and logistics, 25 December 2026

Lab2 ran the English Steam build 13895867 under Proton with the local Phase 8 changes on top of `9f7638a`. All results below are solo. Accelerated recordings used the temporary 16-step clock at F7 (about 64×). The player tests branched from existing development saves. The rival tests started fresh worlds with the human ship offshore. No inventory or treasury was edited. Promotion is manual for the human player.

### Player towns

Each estimate averages recorded retail income minus building charges over 15 accounting cycles per budget minute. It excludes construction, trade and ship expenses. Treasury is separate. A player with two islands has one treasury and two sets of building charges.

| Starting save | Intervention | Game minutes | Population at start and end | Gold/min | End checkpoint |
| --- | --- | ---: | --- | ---: | --- |
| pioneer 1224 204845 | None | 30 | 144 → 144 | −8.2 | initial 1225 014215 |
| underfort 1224 210004 | None | 60 | 165 → 144 | −16.8 | settled 1225 014343 |
| underfort 1224 210004 | One potato distillery | 60 | 165 → 158 | +25.6 | distilled 1225 014736 |
| costpanel 1225 004210 | None | 12 | 409 → 288 | −272.4 | citizens 1225 013618 |
| costpanel 1225 004210 | Two potato distilleries | 12 | 369 → 302 | −278.7 | paired 1225 014900 |

Use profile `plustest52` for the first three rows and `anagnose` for the last two. The named checkpoints come after the recorder stops. Saving a running world takes time, particularly with the accelerated clock.

Underfort began with 120 Pioneers and 45 Settlers in each run. Both branches had zero homes below half a ration throughout. Without a distillery the tavern stayed empty and all Settlers were gone after 15:26. The distillery at (718, 743) made 29.7 t of spirits and the town kept 30 Settlers. For a comparison that removes the difference in setup time, the common clock window from 2:00 to 60:00 gave −17.5 and +25.4 gold/min respectively over 859 cycles per branch. One pair of runs cannot establish a universal ratio of taverns to distilleries.

After restarting Plus with the regular clock, the distilled checkpoint retained 128 Pioneers and 30 Settlers across 18 observations at 1.00× speed. The follow-up save is `regular 1225 015158` in `plustest52`.

The two-island test recorded a charge of 45 gold/min for the uninhabited port alone. The main town had no working drinks chain in the baseline, no books and no printing press. All 179 samples had empty tavern bins. Books were overdue in 139 samples. In a separate replay, the tavern had the lowest service reading in all 456 Settler and Citizen home observations with a negative service factor. These are repeated observations of the same homes. The book penalty capped the food score at 104, which gave a neutral food factor in the observed tables. Adding two distilleries produced 11.9 t of spirits but left both taverns empty in 148 of 179 samples. Neither run retained Citizens. The second recording started later with less cash and fewer people, so it only tests whether those additions were sufficient for recovery.

### Rival towns

| World and checkpoint | Duration | Settlers reached | Citizens reached | Stored food without a counter |
| --- | ---: | ---: | ---: | --- |
| North Wind · north 1225 013918 | 60 min | 1 of 3 | 0 of 3 | Rivals 2 and 3 |
| Spice Coast · spice 1225 014112 | 90 min | 1 of 2 | 0 of 2 | Rival 2 |

Both saves use `plustest52`. The two towns that reached Settlers recorded building 1324 (Aristocrats’ market) four seconds after their first observation. Neither had any Aristocrats. The other three never recorded an animal stand, produce stand or combined market. They had zero recorded fish, game and potato purchases despite sustained episodes of underfed households alongside at least 6 t of game or fish. Check the original AI's starting building selection and the Plus recovery path. In `agriculture_ai.h`, `market_shop` requires an existing meat or produce stand to select a site for its partner. A town missing both needs a separate way to establish its first counter.

### Production and upper ranks

The native fixture withheld the last stock unit of each of three inputs at a brewery, smokehouse, fish salter, printing press and furniture workshop. All 15 interruptions preserved the remaining inputs for 60 more work steps. Restoring one unit completed the expected minute of output. Additional fixtures test all four promotion baskets against all six overdue flags and run one-hour supply budgets across the 200/201 wealthy and 150/151 Aristocrat thresholds.

Two progression risks deserve a separate playtest. The smokehouse and fish salter unlock at 25 Settlers but local barrel production starts at 120. A cheese route can satisfy the processed group without barrels. The first Citizens need school books while the printing press requires 120 Citizens. At full output a single press makes 60 t per hour, equal to four teaching buildings' demand with nothing left for promotions. Check imports and the race to 120 Citizens before changing prices. The fixtures do not establish sustainable live Merchant or Aristocrat economies. No uninterrupted Pioneer-to-Aristocrat playthrough was achieved.

## Town market and construction buttons, 25 December 2026

The current Town market uses a single 4×4 definition. The 3×3 results below describe the previous build. On Steam under Proton at 1920×1080, the new market occupied (724,763) through (727,766). Placement took 4 tools, 10 timber and 6 bricks. The test town had a paused charcoal burner and paused brickworks. After restarting the burner and one brickworks and switching the brick order to buying, warehouse stock reached 14.2 t before placement. The farm's planting shortcut refilled vacant beds. The separate `plaza 1225 000235` save reloaded with all 16 tiles occupied and the food counter panel working. The market was visible at all three zooms.

The construction review included Squares and Streets, public buildings, farms, workshops and mines. The installed tests compare the native button rims and coverage of the four stalls, three markets, school and university across both sidebar sizes and all three button states. The production tests check contact between each input icon and its connector, including the first opaque row. All 15 lab checks passed with 437 interface states across 27 panels. Seven handbook tests passed. This run covered single-player only.

## Production panels, 24 December 2026

All 15 lab checks passed, including 434 preview states across 26 panels. In the English Steam build under Proton at 1920×1080, the vegetable farm showed three joined outputs and the planting button. The fish salter showed three joined inputs. The potato distillery showed 2 t of potatoes and 1 t of spirits over 2:00. A newly placed chicken farm showed a gold + beside grey straw, plain grain, joined eggs and poultry and an 8:00 interval. The test save is `recipes 1224 232941`. Supplied livestock variants and the compact sidebar were checked in preview.

## Markets, materials and schools, 24 December 2026

On Steam under Proton at 1920×1080, the town market occupied tiles (720,763) through (722,765). The build deducted 4 tools, 10 wood and 6 bricks. All four department tabs opened. Turning off pastries set only bit 19. Saving and reopening preserved the selection. Switching the offer back on cleared the bit. The final tab design omits a hover caption that left a blank rectangle over the selected button.

After the paving correction, I reopened the town in the separate Steam Plus installation. At full zoom the stalls sat on the 3×3 paving and a pedestrian and cart were visible at the street edge. At the wide zoom the selected market showed the household search area. Double-clicking a greengrocer extended the highlight to the other greengrocer's district. The Town market excluded the specialist stands.

The live town contained one Town market. The installed AnnoWelt selection loop was also tested in an emulator with two Town markets, one Grand market, one Aristocrats' market, duplicate butchers, the other three food specialists and a stock stall. Each large market returned all four market positions. Each specialist returned only its own kind. The archive test checks the front paving depth in all four orientations at every zoom in all three catalogues. Still verify the combined outline of several large markets in a live town.

The distillery at (713,757) took in potatoes, showed the bottle and a two-minute output interval, and produced a tonne that reached local storage. The bar agreed with the city's inventory, including 23 t of nails. The simulation tests cover foreign-town visibility, a required material at zero, all ten stock labels and switching away from a town.

The material bar test reopened the same town with nine visible materials. With marble still locked, the planks followed the bricks and the population followed the furniture. Selecting a house plan placed the timber cost below the timber count. Cancelling restored the single row. The installed frame tests cover both UI scales, all ten slots, noncontiguous unlocks, placement and foreign towns. The texture checks compare the native bevel and check for variation in the exposed background on both atlases.

The three installed catalogues use the same 5×4 school lot, masks and entrances for both stages. The university is 6×5. The live test inspected an existing school. Still test an in-place school upgrade in a fresh settlement, construction of both late markets, walking distances and delivery counts across a range of population densities, and multiplayer save/reload. The earlier test world contains older building placements and is unsuitable for measuring new-game progression.

## Freight roads, 24 December 2026

**Local single-player check.** English Steam 13895867 under Proton, separate Plus installation. In a developed town, use Squares, Streets to pave a two-by-two block and one isolated street tile. The read-only movement sample compared displacement to the current native velocity and elapsed simulation ticks on straight segments within a tile. Median freight speed relative to baseline was 0.90 on dirt (1,964 observations), 1.15 on the single paved tile (only two observations) and 1.35 on the avenue (48 observations). Resident walkers remained within rounding of 1.00 on all surfaces. These are movement samples from repeated trips, not independent deliveries or a throughput benchmark.

The new town charge went from zero to one gold on the fifteenth pulse. After a normal-speed manual save and reload, all five paved tiles remained. The display cache reset and the bill returned at pulse 75. Local checkpoint **roads 1224 213002**, profile **anagnose**. The C fixtures exercise separate districts, partial blocks, boundaries, town accounts and demolition. The installed DLL test covers moving and stopped workers, the 16-bit clock wrap and pier exclusions. Future tests include LAN, delivery times across alternate routes and early-game profitability.

## First Harvest after the household changes, 24 December 2026

**Fresh start to Settlers.** Local development build based on `9f7638a` with the pending growth, economy and artwork changes, English Steam build 13895867 under Proton. Underfort used seed 1602, 50,000 starting gold and no opponents. The test used normal construction, traders, road deliveries and the manual promotion button. A read-only town and terrain inspection helped choose sites. No stock, money, population or promotions were granted.

The regular executable ran up to F7. The recorder started at 2:07 and collected 534 samples through 38:06 without a gap or a home below half a ration. Times are the first observations on the world clock, rounded down. The small town can live off the initial fish for part of this test.

| Time | Milestone | Gold |
| --- | --- | ---: |
| 6:42 | First Pioneer house | 49,008 |
| 16:54 | Crossed 125 Pioneers | 48,002 |
| 18:03 | 144 Pioneers in 18 homes | 47,913 |
| 36:45 | First manual promotion, eight Settlers | 43,017 |
| 38:06 | 136 Pioneers and 15 Settlers | 43,073 |

The first promotion preceded any salt in recorded city stock. The home had leather, cloth, tavern and chapel coverage. The promotion rule averages eligible goods and tavern supply, so a missing salt delivery alone does not veto an upgrade. Review that trade-off before making salt a hard gate. A different layout and strategy make the earlier 50:27 promotion an unsuitable baseline for measuring a code change.

### Delivery and interface findings

- Both initial foresters retained roughly 5 t while town wood fell to 1 t. Extending roads along the warehouse and huts preceded renewed collection. Test entrances separately from [road speeds](design.md#road-upgrades). Later the town reached its 90 t wood limit. Replaying the same trace after resetting pickup timers at full capacity removed four forester warnings. The hunting lodge still showed a 1.12 t pause followed by a reduction at +375 s, and the tannery ran out of hides.
- The crowded potato farm with planted fields showed 71% spirits and 0% potatoes at inspection. A second farm built on open pasture without planting fields showed 0% spirits and 17% potatoes, followed by potato deliveries. Compare identical sites with partial and full planting before changing yields. Check whether automatic planting leaves room for pasture.
- The residence panel can show 3/3 with a disabled arrow. Three dishes alone do not prove protein coverage. Check the existing food detail view for missing groups, then test a small native protein indicator beside the bar. No UI change was made during this run.

### Accelerated replay

Loaded the saved town in a separate [solo clock session](lab.md) with 16 simulation steps per update. The clock restarts on load. The two recording windows below have a gap between them and exclude loading and saving.

| Test | Simulated time | Wall time | Effective speed | Result |
| --- | ---: | ---: | ---: | --- |
| No player actions, F7 | 60 min | 56.3 s | 63.91× | 889 samples, 136 Pioneers and 15 Settlers throughout. Gold went from 43,180 to 42,570, including trading. |
| Manual upgrades at F8, then F7 | 90 min | 184.9 s | 29.20× | 1,336 samples. Peaked at 112 Pioneers and 60 Settlers, ended at 120 and 45 with 44,156 gold. |

Both windows had zero recording gaps within the window and no home below half a ration. The second window lost an occupied Settler house at +25:30. The remaining three houses dipped to 37 Settlers before recovering to 45. Cloth, leather, tavern and chapel histories were present at the drop. Salt, school and church histories were absent. Presence alone does not measure adequate supply. Replay the loss at regular speed, record individual service levels and check the growth decision before adjusting difficulty.

A 2,950-second window starting at +40:00 averaged an estimated **+29.4 gold per budget minute** in retail receipts less building charges, excluding construction and trade. The warehouse ended with 90 t of game and under 1 t each of fish and potatoes. Check why individual homes miss protein while the town has game. Track the stand and shopper deliveries separately.

Replay on the test PC with profile `plustest52` and the matching local build. Use `pioneer 1224 204845` for the farms, `settlers 1224 205340` for the first promotion and `underfort 1224 210004` for the later town. All three are separate F5 saves. After exiting the accelerated session and restarting normally through Steam, the Underfort checkpoint reloaded with 120 Pioneers and 45 Settlers. A separate clock check measured 1.00×.

### Spice Coast and North Wind retests

With the shortened catalogue, the test driver initially selected First Harvest for the Spice Coast case. The ship had 50 t fish, there were no rival towns and the trace remained empty. The menu still includes two header rows. Removed the one-row offset and verified Spice Coast by the 25 t potato cargo and the two AI settlements. The player ship stayed idle.

- **Spice Coast opening.** The recorder was interrupted after 3,453.8 simulated seconds at 64.00×. The game continued. Both rivals reached Settlers, with populations of 288 and 308 at the last sample. Neither had Citizens.
- **Separate 30-minute follow-up.** 63.99× over 28.1 seconds. Each rival went from zero vegetable farms to at least one and back to zero within 30 seconds. This happened three times per rival. No occupied Settler home registered vegetables, salt or a Citizen diet during this window. Check placement, field planting, demolition and replacement before changing AI budgets. The final ten minutes averaged roughly −88 and +2 gold per budget minute before construction and trade. The towns ended with 5,368 and 3,714 gold. The later checkpoint is `spice 1224 210331`.
- **North Wind.** The corrected automated case completed 15 game minutes at 63.97×. Three rival towns reached 88, 112 and 72 Pioneers. The driver verified `north 1224 210411` and returned to the test profile.

No game crash was observed. These runs do not establish progression to Citizens or later ranks, long-term solvency, parity between accelerated and regular play, or multiplayer stability.

## Expanded production yards

In Ore Monopoly on the test PC, all eight new buildings fit around one industrial district. The placement preview rejected a smokehouse over an occupied chicken farm. A rotated sawmill occupied three by four tiles and accepted timber via its new road. The archive checks cover all three zooms and the AI placement tests include both orientations of rectangular buildings.

The first live run exposed an inherited four-tile search range for two food workshops. After changing it to the bakery's 16 tiles, I reloaded the same district with its grain farm, hunting lodges, cooper and roads. The chicken farm had grain and straw by 24 simulation seconds into the recording, and the smokehouse had game, wood and barrels by 44 seconds. The first positive town stocks were smoked meat at 199 seconds, eggs at 259 and poultry at 474. These are elapsed times for this settlement, including transport and startup. Use the [recipe table](phase-3.md) for production intervals.

A separate fresh run with the revised [lab layout](lab.md) delivered cut stone and glass, and produced bricks. One of 53 settler homes was lost during that run. The settler population fell from 795 to 780, failing the occupancy check even though no underfed homes were recorded. The cause remains open. These single-player runs do not establish multiplayer synchronization or compatibility with settlements from before the expansion of the yards.

## Profitability and promotion

I used the [offline lab](lab.md#testing-food-prices-offline) to reprice the first five complete minutes after a five-minute warmup in three Plus recordings on 24 December. The estimates below are retail receipts less building charges in gold per budget minute. The earlier scenario comparison uses changes in cash, which also include other expenses. The two measures are different.

| Plus recording | Current | Large cut to raw food | Large cut with preservation premium | Smaller change |
| --- | ---: | ---: | ---: | ---: |
| 600 Pioneers, Montana, `123750-564195` | +242.8 | −57.5 | −57.5 | +95.2 |
| Mostly Settlers, Ore, `123156-454204` | +415.7 | +407.6 | +407.6 | +411.8 |
| Two islands including Citizens, `121126-497615` | +15.6 | −43.3 | −23.9 | +2.9 |

The large cut tested fish at 12 and game at 14 gold per tonne, down from 60 and 64. The preservation premium added 40 per tonne to both smoked meat and salted fish. The smaller change used fish at 40 and game at 38, with 25 extra for each preserved food.

The second port cost 45 gold per minute in the mixed town. With the large cut and premium the capital still earned 21.1, leaving a combined loss of 23.9. Even the smaller change left only 2.9. Extending the same window by one minute changed that figure to −3.9. These figures assume identical purchases. They exclude the proceeds and costs of external trade. Ore began with stored rations and bought little fresh food during this window.

None of these trials establishes a safe price change for a full campaign. The game prices remain unchanged. The next comparison needs two equally supplied Pioneer towns with different amounts of unused capacity, then a second measurement after financing the first group of promotions. Test the later ranks on their own before drawing conclusions about their profitability.

## Original History Edition and Plus, 24 December 2026

### Matched scenario starts

I ran **Trade with Montana** and **Ore Monopoly** once each in the unmodified English Steam History Edition and in Plus at `4dc9007`. All 32 files in the patch manifest matched the corresponding build. The two original scenarios matched the stock copies byte for byte. I used separate profiles, started each world from New game and did not build, trade manually or click an upgrade. Existing production, shoppers, automatic orders and opponents continued to run. I used F7 and measured 900 simulation seconds from world creation, then switched to F5 for the saves.

| Scenario and rules | Starting gold | At 5 min | At 10 min | At 15 min | Town upkeep per min | Residents at 15 min |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Montana, original | 15,000 | 16,384 | 15,926 | 15,612 | 690 | 600 Pioneers |
| Montana, Plus | 15,000 | 18,213 | 19,269 | 20,450 | 471 | 600 Pioneers |
| Ore, original | 30,000 | 33,311 | 35,674 | 37,483 | 585 | 825 Settlers |
| Ore, Plus | 30,000 | 36,987 | 38,940 | 40,975 | 467 | 16 Pioneers and 795 Settlers |

I read the human player's treasury, town upkeep and population by rank from the running game. Timed readings are within one simulation second of the column time. The Plus recorder stopped before the end of both trials. I used a direct reading at second 900 for Ore and resumed sampling Montana before minute 12. The checkpoints were saved a few seconds later. Cash includes trade and ship expenses. Town upkeep covers the buildings alone.

### Trade with Montana

The town began with 375 Pioneers. Both versions first reached 600 at about 81 seconds. Over minutes 5–15 the original treasury lost about 77 gold per minute and Plus gained about 224. The 219 gold difference in building costs accounts for much of the gap. A fishing hut costs 20 gold per minute in the original and 10 in Plus. The scenario starts with two.

At the end, all 75 original houses had salt. None of the 75 Plus houses did, despite about 183 t of salt in the warehouse. The six old food stands all map to **Meat, fish & dairy**. Only **Produce & bakery** sells salt in Plus. Neither version had tavern service at the final check. The Plus houses received fish and game, short of the three varieties required for Settlers. A salt delivery alone cannot qualify them.

**One change on a separate Plus replay.** All 75 houses still lacked salt after loading. I placed one Produce & bakery stand by the road at (523, 546). It cost 50 gold, one tool and one wood. Upkeep went from 471 to 476. About two minutes later 45 of 75 homes had salt. All 75 still had two food varieties. For players trying this scenario, start with a produce stand near each group of homes and add a third food such as potatoes. Check tavern coverage as well.

### Ore Monopoly

Both towns began with 10 Pioneers and 795 Settlers. Around 3 min 26 s the original promoted the last two Pioneer houses automatically. The population moved from 16 Pioneers and 795 Settlers to 811 Settlers as the town spent two tools and eight wood. Those houses then filled. In Plus, players must order each upgrade.

The opening treasury gain in Plus is unusually large. All 53 original Settler homes already showed cloth, leather and tavern service at second 22. In Plus all three delivery records were empty at second 14. At the end of the first minute, Plus had about 55 t of cloth left from 100 t and the original had 95 t. Plus also protects full, well-stocked Settler houses from early population loss under [specific conditions](../native/economy.c) during the first ten minutes.

From minute 5 through minute 15, after the initial shopping trips, the original gained 4,172 gold and Plus gained 3,988. The original had more paying residents by then. At minute 14, alcohol reserves were about 53 t in the original and 24 t in Plus. These figures cannot establish long-term profitability.

On reloading the Plus checkpoint the two Pioneer houses were full, with tavern service and enough food to pass the [hunger threshold](phase-3.md#shopping-and-advancement). Each had only two qualifying foods, fish and game. Even a player ready to click the upgrade button would need to arrange a third variety.

### What to take from these runs

These prebuilt towns show that keeping Pioneers solvent can be easier in Plus while getting them to advance requires more planning. Before changing prices again, compare a fresh settlement in each version. Record the first eligible promotion separately from the player's decision to spend the materials. Track gold remaining at 120 Settlers and 120 Citizens, including spending on the extra supply chains. Repeat on several islands. The two short scenario runs do not measure the time to finish a campaign or play against human opponents.

## Cloth, retail prices and the Citizen threshold, 24 December 2026

I replayed `city 1224 105939` twice on the test PC, starting with 420 people, one Citizen house, two sheep farms, two weaving mills and an existing spice route. I left the buildings, orders and routes alone. I used the game's speed controls, checked the homes through read-only observations and clicked the native upgrade button. Both trials began looking for promotions around 272 seconds and stopped clicking after five Citizen houses or 1,200 seconds. There were no grants or forced upgrades.

### What changed

- A sheep farm and a weaving mill each have a reference output of 2 t per minute. Weaving 2 t of wool now yields 2 t of cloth. The intermediate build increased shearing speed but pasture limited the flocks. The final build reduces grazing per tonne by roughly a third while retaining the pasture requirement.
- The Citizen goods table starts awarding a positive score one band earlier. This affects the table used for promotion into Citizens and for Citizen growth. Other ranks keep their tables. The church, school, diet, occupancy, building materials and manual approval still apply.
- The two markets charge the [revised retail prices](phase-3.md). I checked both panels in Anno. Port prices were unchanged. Food still earns money only at purchase.

### Comparing the recordings

Each row uses the first 15 simulation minutes of its recording. The estimates combine operating receipts and charges across both ports. Merchant transactions and construction affect the treasury separately. The recorder samples production in local bins, so stock already present, goods picked up between samples and purchases can all affect comparisons. The earlier reference used an older checkpoint with the same layout and a ship bringing back tools. These three measurements describe the same town at slightly different stages.

| Build and local recording | Wool t/min | Cloth t/min | Receipts/min | Charges/min | Balance/min |
| --- | ---: | ---: | ---: | ---: | ---: |
| Previous rules, `105457-258289` | 1.24 | 0.94 | 497 | 600 | −103 |
| Weaving, shearing, market prices and Citizen table, `120401-581927` | 1.22 | 1.21 | 587 | 600 | −13 |
| Same changes with lower pasture consumption, `121126-497615` | 1.82 | 1.83 | 657 | 600 | +57 |

The first 15 minutes contained 223 home-island observations per run. In the final replay 171 of those still showed zero cloth in storage. Inspect the mills and household deliveries as well as warehouse stock. The replay shows better throughput, with little spare capacity at this population.

### Progression and replay

The intermediate trial ended at 472 residents with five full Citizen houses and 2,429 gold. The printing press unlocked in Workshops at 120 Citizens. Save `city 1224 120917` preserves this branch. The final replay advanced two houses at about 336 and 387 seconds after loading. Both used the normal button with no tobacco supply. The estimated goods scores were 470 and 466, below the earlier target of 500.

Two more homes advanced at about 1,106 and 1,146 seconds with goods scores of 493 and 483. The first recorded count of 120 Citizens was at 1,159 seconds. I confirmed the printing press was available in the original Workshops menu. The final 20-minute recording had 297 home-island observations, zero gaps and no recorded underfed homes. It ended with 459 people, including 131 Citizens, and 2,419 gold. Estimated receipts averaged 646 gold per minute against 600 in charges. Over the same duration the intermediate build averaged 583 against 600. Sustained survival and time to the next rank still depend on deliveries and public services.

The diagnostic also flagged stationary stocks including 5 t of salted fish at (738, 750) and potato spirits at (788, 762). A stationary bin may indicate a paused producer or a collection problem. Neither was counted as food reaching a home. These runs did not test a fresh start, multiplayer or the higher ranks.

All 15 lab checks passed on the final rerun (`121425-790593`), including the installed farm definitions, simulated counter sales, automatic routes, foreign trade and 395 interface states. The offline interface checks do not compare live pixels. I separately checked the two retail panels in the game. One earlier Chromium export test timed out during launch and passed when repeated individually and in the full suite.

### Latest checkpoint on the test PC

I kept playing the final replay without further upgrade clicks. The follow-up recorder (`121640-373165`) stopped early with exit 143 after 354 of 360 seconds. Its 89 home-island samples showed no underfed households. I verified the population again directly in the game beyond the six-minute mark. All five Citizen homes reached 28 occupants, while two other Settler homes regressed to Pioneers. This was a single-player run on one map without rivals. Merchant and Aristocrat progression, victory and multiplayer remain unverified.

Load `city 1224 121825` under `the local test profile`. I saved at F5 and verified the reload with 168 Pioneers, 146 Settlers, 140 Citizens, 3,378 gold and 13 t of tools. Earlier checkpoints are preserved.

## First Harvest follow-up with meals and a spice route, 24 December 2026

**Reached Citizens. Expansion stalled at one Citizen house.** These are branches from the earlier First Harvest campaign below. The new build was installed on the test PC and tested in Steam with the previous campaign's buildings and funds. All construction, purchases, deliveries and promotions happened in the game. No goods, gold or population were granted. This test covers a single map without rivals. A fresh start on this build, Merchants, Aristocrats, the prosperity victory and multiplayer remain unverified.

The local recordings below use seconds since each load. Each reload resets that clock. Do not concatenate the branches or count repeated time as new progress.

| Recording | Test | Observations on the home island |
| --- | --- | --- |
| `103026-318363` | Load `town 1224 100001` from the original run | 178 samples from 33 to 749 s. All 407 residents stayed. Upkeep for the same buildings fell from 626 to 533. Up to 13 of 17 Settler homes met the Citizen diet simultaneously. Shoppers bought 4.5 t of smoked meat and 15.2 t of carrots. |
| `103508-295666` | Reload the meal save. Build a second port, spice plantation and automatic route. Sell surplus barrels, salt and bricks. | 501 samples from 90 to 2,112 s. A merchant visit at 1,104 s brought cash to 2,744. The church cost 1,600 gold, 9 t tools, 15 t wood, 20 t bricks, 4 t cut stone and 2 t glass. The house at (740, 773) upgraded via the normal button at about 1,437 s. Citizens first appeared in the recording at 1,440 s and grew to 28. The treasury went negative at 1,707 s. |
| `105457-258289` | Reload the first Citizen save and bring back the remaining 11 t of tools alongside spices. | 223 samples from 50 to 948 s. Peak population 427. Cash ranged down to −309 and recovered to 1,003. One Settler house fell back to Pioneers. Final population 152 Pioneers, 240 Settlers and 28 Citizens. |

I accidentally scuttled the ship while navigating the orders panel after the second measurement window. I interrupted that recorder and restored the earlier save for the third test. The cut at 2,112 s excludes the mistake. All three windows had zero recorded homes below half a ration. Sampling cannot rule out brief interruptions.

### Remaining constraints

The final ten minutes of the retry averaged about 506 gold per minute in operating receipts and 600 in charges across both ports, excluding construction and trade. Foreign sales kept the treasury afloat. Salt and barrel exports mattered even after idling surplus workshops.

I sampled the 16 remaining Settler homes 132 times from 668 to 980 s on the retry. This separate read-only diagnostic screened for 15 residents, at least five foods and a food rating of at least 109. Of 81 matching house observations, 74 had cloth below 116/128. None reached 500 across cloth, salt, spices and tavern service with each capped at 128 and tobacco absent. The highest was 486. The first successful upgrade in the previous run scored 502. These are repeated observations and an estimate of readiness. Only the game confirms an upgrade. Test dependable local cloth and a second import before drawing conclusions about the difficulty of the higher ranks.

### Normal-speed saves on the test PC

Open profile `the local test profile`. All five checkpoints were made at F5.

| Save | What to inspect |
| --- | --- |
| `meal 1224 103333` | 407 residents and delivered meals after the balance change |
| `port 1224 104140` | Second port and spice route |
| `spice 1224 104716` | Church and imported spices before the first promotion |
| `city 1224 104842` | First Citizen house, 2 t tools |
| `city 1224 105939` | Recommended replay. Verified by reloading with 420 residents, 1,147 gold, 13 t tools and meal portions in all 36 homes. |

## Original First Harvest natural progression, 24 December 2026

**Result — stalled at Settlers.** I played a fresh Lichtenstein campaign on the test PC in Steam History Edition with Plus `d5fc598`. First Harvest used seed 1602, 50,000 gold and no rivals. I used scripted mouse and keyboard input in the game, including manual house upgrades and the game's own speed controls up to F7. I used read-only town measurements and the generated map to locate deposits including salt and iron. There were no grants, state edits or forced promotions. This was a single-island strategy with public trade. The first setup attempt ended after accidentally discarding cargo. The measurements below all come from the fresh restart.

The two local economy recordings (`093233-072193` and `095421-855318` on 24 December) cover 7 min 42 s to 130 min 19 s of world time. Keeping the first recording through its last tick and appending only later ticks from the second gives 1,819 samples. The largest interval was 5.07 seconds. Times below are the first observations, rounded down to seconds. The recording ends in debt while the game is still running.

| World time | Observation | Gold |
| --- | --- | ---: |
| 49:38 | First whole tonne of salt in town | 33,696 |
| 50:27 | First eight Settlers | 33,625 |
| 102:51 | First Settler home meeting the Citizen food requirements | 11,962 |
| 113:19 | 241 Settlers, enough to unlock the church | 7,848 |
| 114:00 | Peak of 407 residents, including 255 Settlers | 6,127 |
| 118:44 | First home below half a staple ration | 2,654 |
| 124:15 | Settler count back below 240 | 719 |
| 125:03 | Cut stone and glass both available in church quantities | 297 |
| 125:48 | First negative treasury | −7 |
| 125:52 | Salt, carrots and bricks sold | 979 |
| 130:19 | 139 Pioneers and 177 Settlers, five underfed homes | −255 |

### Why progression stopped

- **Construction and cash.** Charcoal reached the glassworks after restarting the burner and pausing both brickworks. The masonry yard delivered cut stone after completing the road to the market hall. No sample combined 4 t of cut stone, 2 t of glass and 1,600 gold for a church. The final ten minutes averaged an estimated 360 gold of receipts and 660 of charges per minute over 149 complete accounting cycles, excluding construction and trade.
- **Household needs.** At most seven of the 17 occupied Settler homes simultaneously met the Citizen diet. School coverage peaked at 16. No home received church service, tobacco or spices. Both import orders were present in all 325 samples from 108:31 onward. Neither good appeared in warehouse stock. This run cannot establish whether another island or a different trading partner would have supplied them.
- **Hunger.** In 131 of 151 samples with underfed homes, the warehouse held at least 10 t of smoked meat and less than 1 t of all five staples combined. The final sample had 25 t of smoked meat and zero staples. In that build, processing game into smoked meat provided variety while removing a source of staple rations. These totals cannot identify why a specific shopper missed a delivery.

### Replay on the test PC

Load the named saves under profile `the local test profile`. All were created at F5. I verified the peak checkpoint by reloading it and checking the population at normal speed.

| Save | What to inspect |
| --- | --- |
| `start 1224 093830` | 136 Pioneers before local salt supply |
| `rank 1224 094417` | First district with Settlers |
| `town 1224 100001` | 407 residents and the church unlock |
| `town 1224 100612` | Fuel and construction deliveries |
| `town 1224 100833` | Both church materials available, cash nearly gone |
| `town 1224 101022` | Declining population and debt |

For the next comparison, reserve staple food before processing, build masonry and glass earlier and supply tobacco or spices from a second port. Track the first Citizen promotion and the ten-minute operating balance. Citizens, Merchants, Aristocrats and the 30-minute prosperity requirement remain unverified in natural play.

## Escorted trade and town accounts, 24 December 2026

On the test PC, load **fleet 1224 081239** to start with the trade route switched off. Activate the trader's anchor at Traja. The guard starts idle. The original route handles both ports and the guard uses Anno's sailing orders. The test read the ship positions, assignments and stocks every quarter second while the game ran at up to F7.

| Tools in tonnes | Traja | Trader | Liegetto | Total |
| --- | ---: | ---: | ---: | ---: |
| Route off | 25 | 4 | 9 | 38 |
| Loaded | 15 | 14 | 9 | 38 |
| Delivered | 15 | 5 | 18 | 38 |
| Second departure | 15 | 5 | 18 | 38 |

The first implementation released the guard when the trader left the receiving port. On replay with the fix, the guard followed the trader back and left with it again. The mean gap on the loaded leg was 7.98 tiles over 51 samples, with a sampled maximum of 11.22. **fleet 1224 082728** is the second outbound leg at F5. A reload restored the moving convoy, supplies, cargo and town counters. These checkpoints are local to the test PC.

The automated checks cover the empty return leg, manual release, mutual versus unilateral alliances, blockade range, shortages, repairs, conquest and a 30-minute prosperity streak. The interface suite checked 395 states across 26 panels and compared eight regions against existing game captures. Live combat, separate-PC LAN play and a fresh unassisted campaign to victory remain open.

## Two-island trading, 24 December 2026

On the test PC I started a fresh First Harvest game under the disposable profile with the regular Steam build of Plus. I built warehouses at Weakville and Cembridge, unloaded tools and used the native warehouse and automatic trade panels. The two ports started with 70 t of tools between them. The 50 t ship actions exceeded both limits. No other player was present.

| Observation | Weakville | Ship | Cembridge | Total |
| --- | ---: | ---: | ---: | ---: |
| Before activation | 45 | 0 | 25 | 70 |
| First pickup with a 25 t sell reserve | 25 | 20 | 25 | 70 |
| First delivery to a 35 t buy target | 25 | 10 | 35 | 70 |
| Second circuit, orders unchanged | 25 | 10 | 35 | 70 |
| Next delivery after raising only the target to 40 t | 25 | 5 | 40 | 70 |

The read-only observations tracked the two city records and the ship's actual holds. This was the initial Phase 6 build, before the rival changes. A [regression test](../native/test_cargo.py) now replays all three circuits against the installed game routines, including the final AI build. A separate hold contained fish and lost food in transit. No save command was issued.

The rival route replay also checks a 29 t brick stock with a fraction left over. The ship takes 5 t and leaves the fraction and 24 t in town. In the paid foreign test, a rival with 30 t of bricks and an 11 t posted reserve sold only 6 t. A subsequent purchase with 1,080 gold bought only 2 t at 10 gold per tonne. The test verifies both treasuries and the hold. Live multi-PC synchronization and an automatic inter-island route operated by a computer opponent remain unverified.

## Storage, ports and cargo, 23 December 2026

On the test PC, First Harvest exposed a difference between the simulated ship and a stationary ship in Anno. At anchor the engine still advances a movement animation at speed 0.01. The first implementation charged anchored cargo for that time. The corrected build also checks horizontal direction. On a fresh test ship, all 50 t of fish remained through the first 82,688 world ticks. Six sailing orders brought the remaining cargo to 43 t. With the ship stationary again the hold stayed at 43 t from tick 179,672 through 246,776. The original hover label can show its last reading until the pointer returns to the hold.

The [cargo tests](../native/test_cargo.py) replay installed ship movement, hold serialization, automatic waypoint dispatch and price entry. At three different update intervals the same crossing retained 12 t of fish, 23 t of salted fish, 24 t of clay and 10 t of milk from 24 t each. The final tonne clears its slot. A 31 t surplus split across two holds respected a 9 t floor. A destination with 2 t and 41 internal units accepted 8 t against an 11 t target, then stopped until consumption resumed. A direct transfer bypassed the automatic target. The test covered all four human seat IDs and the three original computer seats.

The [household tests](../native/test_household.c) cover the six building tiers, a detached warehouse, a partial town list, cold and hot climates, local producer and buyer price adjustments and workshop dispatch after drawdown. The tests passed with address and undefined behavior sanitizers. A later live run covered [two ports](#two-island-trading-24-december-2026). Multi-PC synchronization remains open.

In the live Ore Monopoly warehouse the opening buy price for onions was 29 gold and the opening sell price for cabbage was 31. Lowering cabbage to 30 and switching tabs preserved that price. The recorded two orders had IDs 56 and 57, with 85 t targets in a 170 t warehouse. Both the 480-second fuel interruption and the 360-second production control retained 795 settlers. The neighboring village recorded no underfed homes. Glass reached town at 306 and 229 simulation seconds respectively. All live runs used a disposable profile without a save command.

## Scenario startup and accelerated Steam tests, 23 December 2026

On the test PC the old Ore Monopoly trace shows the player falling from 795 settlers to 138 at the lowest point. Only eleven settler homes remained occupied. The seven hungry homes belonged to a village with three original food counters (building 3311). Those counters advertised the original food slot but Plus rejected their fish sales. Replaying the trace fails both new checks.

The village now uses its own shopper, enabled food slot and native paid withdrawal. The player’s prebuilt houses start with several full staple rations and empty delivery histories. The growth check allows full settler houses a maximum of ten simulation minutes to establish service. It requires at least 1.25 rations and three varieties at each check, excludes fire and allows positive growth. Regular orders aim for about 1.11 rations. This uses the house’s current state to recognize a scenario surplus. It does not write stock, fill delivery histories or promote anyone.

An initial version ended the grace period on tavern delivery. A normal F7 shortage run held all 795 settlers and recorded 7.89 t of village fish purchases over 15 simulation minutes. An accelerated production repeat caught a demotion to pioneers even though the other tests passed. The current rule uses the local surplus throughout the opening period, independent of delivery order.

The Linux [clock experiment](lab.md) ran through Steam with the disposable test profile. The following measurements come from real world ticks and monotonic wall time between recorded samples. They exclude loading, the wait for the first town and quitting. The AI trials and the F5 and F6 speed comparisons used the first revision. Both continuous maps start without prebuilt player towns.

| Trial | Observed average | Result |
| --- | --- | --- |
| North Wind, three rivals, 15 minutes | 36.92× | 72, 122 and 69 residents. Last three simulation minutes averaged 63.79× |
| Spice Coast, two rivals, one hour | 43.00× | 83.7 wall seconds. Both reached settlers and finished with 296 and 231 residents |
| Ore Monopoly, delayed charcoal, 15 minutes, F6 after setup | 18.19× | 49.3 wall seconds. Final three minutes averaged 31.82× |
| Ore Monopoly, regular charcoal, 15 minutes, F5 after setup | 14.75× | 60.8 wall seconds. Final three minutes averaged 16.00× |

The final production run at F7 with 16 updates averaged 37.12× over 24.2 wall seconds. All 53 settler homes stayed occupied, with 794 residents at the lowest sample and 795 at the end. Village counters sold 8.23 t of fish and the village reached 56 residents with zero underfed homes. Glass reached town storage at +194 s. With charcoal withheld until +140 s, the same test averaged 28.15× over 32.0 wall seconds, with identical retention and fish sales. Glass reached town storage at +319 s. Both runs covered 15 simulation minutes and had zero observed accounting gaps.

After a regular Steam restart, the six-minute F7 production control averaged 4.00×. All 795 settlers stayed at rank and village purchases totaled 3.52 t with no observed underfed homes. Glass reached town storage at +194 s, matching the accelerated production run. All seven original save hashes matched after restoring the original profile. The installed suite passed 26 panels, 377 states and eight live regions. All 28 Rust tests passed including installed-data cases. Address and undefined behavior sanitizers passed the household fixture.

Spice Coast recorded no accounting gaps or hungry homes. One farm ended with about 7 t of grain locally and none in town. The second rival had grain in storage and its flagged farm disappeared from subsequent samples. The observations alone do not identify a pathfinding fault. The report now shows storage and workshop balances separately and flags absent buildings. The tests do not establish multiplayer synchronization, identical random outcomes or long-term AI solvency.

## Test lab, 23 December 2026

The [test lab](lab.md) ran on the test PC with the installed 5.2 build. Five offline batches reached identical checksums after one simulated hour each. Each batch took about 14–16 ms for the isolated rules on this machine. A warm fast suite, including the other compiled tests and Python checks, took under a second. The installed suite passed 26 interface panels and 377 states. The empty route capture supplied eight live regions for comparison.

| Fresh world | Measured speed | Observations from the first town sample |
| --- | --- | --- |
| Ore Monopoly, run 1 | 4.00× | Charcoal in the glassworks at 98 s, glass output at 122 s and stored glass at 190 s |
| Ore Monopoly, run 2 | 4.00× | Charcoal at 98 s, glass output at 118 s and stored glass at 208 s |
| Ore Monopoly, delayed charcoal | 3.99× | Brickworks and glassworks both flagged missing charcoal. The first observed fuel and glass output were at 296 s. Town glass appeared at 385 s. |
| North Wind, 12 recorded minutes | 3.99× | All three rivals reached 40 residents. Final observed counts were 72, 90 and 71. A hunting lodge flagged at 353 s had lower output stock by 438 s. |

The construction runs used the automated driver. The second run's Mines capture matched the five available icons and the locked furniture slot. The North Wind measurement used direct menu input and the lab recorder. The automated launch and exit paths for North Wind and Spice Coast were then checked separately. Longer AI tests can use the same commands. Replaying a previous 38-minute two-rival recording identified a ten-minute growth pause.

The starting player town in Ore Monopoly lost over half its peak population during all three tests before recovering partly. During the fuel shortage test the village also lost population, from 56 to 26, with seven underfed homes at the last sample. See the follow-up above. The runs establish no causal link between the player's burner and a rival's food supply. The tests left all seven original save hashes unchanged.

## Construction in the Steam game, 23 December 2026

On the test PC the 5.2 package replaced 5.1. All six Plus scenarios passed the installer check. The following tests used the English History Edition under Proton, a dedicated profile and fresh worlds. No games were saved. All seven original saves matched the pre-test hashes after returning to the main menu.

- **Ore Monopoly.** The five settler buildings unlocked. A clay pit supplied clay and sand independently. With a connected charcoal burner, the brickworks and glassworks produced bricks and glass. The stone quarry supplied the masonry yard. Both cut stone and glass reached town storage. The citizen workshop stayed locked.
- **Construction cost.** With a church selected, town stock was 4.66 t of cut stone and 4.80 t of glass. Placement left 0.66 t and 2.80 t respectively. The same placement spent 9 t of tools, 15 t of wood and 20 t of bricks. A second attempt without the necessary stone added no church and spent no additional tools or bricks. Fractions here are recorder readings.
- **Shipping.** The ship transfer list showed all six materials at the bottom. Loading 1 t of glass changed the port stock from 3.71 t to 2.71 t. Unloading restored it to 3.71 t. On Charli, the load and unload actions at one waypoint retained 6 t of glass and 5 t of cut stone when the editor reopened. This only tests editing. A complete automatic journey between two ports remains open.
- **Furniture.** For a controlled start, a local copy of Ore Monopoly used 20 citizen houses in place of settler houses. The First Harvest file was temporarily substituted at load time, then restored byte for byte. The furniture workshop unlocked, collected cloth and received planks and nails from the local supply chain. Production started with all three inputs present. The recorder saw more than 6 t of furniture reach storage. The citizen population later dropped to zero. This test does not establish sustainable citizen progression.
- **Artwork.** Checked each of the six placement previews in four orientations at all three zoom levels in the game. The offline catalog also passed eight comparisons against the empty route editor, covering four tabs and four cargo cells.
- **Cleanup.** The restored First Harvest launched from the flag selector with a single starting ship and zero residents. The original profile was reselected at the main menu.

## Industrial supply and advancement

The 5.3 [installed code tests](../native/test_cargo.py) run the English History Edition routines in memory with controlled inputs. No save file is opened.

- Filled each clay pit bin separately and then both together. The free bin continued at its own rate for a minute. Stocks stayed out of town storage until collection.
- Interrupted cloth halfway through furniture production for 75 simulation seconds. The workshop preserved its inputs, output and fractional progress through a record reload. A porter supplied the replacement cloth and work resumed.
- Checked all eight building definitions with additional bills, including both church and university forms. Missing even one internal unit blocked a required material. Cancelling and retrying left stock intact, and one paid order retained the exact fractional remainder.
- Loaded all six construction goods in pairs using the automatic route routines. Anno selected the holds and executed the port transfers. Reloaded the cargo records, unloaded in reverse order and checked both town ledgers and all four holds. Port arrival was simulated. The test does not cover sailing or pathfinding.
- Checked load requests for rival smokehouses and fish salters with empty staple stocks and again after restocking to 8 t. Verified the human seats could still request supplies, and a returning porter completed one delivery even after a new shortage. The C tests also exercise the spice kitchen, the consumption-dependent threshold and the 8 t processed stock limit.
- Used settler needs observed on Spice Coast for the automatic upgrade test. Each rival seat could request citizenship with the required diet and services, a nail shipment and a permit. The shopping check passed with either tobacco goods or spices in a fully supplied basket. Removing the vegetable, church, school, tavern, both luxury supplies or the nail payment individually blocked the test case. A rejected order kept the nails. Human seats stayed manual. The city permit, unlock mask and command queue were simulated.

On the installed revision I ran both Ore Monopoly cases in Steam. Both finished with all 53 settler houses occupied and 795 settlers. In the six-minute production run, fuel reached the glassworks at 105 seconds and glass reached the town at 237 seconds. The recorder observed 13.86 t of brick output. In the eight-minute delayed-charcoal run, fuel arrived at 230 seconds and glass reached the town at 307 seconds. Brick output was 14.13 t. Both live construction menus matched the expected five unlocked buildings and locked furniture workshop.

See [live results](economy.md#phase-53-industrial-supply) for the supply and income observations. Verification on a pair of physical PCs is still outstanding.

## Progression and construction, 23 December 2026

The [Spice Coast baseline](economy.md#industry-baseline) ran on the earlier industry build. Neither rival reached citizens in 71 minutes 45 seconds. The earlier startup crash did not recur in that session or during a subsequent Steam launch and load of Lastgame. There is no confirmed crash location or verified fix. Anno rewrote Lastgame at ten-minute wall-clock intervals, including while paused. The test ended at the main menu. After restoration all seven saves matched the original hashes. Use a disposable save profile for longer tests.

I repeated the Spice Coast test on a separate profile with two rivals from the same automatic checkpoint, about 40 minutes into the game. Times below start at the reload.

- In `c3e9743`, rival two upgraded its warehouse after 8 minutes 6 seconds. The recorder showed no orders in the first 39 samples after the upgrade, despite active orders in Anno. Steam logged off during that run and the game closed.
- After restarting Steam with `15fda3b` installed, the first settler promotions came after 3 minutes 2 seconds and 9 minutes 36 seconds. Both ports requested salt. The first town built a sawmill and held 5 t of planks.
- The second port upgraded after 16 minutes 21 seconds. The [warehouse fix](economy.md#warehouse-upgrades) kept the orders visible in all 39 samples after the upgrade. I compared the running game's eight buy slots and six sell slots with the recorder and its browser report. They agreed on bids for tools, iron, bricks, salt and wood, and offers of leather and cloth. The timing varied between runs. The comparison only measures order visibility.
- At the end of the replay, 18 minutes 55 seconds after reload, the towns had 250 and 90 settlers. Neither town had reached citizens. Neither recorded salt or preserved food at a settler home. Import availability and deliveries still need a longer test.

Tests of the separate construction build covered the following.

- On a copy of the stock English installation, setup and verification passed for all presets. Uninstall restored the original hashes for 29 game files.
- All 28 Rust tests passed with licensed data. Clippy, both AI planner wrappers and the household suite passed. The household suite also passed with address and undefined behaviour sanitizers. It checks bid rotation, emergency priorities, placement alternatives, incomplete town lists, material gates and house costs.
- The [compiled command tests](../native/test_cargo.py) exercised independent clay and sand bins, capacity limits, clock wrap, cart reservations, cloth as a third ingredient, 240 intermediate workshop reloads, seven civic and military placement records, transfers of 81 goods, route orders, both free trader controllers and the gap in the service IDs.
- Two linked command sequences kept finite stocks. In two production minutes the pit and quarry supplied 8 t of bricks, 2 t of cut stone and 2 t of glass with 2 t of charcoal delivered. A separate run turned 13 t of timber, 1 t of iron, 2 t of cloth and 2 t of charcoal into 2 t of barrels, 2 t of books and 4 t of furniture. Unused nails and fuel remained in the actual workshop records. The test substitutes building definitions and worker objects and invokes the game methods directly. It does not simulate walking time.
- The [asset checks](../native/test_farms.py) verified 74 production definitions and 978 frames in each of the three building archives. Strict browser checks covered 362 states across 25 panels. The house editor tested 18 pairs and the offline town report passed its browser tests. These were rendered fixtures with no live pixel comparisons.
- The [live construction test](#construction-in-the-steam-game-23-december-2026) covers the six workshops. Measure citizen promotions on a repeat run, play through aristocrats from a fresh start and compare two synchronized LAN clients. The [acceptance checks](phase-5.md#acceptance-checks-for-the-new-chains) include the preceding timber and printing chains.

## Hunger plate and variety bar, 23 December 2026

- The Steam build loaded Lastgame and two earlier test towns. A pioneer house showed 2/3 with fish and game. The grey button had no effect. In Ore Monopoly a settler house showed 4/5, with a full ration and gold outlines around three vegetables and three processed foods. The two sets of choices represent separate missing groups.
- The settler panel passed 32 alternating clicks on the plate, toggle, meter and count. The check compared the goods and service area with both starting views after each click. All seven existing save files matched their original checksums after returning to the main menu.
- The recorder exercised locked and ready clicks through the house mouse handler with a simulated command receiver. It checked the source tier and house passed to the upgrade command. Live promotion, higher ranks and multiplayer still need playtesting.
- Both strict layout reports passed 308 states across 26 panels. The browser editor checked 18 pairs at the two interface sizes. All 25 Rust tests passed with installed data. Household tests with address and undefined behaviour sanitizers checked food quantity, prerequisites, promotion and expiry.

## Expandable house panel, 23 December 2026

- In a disposable Ore Monopoly game, selecting a settler home showed 100% food, four varieties, protein and no processed delivery. The disabled upgrade stayed disabled and switching homes returned to the overview. The grid contained four coloured staples and nine grey alternatives.
- A development build crashed when the hidden native list drew bars offscreen. The panel now leaves both lists in bounds, sets their visible counts to zero and restores the original counts on collapse. The house background covers the full grid so previous icons cannot bleed through. The fixed build passed 32 consecutive toggles with checks of the exposed stone on each frame. The first closed panel matched its starting screenshot pixel for pixel.
- Lastgame loaded three times from the menu after the town test. Both AI settlements were present after each load. All seven saves retained their initial SHA-256 checksums. The separate earlier crash remains unexplained.
- The workshop records both views at five ranks. The installed and source reports each passed 312 states across 26 panels. The editor also checks the actual label bounds. This caught a merchant label crossing the cost divider. The browser draft shows an alternative arrangement for review.

## Lastgame and the settler panel, 23 December 2026

**Crash status remains open.** Steam recorded an unexpected exit at 14:56 while the player was loading Lastgame. No matching fault address or dump was available. The earlier diagnostic log predates this exit.

- Lastgame predates the sawmill update. It loaded from an active session and the main menu during diagnosis. After restoring the release adapter and restarting the game, Lastgame was the first load. Both AI towns were present. The same process completed five further loads from the menu and returned to the menu after each one. The SHA-256 checksums of all seven saves stayed identical.
- The [installed display module test](../native/test_cargo.py) starts with an invalid old house address, sends a world change, and checks both pending refresh callbacks before and after a new selection. The test stops at the original dispatcher and does not exercise the renderer.
- The live settler panel showed a grey beef icon with a full bar. The game selects the icon by progression while Plus reports shared food satisfaction on each substantial staple. The [browser proposal](ui-preview.md#reviewing-the-settler-house) separates the two. The strict report covered 303 states in 26 panels. The [household test](../native/test_household.c) verifies all three example diets, including the distinction between variety and processed food. The installed UI and food rules are unchanged.

## Phase 5 workshop checks, 23 December 2026

- [Live sawmill and cooper test](phase-5.md#sawmill-and-cooper-test-23-december-2026) covers the two input bins, a disconnected cart route, delivery after adding a road and separate market hall counters.
- The archive builder counts production alternatives recursively. A regression test restores the rejected cooper definition in memory and checks that the 80-way armour tree exceeds the 64-entry limit. All three archives pass with the shipped definition.
- The layout test uses the installed display module’s section permissions and executes the widget ID write across the new seven-row workshop grid. The order picker test checks the final row against the hall upgrade area.
- The strict preview covers 297 states in 25 panels. The two order tabs also render the upgrade controls underneath the goods. In the 1920 × 1080 Steam game, clicking the lower edge of the barrel icon in Buy goods selected a barrel order at 42 gold without triggering the upgrade. A second slot selected planks at 21 gold.

## Natural progression on December 23, 2026

See the [town accounts and progression results](economy.md). A fresh Spice Coast game reached 60 settlers through four manual upgrades. More testing is needed for citizens and later ranks, merchant arrivals and AI finances. Both AI opponents advanced to settlers unassisted after the potato planting and farm budget changes. The standalone recorder reads the current Linux Steam installation. No live game was saved.

All 22 Rust tests passed with installed data. The household tests ran with address and undefined behavior sanitizers. They covered both directions of the stand repair, duplicate prevention, payment prerequisites for services, locked services and retry delays. The mixed farm fixture checks blocked plots, roads, existing buildings, ripe crops, island boundaries and repeat plant orders. The installed city preview ran in an emulator with a controlled site validator. Only seats 1–3 refused a fourth potato farm at zero residents. Seats 0 and 7–9 preserved the original result. The native tests also check the population threshold and removal of a producer. The cargo and farm tests checked the installed game and all three building catalogues. The strict offline UI check covered 25 panels and 286 states. The three layout tests and both AI demand routines passed.

Run the additional offline report test with Chromium installed on Linux.

```sh
uv run --no-project --with playwright python native/test_economy_report.py
```

It creates two synthetic towns and tests the town selector, time controls, milestone buttons, building counts, interval calculations, narrow layout and CSV export without a live game. Also check the recorded human settlement and both rival towns in the browser after a new capture.

## Separate food stands on December 23, 2026

**Steam under Proton at 1920 × 1080.** Loaded the disposable town, built Produce & bakery near Meat, fish & dairy and saw cabbage reach a pioneer. Switched individual goods off and on. Checked the pause control after restarting the game and opened a cloth and leather stand to check its two original slots. Both sidebar captures passed all twenty live icon comparisons. No game was saved.

**Automated checks.** The installed DLL tests rejected each product at the opposite stand, applied each switch twice, verified the stock and exact revenue change on sale and exercised the fourteen additional home deliveries. The household tests exercised 2,048 switch and pause combinations for each stand with memory streams, including short reads. They also checked that 256 small orders in separate accounting cycles return the displayed one-tonne price for every product. The AI test checks placement of a missing produce stand and skips a duplicate.

These checks leave real save and reload, a full AI campaign and multiplayer with another computer outstanding.

## Shopping, livestock and opponent supplies on December 23, 2026

**Steam under Proton, 1920×1080.** In a disposable Solengen session the original Food market sold cabbage. A pioneer house showed its delivery and the market hall showed recent sales and the next estimated storage losses. Built a second Food market and switched off opposite rows on the two stands. Both retained independent settings. With both potato counters closed, the same house lost carrots, onions and cabbage while the market hall still held produce. Reopening only the plant stand’s potato counter restored all three at that house. Fish and game remained available throughout. The milk farm initially showed a grey straw icon and 0:30 per tonne. With grain production and warehouse pickups running, the icon became coloured and the time changed to 0:24. This session was left at normal speed. No game was saved.

**Installed code.** The [DLL tests](../native/test_cargo.py) ran the actual market and house callbacks for all fourteen extra foods, including counter closures and mixed lamp oil and tallow sales. A successful visit to the cattle farm supplied grain once. Tests covered 69 ship cargo IDs, both merchant modules, automatic route orders and the 34 consumer cells. An AI port with an existing wood order opened a second slot, bought six tonnes of fish at 56 gold each from a ship, and retired only the fish order. Tests use controlled objects and commands in an emulator.

**Simulation.** The [C tests](../native/test_household.c) ran with address and undefined behaviour sanitizers. They covered every rank, repeated loss and recovery of an imported food, orders in transit, closed stands, progression checks, partial supplies, feed balances, conflicting bids, unsuitable sites, a refused farm and sixteen planting commands after successful placement. Placement callbacks in this test are simulated. The AI demand tests and all 17 Rust tests passed. The strict offline preview and three preview tests passed with 274 states in 24 panels at two sizes.

A local optimized run measured about 0.17 CPU seconds per million paired household updates and stocked market searches. Reproduce with the commands below. This synthetic run reuses a single household, with no pathfinding, rendering, networking or disk I/O. It cannot predict late-game frame rates.

```sh
cc -std=c11 -O2 -fno-strict-aliasing -DBENCHMARK native/test_household.c -o target/test_household
target/test_household
```

Open tests include a natural campaign through aristocrats, multi-island AI recovery over a long match, full settlement performance, compact mode in game, persistence of the new counters and a separate-PC LAN session. The original opponent still decides when to found new colonies and send ships. Earlier results below describe their respective builds.

## Production panels on December 23, 2026

The strict preview passed all 269 states across 23 panels, including the production recipes at both interface sizes. The production checks compare arrow heights and column centres, reject decimal stocks and verify the straw bonus timers. Three vegetable farm product cells also matched a live capture.

On Steam under Proton at 1920×1080, the tannery and chicken farm showed all 289 opaque pixels of the original 32-pixel arrow in each of six positions. The grain farm's original field button planted wheat. The chicken farmer collected grain and straw. With straw in stock the timers changed from 4:00 and 8:00 to 3:12 and 6:24. The coop reached 44% after missed and successful batches. No game was saved. Compact mode, save persistence and multiplayer were not tested in a live game during this check.

## Food market and fertility artwork on December 22, 2026

At 1920×1080 in Solengen on Steam under Proton, the original 5-gold frame is visible below both price rows. Switching off all six products showed six crosses and reduced upkeep to zero. Turning them on again and switching through the tavern restored the six goods and 5-gold cost. Returned to the main menu without saving.

The [local preview](ui-preview.md) rejected the previous market layout, the previous market capture and the transparent fertility tiles. It matched the revised portrait edge, six product faces, six coins, upkeep border and both new fertility sprites. The installed archive checks cover three interface atlases and the 30- and 23-pixel crop frames. The compact interface has only been checked offline.

## Agriculture and trade on December 22, 2026

- Solengen, Steam under Proton at 1920×1080. The market had nine rows of four cells, with straw beside pastries and the two drinks on the last row. Selected all three in the warehouse purchase screen. Prices were 17, 59 and 83 gold, respectively. All three order markers appeared in the matching inventory cells. No town was saved.
- The tavern displayed three input bins. Its potato spirits counter increased to one tonne and then dropped as residents bought service. The new grain farm produced grain and straw at a two-to-one ratio. A coop outside pickup range stayed empty. A second placement with a highlighted grain farm received grain, then produced eggs and poultry. The chicken farmer also collected 1.25 t of straw. While straw was available, the displayed egg and poultry rates moved from +0.25 and +0.125 to +0.313 and +0.156 t/min.
- In the North Wind start, three AI players appeared in the results. One rival reached 60 residents on one island in a short accelerated session. This does not establish sustained growth or use of every new recipe.
- The native tests check short supplies, substitutions, multiple progression tiers, beverage preferences, worker hand-in, save snapshots and AI construction decisions. At all 60 starting phases a productive minute used one tonne of hops and two of grain for two tonnes of beer, or four tonnes of sugarcane for two of rum. A brewery with no grain left the hops untouched. Site tests use simulated roads and native placement callbacks replaced by test functions. Both free traders accept all three new goods. In the Classic simulation a trader sold nine tonnes of straw at a four-coin spread, then sold the remaining tonne after the bid improved.
- All eleven default Rust tests and six installation-dependent tests passed, including generated world transfer on one computer. Actual LAN progression remains unverified.

## Repeated town loads on December 22, 2026

Several development builds crashed after four to eight visits to a town in the same game process. The last captured exception was a read during the 57-byte text copy in AnnoFrame, called at offset `0x60F71`. The built-in scrolling text reader rejected null and past-end addresses but accepted a cursor below its table. Replaying the captured cursor in the original Steam library reproduced the same invalid source, destination and copy length. The new bounds check routes invalid cursors through Anno’s existing reset code. The source of the invalid cursor remains unknown.

The [installed code tests](../native/test_cargo.py) cover this address, both table boundaries, valid lines, ten world changes in the Food market and delayed refreshes in all seven production views. The building checks also clear references when switching worlds. They alone did not prevent the earlier crashes.

The final build ran twelve consecutive Solengen loads and returns to the main menu in one Steam process under Proton. The first eight alternated the tavern sequence with the home and food market sequence from the crash. The next four also covered a warehouse, market hall and farm. No crash occurred. The diagnostic adapter was removed before this run. No game was saved. Both the manual save and Lastgame retained their previous timestamps and sizes. This test covers repeated loading, not prolonged play or saving a new settlement.

## Manual upgrades, market and household bars on December 22, 2026

- At 1920×1080 in Solengen, the Food market had six item controls below the portrait. The house view showed the regular item and service bars without the former text panel. Fish and game both reached 100% in one pioneer home. Stock at a stand alone is insufficient.
- A temporary single-player test supplied the nonfood needs so the existing settlement could exercise the buttons. Eligible houses stayed at eight residents until clicked. One selected house advanced to settlers and charged one tool and four wood. After four manual promotions the town reached 50 settlers. The main market building upgraded in place, consumed five tools and twelve wood, then displayed its locked tier III costs. Exited without saving and removed the test inputs. This test does not establish natural progression through every tier.
- Vegetable and apple icons appeared alongside the three original island crops. The installed Frame test exercises all six climates, missing yield bits and a full six-icon row. Smaller screen layouts, tier III construction and multiplayer command replay still need live testing.

## Farm icons and fertility on December 22, 2026

- In Solengen, moving the pointer over land showed three original crop icons and their vertical bars beside the population count. Moving over water cleared them. This was the baseline before extending the row.
- Compared the vegetable farm, orchard, grain farm and potato farm on the same open grass in Solengen. The first two placement bars went from about four to nine filled segments out of ten after reloading the same settlement. The two original farms retained full bars. A nearby vegetable farm preview filled all ten segments.
- Confirmed in the Steam game that the carrot and apple buttons select Vegetable bed and Fruit trees. The four added farms use their own building portraits on the original grass. Checked normal, pressed and locked states across the three UI archives.
- Ran the installed island initialization and field growth calculation in memory for six climates and three soil scores. Both new crops preserve the soil score on the five supported climates. Polar land remains unsuitable. The original crop mask and penalty for an absent crop are preserved.

## Marketplace inventory on December 22, 2026

- In Solengen under Steam and Proton at 1920×1080, the marketplace and coastal warehouse showed one Consumer goods grid with four columns and eight rows. Milk and cheese appeared once each. Checked all eleven added tooltips through pastries, including the last row. Cabbage rose from 1 t to 2 t. Both buildings showed 2 t after switching tabs and selecting each in turn. Left the test town without saving.
- The [installed DLL test](../native/test_cargo.py) checks the loop order and termination, both grid height assignments, and all 34 buttons against the game’s stock and order methods. Each button displays the same whole-tonne rounding, capacity and buy or sell indicators. The [archive test](../native/test_farms.py) checks the full-size icons and confirms removal of the smaller duplicate set from all three interfaces.

## Physical deliveries, production rates and ships on December 22, 2026

- In the Steam game under Proton, the eight-pioneer settlement loaded with the converted smokehouse and coop. Checked the grain, chicken, dairy and smokehouse panels with their native arrows. Watched grain arrive and separate batches add 0.25 t eggs and 0.125 t poultry. Both product bins emptied on separate pickups.
- Tried placing a potato farm twice on the existing dairy. Both attempts left the dairy and material totals unchanged. The older layout already has a market within the current dairy site. The test did not move those buildings.
- Reproduced the partially obscured flagship at medium zoom after turning the map and changing zoom. Repeated the voyage past the submerged wreck, rotated through four views, changed through three zoom levels and sailed back across open water. The hull remained visible with the revised sprite depth.
- The [installed DLL test](../native/test_cargo.py) executes the workshop's fixed-point step for 60 ticks and round-trips the phase and local lot counts in memory. It checks cart selection, reservations, release, collection, an unchanged city balance at pickup and a single increase on delivery for both coop IDs, all five prepared goods, milk, cabbage, onions, pears, hides and tallow.
- The [archive tests](../native/test_farms.py) check all 62 balance entries, native lot sizes, movement and ownership masks, door locations, 810 artwork frames per archive, and ship depth adjustments for both sprite encodings. The build rejects overcrowded producer lists.
- Two-PC play, prolonged AI progression, every ship model and live end-to-end operation of the four new workshops still need field tests.

## Earlier test runs

The entries below describe earlier builds. The current [production table](phase-3.md#planning-a-chain) supersedes their rates, direct byproduct credits and smokehouse switches.

## Chicken farm deliveries and the Food market on December 22, 2026

- Loaded an existing eight-pioneer settlement under Steam and Proton without rebuilding the older chicken farm. The chicken farmer brought in grain. The panel showed the local egg and poultry quantities separately from city stores. At 1 t of eggs the status changed to **Cart on the way**. Local eggs dropped to 0 at pickup and warehouse eggs rose from 5 t to 6 t after delivery. When both products reached 1 t together, the cart delivered poultry first, then eggs. Final warehouse counts were 9 t of eggs and 2 t of poultry.
- At F7 successive batches occurred about 16.4 seconds apart, equivalent to 65.536 seconds at F5. The previous labels for the coop and smokehouse assumed twice the observed speed. Checked both corrected panels and the grain field tooltip. Checked the smaller dairy alongside the Food market at four camera angles. The market retained its six price controls. From behind the dairy, the roof naturally hides part of the stall.
- The installed DLL tests exercise both coop IDs, enabled and paused legacy records, current workshop quantities, a normal mill, both cart search stages, a full city bin, cancellation, pickup and delivery. The live test used an existing save. It did not create a new save or test two PCs.

## Grain collection, rotation and upkeep on December 22, 2026

- In a disposable English Steam town under Proton, loaded two legacy coops, planted grain and placed two new coops. With both old stands paused, a new worker picked up 3 t while the city grain count stayed at 43 t. The status changed from **Collecting grain** to **Feeding hens**. The city egg count rose from 3 t to 4 t.
- Checked all four chicken farm previews with comma and period. Also rotated a potato farm with the gold arrow beside the model. The keyboard arrows scrolled the map.
- At F5 the cash display updated about every four seconds. The city finance routine in this build (AnnoWelt RVA 0xAD350, deduction at 0xAD6D8) divides the combined city charges by 15 with integer truncation. Sales and military charges can change the net amount.
- The worker uses the mill's native dispatch and reservation calls. Its ordinary mill output stays at zero. The first prototype had the same input and output ID and overflowed the stack on town load. The catalogue test now guards against that loop. Sanitized tests cover timer wrap, pause, duplicate dispatch, grain consumption and storage caps. The separate worker has yet to be tested on two PCs.

## Expanded production sidebar and animated coops on December 22, 2026

- Tested in English Steam History Edition through Proton at 1920 × 1080. The sidebar shares its extended stone background across tabs. The stock ledger is specific to production buildings. Other resolutions and native Windows still need visual checks.
- Repeatedly loaded two disposable towns, switching between coops, a smokehouse, a dairy, a tannery, a vegetable farm, a food market, homes and empty terrain. Checked the stock list against the selected recipe. The empty panel returned to the same stone background after both the coop and smokehouse. The paused coop still showed grain, eggs and poultry. The six-price food market still worked after selecting the smoker.
- Verified movement around two adjacent coops at close zoom. All three archives decode 762 Plus frames each. For the coop, tests check four distinct orientations, 48 frames per loop and animation changes at every zoom.
- Checked the nominal rates and byproduct IDs in the sanitized C tests. The installed View checks cover all six production layouts, two vendor layouts and the enclosing sidebar and info windows. The Rust suite, AI checks and trade tests cover unchanged world and cargo behavior. Separate-PC multiplayer remains untested.

## Native production panels and field shortcuts on December 22, 2026

- In the English Steam game, **Build fields** on a selected vegetable farm planted vegetable beds in one click. The same action on an orchard planted fruit trees. The orchard's current percentage changed from 0 to 2 and then 4 while the full rates stayed at 1.4 t/min of apples and 0.7 t/min of pears.
- Checked the production text in the vegetable farm, orchard, potato farm, tannery and dairy. The dairy showed 2 t/min of cheese, 1.78 milk and 0.44 salt. Its two inputs and the vegetable farm's three outputs fit above upkeep at 1920 × 1080. The coop showed grain, eggs and poultry alongside the existing status and stores. Pausing both smokehouse lines preserved the full rates. Switching back to the Food market restored all six prices.
- The display reads the native productivity denominator and fixed-point per-step quantities. The sanitized C tests cover a dairy, mill, milk farm, vegetable farm, orchard, two-output weapons workshop, invalid IDs, zero rates and extreme inputs. The installed-file checks cover creation and refresh for six panel layouts. The remaining production buildings have not each been played through, including the late-game weapon lines. No two-PC test was performed.
- All 59 original buttons in the three affected tabs matched the original artwork in all three states and interface sets, including relocated buttons. The six new farm buttons use the sheep farm's local grass samples with original palette indices. The dairy and smokehouse use an empty workshop tile.

## Farm milestones, placement and menus on December 22, 2026

- In the English Steam game under Proton, the new farms were hidden at eight residents. A larger test town showed the vegetable farm and its bed together with the 30-pioneer tooltip. A settlement grown by building pioneer homes could plant vegetables and grain became available before chickens. I checked the coop at 122 pioneers and again above 125. The first click was blocked and the second opened the construction panel. These towns used separate test saves with extra supplies. The exact 29 to 30 and 79 to 80 transitions have only been checked in the game data.
- Built a vegetable farm, planted beds, placed an orchard and built three chicken farms in a dense settlement with pioneer houses, grass and trees. Inspected them at all three zoom levels. The coops remained visible. Buildings and trees closer to the camera can still naturally obscure objects behind them.
- Hovered at the bottom right of the seven-row Farms grid at 1920 × 1080. The hammer stayed below the grid. The last field was locked in the test town. A late-game click on an unlocked medicinal herb field and other display sizes remain live checks.
- The installed-data tests verify the population rules, all button IDs, moved tooltip names, both native panel counts, planting links and 198 frames per archive in Classic, base and Add-on. They check depth bounds and four distinct orientations for all six buildings. The 39 and 50 pixel interface resources were decoded and compared beside the original sheep farm for normal, selected and locked states. The game supplies the grass pixels, border and palette for each state.

## Shipping, routes and foreign trade on December 22, 2026

- In the Steam game under Proton, the ship's Consumer goods tab scrolled past wine to the new icons. The first new tooltip showed 10 t of onions, matching the test town. This UI check preceded the changes to the underlying transfer and save routines.
- The installed display checks verify all three ship list readers, the scroll bound, sixteen labels and distinct colour and grey icons in all three English interface sets.
- The [cargo test](../native/test_cargo.py) executes the installed AnnoWelt.dll command in Unicorn with two simulated cities, a four-hold ship and a 25 t hold limit. All 71 cargo IDs passed. The sixteen new goods also passed a fractional capacity test, a reduction in warehouse capacity below current stock, and foreign trade with matching orders. Negative cases cover a missing trade agreement, incorrect quotes, insufficient funds and an absent order.
- The test runs Anno's eight-byte hold writer and reader in memory. Five mixed loads cover cheese and the sixteen additional products. Four holds were restored on each run and unloaded in reverse order. A separate check exercises the ID mapping for all 256 input bytes.
- In Steam under Proton, I assigned pastries and onions to an automatic route with two stops at Monte Cassino. The ship loaded the goods into separate holds. After a disk save, exit and reload, both route icons and cargo returned. I set the second stop to unload, observed both holds empty and watched the next load refill them.
- In the same save, an onion sale at 25 gold and a pastry purchase at 94 gold both returned with their 25 t thresholds. I changed the prices with the native sliders from their defaults of 24 and 92. Selecting cheese still returned a regular price.
- The cargo test runs the route, purchase and sale writers and readers, checks both trade pages and all four price lookups, and verifies that the new orders leave the memory after the retail stock table intact.
- In both CompLogic DLLs, the free trader calculated demand from simulated orders, bought the goods through the actual transfer command and resold them. All 20 Plus products passed. The test checks money and quantities and includes a visit without demand. The port registry, player accounts and trade rights are fixtures.
- A [live solo test](economy.md#venetian-trade) confirmed paid tool deliveries to both AI ports and a cloth purchase by the free trader. The installed simulation also passed a 20 t tool import and a game meat export with a 16 t local reserve in a controlled port test. A replay of an AI order change just before delivery bought 21 t of tools and 10 t of iron for 1,399 gold. It left the excess cargo aboard. The same test kept a human order above the rival limit intact. The installed preview rejected a disconnected smokehouse and toolsmith for a rival and accepted them with a connecting road. Human previews were unaffected. A player route between islands and a two-PC LAN run remain open.

## Phase 3 independent products on December 22, 2026

**English Steam History Edition with Proton Experimental.** Tested in single player with disposable copies of a Spice Coast settlement. Production tests used a town supplied with milk, salt, grain and other ingredients. The fixtures were kept separate from normal starts.

- Built two dairies in Workshops. The nearer one received both milk and salt and delivered cheese. Distance and road access mattered. The warehouse showed 3 t of cheese before and after reload, then production raised it to 4 t. The ship panel loaded 1 t of cheese and returned it to the warehouse.
- A vegetable harvest produced separate carrot, onion and cabbage counts. An orchard delivered 5 t of apples and added pears. A grain-fed coop produced eggs and poultry. Poultry supplied protein at the house. Both computer rivals reached 168 inhabitants in a farm test on the development build before the new AI salt and spice adjustments.
- An earlier panel change crashed during in-game testing. The smokehouse now reuses the two native price labels. Checked both meat switches, the paused state, resumed smoking and the grain switch. Repeated the chicken farm, smokehouse and Food market selection sequence four times. The market retained its six products and prices. The settler house subsequently displayed 12/3 varieties.
- Loaded a test town with eleven distinct local quantities. Confirmed the corresponding eleven values in the warehouse, saved again and inspected the eight-byte records. The fractional parts survived for idle stocks. Working lines produced or consumed the expected fractional quantities. Confirmed that switching from homes and warehouses to other panels clears their respective widgets.
- Controlled rank tests use separate copies with a single house changed to the target building, population, history size and supplied needs. This isolates kitchen operation from urban development, service coverage and natural promotion. The settler panel reached 12/3 varieties and showed Cheese. Citizens reached 17/5, merchants 17/7 and aristocrats 17/7. The aristocrat save contained all 14 active timers. After reload the house still showed 17/7, including the dairy and luxury groups.
- Passed 17 Rust tests including the generated-world matrix, installer and local pairing tests, Rust formatting, Linux and Windows-target Clippy, C fixtures under AddressSanitizer and UndefinedBehaviorSanitizer, and the AI demand fixture. The installed archive check decoded 198 frames per archive in Classic, Data and Add-on and checked twelve distinct stock icons in all three interface sets.
- The packaged Linux installer ran setup twice, verified the mod and restored the clean test copy. All 21 stock hashes and the 21 corresponding Plus files in the Steam installation matched. The Windows ZIP passed integrity checks. Windows runtime and multiplayer on separate PCs remain untested.

**Scope.** These tests do not establish natural progression through all ranks, independent AI construction of Plus buildings, every possible trade route, or long-session multiplayer stability. See [shipping between ports](phase-3.md#shipping-between-your-own-ports) for the current transport rules.

## Historical Phase 3 farm tests before the cheese workshop on December 22, 2026

**English Steam History Edition under Proton Experimental.** Ran Spice Coast with two Hard opponents. Used separate test saves. The new buildings appear in the existing grids, using the original building art with added product icons.

- With only potatoes a pioneer home showed Basic meals and 1/2 variety. A vegetable farm harvested from vegetable beds and the warehouse received 5 t of Vegetables. The house then showed Vegetables, 2/2 and Add protein. Reloading `plusfood6` preserved the house result and farms. A milk farm produced on grass and the warehouse received 8 t of Milk. After reloading on the final build and planting more trees, the warehouse received 5 t of Fruit from the orchard. Heinrich and De La Rourke each reached 168 residents and one town.
- A grain farm fed a chicken farm. The warehouse received eggs and the pioneer house registered a Game & poultry delivery with no hunter or fishery. It showed 2/2 and Diet ready. Built the dairy and smokehouse. Closing milk at the dairy removed that service from the house panel. Reloaded `plusfood7` with both stalls, both farms and Diet ready.
- An early session stopped responding after a Steam web helper crash notification. Terminated the stalled test session, relaunched through Steam and repeated construction and road placement successfully. The cause is unconfirmed.
- The installed archive checks cover both four-stage crops, their harvest links, producers, processor inputs, the six product and field IDs, the eight new menu entries and their labels, and all three sets of inventory icons. The household fixture covers the missing-input cases, producer yields, closed stalls and smokehouse preservation. All 17 Rust tests, native C tests with address and undefined behavior sanitizers, AI fixture, Rust formatting and Linux and Windows-target Clippy passed. Rebuilding from stock produced identical patch and LAN adapter bytes.

**Still open.** Verify every later-tier recipe in a live city, cattle and beef byproducts, ship transfers for the four goods, AI advancement, multiplayer on separate PCs, Windows runtime and long sessions. The AI has no specific plan for the new buildings. No claim of multiplayer stability or performance improvement follows from these solo runs.

## Historical Phase 3 household tests before independent farm stocks

**Steam History Edition, English, Proton Experimental.** The previous build ran Spice Coast with two Hard opponents. The generated ship carried 25 tonnes of potatoes. A previous attempt produced an empty hold because the stock scene still identified the slot as unused. The solo generator now writes the food names into the scenario goods dictionary and the Rust test checks them.

- Unloaded all 25 tonnes with zero fish in the town. A home started with emergency provisions, grew from five to eight pioneers and replenished its food coverage at the market. The original house panel showed 2/2 varieties, Vegetables, Add protein and 0.04 t projected loss. Starting provisions did not satisfy protein.
- Saved as `plusfood4` before building a fishery. Reloaded in the same game session and again after a complete Steam game restart. The house retained eight residents, 2/2 varieties, Vegetables and Add protein. Connected a fisherman's hut to the port with a dirt road. Once fish arrived, the panel showed 3/2 varieties and Diet ready. The market later showed 8 t fish and 22 t potatoes, with 0.12 t projected city spoilage. Both opponents had one town and 48 residents at the end of that run. The native LAN menu still showed Host LAN, Join LAN and World settings.
- A longer development run before the revised AI planner reached 88 and 72 AI residents. The player reached eight on potatoes with zero fish in the Food market. When the initial fish field fell to 7%, the household still showed 100% fed. The final build excludes the initial ration from variety and protein from the outset. The two runs had different durations and cannot measure the planner's performance against the earlier build.

**Installer checks.** Both archives passed integrity tests. On a separate stock copy, the packaged Linux installer completed setup twice, verification and uninstall. All 21 stock hashes matched after removal. The real Steam installation retained all 21 Plus hashes.

**Automated coverage.** All 17 Rust tests passed. The Rust suite exercises the generator, installer, archive checks and local socket pairing. The native household test simulates repeated purchases and stockouts for each eligible staple and tier, switches, cargo in transit, token deliveries, preparation and expiry of all ten dishes, input reserves, hunger, advancement ratings, spoilage and sale counters. The C fixture passed with address and undefined behavior sanitizers. The AI fixture runs the assembly demand calculation with missing mappings, balanced supplies and asymmetric stocks. The MinGW pairing executable can differ in timestamp and PE checksum between builds. Distribute one complete build to all peers.

**Open tests.** Verify live promotion through all ranks, independent cities in different climates, each late recipe, extended AI growth and recovery, large-city performance, Windows execution and a saved LAN game between separate computers. No conclusions about multiplayer synchronization or late-game stability follow from a local socket test.

## Historical Phase 3.1 results before substitution

The English Steam build ran under Proton Experimental. The combined installation retained Host LAN, Join LAN and World settings in the native menu. Anno indexed all three solo and three LAN presets. Spice Coast loaded with the expected 30,000 gold, 25 tonnes of fish and two rivals. The human ship reached a viable coast and founded a settlement. The warehouse and ship-loading lists showed the five products. The market showed five foods and salt with prices.

An early test using combined diet coverage for population loss emptied the pioneer house despite a supply of fish. The Phase 3.1 build kept the original staple check using the guarded household getters. In the repeated opening the house grew from five residents to eight with fish as the only food. The test save loaded both from the in-game menu and after quitting and relaunching through Steam. The house then displayed eight residents, 45% diet coverage and a potato shortage. The food market showed 24 tonnes of fish, down from 25 tonnes unloaded.

Heinrich reached 63 residents in the Phase 3.1 short run. De La Rourke had no settled island at the end of the run. Investigate his start and subsequent expansion before calling this a reliable two-rival opening. The higher tiers, full production and sale chains, extended performance and a two-computer session remain unverified.

All 17 Rust tests passed including the licensed-data cases. The new tests cover solo world-code reconstruction, one-human rosters, ship ownership, scenario installation and removal, and archive edits with corrupt patch rejection. A native C fixture checked the shortage label. Rust formatting and Linux and Windows-target Clippy passed. Both archives built. The extracted Linux installer completed setup twice, verification and uninstall on a separate local game copy. All 21 replaced files matched their original hashes afterwards. The Windows build has only been cross-compiled.

## Automated checks

Run `cargo test --locked --release -- --include-ignored` with the game installed. The ignored tests read licensed files and write to temporary directories. No active save is used.

- Legacy layouts cover 4,000 seeds and 120 generated scenarios. Verify original preset codes, cargo, opponents, controllers, starting gold, climate records and island links.
- New layouts cover 10,800 settings including all layout, climate, island and AI counts. Check separation, bounds, 32-tile ship clearance and the open center. Rebuild 324 real worlds from codes using boundary seeds and seed 7628. Count land samples, home deposits, all six climates and all five mineral types.
- Check damaged files, failed checksums, recovery from partial updates, stable scenario identity, install and removal.
- Run two-, three- and four-player pairings on local sockets. Exercise guest cancellation, rejoining while the room forms, wrong packs, incomplete rooms, invalid acknowledgements and stable identities. Generate the 32-island scenario independently in two installation directories and compare every island, the briefing, the recipe and the scenario.

## Alpha 3 Steam host results on December 22, 2026

All 15 automated tests passed on Linux with the installed English game data. Rust formatting and Clippy passed, including Windows cross-target checks. Steam launched the installed English game with Proton Experimental.

The host ran in the actual game. Separate Rust test processes used private virtual interface addresses and independent scenario folders on the same machine. The test guest bound a specific local address and used a directed connection to the host. This exercises the host adapter and file comparison. No guest ran the Anno simulation.

- Entered seed 7628, selected 32 islands, Archipelago, Warm climates, three Admiral AI opponents and four humans in the native menu. All three guests built byte-identical scenario, briefing, recipe and island files. Mission showed the correct settings in the game and flag selection worked.
- Returned from the lobby, entered seed 1503 with Backspace, selected Open sea and reversed the three guest connections. The same identities received the same names. All world files matched again.
- The guest button broadcast a discovery query and displayed **Files differ** when a local test host reported a mismatch. Reset and Auto paired with a test guest on Even spread, 24 islands and two Hard rivals.
- Also tested cancellation, fixed two-person pairing and reusing a generated world after restarting during development. A menu issue with extra launcher output led to a dedicated results pipe. Numeric input after leaving a lobby was corrected.

Map checks verify encoded resources, land samples and separation. They do not measure actual building space, port construction, optimal sailing routes, equal economic outcomes or AI competence. The additional W options such as a native graphical preview, individual faction switches and advanced exploration rules remain proposed.

## What still needs real matches

Use separate licensed PCs with matching builds, individual profiles and a trusted private network. Keep the same host, guest installations and local seat files throughout. Start from fresh worlds. Record Steam build, Plus version, seed, settings, operating systems, adapters, elapsed game time and first visible difference. Keep each PC's own named checkpoint. Do not overwrite an existing save.

1. With two humans and no AI, host Safe Haven, join by discovery, choose separate flags and start. Build, trade, pause and change speed. Check that the other player sees the same ships, towns and trades. Repeat with the guest hosting.
2. With two humans, set seed 7628, 32 islands, Archipelago, Warm climates, three Admiral opponents and two humans. Verify Mission and flags. Confirm all AI settle and expand. Inspect ports, crops, deposits and buildable coastlines. Repeat on Even spread and Open sea.
3. Save a named multiplayer checkpoint. Verify a copy exists on both computers. Return to desktop. Reopen, pair with the last world and the same count, choose Load game and check the same flags and towns return. Sail and trade again. Save and reload a second time.
4. Repeat with three and four human players. Reverse guest arrival order after quitting. Check that no name or flag moves to another friend. Repeat across Windows and Proton.
5. Intentionally cancel a guest during search, retry, and check one seat per person. Separately test a dropped player during play. Check recovery from the last shared checkpoint. In-session reconnect is unverified.
6. Run a populated map for at least an hour with AI and busy routes. Compare state after a save cycle and record frame times, memory, desyncs and any stalls against an equivalent stock session.

Any crash, divergent simulation, missing player, invalid start, unreadable save or unexplained resource mismatch keeps the relevant check open. A passing local socket test cannot certify these outcomes.

## Phase 5 industry preview, 23 December 2026

The installer ran on an isolated stock copy. Its check passed before the game indexed the new scenarios. After removal, all 29 patched files matched their original SHA-256 digests and both LAN tools were absent. The seven existing game saves were checked separately and retained their original digests.

- All 26 Rust tests passed, including the local game matrix and pairing tests. The C household suite passed with address and undefined behavior sanitizers.
- The [archive tests](../native/test_farms.py) decoded 906 frames in each of the three building archives. The [command tests](../native/test_cargo.py) ran the installed native code in an emulator with controlled city, ship, worker and game objects. They covered 75 product IDs, both trader controllers, all six ship orders, domestic and foreign wine transfers, the new recipes and 180 barrel stock reloads in memory.
- The browser recorder checked 324 states across 25 panels with no live captures. Chromium exercised the house editor and economy report. The C tests checked the new house payments, rival site selection and shortage decisions.

No live industrial town, natural promotion to citizens, sustained rival profit or two-computer LAN session has been verified for this revision. See the [remaining playtests](phase-5.md#acceptance-checks-for-the-new-chains).

## Custom coasts, domestic shipping and fleet supply · 24 December 2026

**Live on the test PC, Steam History Edition, Proton, 1920 × 1080.** Generated and recalled a solo recipe through the native menu. The product limits in a warehouse survived a named save and reload. The scripted industry and shortage runs reached six and eight simulation minutes respectively. A fresh North Wind run reached fifteen simulation minutes. The three rivals reached 88, 146 and 72 inhabitants, with no underfed houses at the final sample. All three still had negative estimated operating balances over the last ten minutes.

The first live escort test showed that the small trader discards gun counts. The revised 2403 archipelago uses the native two-hold small warship. Each of three players started with one trader and one escort carrying two guns. Sailed to the coast, placed a warehouse and unloaded 45 t of tools. Keeping 25 t showed 20 t available for shipping and 5 t landing space. Saved with the escort order active, restarted the game and loaded the copy from a second profile. The 25 t reserve, escort order, two guns, 24 volleys and 15 remaining rations survived. Brought the escort within range and checked the warehouse fleet totals. A forester's hut added 150 gold to the building counter. Dirt roads did not count towards this building total.

**Installed code exercised in isolation.** The cargo fixture runs the installed simulation routines under emulation. Two distinct hulls shared one reserve and landing target, with a skipped trip and restored cargo. A ship exhausted all 24 volleys and could still move. An empty magazine stayed empty after reloading. A reserve, foreign ownership and missing materials each prevented a withdrawal. The test covered one pair of repair materials across five steps and a reload, a missing escort, an escort sailing away, an empty escort, a supplied escort, a lost escort and manual withdrawal. It exercised successful and rejected purchases and sales for 81 goods. The world tests checked all eight sea combinations in both solo and LAN scenarios. Chromium checked both installed charts, the resource toggle, P3 import and the existing interface previews.

**Still open.** Repeat on separate LAN PCs, under Windows and at compact resolutions. Exercise actual naval combat through a blockade, a lost escort, shipyard repair and relief. Check a sustained campaign on more seeds. The automated firing and convoy tests alone do not establish live combat balance or multiplayer synchronization.

## Neighborhood shopping and coastal surveys

The first full minute observed in Underfort showed 20 filled food orders, zero short orders and 12 receipts at homes. The hall matched the event counts. Each count covers its own location within 24 tiles. There is no shopper identity link and an unsuccessful search that never reaches a stand cannot generate an order. Compare one market against two before changing service radii or capacity.

Two transient windows per city reserve 48 KiB plus a 16-byte header. Each accepts 4,096 events per game minute. A busier minute reports **Too many orders**. A reload starts counting again. Offline tests cover partial and refused purchases, candidate checks, boundary distances, overflow, turnover and receipts.

The [starting coast check](lab.md#starting-coast-checks) passed 378 of 378 landfalls across six seeds, three layouts and three climate and island-count pairings. Each offered space for separate clay and stone sites with a road margin within 24 tiles of shore. The check uses land masks. Slopes, forests, port construction and cart paths need in-game checks. A ship in First Harvest revealed the clay bonus off an unclaimed prairie island before settlement.

At 1920 × 1080 the original background only cleared its first 999 pixels. Reproduced stale carrots, apples and clay over water, then moved all seven cells inside that region. After rebuilding and loading the scouting save, checked five northern crops, six prairie icons including clay, seven jungle icons including clay and five steppe icons including stone. The full row cleared over water and the clay icon disappeared on returning to northern land. The live preview check matched both produce sprites. Other screen sizes and high-tier material layouts still need visual playtests.
