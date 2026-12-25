# Phase 5.2.1 · Test lab

Use the smallest test that exercises the change. Only the live driver sends input. Normal runs use Anno’s own speed controls. An optional experimental Steam session accelerates single-player tests. No test needs a personal save.

| Command | Coverage |
| --- | --- |
| `./lab fast` | Production and freight accounting, interruptions, 400 households, three rival planners and the existing demand, promotion and economy tests |
| `./lab check` | Fast suite plus Rust, installed farm archives, cargo, automatic routes, merchants, the strict interface preview and Chromium |
| `./lab check --captures DIR` | Also compare [named native panels](ui-preview.md) in DIR |
| `./lab review FILE.jsonl` | Reanalyze a recording offline. Add `--case shortage` to recheck fuel recovery. Also reads older [town accounts](economy.md) |
| `./lab margins FILE.jsonl` | Compare recorded and hypothetical retail balances across all of a player’s ports |
| `./lab roads` | Read the open solo map once and compare loading entrances with access from any tile along an edge |
| `./lab shopping 6 --island 0` | Observe six complete shopping minutes in one town and list occupied homes with no receipts |
| `./lab record 1200` | Observe an already open solo game for 20 simulation minutes without controlling it |
| `./lab clock 16` | Start Steam with a temporary single-player timing change. Use only on the Linux lab PC with Anno closed |
| `./lab clock` | Recover the installed frame after an interrupted launch, with Anno closed |
| `./lab live production` | Build six industries on Ore Monopoly and follow the first glass delivery for six simulation minutes |
| `./lab live shortage` | Withhold charcoal until about +140 seconds and check recovery over eight simulation minutes |
| `./lab live rivals` | Observe North Wind for 15 simulation minutes with three rivals |
| `./lab live progression` | Observe Spice Coast for 20 simulation minutes with two rivals |

Run from the repository root on Linux. Use uv, GNU Make and a C11 compiler for fast tests. For the full suite use the [build environment](../CONTRIBUTING.md), Chromium, the matching installed English Plus game. Set `ANNO1503_DIR` for another Steam library. The launcher resolves the Python dependencies. Cargo builds the optional `lab` feature under `target/lab/rust`, separate from the packaged installer.

Each run prints the path to its local `target/lab/<timestamp>/index.html`. Open it after the run. Search, filter by outcome, open logs and town charts, or download results as JSON. The exit code indicates failed checks or an interrupted run. Watch items need investigation. A closed process can indicate a crash or a normal exit. The recorder cannot determine the cause. Recordings include rival data. Use single player only and keep recordings and game captures private.

## Diagnosing a declining town

`./lab roads` follows cardinal road links from inland halls to each producer. It checks the operating game’s entrance masks and rotation, then repeats the distance comparison using every tile along the four sides. Diagonal contact never counts. The summary shows how many additional buildings would connect, how many routes would get shorter and the total reduction in road tiles. In the all-side build the two counts and the distance saving should all be zero. A discrepancy indicates stale or incomplete catalogue data. A player can pause before sampling for a stable snapshot. This diagnostic does not change doors, carts or arrows. It measures the shortest available road. An individual cart can take another route. Compare the result with local bin changes in a recording.

The lab recorder includes the last municipal check in each sample. `lab.overdue` records the six Town supplies flags in display order. `lab.coverage` is the percentage of residents meeting their rank’s food targets at the last minute check. Older recordings lack these readings. The separate `hungry` counter counts occupied homes below half a ration. A town can have no hungry homes and still lose residents to poor service.

A two-minute warning identifies empty taverns, an overdue bill or stored fish and game without a counter while homes are underfed. A gap in accounting resets the timer. The counter check recognizes the three combined markets. It cannot prove that a particular household can walk to the stand. Compare otherwise identical runs over the same clock interval and include every island in the balance.

## How fast tests work

The C fixture calls the actual Plus excavation, recipe, household and AI routines with synthetic towns. One simulated hour includes 3,600 one-second industry updates, 288,000 household updates and 720 rival planning rounds. The fixture models a cart departing once per minute and arriving a second later. It checks every step against expected extraction, in-transit cargo, local bins, consumption and finished output. Two missed fuel deliveries leave 57 productive minutes after startup. Expected totals are 228 t of bricks and 57 t of glass.

Batches of 1, 4, 16, 32 and 64 seconds must produce identical checksums. Every intermediate step still runs. This isolates rules for rapid iteration. It omits Anno's map, paths, household movement, graphics, save system and network. The compiled cargo tests cover all products, load and unload commands, automatic route orders and the free traders on controlled objects.

## Live checks on the test PC

Start Steam and Plus. Leave the game on the main menu with the **plustest52** disposable profile selected. Launch the command from a remote terminal while Anno has focus. The driver requires the calibrated 1920 × 1080 English display at (0, 0), Hyprland, grim, XWayland and XTest. Leave controls untouched. The driver verifies the profile label and menu states, monitors focus and stops on a mismatch. A successful run returns to F5, creates a new named save through the Options panel and checks its header, size and title before leaving the world. The report links to checkpoint.txt with the title and filename. An unverified save leaves the world open for recovery. On interruption it stops input and leaves the screen for inspection. Anno may autosave on its own. Never use a personal profile for unattended runs.

F7 is the highest speed documented by the installed History Edition help. Live time starts at the first observed town. A wall clock deadline and a check for missing accounting updates bound the driver. Fresh Ore Monopoly runs use the starting camera and capture the Mines panel under `captures/mines.png`. The lab checks the five available icons and the locked furniture slot against this capture. Use that directory with the next `check --captures` run. The continuous maps leave the player's ship at sea and require every rival to reach 40 residents. Rank milestones, cash and nutrition help track subsequent growth. Use a longer read-only recording to test later promotions in a played town.

### Faster Steam simulations

1. Exit Anno and run `./lab clock 16` from the repository root. Wait for the message confirming restoration on disk. Use the same dependencies as `./lab check`.
2. Leave Anno focused on the main menu with **plustest52** selected. Run `./lab live shortage --seconds 900` or `./lab live progression --seconds 3600` from the remote shell. The duration can extend a case up to 86,400 simulation seconds.
3. Exit Anno completely before resuming normal play. A normal Steam launch uses the regular clock. If staging was interrupted, run `./lab clock` with Anno closed and check `./launch check` before restarting.

Before the status row fix, North Wind crashed during both fresh and consecutive accelerated trials. The regular clock also crashed when moving the pointer to a screen edge. Only that last run captured the failing instruction. The input handler read a missing control in the former fertility row. The installed regression test now covers edge positions, empty slots, every control and repeated cleanup. Keep interrupted recordings separate from completed comparisons.

For a manual retest on the test PC, start North Wind on the disposable profile with the regular clock. Move the pointer to the center of each screen edge and hold for 2.5 seconds, returning to the center of the playfield each time. Repeat at each corner. No click or wheel input is needed to trigger the original failure. Repeat after changing zoom, then quit to the profile without saving and start a fresh world. In the 23 December retest the game stayed open through 48 edge and corner visits over two worlds and returned to the profile after both runs.

For a hands-off economy test, load a disposable checkpoint in the clock session, select F7 and use `./lab record 3600`. Keep the original checkpoint and save any later branch under a new name. With 16 updates, even F5 runs accelerated until you exit Anno. Relaunch normally to inspect the saved town at regular speed. The [Underfort trial](validation.md#accelerated-replay) measured 63.91× for a quiet hour. Manual construction and bigger populations can lower that figure.

The experiment supports 2, 4, 8 or 16 updates per frame in the installed Plus single-player loop. It repeats Anno’s AI and world calls in order after the normal pause and elapsed-time checks. Each update uses the same bounded step. The installed suite checks the call sequence, step size, pause behavior and file recovery. Keep these sessions strictly for disposable solo testing. The network scheduler is unchanged. Do not join LAN games or open personal worlds during a trial.

The lab checks the exact Plus frame hash and instruction site, links the original file as a backup and stages the change for launch. Once the Steam game has mapped the trial file, the lab restores and verifies the original bytes on disk. The loaded process retains the trial until exit. A PID and process start time identify this session to the recorder. The trial is excluded from all distributed patches and installers.

The driver waits for the world and AI modules in the focused Anno process before sending the speed key. This avoids starting the recorder while a cold load is still initializing the AI. The driver slows construction to roughly 4× or 8× and then presses F7. Use `--speed-key F6` for a lower target or F5 or F8 to go slower. With 16 updates the nominal F7 target is 64×. The measured rate depends on CPU load and the world. The report shows the average and the final three simulation minutes separately. Repeat any suspicious behavior at ordinary F7 speed. Different runs can have different delivery times and outcomes.

### Comparing rival economies

For the three-hour target use `./lab live progression --seconds 11220` and `./lab live rivals --seconds 11220`. The extra seven minutes allow time to found a settlement. Each rival must have three hours of continuous habitation, finish with Citizens or higher, have positive cash and average a positive operating balance over the final ten minutes. The balance includes outposts without residents and needs at least 140 accounting samples per active island in that window. A gap longer than nine simulated seconds restarts the habitation clock. A missed target is a **watch** result, independent of whether the simulation ran successfully.

For a shorter comparison run `./lab live progression --seconds 7200` on Spice Coast and `./lab live rivals --seconds 7200` on North Wind. Use `./lab review FILE.jsonl --case progression` or `--case rivals` to apply the same analysis to an earlier recording.

- After 15 minutes, check each established rival for a food counter and recorded purchases of fish, game or potatoes. The report separates these sales and flags towns that held 8 t or more of potatoes with less than 1 t of recorded potato purchases. Vegetable farm additions count observed increases between consecutive samples. The count can miss a farm that disappears before the next sample. Peak vegetable stocks and purchases are separate measures. An early market warning means no island of that rival showed the required rank before the market appeared. Earlier unlocks can be missing from partial recordings.
- Compare peak and final residents at settler rank or higher. A promotion counts towards retention. After an hour the report flags towns still below 25 settlers and towns that reached 240 settlers or higher without ever reaching citizens. The separate peak for citizens and higher ranks keeps a temporary promotion visible. A separate survival check counts rivals still holding a town of at least 40 residents in their last sample, ignoring villages and towns missing from the final eight seconds.
- The last ten minutes show estimated sales less building upkeep per minute, based on the observed four-second accounting cycles. Gaps are omitted. Treasury changes also include construction and trading.
- Grain, eggs and poultry show the largest current producer bin and current and peak stocks in town. A full coop with no observed stock in town warrants a closer look. Stock levels alone cannot identify the cart or rule out imports.
- The settler delivery report lists categories never observed in an occupied home. The citizen diet figure counts houses with at least five qualifying foods together, the necessary protein, processed food and vegetables, and staple coverage of at least 109/128. It uses observed portions and dish timers. It cannot confirm unlock flags, native service scores, happiness or permission to build. Older recordings without these fields omit the report.
- For a rival observed with at least 240 settlers or higher and no church, the report checks whether four tonnes of cut stone and two tonnes of glass were ever available together. These stocks alone do not prove the building could be placed.
- Two or more occasions when a town regained potato or vegetable farms and lost all of that type again within 30 seconds trigger a rebuilding warning. Gaps interrupt the measurement. Check the drinks history and cash before drawing conclusions.
- A rival with settlers and a tavern triggers a supply warning after two minutes with empty tavern bins and less than one tonne of spirits, beer and rum combined in town. An interrupted recording resets the timer. Use `./lab review FILE.jsonl` to check a prior run with drink records.
- Underfed homes alongside at least six tonnes of fish and game trigger a coverage warning. Check the positions of stands and actual purchases before attributing a shortage to production.

### Interpreting results

- Speed is the change in simulation ticks divided by 500 and elapsed wall seconds. Town read p95 measures the recorder's sampling cost. It does not measure rendering speed.
- The lab records local input and output quantities by building type and tile. A pickup warning needs an unchanged output of at least one tonne for two minutes. When the town reaches its recorded capacity for that product, the timer resets. Recordings without a known capacity keep the original check. An input warning needs an empty output and a consistently missing ingredient for the same interval. A full store or deliberate pause can explain either. Compare the local and town quantities and check if the building still exists in the last sample. Gaps break the timer.
- The final report lists persistent pickup delays by building and coordinates. It flags at least 2 t unchanged for the last ten uninterrupted simulation minutes while the store has room. Check the road against actual loading entrances, then check cart availability. A delay alone cannot identify the cause.
- Other warnings include an exhausted treasury, a population loss of at least half from a peak of 40 or more, two minutes of hunger and ten minutes without a change in rival population or buildings.
- Live samples can miss simultaneous deliveries and production. Use the controlled freight and recipe tests for exact accounting. The construction scenario checks for fuel in the glassworks, glass in its local bin and then glass in town storage.
- In Ore Monopoly the driver requires all 53 settler homes to stay occupied and at least 95% of the starting settlers to remain. It flags dips below 790 and requires full population recovery on runs over ten minutes. The village must buy fish, finish with 56 residents and have no observed underfed homes. Village markets identify a separate population from the expansion rival.
- The interface suite checks the catalog at both panel sizes, including construction rotations and zooms. Comparisons with the running game require captures. A clean suite does not establish multiplayer synchronization or long-term AI solvency.

## Testing food prices offline

Run the following command on a Plus town recording to ask how much the same purchases would have earned if fish had sold for 20 gold less per tonne and smoked meat for 25 more.

```sh
./lab margins target/economy/RECORDING.jsonl --skip 300 --seconds 300 --delta 26 -20 --delta 62 25
```

The two times are simulation seconds from the player's first recorded town and the duration to compare. Both default to 300. Use `--seat 1` for the first rival. Repeat `--delta` once per [recorded food ID](../src/economy.rs). Omit all changes to measure the recorded balance alone. Salt and other goods without individual purchase counters cannot be repriced.

The tool counts the fourth goods column, purchases in 1/256 t, and estimates retail receipts less building charges over 15 accounting cycles per budget minute. It includes uninhabited ports, reports the average population by rank and rejects incomplete windows. The player total per 100 people includes those ports' costs. Ships, construction, international trade, customer reactions and production changes are outside this calculation. Verify a candidate in fresh worlds before changing the release.

## Starting coast checks

Run `ANNO1503_DIR="/path/to/stock/game" cargo test --locked --release --lib generated_landfalls -- --ignored --nocapture` with a C11 compiler available as `cc`. The test generates 54 maps from the local game and passes each starting island's land mask to `dev/test_landfall.c`. It checks the Plus clay and stone rules, both lot orientations, room for roads and separation between the two sites. Confirm actual placement, clearance, road access and collection in play.

## Comparing food stands

Use `./lab shopping 6 --island 0 > one.jsonl` in an open single-player game on Proton. The island number defaults to zero. The recorder reads one town, including every stand and occupied home. The hall display covers a smaller area. Start just after loading. After the first partial minute the recorder prints one JSON line per complete minute and a final summary. Pausing pauses the count. Reloading, missing a window or overflowing the event log invalidates the run. Only use runs with a final summary.

Reload the same save, add a second stand before the first full minute begins and record to a different file. Keep roads, population, permitted goods and production unchanged. Check that the pulse ranges match. Use the stand coordinates to distinguish extra orders from orders diverted away from the original stand. The final row lists each home that received food and the number of receipts. For homes occupied at every sampled boundary with no receipts, the report lists the tile and how often the home fell below the recorder's food threshold. Existing supplies can last for several minutes. Absence of deliveries alone cannot establish that the route is blocked. Avoid rebuilding houses during the run because the comparison uses locations.

To check the original hut artwork and menu buttons after a local build, run `python native/test_farms.py "/path/to/Plus" "/path/to/stock/game"` with the lab dependencies. The optional second folder enables byte comparisons without distributing game assets.
